import json
from datetime import date

import httpx
import pytest

from app import alerts, db, telegram

URL = "https://www.instagram.com/reel/abc/"
RECORD = {
    "official_url": "https://devfest.example.org/2027",
    "apply_url": "https://devfest.example.org/register",
    "dates": [
        {"label": "deadline", "date": "2027-01-20", "quote": "closes 20 January 2027", "source": "https://devfest.example.org/2027", "unsure": False},
        {"label": "event", "date": "2027-02-14", "quote": "runs on 14 February", "source": "https://blog.example.com/x", "unsure": True},
    ],
    "eligibility": [{"quote": "Students only", "source": "https://devfest.example.org/2027"}],
    "pay_or_prizes": [{"quote": "Prizes worth Rs 5,00,000.", "source": "https://devfest.example.org/2027"}],
    "warnings": ["Asks for a registration fee."],
    "sources": ["https://devfest.example.org/2027"],
    "eligibility_check": {"verdict": "likely", "reasons": ["Students only"]},
}


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    yield connection
    connection.close()


def researched(conn, url=URL, caption="DevFest hackathon 2027\nmore text"):
    item_id, _ = db.save_item(conn, url, "extension", caption)
    db.set_type(conn, item_id, "hackathon")
    db.save_research(conn, item_id, RECORD)
    return item_id


def test_alert_text():
    item = {"id": 1, "type": "hackathon", "caption": "DevFest hackathon 2027\nmore text", "url": URL}
    text = alerts.format_alert(item, RECORD, today=date(2026, 12, 1))
    assert text.splitlines() == [
        "New hackathon: DevFest hackathon 2027",
        "Deadline: 20 Jan 2027 (from devfest.example.org)",
        "Event: 14 Feb 2027 (from blog.example.com, check the year)",
        "Eligibility: you seem to meet the rules (Students only)",
        "Pay or prizes: Prizes worth Rs 5,00,000.",
        "Apply: https://devfest.example.org/register",
        "Warning: Asks for a registration fee.",
        f"Saved post: {URL}",
    ]
    assert "you qualify" not in text


def test_alert_for_empty_record():
    item = {"id": 1, "type": "job", "caption": "", "url": URL}
    record = {"dates": [], "warnings": ["No web page found for this post."],
              "eligibility_check": {"verdict": "unknown", "reasons": []}}
    assert alerts.format_alert(item, record).splitlines() == [
        f"New job: {URL}",
        "Eligibility: unknown",
        "Warning: No web page found for this post.",
        f"Saved post: {URL}",
    ]


def test_one_alert_per_item_even_when_saved_again(conn):
    researched(conn)
    sent = []
    assert alerts.run_alerts(conn, send=lambda text: sent.append(text) or True) == 1
    db.save_item(conn, "https://www.instagram.com/reel/abc/", "telegram", "seen again")
    assert alerts.run_alerts(conn, send=lambda text: sent.append(text) or True) == 0
    assert len(sent) == 1


def test_failed_send_is_tried_again_later(conn):
    researched(conn, URL)
    researched(conn, URL + "2")
    tries = []
    assert alerts.run_alerts(conn, send=lambda text: tries.append(text) and False) == 0
    assert len(tries) == 1  # stops at the first failure instead of hammering Telegram
    assert alerts.run_alerts(conn, send=lambda text: True) == 2


def test_failed_research_is_not_alerted(conn):
    item_id, _ = db.save_item(conn, URL, "extension", "Job")
    db.set_type(conn, item_id, "job")
    db.research_failed(conn, item_id, 60)
    assert alerts.run_alerts(conn, send=lambda text: True) == 0


def test_send_needs_telegram_settings(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_OWNER_CHAT_ID", "111")
    calls = []
    client = httpx.Client(transport=httpx.MockTransport(lambda r: calls.append(r) or httpx.Response(200)))
    assert telegram.send("hi", client) is False
    assert calls == []


def test_send_goes_to_the_owner_as_plain_text(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_OWNER_CHAT_ID", "111")
    calls = []
    client = httpx.Client(transport=httpx.MockTransport(lambda r: calls.append(r) or httpx.Response(200, json={"ok": True})))
    assert telegram.send("x" * 5000, client) is True
    body = json.loads(calls[0].content)
    assert str(calls[0].url) == "https://api.telegram.org/bot123:abc/sendMessage"
    assert body["chat_id"] == "111" and len(body["text"]) == 4096
    assert "parse_mode" not in body


@pytest.mark.parametrize("answer", [httpx.Response(400), httpx.ConnectError("down")])
def test_send_failure_is_false(monkeypatch, answer):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_OWNER_CHAT_ID", "111")

    def handler(request):
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert telegram.send("hi", httpx.Client(transport=httpx.MockTransport(handler))) is False


def test_past_deadline_is_marked_closed_and_other_dates_left_out():
    item = {"id": 1, "type": "hackathon", "caption": "SIH 2026", "url": URL}
    record = {"dates": [
        {"label": "deadline", "date": "2026-10-09", "quote": "9 Oct 2026", "source": "https://sih.gov.in/", "unsure": False},
        {"label": "other", "date": "2026-09-01", "quote": "Posted 1 Sep 2026", "source": "https://sih.gov.in/", "unsure": False},
    ]}
    lines = alerts.format_alert(item, record, today=date(2026, 12, 9)).splitlines()
    assert lines[0] == "New hackathon (closed): SIH 2026"
    assert lines[1] == "Deadline: 09 Oct 2026 (from sih.gov.in, already passed)"
    assert not any(line.startswith("Other") for line in lines)
