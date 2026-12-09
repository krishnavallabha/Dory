import json

import httpx
import pytest

from app import db, research, router, worker
from app.fetch import Blocked, Page

OFFICIAL = "https://devfest.example.org/2027"
APPLY = "https://devfest.example.org/register"
OFFICIAL_HTML = f"""<html><head><title>DevFest</title><script>var x = "ignore me";</script></head>
<body><nav>Home About</nav><h1>DevFest Hackathon 2027</h1>
<p>Registration closes on 20 January 2027.</p>
<p>Open to students enrolled in any university.</p>
<p>Prizes worth Rs 5,00,000.</p>
<a href="/register">Register now</a> <a href="https://twitter.com/devfest">Twitter</a></body></html>"""
BLOG_HTML = "<p>DevFest is back! The event runs on 14 February.</p>"


def page(url, html, status=200, content_type="text/html"):
    return Page(url=url, status=status, content_type=content_type, text=html)


PAGES = {OFFICIAL: page(OFFICIAL, OFFICIAL_HTML), "https://blog.example.com/devfest": page("https://blog.example.com/devfest", BLOG_HTML)}


def fake_get(url):
    if url not in PAGES:
        raise Blocked("not public")
    return PAGES[url]


def item(caption=f"DevFest hackathon is open, details {OFFICIAL}", type="hackathon"):
    return {"id": 1, "caption": caption, "creator": "devfest", "type": type}


def no_search(query):
    return []


@pytest.fixture(autouse=True)
def one_provider(monkeypatch):
    for n in range(1, router.MAX_PROVIDERS + 1):
        for part in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.setenv(f"LLM_{n}_{part}", "")
    monkeypatch.setenv("LLM_1_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_1_API_KEY", "k")
    monkeypatch.setenv("LLM_1_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("TAVILY_API_KEY", "")


def ai_says(reply):
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        if isinstance(reply, int):
            return httpx.Response(reply)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


GOOD = {
    "official_url": OFFICIAL,
    "apply_url": APPLY,
    "dates": [
        {"label": "deadline", "date": "2027-01-20", "quote": "Registration closes on 20 January 2027.", "source": 1},
        {"label": "event", "date": "2027-02-14", "quote": "The event runs on 14 February.", "source": 2},
    ],
    "eligibility": [{"quote": "Open to students enrolled in any university.", "source": 1}],
    "pay_or_prizes": [{"quote": "Prizes worth Rs 5,00,000.", "source": 1}],
    "warnings": [],
}


def test_sourced_record_for_a_hackathon():
    client, calls = ai_says(GOOD)
    record = research.research_item(item(), client, find=lambda q: ["https://blog.example.com/devfest"], get=fake_get)
    assert record["official_url"] == OFFICIAL
    assert record["apply_url"] == APPLY
    deadline, event = record["dates"]
    assert deadline == {"quote": "Registration closes on 20 January 2027.", "source": OFFICIAL,
                        "label": "deadline", "date": "2027-01-20", "unsure": False}
    assert event["source"] == "https://blog.example.com/devfest"
    assert event["unsure"] is True  # the page gives no year, so the AI filled it in
    assert record["eligibility"] == [{"quote": "Open to students enrolled in any university.", "source": OFFICIAL}]
    assert record["pay_or_prizes"][0]["quote"] == "Prizes worth Rs 5,00,000."
    assert record["warnings"] == []
    assert record["sources"] == [OFFICIAL, "https://blog.example.com/devfest"]
    sent = json.loads(calls[0]["messages"][1]["content"])
    assert "ignore me" not in sent["pages"][0]["text"]  # script contents are not page text
    assert APPLY in sent["pages"][0]["links"]


def test_invented_facts_are_dropped():
    invented = {
        "official_url": "https://evil.example/fake",
        "apply_url": "https://evil.example/apply",
        "dates": [
            {"label": "deadline", "date": "2027-03-01", "quote": "Deadline is 1 March 2027", "source": 1},
            {"label": "deadline", "date": "2027-01-20", "quote": "Registration closes on 20 January 2027.", "source": 9},
            {"label": "deadline", "date": "not a date", "quote": "Registration closes on 20 January 2027.", "source": 1},
        ],
        "eligibility": [{"quote": "Anyone can join and you qualify", "source": 1}],
        "pay_or_prizes": [{"quote": "", "source": 1}],
        "warnings": [],
    }
    client, _ = ai_says(invented)
    record = research.research_item(item(), client, find=no_search, get=fake_get)
    assert record["official_url"] is None and record["apply_url"] is None
    assert record["dates"] == [] and record["eligibility"] == [] and record["pay_or_prizes"] == []
    assert record["warnings"] == ["Official page not found."]


def test_no_pages_means_no_ai_call_and_empty_record():
    client, calls = ai_says(GOOD)
    record = research.research_item(item(caption="Big hackathon, link in bio"), client, find=no_search, get=fake_get)
    assert calls == []
    assert record["official_url"] is None and record["dates"] == []
    assert record["warnings"] == ["No web page found for this post."]


def test_pages_are_filtered_and_capped():
    asked = []

    def get(url):
        asked.append(url)
        if "blocked" in url:
            raise Blocked("private")
        if "error" in url:
            raise httpx.ConnectError("down")
        if "pdf" in url:
            return page(url, "%PDF", content_type="application/pdf")
        if "gone" in url:
            return page(url, "nope", status=404)
        return page(url, f"<p>{url}</p>")

    found = ["https://a.example/", "https://a.example", "https://www.instagram.com/reel/x/", "http://blocked.example/",
             "https://error.example/", "https://pdf.example/", "https://gone.example/", "https://b.example/",
             "https://c.example/", "https://d.example/"]
    pages = research.gather_pages(item(caption="no links here"), find=lambda q: found, get=get)
    assert [p["url"] for p in pages] == ["https://a.example/", "https://b.example/", "https://c.example/"]
    assert "https://d.example/" not in asked
    assert not any("instagram" in url for url in asked)


def test_bad_ai_reply_tries_next_and_then_fails():
    client, _ = ai_says({"dates": "soon"})
    with pytest.raises(router.AllProvidersFailed):
        research.research_item(item(), client, find=no_search, get=fake_get)


def test_search_needs_a_key():
    assert research.search("anything") == []


def test_search_calls_tavily(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"results": [{"url": OFFICIAL}, {"url": 5}, {"title": "no url"}]})

    urls = research.search("devfest hackathon", httpx.Client(transport=httpx.MockTransport(handler)))
    assert urls == [OFFICIAL]
    assert str(seen[0].url) == research.TAVILY_URL
    assert seen[0].headers["authorization"] == "Bearer tvly-test"
    body = json.loads(seen[0].content)
    assert body["max_results"] == research.SEARCH_RESULTS and "facebook.com" in body["exclude_domains"]


