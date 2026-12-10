import json
import sqlite3
from datetime import date

import pytest

from app import db, scout, settings
from app.fetch import Page

DEVPOST_PAGE = {"hackathons": [
    {"url": "https://aihack.devpost.com/", "title": "AI Builders Hackathon", "organization_name": "Acme",
     "themes": [{"name": "Machine Learning/AI"}], "displayed_location": {"location": "Online"},
     "submission_period_dates": "Dec 1 - Jan 20, 2027", "prize_amount": "$<span>10,000</span>", "invite_only": False},
    {"url": "https://farm.devpost.com/", "title": "Farm Tech Jam", "themes": [{"name": "Agriculture"}]},
    {"url": "https://secret.devpost.com/", "title": "AI Private Hack", "themes": [], "invite_only": True},
]}
REMOTIVE_JOBS = {"jobs": [
    {"url": "https://remotive.com/remote-jobs/software-dev/python-dev-1", "title": "Python Developer",
     "company_name": "Globex", "category": "Software Development", "tags": ["django"], "candidate_required_location": "India"},
    {"url": "https://remotive.com/remote-jobs/sales/sales-1", "title": "Sales Lead", "company_name": "Initech", "tags": []},
]}
GREENHOUSE = {"jobs": [{"absolute_url": "https://stripe.com/jobs/1", "title": "Machine Learning Intern",
                        "company_name": "Stripe", "location": {"name": "Bengaluru"}}]}


def fake_get(answers):
    asked = []

    def get(url, max_bytes=None):
        asked.append(url)
        for start, body in answers.items():
            if url.startswith(start):
                return Page(url, 200, "application/json", json.dumps(body))
        return Page(url, 404, "text/html", "")

    get.asked = asked
    return get


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    profile = {**settings.load(connection), "skills": ["Python"], "interests": ["AI", "machine learning"]}
    settings.save(connection, settings.Settings(**profile))
    yield connection
    connection.close()


def no_search(query):
    return []


def urls(conn):
    return {row["url"]: row["type"] for row in conn.execute("SELECT url, type FROM items")}


def test_matching_finds_are_saved_sorted(conn, monkeypatch):
    monkeypatch.setenv("SCOUT_BOARDS", "greenhouse:stripe")
    get = fake_get({"https://devpost.com/": DEVPOST_PAGE, "https://remotive.com/": REMOTIVE_JOBS,
                    "https://boards-api.greenhouse.io/v1/boards/stripe/": GREENHOUSE})
    assert scout.run(conn, get=get, find=no_search) == 3
    assert urls(conn) == {
        "https://aihack.devpost.com/": "hackathon",
        "https://remotive.com/remote-jobs/software-dev/python-dev-1": "job",
        "https://stripe.com/jobs/1": "job",
    }
    item_id = conn.execute("SELECT id FROM items WHERE url = 'https://aihack.devpost.com/'").fetchone()[0]
    item = db.get_item(conn, item_id)
    assert item["caption"].splitlines()[0] == "AI Builders Hackathon"
    assert item["status"] == "done" and item["sources"][0]["kind"] == "scout"
    assert "Machine Learning/AI" in item["caption"] and item["creator"] == "Acme"


def test_finds_wait_for_the_briefing_unless_the_owner_saves_them(conn):
    get = fake_get({"https://devpost.com/": DEVPOST_PAGE})
    scout.run(conn, get=get, find=no_search)
    assert db.research_due(conn, 10) == []
    db.save_item(conn, "https://aihack.devpost.com/", "telegram", "")
    assert [i["url"] for i in db.research_due(conn, 10)] == ["https://aihack.devpost.com/"]


def test_known_links_are_left_alone(conn):
    db.save_item(conn, "https://aihack.devpost.com/", "extension", "my caption")
    assert scout.run(conn, get=fake_get({"https://devpost.com/": DEVPOST_PAGE}), find=no_search) == 0
    assert [s["kind"] for s in db.get_item(conn, 1)["sources"]] == ["extension"]


def test_web_search_uses_interests(conn):
    queries = []

    def find(query):
        queries.append(query)
        return [{"url": "https://hack.example/ai", "title": "AI hackathon 2027", "content": "Register now"},
                {"url": "https://news.example/old", "title": "AI hackathon 2024 winners", "content": ""}]

    assert scout.run(conn, get=fake_get({}), find=find, today=date(2026, 12, 9)) == 1
    assert queries == ["AI hackathon registration open", "AI internship or job opening apply",
                       "machine learning hackathon registration open", "machine learning internship or job opening apply"]


def test_a_failing_source_does_not_stop_the_others(conn):
    get = fake_get({"https://remotive.com/": REMOTIVE_JOBS})  # devpost answers 404
    assert scout.run(conn, get=get, find=no_search) == 1


