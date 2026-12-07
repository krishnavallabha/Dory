import json
import subprocess

import pytest

from app import db, enrich, worker

REEL = "https://www.instagram.com/reel/DeGVJIlEhoC/"


@pytest.fixture(autouse=True)
def turned_on(monkeypatch):
    monkeypatch.setenv("DORY_ENRICH", "on")
    monkeypatch.setattr(enrich, "_last_request", 0.0)


class FakeRun:
    def __init__(self, stdout=b"", returncode=0, error=None):
        self.stdout, self.returncode, self.error, self.calls = stdout, returncode, error, []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if self.error:
            raise self.error
        return subprocess.CompletedProcess(command, self.returncode, self.stdout, b"")


def answer(**fields):
    return FakeRun(json.dumps(fields).encode())


def fetch(url, run, **kw):
    return enrich.fetch_details(url, run=run, sleep=lambda s: None, **kw)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000/api/items",
        "http://localhost/reel/abc/",
        "http://169.254.169.254/latest/meta-data/",
        "https://192.168.1.1/reel/abc/",
        "file:///c:/Windows/win.ini",
        "https://example.com/reel/abc/",
        "https://www.instagram.com.evil.com/reel/abc/",
        "https://www.instagram.com@evil.com/reel/abc/",
        "https://evil.com/?u=https://www.instagram.com/reel/abc/",
        "http://www.instagram.com/reel/abc/",
        "https://www.instagram.com/reel/abc/?x=1",
        "https://www.instagram.com/reel/abc/\n--exec=calc",
        "https://www.instagram.com/p/abc/",
        "https://www.instagram.com/reel/abc/ --cookies-from-browser chrome",
        "--version",
        "",
    ],
)
def test_only_instagram_reel_links_are_ever_fetched(url):
    run = answer(channel="x", description="y")
    assert fetch(url, run) is None
    assert run.calls == []


def test_reads_caption_and_creator():
    run = answer(channel="itsjakebruce", description="  My AI watched 800 reels  ")
    assert fetch(REEL, run) == {"caption": "My AI watched 800 reels", "creator": "itsjakebruce"}


def test_command_is_locked_down():
    run = answer(channel="a", description="b")
    fetch(REEL, run)
    command, kwargs = run.calls[0]
    assert command[-2:] == ["--", REEL]  # link can never be read as an option
    for flag in ("--ignore-config", "--skip-download", "--no-playlist"):
        assert flag in command
    assert not any("cookie" in part.lower() or "password" in part.lower() for part in command)
    assert kwargs["shell"] is False
    assert kwargs["timeout"] == enrich.TIMEOUT


def test_untrusted_output_is_cut_down():
    run = answer(channel="not a username <script>", description="x" * 20000)
    result = fetch(REEL, run)
    assert result["creator"] == ""
    assert len(result["caption"]) == enrich.MAX_CAPTION


@pytest.mark.parametrize(
    "run",
    [
        FakeRun(returncode=1),
        FakeRun(error=subprocess.TimeoutExpired("yt-dlp", 45)),
        FakeRun(error=FileNotFoundError()),
        FakeRun(b"not json"),
        FakeRun(b""),
        FakeRun(b'{"channel": 5, "description": ["x"]}'),
        FakeRun(b"x" * (enrich.MAX_OUTPUT + 1)),
    ],
)
def test_any_failure_gives_none(run):
    assert fetch(REEL, run) is None


def test_reel_without_caption_is_not_a_failure():
    assert fetch(REEL, answer(channel="acme", description=None)) == {"caption": "", "creator": "acme"}


def test_off_switch(monkeypatch):
    monkeypatch.setenv("DORY_ENRICH", "off")
    run = answer(channel="a", description="b")
    assert fetch(REEL, run) is None
    assert run.calls == []


def test_waits_between_requests():
    sleeps = []
    clock = iter([100.0, 100.0, 101.0, 101.0])
    run = answer(channel="a", description="b")
    for _ in range(2):
        enrich.fetch_details(REEL, run=run, now=lambda: next(clock), sleep=sleeps.append)
    assert sleeps and 0 < sleeps[0] <= enrich.MIN_GAP


# ---- the worker side ----


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "t.db"))
    yield connection
    connection.close()


class FakeAI:
    """Stands in for the model: always answers 'job'."""

    def post(self, *a, **k):
        class R:
            def raise_for_status(self): pass
            def json(self): return {"choices": [{"message": {"content": '{"type": "job"}'}}]}
        return R()


@pytest.fixture(autouse=True)
def one_provider(monkeypatch):
    monkeypatch.setenv("LLM_1_BASE_URL", "http://x")
    monkeypatch.setenv("LLM_1_API_KEY", "k")
    monkeypatch.setenv("LLM_1_MODEL", "m")


def test_only_asked_when_caption_is_empty(conn):
    db.save_item(conn, REEL, "extension", "I already have a caption", "acme")
    calls = []
    worker.run_once(conn, FakeAI(), fetch=lambda url: calls.append(url))
    assert calls == []


def test_empty_caption_is_filled_then_sorted(conn):
    item_id, _ = db.save_item(conn, REEL, "extension")
    worker.run_once(conn, FakeAI(), fetch=lambda url: {"caption": "Python internship", "creator": "acme"})
    item = db.get_item(conn, item_id)
    assert (item["caption"], item["creator"], item["type"]) == ("Python internship", "acme", "job")


def test_existing_creator_is_not_overwritten(conn):
    item_id, _ = db.save_item(conn, REEL, "extension", "", "mine")
    worker.run_once(conn, FakeAI(), fetch=lambda url: {"caption": "Hiring", "creator": "someoneelse"})
    assert db.get_item(conn, item_id)["creator"] == "mine"


def test_failure_waits_then_gives_up_after_three_tries(conn):
    item_id, _ = db.save_item(conn, REEL, "extension")
    for expected_attempts in (1, 2):
        conn.execute("UPDATE items SET next_attempt_at = datetime('now','-1 second') WHERE id = ?", (item_id,))
        assert worker.run_once(conn, FakeAI(), fetch=lambda url: None) == 0
        assert db.get_item(conn, item_id)["attempts"] == expected_attempts
        assert db.get_item(conn, item_id)["status"] == "queued"
    conn.execute("UPDATE items SET next_attempt_at = datetime('now','-1 second') WHERE id = ?", (item_id,))
    assert worker.run_once(conn, FakeAI(), fetch=lambda url: None) == 1
    item = db.get_item(conn, item_id)
    assert (item["caption"], item["type"]) == ("", "other")  # no caption, so no model call


def test_other_sites_are_never_retried_or_fetched(conn):
    item_id, _ = db.save_item(conn, "https://example.com/post", "telegram")
    # Real fetch function: it refuses the link without any request.
    assert worker.run_once(conn, FakeAI()) == 1
    assert db.get_item(conn, item_id)["type"] == "other"


def test_off_switch_skips_the_step(conn, monkeypatch):
    monkeypatch.setenv("DORY_ENRICH", "off")
    db.save_item(conn, REEL, "extension")
    calls = []
    worker.run_once(conn, FakeAI(), fetch=lambda url: calls.append(url))
    assert calls == []
