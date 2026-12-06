import sqlite3

import pytest

from app import db

URL = "https://www.instagram.com/reel/abc/"


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "test.db"))
    yield connection
    connection.close()


def test_found_by_caption_word(conn):
    item_id, created = db.save_item(conn, URL, "extension", "Python internship", "acme")
    assert created
    assert [item["id"] for item in db.list_items(conn, q="python")] == [item_id]
    assert db.list_items(conn, q="java") == []


def test_same_url_twice_makes_one_item(conn):
    first_id, _ = db.save_item(conn, URL, "extension", "hello")
    second_id, created = db.save_item(conn, URL, "telegram", "hello again")
    assert second_id == first_id
    assert not created
    assert len(db.list_items(conn)) == 1
    assert len(db.get_item(conn, first_id)["sources"]) == 2


def test_second_save_fills_empty_and_keeps_existing(conn):
    item_id, _ = db.save_item(conn, URL, "telegram", "", "acme")
    db.save_item(conn, URL, "extension", "hackathon", "someone else")
    item = db.get_item(conn, item_id)
    assert item["caption"] == "hackathon"
    assert item["creator"] == "acme"
    assert len(db.list_items(conn, q="hackathon")) == 1


@pytest.mark.parametrize("text", ['c++ "', "AND", "a-b", "*", "(", "\x00", "   "])
def test_odd_search_text_does_not_crash(conn, text):
    db.save_item(conn, URL, "extension", "hello")
    db.list_items(conn, q=text)


def test_retry_later_leaves_the_queue(conn):
    item_id, _ = db.save_item(conn, URL, "extension")
    assert [item["id"] for item in db.due_items(conn)] == [item_id]
    db.retry_later(conn, item_id, 60)
    assert db.due_items(conn) == []
    assert db.get_item(conn, item_id)["attempts"] == 1


def test_set_type(conn):
    item_id, _ = db.save_item(conn, URL, "extension")
    db.set_type(conn, item_id, "job")
    assert db.get_item(conn, item_id)["status"] == "done"
    assert len(db.list_items(conn, type="job")) == 1
    assert db.list_items(conn, type="movie") == []
    assert db.due_items(conn) == []


@pytest.mark.parametrize("bad", ["song", None])
def test_set_type_rejects_unknown_type(conn, bad):
    item_id, _ = db.save_item(conn, URL, "extension")
    with pytest.raises(ValueError):
        db.set_type(conn, item_id, bad)


def test_bad_kind_saves_nothing(conn):
    with pytest.raises(sqlite3.IntegrityError):
        db.save_item(conn, URL, "email")
    assert db.list_items(conn) == []


def test_missing_item(conn):
    assert db.get_item(conn, 999) is None


@pytest.mark.parametrize("text", ["intern", "ship", "TERNSH", "ai", "acm", "café", "100%", "ai intern"])
def test_search_matches_part_of_a_word(conn, text):
    item_id, _ = db.save_item(conn, URL, "extension", "AI Internship at CAFÉ, 100% remote", "acme")
    assert [item["id"] for item in db.list_items(conn, q=text)] == [item_id]


@pytest.mark.parametrize("text", ["java", "1_0", "%x", "intern java"])
def test_search_needs_every_word_as_written(conn, text):
    db.save_item(conn, URL, "extension", "AI Internship, 100% remote")
    assert db.list_items(conn, q=text) == []


def test_set_type_on_missing_item_raises(conn):
    with pytest.raises(LookupError):
        db.set_type(conn, 999, "job")


def test_uses_wal_and_busy_timeout(conn):
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
    assert conn.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION


def test_instagram_dm_source_allowed(conn):
    item_id, _ = db.save_item(conn, URL, "instagram_dm")
    assert db.get_item(conn, item_id)["sources"][0]["kind"] == "instagram_dm"