def test_empty_profile_checks_nothing(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    get = fake_get({"https://devpost.com/": DEVPOST_PAGE})
    assert scout.run(conn, get=get, find=no_search) == 0
    assert get.asked == []


def test_runs_once_a_day(conn):
    get = fake_get({"https://devpost.com/": DEVPOST_PAGE})
    assert scout.run_daily(conn, date(2027, 1, 1), get=get, find=no_search) == 1
    assert scout.run_daily(conn, date(2027, 1, 1), get=get, find=no_search) == 0
    assert len(get.asked) == scout.DEVPOST_PAGES + 1  # devpost pages and remotive, once
    scout.run_daily(conn, date(2027, 1, 2), get=get, find=no_search)
    assert len(get.asked) == 2 * (scout.DEVPOST_PAGES + 1)


def test_bad_board_entries_are_ignored(monkeypatch):
    monkeypatch.setenv("SCOUT_BOARDS", "greenhouse:stripe, lever:../../x, nope:abc, ashby:openai,")
    assert scout.boards_setting() == [("greenhouse", "stripe"), ("ashby", "openai")]


def test_short_terms_match_whole_words_only():
    find = scout.Find("https://x.example/", "job", "", "", "Paid internship | retail")
    assert not scout.matches(find, ["AI"])
    assert scout.matches(scout.Find("https://x.example/", "job", "", "", "AI engineer"), ["ai"])


def test_old_database_accepts_scout_sources(tmp_path):
    path = str(tmp_path / "old.db")
    old = sqlite3.connect(path)
    old.executescript(
        "CREATE TABLE items (id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, type TEXT, status TEXT NOT NULL DEFAULT 'queued', "
        "caption TEXT NOT NULL DEFAULT '', creator TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0, "
        "next_attempt_at TEXT NOT NULL DEFAULT (datetime('now')), created_at TEXT NOT NULL DEFAULT (datetime('now')));"
        "CREATE TABLE sources (id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE, "
        "kind TEXT NOT NULL CHECK (kind IN ('extension','telegram','instagram_dm')), caption TEXT NOT NULL DEFAULT '', "
        "creator TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL DEFAULT (datetime('now')));"
        "INSERT INTO items (url) VALUES ('https://a.example/');"
        "INSERT INTO sources (item_id, kind) VALUES (1, 'telegram');"
    )
    old.close()
    conn = db.connect(path)
    assert db.save_find(conn, "https://b.example/", "job", "Python dev", "Globex") is True
    assert [s["kind"] for s in db.get_item(conn, 1)["sources"]] == ["telegram"]  # old rows kept
    assert conn.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION
    conn.close()


def test_one_source_cannot_crowd_out_the_others(conn):
    many = {"hackathons": [{"url": f"https://h{n}.devpost.com/", "title": f"AI hack {n}"} for n in range(20)]}
    get = fake_get({"https://devpost.com/": many, "https://remotive.com/": REMOTIVE_JOBS})
    assert scout.run(conn, get=get, find=no_search) == scout.PER_SOURCE + 1


@pytest.mark.parametrize("title, kept", [
    ("Machine Learning Intern", True),
    ("Software Engineer, New Grad (Python)", True),
    ("Junior Data Analyst", True),
    ("Senior Data Engineer", False),
    ("Sr. Python Developer", False),
    ("Tech Lead Full-Stack Rails Engineer", False),
    ("Staff AI Engineer", False),
    ("Account Executive, AI Sales", False),
    ("Engineering Manager, AI", False),
    ("Software Engineer II", False),
    ("Content Reviewer - United States", False),
])
def test_student_level_jobs_only(title, kept):
    assert scout.fits(scout.Find("https://x.example/", "job", title, "", ""), []) is kept


def test_hackathon_titles_are_not_judged_by_level():
    assert scout.fits(scout.Find("https://x.example/", "hackathon", "Lead the Future Hackathon", "", ""), [])


@pytest.mark.parametrize("where, kept", [
    ("Bengaluru, India", True), ("Online", True), ("Worldwide", True), ("", True),
    ("San Francisco, CA", False), ("USA", False),
])
def test_places_setting(monkeypatch, where, kept):
    monkeypatch.setenv("SCOUT_PLACES", "India, Remote")
    find = scout.Find("https://x.example/", "job", "ML Intern", "", "", where)
    assert scout.fits(find, scout.places_setting()) is kept


def test_any_place_when_places_not_set():
    assert scout.fits(scout.Find("https://x.example/", "job", "ML Intern", "", "", "San Francisco"), scout.places_setting())
