import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import db, moods, router, telegram, worker
from app.main import app

SONG = {"song": "Blinding Lights - The Weeknd", "mood": "energetic", "sure": True}
NOT_A_SONG = {"song": "", "mood": "", "sure": True}


@pytest.fixture(autouse=True)
def one_provider(monkeypatch):
    for n in range(1, router.MAX_PROVIDERS + 1):
        for part in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.setenv(f"LLM_{n}_{part}", "")
    monkeypatch.setenv("LLM_1_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_1_API_KEY", "k")
    monkeypatch.setenv("LLM_1_MODEL", "openai/gpt-oss-120b")


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    yield connection
    connection.close()


def ai_says(*replies):
    calls = []

    def handler(request):
        reply = replies[min(len(calls), len(replies) - 1)]
        calls.append(json.loads(request.content))
        if isinstance(reply, int):
            return httpx.Response(reply)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def video(conn, caption, url="https://www.instagram.com/reel/a/", type="video"):
    item_id, _ = db.save_item(conn, url, "extension", caption)
    db.set_type(conn, item_id, type)
    return item_id


def test_a_song_gets_its_mood(conn):
    item_id = video(conn, "This song on repeat: Blinding Lights by The Weeknd")
    client, calls = ai_says(SONG)
    assert worker.run_moods(conn, client) == 1
    assert db.get_item(conn, item_id)["song"] == {"song": "Blinding Lights - The Weeknd", "mood": "energetic", "sure": 1}
    assert json.loads(calls[0]["messages"][1]["content"])["caption"].startswith("This song")
    assert worker.run_moods(conn, client) == 0 and len(calls) == 1  # checked once


def test_only_videos_are_checked_and_not_songs_have_no_mood(conn):
    video(conn, "Senior Python job", url="https://jobs.example/1", type="job")
    talk = video(conn, "A talk on databases")
    client, calls = ai_says(NOT_A_SONG)
    assert worker.run_moods(conn, client) == 1 and len(calls) == 1
    assert db.get_item(conn, talk)["song"] is None


def test_empty_caption_needs_no_call(conn):
    video(conn, "")
    client, calls = ai_says(SONG)
    assert worker.run_moods(conn, client) == 1 and calls == []


@pytest.mark.parametrize("reply", ["not json", {"song": "X", "mood": "spooky", "sure": True}, {"song": "X"}])
def test_bad_replies_are_refused(reply):
    with pytest.raises(ValueError):
        moods.parse_tag(reply if isinstance(reply, str) else json.dumps(reply))


def test_failure_waits_and_tries_again(conn):
    item_id = video(conn, "Blinding Lights")
    client, calls = ai_says(500)
    assert worker.run_moods(conn, client) == 0
    assert worker.run_moods(conn, client) == 0 and len(calls) == 1  # waiting
    conn.execute("UPDATE moods SET next_try = datetime('now', '-1 second')")
    client, _ = ai_says(SONG)
    assert worker.run_moods(conn, client) == 1
    assert db.get_item(conn, item_id)["song"]["mood"] == "energetic"


def test_unsure_mood_is_asked_once(conn):
    item_id = video(conn, "Some tune")
    client, _ = ai_says({**SONG, "sure": False})
    worker.run_moods(conn, client)
    sent = []
    assert moods.ask_unsure(conn, lambda text: sent.append(text) or True) == 1
    assert f"/mood {item_id} <mood>" in sent[0] and "I guessed energetic" in sent[0]
    assert moods.ask_unsure(conn, lambda text: sent.append(text) or True) == 0 and len(sent) == 1


def test_failed_ask_is_tried_again(conn):
    video(conn, "Some tune")
    worker.run_moods(conn, ai_says({**SONG, "sure": False})[0])
    assert moods.ask_unsure(conn, lambda text: False) == 0
    assert moods.ask_unsure(conn, lambda text: True) == 1


def test_sure_moods_are_not_asked(conn):
    video(conn, "Blinding Lights")
    worker.run_moods(conn, ai_says(SONG)[0])
    assert moods.ask_unsure(conn, lambda text: pytest.fail("asked")) == 0


def test_owner_changes_mood_in_telegram(conn):
    item_id = video(conn, "Some tune")
    worker.run_moods(conn, ai_says({**SONG, "sure": False})[0])

    def say(text):
        return telegram.handle_update(conn, {"message": {"chat": {"id": 5}, "text": text}}, "5")[1]

    assert say(f"/mood {item_id} Chill") == "Mood set to chill."
    assert db.get_item(conn, item_id)["song"] == {"song": SONG["song"], "mood": "chill", "sure": 1}
    assert moods.ask_unsure(conn, lambda text: pytest.fail("asked")) == 0  # the owner already chose
    assert "Moods: chill" in say(f"/mood {item_id} spooky")
    assert say("/mood 999 chill") == "No song with that number."
    assert "/mood <item number> <mood>" in say("/mood")
    assert telegram.handle_update(conn, {"message": {"chat": {"id": 7}, "text": f"/mood {item_id} sad"}}, "5") is None


def test_owner_changes_mood_through_the_api(tmp_path, monkeypatch):
    path = str(tmp_path / "api.db")
    monkeypatch.setenv("DATABASE_PATH", path)
    conn = db.connect(path)
    item_id = video(conn, "Blinding Lights")
    worker.run_moods(conn, ai_says(SONG)[0])
    api = TestClient(app)
    assert api.put(f"/api/items/{item_id}/mood", json={"mood": "Sad"}).json() == {"item_id": item_id, "mood": "sad"}
    assert db.get_item(conn, item_id)["song"]["mood"] == "sad"
    assert api.put(f"/api/items/{item_id}/mood", json={"mood": "spooky"}).status_code == 422
    assert api.put("/api/items/999/mood", json={"mood": "sad"}).status_code == 404
    conn.close()
