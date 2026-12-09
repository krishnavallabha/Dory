import json

import httpx
import pytest

from app import db, eligibility, router, settings, worker

RULES = {"eligibility": [{"quote": "Open to final-year students in India.", "source": "https://x.example/"}]}
PROFILE = {"skills": ["Python"], "eligibility_notes": "Final-year BTech student, India"}


@pytest.fixture(autouse=True)
def one_provider(monkeypatch):
    for n in range(1, router.MAX_PROVIDERS + 1):
        for part in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.setenv(f"LLM_{n}_{part}", "")
    monkeypatch.setenv("LLM_1_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_1_API_KEY", "k")
    monkeypatch.setenv("LLM_1_MODEL", "openai/gpt-oss-120b")


def ai_says(reply):
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        if isinstance(reply, int):
            return httpx.Response(reply)
        content = reply if isinstance(reply, str) else json.dumps(reply)
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


@pytest.mark.parametrize("verdict", ["likely", "unlikely", "unknown"])
def test_verdict_passed_through(verdict):
    client, calls = ai_says({"verdict": verdict, "reasons": [" Final-year students only "]})
    assert eligibility.check(RULES, PROFILE, client) == {"verdict": verdict, "reasons": ["Final-year students only"]}
    sent = json.loads(calls[0]["messages"][1]["content"])
    assert sent["rules"] == ["Open to final-year students in India."]
    assert sent["profile"]["eligibility_details"] == PROFILE["eligibility_notes"]


def test_no_rules_is_unknown_without_a_call():
    client, calls = ai_says({"verdict": "likely", "reasons": []})
    result = eligibility.check({"eligibility": []}, PROFILE, client)
    assert result["verdict"] == "unknown" and calls == []


def test_empty_profile_is_unknown_without_a_call():
    client, calls = ai_says({"verdict": "likely", "reasons": []})
    result = eligibility.check(RULES, {"skills": [], "eligibility_notes": "  "}, client)
    assert result["verdict"] == "unknown" and "Settings" in result["reasons"][0]
    assert calls == []


@pytest.mark.parametrize("reply", [{"verdict": "you qualify", "reasons": []}, "yes", 500])
def test_anything_else_is_unknown(reply):
    client, _ = ai_says(reply)
    assert eligibility.check(RULES, PROFILE, client)["verdict"] == "unknown"


def test_worker_stores_the_check(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    monkeypatch.setenv("DATABASE_PATH", path)
    conn = db.connect(path)
    settings.save(conn, settings.Settings(**{**settings.load(conn), **PROFILE}))
    item_id, _ = db.save_item(conn, "https://x.example/job", "extension", "Job, link in bio")
    db.set_type(conn, item_id, "job")
    client, calls = ai_says({"verdict": "likely", "reasons": []})
    worker.run_research(conn, client, find=lambda q: [], get=lambda url: None)
    record = db.get_item(conn, item_id)["research"]["record"]
    conn.close()
    assert record["eligibility_check"]["verdict"] == "unknown"  # no page, so no rules
    assert calls == []


def test_thinking_models_are_understood():
    verdict = eligibility.parse_verdict('<thought>maybe</thought>{"verdict": "likely", "reasons": []}')
    assert verdict.verdict == "likely"
