import json
from datetime import date

import httpx
import pytest

from app import db, questions, router

TODAY = date(2027, 1, 10)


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


def researched(conn, url, caption, type, dates, apply_url=None):
    item_id, _ = db.save_item(conn, url, "telegram", caption)
    db.set_type(conn, item_id, type)
    record = {"dates": [{"label": l, "date": d, "quote": "q", "source": url, "unsure": u} for l, d, u in dates],
              "apply_url": apply_url}
    db.save_research(conn, item_id, record)


def lookup(**fields):
    return questions.Lookup(**{"look_for": "deadlines", **fields})


def ai_says(reply):
    def handler(request):
        if isinstance(reply, int):
            return httpx.Response(reply)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_what_closes_this_week(conn):
    researched(conn, "https://a.example/", "DevFest hackathon\nmore", "hackathon",
               [("deadline", "2027-01-14", True), ("event", "2027-01-12", False)], "https://a.example/register")
    researched(conn, "https://b.example/", "ML intern at Acme", "job", [("deadline", "2027-01-11", False)])
    researched(conn, "https://c.example/", "Later job", "job", [("deadline", "2027-02-20", False)])
    researched(conn, "https://d.example/", "Closed job", "job", [("deadline", "2027-01-01", False)])
    text = questions.look_up(conn, lookup(days=7), TODAY)
    assert text.splitlines() == [
        "Mon 11 Jan: deadline of ML intern at Acme",
        "  https://b.example/",
        "Thu 14 Jan: deadline of DevFest hackathon (check the year)",
        "  https://a.example/register",
    ]


def test_dates_include_events_and_type_filter(conn):
    researched(conn, "https://a.example/", "DevFest", "hackathon", [("event", "2027-01-12", False), ("other", "2027-01-11", False)])
    researched(conn, "https://b.example/", "Job", "job", [("start", "2027-01-12", False)])
    text = questions.look_up(conn, lookup(look_for="dates", type="hackathon", days=7), TODAY)
    assert text.splitlines() == ["Tue 12 Jan: event of DevFest", "  https://a.example/"]


def test_nothing_found_says_so(conn):
    assert questions.look_up(conn, lookup(days=7, type="job"), TODAY) == \
        "Nothing closes in the next 7 days among your researched job items."


def test_new_and_search(conn):
    db.save_item(conn, "https://x.example/1", "telegram", "Python job in Pune")
    db.save_item(conn, "https://x.example/2", "telegram", "Cooking reel")
    assert "Python job in Pune" in questions.look_up(conn, lookup(look_for="new", days=1), date.today())
    found = questions.look_up(conn, lookup(look_for="search", words="python"), TODAY)
    assert "Python job in Pune" in found and "Cooking" not in found
    assert questions.look_up(conn, lookup(look_for="search", words="rust"), TODAY) == 'No saved items match "rust".'


def test_long_answers_are_cut(conn):
    for n in range(15):
        db.save_item(conn, f"https://x.example/{n}", "telegram", f"Item {n}")
    text = questions.look_up(conn, lookup(look_for="new", days=1), date.today())
    assert text.endswith("...and 5 more on the website.")


def test_unknown_question_gets_help(conn):
    assert questions.look_up(conn, lookup(look_for="unknown"), TODAY) == questions.HELP


def test_answer_uses_the_ai_only_for_the_lookup(conn):
    researched(conn, "https://b.example/", "ML intern at Acme", "job", [("deadline", "2027-01-11", False)])
    client = ai_says({"look_for": "deadlines", "type": "any", "days": 7, "words": ""})
    assert questions.answer(conn, "what closes this week?", client, TODAY).startswith("Mon 11 Jan: deadline of ML intern")


@pytest.mark.parametrize("reply", [{"look_for": "delete everything"}, {"look_for": "deadlines", "days": 900}, 503])
def test_bad_or_failed_ai_reply(conn, reply):
    text = questions.answer(conn, "what closes?", ai_says(reply), TODAY)
    assert text == "I couldn't read that question right now. Please try again in a while."


def test_thinking_models_are_understood():
    assert questions.parse_lookup('<thought>x</thought>{"look_for": "new", "days": 1}').look_for == "new"
