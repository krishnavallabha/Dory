import pytest
from fastapi.testclient import TestClient

from app import db, router
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    # Whatever is in the real .env, tests use exactly these two slots.
    for n in range(1, 10):
        for part in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.setenv(f"LLM_{n}_{part}", "")
    monkeypatch.setenv("LLM_1_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_1_API_KEY", "secret-groq-key")
    monkeypatch.setenv("LLM_1_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("LLM_2_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
    monkeypatch.setenv("LLM_2_API_KEY", "secret-google-key")
    monkeypatch.setenv("LLM_2_MODEL", "gemini-3.5-flash-lite")
    return TestClient(app)


def body(**changes):
    base = {
        "skills": ["Python", "SQL"],
        "interests": ["AI"],
        "eligibility_notes": "Final-year student",
        "research_daily_limit": 5,
        "providers": [
            {"slot": "LLM_1", "enabled": True, "model": "openai/gpt-oss-120b"},
            {"slot": "LLM_2", "enabled": True, "model": "gemini-3.5-flash-lite"},
        ],
    }
    return {**base, **changes}


def test_defaults_come_from_env_in_slot_order(client):
    data = client.get("/api/settings").json()
    assert [(p["slot"], p["model"], p["enabled"]) for p in data["providers"]] == [
        ("LLM_1", "openai/gpt-oss-120b", True),
        ("LLM_2", "gemini-3.5-flash-lite", True),
    ]
    assert data["research_daily_limit"] == 5
    assert "openai/gpt-oss-20b" in data["providers"][0]["models"]


def test_keys_never_leave_the_backend(client):
    text = client.get("/api/settings").text + client.put("/api/settings", json=body()).text
    assert "secret-groq-key" not in text and "secret-google-key" not in text


def test_save_changes_order_model_and_profile(client):
    new = body(providers=[
        {"slot": "LLM_2", "enabled": True, "model": "gemma-4-26b-a4b-it"},
        {"slot": "LLM_1", "enabled": False, "model": "openai/gpt-oss-20b"},
    ])
    assert client.put("/api/settings", json=new).status_code == 200
    data = client.get("/api/settings").json()  # a fresh read, from the database
    assert [(p["slot"], p["model"], p["enabled"]) for p in data["providers"]] == [
        ("LLM_2", "gemma-4-26b-a4b-it", True),
        ("LLM_1", "openai/gpt-oss-20b", False),
    ]
    assert data["skills"] == ["Python", "SQL"]


@pytest.mark.parametrize(
    "providers",
    [
        [{"slot": "LLM_1", "enabled": True, "model": "not-a-real-model"}],
        [{"slot": "LLM_1", "enabled": True, "model": "gemini-3.5-flash-lite"}],  # other provider's model
        [{"slot": "LLM_5", "enabled": True, "model": "x"}],  # no key in .env
        [{"slot": "LLM_1", "enabled": True, "model": "openai/gpt-oss-20b"}] * 2,  # twice
        [{"slot": "../etc", "enabled": True, "model": "x"}],
    ],
)
def test_bad_provider_choices_refused(client, providers):
    assert client.put("/api/settings", json=body(providers=providers)).status_code == 422


@pytest.mark.parametrize(
    "changes",
    [{"research_daily_limit": -1}, {"research_daily_limit": 999}, {"eligibility_notes": "x" * 2001},
     {"skills": ["x"] * 51}],
)
def test_bad_profile_values_refused(client, changes):
    assert client.put("/api/settings", json=body(**changes)).status_code == 422


def test_lists_are_tidied(client):
    client.put("/api/settings", json=body(skills=["  Python ", "python", "", "SQL  server"]))
    assert client.get("/api/settings").json()["skills"] == ["Python", "SQL server"]


def test_new_slot_in_env_is_added_and_removed_one_dropped(client, monkeypatch):
    client.put("/api/settings", json=body())
    monkeypatch.setenv("LLM_2_API_KEY", "")
    monkeypatch.setenv("LLM_3_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("LLM_3_API_KEY", "k")
    monkeypatch.setenv("LLM_3_MODEL", "m")
    data = client.get("/api/settings").json()
    assert [p["slot"] for p in data["providers"]] == ["LLM_1", "LLM_3"]
    third = data["providers"][1]
    assert third["can_change_model"] is False and third["models"] == ["m"]


def test_unknown_provider_model_cannot_be_changed(client, monkeypatch):
    monkeypatch.setenv("LLM_3_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("LLM_3_API_KEY", "k")
    monkeypatch.setenv("LLM_3_MODEL", "m")
    ok = [{"slot": "LLM_3", "enabled": True, "model": "m"}]
    assert client.put("/api/settings", json=body(providers=ok)).status_code == 200
    bad = [{"slot": "LLM_3", "enabled": True, "model": "other"}]
    assert client.put("/api/settings", json=body(providers=bad)).status_code == 422


def test_env_model_outside_the_list_is_still_allowed(client, monkeypatch):
    monkeypatch.setenv("LLM_1_MODEL", "some/new-model")
    card = client.get("/api/settings").json()["providers"][0]
    assert card["model"] == "some/new-model" and card["models"][0] == "some/new-model"
    assert client.put("/api/settings", json=body(providers=[
        {"slot": "LLM_1", "enabled": True, "model": "some/new-model"},
    ])).status_code == 200


def tried():
    return [(p["name"], p["model"]) for p in router.providers()]


def test_router_follows_env_until_something_is_saved(client):
    assert tried() == [("LLM_1", "openai/gpt-oss-120b"), ("LLM_2", "gemini-3.5-flash-lite")]


def test_router_uses_saved_order_model_and_switch(client):
    client.put("/api/settings", json=body(providers=[
        {"slot": "LLM_2", "enabled": True, "model": "gemma-4-26b-a4b-it"},
        {"slot": "LLM_1", "enabled": True, "model": "openai/gpt-oss-20b"},
    ]))
    assert tried() == [("LLM_2", "gemma-4-26b-a4b-it"), ("LLM_1", "openai/gpt-oss-20b")]
    client.put("/api/settings", json=body(providers=[
        {"slot": "LLM_2", "enabled": False, "model": "gemma-4-26b-a4b-it"},
        {"slot": "LLM_1", "enabled": True, "model": "openai/gpt-oss-20b"},
    ]))
    assert tried() == [("LLM_1", "openai/gpt-oss-20b")]


def test_saved_model_dropped_when_slot_changes_provider(client, monkeypatch):
    client.put("/api/settings", json=body())
    monkeypatch.setenv("LLM_1_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("LLM_1_MODEL", "m")
    assert tried()[0] == ("LLM_1", "m")


def test_unreadable_saved_settings_fall_back_to_defaults(client, tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    conn.execute("INSERT INTO settings VALUES ('owner', 'not json')")
    conn.commit()
    conn.close()
    assert client.get("/api/settings").status_code == 200


def test_keywords_and_switch_are_saved(client):
    assert client.get("/api/settings").json()["auto_match"] is False
    new = body(keywords=["hackathon", " hackathon ", "Internship"], auto_match=False)
    assert client.put("/api/settings", json=new).status_code == 200
    data = client.get("/api/settings").json()
    assert data["keywords"] == ["hackathon", "Internship"]
    assert data["auto_match"] is False