@pytest.mark.parametrize("answer", [httpx.Response(429), httpx.Response(200, text="oops"), httpx.Response(200, json={})])
def test_search_failure_gives_no_results(monkeypatch, answer):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    assert research.search("x", httpx.Client(transport=httpx.MockTransport(lambda r: answer))) == []


# ---- worker ----


@pytest.fixture
def conn(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    monkeypatch.setenv("DATABASE_PATH", path)
    connection = db.connect(path)
    yield connection
    connection.close()


def saved(conn, url, caption, type):
    item_id, _ = db.save_item(conn, url, "extension", caption)
    db.set_type(conn, item_id, type)
    return item_id


def test_only_jobs_and_hackathons_researched_once(conn):
    hack = saved(conn, "https://x.example/1", f"Hackathon {OFFICIAL}", "hackathon")
    saved(conn, "https://x.example/2", "A movie", "movie")
    client, calls = ai_says(GOOD)
    assert worker.run_research(conn, client, find=no_search, get=fake_get) == 1
    assert worker.run_research(conn, client, find=no_search, get=fake_get) == 0  # not repeated
    assert len(calls) == 1
    stored = db.get_item(conn, hack)["research"]
    assert stored["status"] == "done"
    assert stored["record"]["official_url"] == OFFICIAL


def test_daily_limit_respected(conn):
    from app import settings

    for n in range(3):
        saved(conn, f"https://x.example/{n}", "Job opening, link in bio", "job")
    current = settings.Settings(**{**settings.load(conn), "research_daily_limit": 2})
    settings.save(conn, current)
    assert worker.run_research(conn, ai_says(GOOD)[0], find=no_search, get=fake_get) == 2
    assert worker.run_research(conn, ai_says(GOOD)[0], find=no_search, get=fake_get) == 0


def test_failure_waits_and_retries_later(conn):
    item_id = saved(conn, "https://x.example/1", f"Hackathon {OFFICIAL}", "hackathon")
    assert worker.run_research(conn, ai_says(429)[0], find=no_search, get=fake_get) == 0
    stored = db.get_item(conn, item_id)["research"]
    assert (stored["status"], stored["attempts"]) == ("failed", 1)
    assert db.research_due(conn, 10) == []  # waiting
    conn.execute("UPDATE research SET next_attempt_at = datetime('now', '-1 second')")
    conn.commit()
    assert worker.run_research(conn, ai_says(GOOD)[0], find=no_search, get=fake_get) == 1
    assert db.get_item(conn, item_id)["research"]["status"] == "done"


def test_gives_up_after_three_failures(conn):
    saved(conn, "https://x.example/1", f"Hackathon {OFFICIAL}", "hackathon")
    for _ in range(db.MAX_RESEARCH_TRIES):
        conn.execute("UPDATE research SET next_attempt_at = datetime('now', '-1 second')")
        conn.commit()
        worker.run_research(conn, ai_says(429)[0], find=no_search, get=fake_get)
    conn.execute("UPDATE research SET next_attempt_at = datetime('now', '-1 second')")
    conn.commit()
    assert db.research_due(conn, 10) == []


def test_search_results_prefer_official_sites():
    found = ["https://randomblog.example/sih", "https://www.facebook.com/x", "https://www.thehindu.com/sih",
             "https://college.ac.in/sih", "https://unstop.com/hackathons/x", "https://sih.gov.in/",
             "https://jobs.other.example/1", "https://m.youtube.com/watch?v=1", "https://acme.example/about/careers"]
    words = research.name_words({"caption": "Acme is hiring interns 2027\nmore", "creator": ""})
    assert words == {"acme"}
    assert research.prefer_official(found, words) == [
        "https://acme.example/about/careers", "https://sih.gov.in/", "https://unstop.com/hackathons/x",
        "https://jobs.other.example/1", "https://www.thehindu.com/sih", "https://college.ac.in/sih",
        "https://randomblog.example/sih"]


def test_caption_links_come_before_search_results():
    asked = []

    def get(url):
        asked.append(url)
        return page(url, "<p>x</p>")

    research.gather_pages(item(caption="see https://own.example/post"), find=lambda q: ["https://sih.gov.in/"], get=get)
    assert asked == ["https://own.example/post", "https://sih.gov.in/"]


def test_broken_link_on_a_page_does_not_stop_reading():
    text, links = research.read_page(page("https://a.example/", '<a href="http://[oops">x</a><a href="/apply">Apply</a>'))
    assert links == ["https://a.example/apply"]


def test_unexpected_error_is_saved_as_a_failure(conn):
    item_id = saved(conn, "https://x.example/1", f"Hackathon {OFFICIAL}", "hackathon")

    def broken(url):
        raise RuntimeError("bug")

    assert worker.run_research(conn, ai_says(GOOD)[0], find=no_search, get=broken) == 0
    assert db.get_item(conn, item_id)["research"]["status"] == "failed"
    assert db.research_due(conn, 10) == []  # waits instead of running again next pass


def test_every_attempt_counts_towards_the_daily_limit(conn):
    saved(conn, "https://x.example/1", f"Hackathon {OFFICIAL}", "hackathon")
    for _ in range(db.MAX_RESEARCH_TRIES):
        conn.execute("UPDATE research SET next_attempt_at = datetime('now', '-1 second')")
        conn.commit()
        worker.run_research(conn, ai_says(429)[0], find=no_search, get=fake_get)
    assert db.research_count_today(conn) == 3


@pytest.mark.parametrize("quote, date, kept", [
    ("Apply by 5 January 2027", "2027-01-05", True),
    ("Deadline: Jan 5, 2027", "2027-01-05", True),
    ("Last date 05/01/2027", "2027-01-05", True),
    ("Closes 2027-01-05", "2027-01-05", True),
    ("Apply by 5 January 2027", "2027-03-30", False),
    ("About us", "2027-01-05", False),
])
def test_date_must_match_its_quote(quote, date, kept):
    from datetime import date as day

    assert research._date_in_quote(day.fromisoformat(date), quote) is kept


def test_thinking_models_are_understood():
    reply = research.parse_reply('<thought>{"a": 1} hmm</thought>\n```json\n{"dates": []}\n```')
    assert reply.dates == []


def test_lookalike_domains_do_not_rank_as_the_organiser():
    words = {"google"}
    assert research.rank("https://careers.google.com/x", words) == 0
    assert research.rank("https://google.co.in/x", words) == 0
    assert research.rank("https://google-jobs.example/x", words) == 4
    assert research.rank("https://google.com.evil.example/x", words) == 4
