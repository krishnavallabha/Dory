import json
from datetime import date

import httpx
import pytest

from app import db, gcal, telegram

TODAY = date(2027, 1, 1)
RECORD = {
    "official_url": "https://devfest.example.org/2027",
    "apply_url": "https://devfest.example.org/register",
    "dates": [
        {"label": "deadline", "date": "2027-01-20", "quote": "q", "source": "https://www.devfest.example.org/2027", "unsure": False},
        {"label": "event", "date": "2027-02-14", "quote": "q", "source": "https://blog.example.com/x", "unsure": False},
        {"label": "start", "date": "2027-03-01", "quote": "q", "source": "https://devfest.example.org/2027", "unsure": True},
        {"label": "other", "date": "2027-01-25", "quote": "q", "source": "https://devfest.example.org/2027", "unsure": False},
        {"label": "deadline", "date": "2026-12-01", "quote": "q", "source": "https://devfest.example.org/2027", "unsure": False},
    ],
}


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    yield connection
    connection.close()


@pytest.fixture
def google(monkeypatch):
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    made = []

    def handler(request):
        if "oauth2" in request.url.host:
            return httpx.Response(200, json={"access_token": "t"})
        body = json.loads(request.content)
        if body["id"] in [m["id"] for m in made]:
            return httpx.Response(409)
        made.append(body)
        return httpx.Response(200, json={})

    return made, httpx.Client(transport=httpx.MockTransport(handler))


def saved(conn, type="hackathon", record=RECORD, url="https://www.instagram.com/reel/a/"):
    item_id, _ = db.save_item(conn, url, "extension", "DevFest 2027")
    db.set_type(conn, item_id, type)
    db.save_research(conn, item_id, record)
    return item_id


def test_candidates_skip_other_and_past():
    found = [(label, day) for label, day, _ in gcal.candidates(RECORD, TODAY)]
    assert found == [("deadline", "2027-01-20"), ("event", "2027-02-14"), ("start", "2027-03-01")]


def test_official_only_on_organiser_page_and_not_unsure():
    facts = RECORD["dates"]
    assert gcal.is_official(facts[0], RECORD)
    assert not gcal.is_official(facts[1], RECORD)
    assert not gcal.is_official(facts[2], RECORD)


def test_official_added_with_reminders_other_asked_once(conn, google):
    made, client = google
    sent = []
    item_id = saved(conn)
    assert gcal.run_calendar(conn, lambda t: sent.append(t) or True, client, TODAY) == 1
    assert len(made) == 1 and made[0]["start"] == {"date": "2027-01-20"}
    assert [o["minutes"] for o in made[0]["reminders"]["overrides"]] == [4320, 1440]
    assert len(sent) == 1 and f"/calendar {item_id}" in sent[0] and "14 Feb 2027" in sent[0]
    # a second pass makes no new entry and asks nothing again
    assert gcal.run_calendar(conn, lambda t: sent.append(t) or True, client, TODAY) == 0
    assert len(made) == 1 and len(sent) == 1


def test_yes_adds_asked_dates_once(conn, google):
    made, client = google
    item_id = saved(conn)
    gcal.run_calendar(conn, lambda t: True, client, TODAY)
    assert "Added 2" in gcal.add_asked(conn, item_id, client)
    assert len(made) == 3
    assert "Nothing waiting" in gcal.add_asked(conn, item_id, client)


def test_same_event_sent_twice_is_not_duplicated(conn, google):
    made, client = google
    item = {"id": 1, "caption": "x", "url": "u"}
    gcal.add_event(item, RECORD, "deadline", "2027-01-20", client)
    gcal.add_event(item, RECORD, "deadline", "2027-01-20", client)
    assert len(made) == 1


def test_does_nothing_without_google_setup_or_for_other_types(conn, google, monkeypatch):
    made, client = google
    saved(conn, type="movie")
    assert gcal.run_calendar(conn, lambda t: True, client, TODAY) == 0 and made == []
    saved(conn, url="https://www.instagram.com/reel/b/")
    monkeypatch.setenv("GOOGLE_REFRESH_TOKEN", "")
    assert gcal.run_calendar(conn, lambda t: True, client, TODAY) == 0 and made == []


def test_failed_telegram_asks_again_next_time(conn, google):
    made, client = google
    saved(conn)
    gcal.run_calendar(conn, lambda t: False, client, TODAY)
    sent = []
    gcal.run_calendar(conn, lambda t: sent.append(t) or True, client, TODAY)
    assert len(sent) == 1 and len(made) == 1


def test_calendar_command_in_telegram(conn, monkeypatch):
    update = {"message": {"chat": {"id": 5}, "text": "/calendar 99"}}
    assert "not set up" in telegram.handle_update(conn, update, "5")[1]
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    assert "No researched item" in telegram.handle_update(conn, update, "5")[1]
    assert telegram.handle_update(conn, update, "7") is None


def failing_google(monkeypatch, status, bad_ids=()):
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    calls = {"token": 0, "events": 0, "made": []}

    def handler(request):
        if "oauth2" in request.url.host:
            calls["token"] += 1
            return httpx.Response(200, json={"access_token": "t"})
        calls["events"] += 1
        body = json.loads(request.content)
        if not bad_ids or body["summary"] in bad_ids:
            return httpx.Response(status)
        calls["made"].append(body)
        return httpx.Response(200, json={})

    return calls, httpx.Client(transport=httpx.MockTransport(handler))


def test_one_token_per_run_and_a_bad_entry_does_not_stop_the_rest(conn, monkeypatch):
    two_dates = {**RECORD, "dates": [
        {"label": "deadline", "date": "2027-01-20", "quote": "q", "source": RECORD["official_url"], "unsure": False},
        {"label": "start", "date": "2027-02-01", "quote": "q", "source": RECORD["official_url"], "unsure": False}]}
    saved(conn, record=two_dates)
    calls, client = failing_google(monkeypatch, 400, bad_ids=("Deadline: DevFest 2027",))
    assert gcal.run_calendar(conn, lambda t: True, client, TODAY) == 1
    assert calls["token"] == 1 and len(calls["made"]) == 1
    # the failed one was not remembered, so the next pass tries only it again
    calls["events"] = 0
    gcal.run_calendar(conn, lambda t: True, client, TODAY)
    assert calls["events"] == 1


def test_refusal_stops_the_run(conn, monkeypatch):
    saved(conn)
    saved(conn, url="https://www.instagram.com/reel/b/")
    calls, client = failing_google(monkeypatch, 403)
    assert gcal.run_calendar(conn, lambda t: True, client, TODAY) == 0
    assert calls["events"] == 1  # stopped after the first 403
    gcal.run_calendar(conn, lambda t: True, client, TODAY)
    assert calls["token"] == 1 and calls["events"] == 1  # paused: the next pass asks nothing
    conn.execute("UPDATE settings SET value = datetime('now', '-1 second') WHERE key = 'calendar_paused_until'")
    gcal.run_calendar(conn, lambda t: True, client, TODAY)
    assert calls["events"] == 2  # tries again after the hour


def test_revoked_token_does_not_raise(conn, monkeypatch):
    saved(conn)
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(400, json={"error": "invalid_grant"})))
    assert gcal.run_calendar(conn, lambda t: True, client, TODAY) == 0


def test_asked_dates_in_the_past_are_not_added(conn, google):
    made, client = google
    item_id = saved(conn)
    gcal.run_calendar(conn, lambda t: True, client, TODAY)
    made.clear()
    assert "Nothing waiting" in gcal.add_asked(conn, item_id, client, today=date(2027, 6, 1))
    assert made == []
