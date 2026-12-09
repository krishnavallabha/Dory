import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.urls import clean_url

TOKEN = "test-token"
REEL = "https://www.instagram.com/reel/abc123/"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CAPTURE_TOKEN", TOKEN)
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    return TestClient(app)


def post(client, body, token=TOKEN):
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    return client.post("/api/capture", json=body, headers=headers)


@pytest.mark.parametrize("token", ["wrong", "", None, "test-tokenx"])
def test_wrong_or_missing_token_rejected(client, token):
    assert post(client, {"url": REEL}, token).status_code == 401


def test_not_bearer_rejected(client):
    response = client.post("/api/capture", json={"url": REEL}, headers={"Authorization": TOKEN})
    assert response.status_code == 401


def test_empty_server_token_refuses_everything(client, monkeypatch):
    monkeypatch.setenv("CAPTURE_TOKEN", "")
    assert post(client, {"url": REEL}, "").status_code == 401


def test_token_checked_before_body(client):
    assert post(client, {"url": "ftp://x"}, "wrong").status_code == 401


def test_same_reel_in_two_forms_makes_one_item(client, tmp_path):
    first = post(client, {"url": REEL, "caption": "Python internship", "creator": "acme"})
    assert first.status_code == 201
    assert first.json()["created"] is True
    second = post(client, {"url": "https://instagram.com/reels/abc123?igsh=xyz#top"})
    assert second.status_code == 200
    assert second.json() == {"id": first.json()["id"], "created": False}
    conn = db.connect(str(tmp_path / "test.db"))
    item = db.get_item(conn, first.json()["id"])
    conn.close()
    assert item["url"] == REEL
    assert item["status"] == "queued"
    assert [source["kind"] for source in item["sources"]] == ["extension", "extension"]


@pytest.mark.parametrize(
    "body",
    [
        {"url": "ftp://example.com/file"},
        {"url": "javascript:alert(1)"},
        {"url": "not a url"},
        {"url": "https://example.com/" + "a" * 2000},
        {"url": REEL, "caption": "a" * 5001},
        {"url": REEL, "creator": "a" * 201},
        {},
    ],
)
def test_bad_body_is_422(client, body):
    assert post(client, body).status_code == 422


@pytest.mark.parametrize(
    "raw",
    [
        "https://www.instagram.com/reel/abc123/",
        "https://instagram.com/reel/abc123",
        "https://www.instagram.com/reels/abc123/?igsh=MTIz",
        "  https://m.instagram.com/reel/abc123/?utm_source=ig_web_copy_link#x ",
        "https://instagram.com./reel/abc123",
        "HTTPS://WWW.INSTAGRAM.COM/reel/abc123/",
    ],
)
def test_clean_url_instagram_forms(raw):
    assert clean_url(raw) == REEL


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("https://Example.COM", "https://example.com/"),
        ("https://example.com./a", "https://example.com/a"),
        ("https://example.com/Job?id=7&utm_source=x&UTM_medium=y&si=1#apply",
         "https://example.com/Job?id=7"),
        ("https://youtu.be/xyz?si=abc&t=30", "https://youtu.be/xyz?t=30"),
        ("http://user:pass@example.com:8080/a", "http://example.com:8080/a"),
        ("http://[::1]:8000/x", "http://[::1]:8000/x"),
    ],
)
def test_clean_url_other_links(raw, expected):
    assert clean_url(raw) == expected


@pytest.mark.parametrize("raw", ["ftp://x.com", "mailto:a@b.c", "example.com", "", "https://", "http://x.com:99999/"])
def test_clean_url_rejects(raw):
    with pytest.raises(ValueError):
        clean_url(raw)


def test_keywords_need_the_token(client):
    assert client.get("/api/keywords").status_code == 401
    assert client.get("/api/keywords", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_keywords_are_keywords_plus_interests_and_nothing_else(client):
    client.put("/api/settings", json={
        "skills": ["Python"], "interests": ["AI", "robotics"], "keywords": ["hackathon", "ai"],
        "eligibility_notes": "secret details", "auto_match": True,
    })
    data = client.get("/api/keywords", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    assert data == {"auto_match": True, "keywords": ["hackathon", "ai", "robotics"]}
