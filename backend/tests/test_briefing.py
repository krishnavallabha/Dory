from datetime import date, datetime, timedelta

import pytest

from app import briefing, db

TODAY = date(2027, 1, 10)
MORNING = datetime(2027, 1, 10, 9, 0)


@pytest.fixture(autouse=True)
def default_hour(monkeypatch):
    monkeypatch.delenv("BRIEFING_HOUR", raising=False)


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    yield connection
    connection.close()


class Telegram:
    """Stands in for telegram.send: records messages, can be told to fail."""

    def __init__(self, works=True):
        self.works = works
        self.messages = []

    def __call__(self, text):
        if self.works:
            self.messages.append(text)
        return self.works


def researched(conn, url, caption, deadline, label="deadline", unsure=False, apply_url=None):
    item_id, _ = db.save_item(conn, url, "telegram", caption)
    db.set_type(conn, item_id, "hackathon")
    fact = {"label": label, "date": deadline.isoformat(), "quote": "q", "source": url, "unsure": unsure}
    db.save_research(conn, item_id, {"dates": [fact], "apply_url": apply_url})
    return item_id


def find(conn, n, type="job"):
    return db.save_find(conn, f"https://jobs.example/{n}", type, f"Find number {n}\nabout", "Acme")


def day(offset):
    return datetime.combine(TODAY + timedelta(days=offset), datetime.min.time()).replace(hour=9)


def test_message_has_deadlines_and_finds(conn):
    researched(conn, "https://a.example/", "DevFest hackathon\nmore", TODAY + timedelta(days=4),
               unsure=True, apply_url="https://a.example/register")
    find(conn, 1)
    send = Telegram()
    assert briefing.run_daily(conn, MORNING, send) == 1
    assert send.messages == [
        "Good morning, Sun 10 Jan.\n\n"
        "Closing soon:\n"
        "- Thu 14 Jan (in 4 days, check the year): DevFest hackathon\n"
        "  https://a.example/register\n\n"
        "New finds from the scout:\n"
        "- job: Find number 1\n"
        "  https://jobs.example/1"
    ]


def test_wording_for_today_and_tomorrow(conn):
    researched(conn, "https://a.example/", "Today one", TODAY)
    researched(conn, "https://b.example/", "Tomorrow one", TODAY + timedelta(days=1))
    send = Telegram()
    briefing.run_daily(conn, MORNING, send)
    assert "(today): Today one" in send.messages[0] and "(tomorrow): Tomorrow one" in send.messages[0]


def test_nothing_new_sends_nothing_but_uses_up_the_day(conn):
    send = Telegram()
    assert briefing.run_daily(conn, MORNING, send) == 0
    assert send.messages == []
    find(conn, 1)  # arrives later the same day
    assert briefing.run_daily(conn, MORNING, send) == 0
    assert send.messages == []
    assert briefing.run_daily(conn, day(1), send) == 1  # tomorrow's briefing has it


def test_not_before_the_set_hour(conn, monkeypatch):
    find(conn, 1)
    send = Telegram()
    assert briefing.run_daily(conn, MORNING.replace(hour=7), send) == 0
    assert send.messages == []
    monkeypatch.setenv("BRIEFING_HOUR", "6")
    assert briefing.run_daily(conn, MORNING.replace(hour=7), send) == 1


def test_laptop_awake_late_still_sends_once(conn):
    find(conn, 1)
    send = Telegram()
    assert briefing.run_daily(conn, MORNING.replace(hour=15), send) == 1
    assert briefing.run_daily(conn, MORNING.replace(hour=16), send) == 0
    assert len(send.messages) == 1


@pytest.mark.parametrize("value, expected", [("off", None), ("OFF", None), ("6", 6), ("25", 23), ("-3", 0),
                                              ("banana", 8), ("", 8)])
def test_hour_setting(monkeypatch, value, expected):
    monkeypatch.setenv("BRIEFING_HOUR", value)
    assert briefing.hour() == expected


def test_switched_off_sends_nothing(conn, monkeypatch):
    monkeypatch.setenv("BRIEFING_HOUR", "off")
    find(conn, 1)
    send = Telegram()
    assert briefing.run_daily(conn, MORNING, send) == 0
    assert send.messages == [] and db.briefing_ran_on(conn) is None


def test_a_find_is_told_once(conn):
    find(conn, 1)
    send = Telegram()
    briefing.run_daily(conn, MORNING, send)
    briefing.run_daily(conn, day(1), send)
    briefing.run_daily(conn, day(2), send)
    assert len(send.messages) == 1


def test_a_deadline_is_told_when_it_enters_the_week_and_again_when_urgent(conn):
    researched(conn, "https://a.example/", "DevFest", TODAY + timedelta(days=6))  # Jan 16
    send = Telegram()
    results = [briefing.run_daily(conn, day(n), send) for n in range(0, 7)]  # Jan 10 to 16
    assert results == [1, 0, 0, 0, 1, 0, 0]  # Jan 10 (in 6 days), Jan 14 (in 2 days), then quiet
    assert "(in 6 days)" in send.messages[0] and "(in 2 days)" in send.messages[1]


def test_a_deadline_that_first_shows_up_urgent_is_told_once(conn):
    researched(conn, "https://a.example/", "DevFest", TODAY + timedelta(days=1))
    send = Telegram()
    results = [briefing.run_daily(conn, day(n), send) for n in range(0, 2)]
    assert results == [1, 0]


def test_a_moved_deadline_is_told_again(conn):
    item_id = researched(conn, "https://a.example/", "DevFest", TODAY + timedelta(days=5))
    send = Telegram()
    briefing.run_daily(conn, MORNING, send)
    db.save_research(conn, item_id, {"dates": [{"label": "deadline", "date": (TODAY + timedelta(days=6)).isoformat(),
                                                "quote": "q", "source": "https://a.example/", "unsure": False}]})
    assert briefing.run_daily(conn, day(1), send) == 1


def test_only_deadlines_inside_the_week_count(conn):
    researched(conn, "https://a.example/", "Passed", TODAY - timedelta(days=1))
    researched(conn, "https://b.example/", "Far away", TODAY + timedelta(days=8))
    researched(conn, "https://c.example/", "Not a deadline", TODAY + timedelta(days=2), label="event")
    assert briefing.build(conn, TODAY) is None


def test_more_than_five_wait_for_tomorrow(conn):
    for n in range(7):
        find(conn, n)
    send = Telegram()
    briefing.run_daily(conn, MORNING, send)
    assert send.messages[0].count("\n- ") == 6 and send.messages[0].endswith("- 2 more tomorrow.")
    briefing.run_daily(conn, day(1), send)
    assert "Find number 5" in send.messages[1] and "Find number 6" in send.messages[1]
    assert "more tomorrow" not in send.messages[1]


def test_failed_send_is_not_remembered(conn):
    find(conn, 1)
    down, up = Telegram(works=False), Telegram()
    assert briefing.run_daily(conn, MORNING, down) == 0
    assert db.briefing_ran_on(conn) is None
    assert briefing.run_daily(conn, MORNING, up) == 1
    assert len(up.messages) == 1


def test_a_find_the_owner_saved_too_is_left_to_its_own_alert(conn):
    find(conn, 1)
    db.save_item(conn, "https://jobs.example/1", "telegram", "")
    assert briefing.build(conn, TODAY) is None


def test_unsorted_find_still_reads_well(conn):
    db.save_find(conn, "https://x.example/1", None, "", "")
    message, _ = briefing.build(conn, TODAY)
    assert "- find: https://x.example/1" in message
