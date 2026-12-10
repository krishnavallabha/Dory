import pytest

from app import db
from app.telegram import handle_update

OWNER = "111"
REEL = "https://www.instagram.com/reel/abc123/"


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "test.db"))
    yield connection
    connection.close()


def update(text=None, chat_id=111, **message):
    message.setdefault("chat", {"id": chat_id})
    if text is not None:
        message["text"] = text
    return {"update_id": 1, "message": message}


def test_owner_link_saved_with_caption(conn):
    reply = handle_update(conn, update(f"Python internship {REEL}?igsh=x, apply soon"), OWNER)
    assert reply == (111, "Saved.")
    [item] = db.list_items(conn)
    assert item["url"] == REEL
    assert item["caption"] == "Python internship apply soon"
    assert item["status"] == "queued"
    assert db.get_item(conn, item["id"])["sources"][0]["kind"] == "telegram"


def test_other_chat_ignored(conn):
    assert handle_update(conn, update(REEL, chat_id=222), OWNER) is None
    assert db.list_items(conn) == []


def test_no_owner_configured_ignores_everyone(conn):
    assert handle_update(conn, update(REEL), "") is None
    assert db.list_items(conn) == []


def test_same_link_twice(conn):
    handle_update(conn, update(REEL), OWNER)
    assert handle_update(conn, update("https://instagram.com/reels/abc123"), OWNER) == (111, "Already saved.")
    assert len(db.list_items(conn)) == 1


def test_hidden_link_in_forwarded_post(conn):
    message = update(
        "Hackathon open, register here",
        entities=[{"type": "text_link", "offset": 22, "length": 13, "url": "https://devfest.example/apply"}],
    )
    assert handle_update(conn, message, OWNER) == (111, "Saved.")
    assert db.list_items(conn)[0]["url"] == "https://devfest.example/apply"


def test_photo_caption_link(conn):
    message = update(caption=f"Movie night {REEL}")
    assert handle_update(conn, message, OWNER) == (111, "Saved.")


def test_several_links(conn):
    reply = handle_update(conn, update(f"{REEL} and https://example.com/job."), OWNER)
    assert reply == (111, "Saved 2 links.")
    assert {item["url"] for item in db.list_items(conn)} == {REEL, "https://example.com/job"}


def test_no_text_no_link(conn):
    assert handle_update(conn, update(""), OWNER) == (111, "No link found.")
    assert db.list_items(conn) == []


@pytest.mark.parametrize("text", ["what closes this week?", "ftp://example.com"])
def test_text_without_a_link_is_a_question(conn, text):
    asked = []
    reply = handle_update(conn, update(text), OWNER, ask=lambda c, q: asked.append(q) or "answer")
    assert reply == (111, "answer") and asked == [text]
    assert db.list_items(conn) == []


def test_start_command_gets_help_without_the_ai(conn):
    reply = handle_update(conn, update("/start"), OWNER, ask=lambda c, q: pytest.fail("asked the AI"))
    assert "what closes this week?" in reply[1]


def test_not_a_message(conn):
    assert handle_update(conn, {"update_id": 1, "edited_message": {"chat": {"id": 111}}}, OWNER) is None
