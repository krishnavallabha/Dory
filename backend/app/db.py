import json
import sqlite3
import unicodedata

TYPES = ("job", "hackathon", "movie", "video", "other")

SOURCES = """CREATE TABLE IF NOT EXISTS {name} (
  id          INTEGER PRIMARY KEY,
  item_id     INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  kind        TEXT NOT NULL CHECK (kind IN ('extension','telegram','instagram_dm','scout')),
  caption     TEXT NOT NULL DEFAULT '',
  creator     TEXT NOT NULL DEFAULT '',
  received_at TEXT NOT NULL DEFAULT (datetime('now'))
);"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id              INTEGER PRIMARY KEY,
  url             TEXT NOT NULL UNIQUE,
  type            TEXT CHECK (type IN ('job','hackathon','movie','video','other')),
  status          TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','done')),
  caption         TEXT NOT NULL DEFAULT '',
  creator         TEXT NOT NULL DEFAULT '',
  attempts        INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TEXT NOT NULL DEFAULT (datetime('now')),
  created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

{sources}

CREATE TABLE IF NOT EXISTS settings (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research (
  item_id         INTEGER PRIMARY KEY REFERENCES items(id) ON DELETE CASCADE,
  status          TEXT NOT NULL CHECK (status IN ('done','failed')),
  attempts        INTEGER NOT NULL DEFAULT 1,
  next_attempt_at TEXT NOT NULL DEFAULT (datetime('now')),
  record          TEXT NOT NULL DEFAULT '{}',
  alerted_at      TEXT,
  researched_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Dates already added to Google Calendar, or asked about in Telegram (see gcal.py).
CREATE TABLE IF NOT EXISTS calendar_events (
  item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  label   TEXT NOT NULL,
  day     TEXT NOT NULL,
  status  TEXT NOT NULL CHECK (status IN ('added','asked')),
  PRIMARY KEY (item_id, label, day)
);
-- One row per research attempt, for the daily limit; rows older than a week are deleted.
CREATE TABLE IF NOT EXISTS research_attempts (at TEXT NOT NULL DEFAULT (datetime('now')));
-- What the morning briefing has already told the owner, so it never repeats itself.
CREATE TABLE IF NOT EXISTS briefed (
  item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  key     TEXT NOT NULL,
  PRIMARY KEY (item_id, key)
);
-- Mood of a saved song (moods.py). checked is 0 until the AI has answered; song is NULL
-- when the item is not a song. sure is 1 when the AI was sure or the owner chose.
CREATE TABLE IF NOT EXISTS moods (
  item_id  INTEGER PRIMARY KEY REFERENCES items(id) ON DELETE CASCADE,
  checked  INTEGER NOT NULL DEFAULT 0,
  song     TEXT,
  mood     TEXT,
  sure     INTEGER NOT NULL DEFAULT 0,
  asked    INTEGER NOT NULL DEFAULT 0,
  tries    INTEGER NOT NULL DEFAULT 0,
  next_try TEXT NOT NULL DEFAULT (datetime('now'))
);
""".replace("{sources}", SOURCES.format(name="sources"))


def fold(text):
    # Lets search ignore capitals in any language, and read stylised letters as normal ones.
    return unicodedata.normalize("NFKC", text).casefold()


SCHEMA_VERSION = 6  # 2 added the settings table, 3 the research table, 4 the scout source, 5 the briefed table, 6 the moods table


def connect(path):
    # One connection per thread or task: do not share a connection between threads.
    # WAL lets the API and the worker work at the same time; the timeout makes a
    # writer wait for the other instead of failing with "database is locked".
    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.create_function("fold", 1, fold, deterministic=True)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA)
    _allow_scout_source(conn)
    # Bump SCHEMA_VERSION and add a migration step here when a table must change.
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    return conn


def _allow_scout_source(conn):
    """Version 4: older databases rebuild sources so its kind may be 'scout'."""
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'sources'").fetchone()[0]
    if "'scout'" in sql:
        return
    with conn:  # nothing references sources, so it can be rebuilt in place
        conn.execute(SOURCES.format(name="sources_new"))
        conn.execute("INSERT INTO sources_new SELECT id, item_id, kind, caption, creator, received_at FROM sources")
        conn.execute("DROP TABLE sources")
        conn.execute("ALTER TABLE sources_new RENAME TO sources")


def save_find(conn, url, type, caption, creator):
    """Save a scout find, already sorted. Returns True if the link is new; known links are left alone."""
    with conn:
        cursor = conn.execute(
            "INSERT INTO items (url, type, status, caption, creator) VALUES (?, ?, 'done', ?, ?) "
            "ON CONFLICT(url) DO NOTHING",
            (url, type, caption, creator),
        )
        if cursor.rowcount != 1:
            return False
        conn.execute(
            "INSERT INTO sources (item_id, kind, caption, creator) VALUES (?, 'scout', ?, ?)",
            (cursor.lastrowid, caption, creator),
        )
    return True


def scout_ran_on(conn):
    row = conn.execute("SELECT value FROM settings WHERE key = 'scout_last_run'").fetchone()
    return row["value"] if row else None


def set_scout_ran_on(conn, day):
    with conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES ('scout_last_run', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (day,),
        )


def briefing_ran_on(conn):
    row = conn.execute("SELECT value FROM settings WHERE key = 'briefing_last_run'").fetchone()
    return row["value"] if row else None


def set_briefing_ran_on(conn, day):
    with conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES ('briefing_last_run', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (day,),
        )


def new_finds(conn):
    """Scout finds the briefing has not mentioned yet. A find the owner saved too is left out:
    it gets its own alert once researched."""
    rows = conn.execute(
        "SELECT items.* FROM items "
        "WHERE EXISTS (SELECT 1 FROM sources WHERE sources.item_id = items.id AND sources.kind = 'scout') "
        "AND NOT EXISTS (SELECT 1 FROM sources WHERE sources.item_id = items.id AND sources.kind != 'scout') "
        "AND NOT EXISTS (SELECT 1 FROM briefed WHERE briefed.item_id = items.id AND briefed.key = 'find') "
        "ORDER BY items.id"
    )
    return [dict(row) for row in rows]


def is_briefed(conn, item_id, key):
    return conn.execute("SELECT 1 FROM briefed WHERE item_id = ? AND key = ?", (item_id, key)).fetchone() is not None


def mark_briefed(conn, pairs):
    """Remember (item_id, key) pairs the briefing has told the owner about."""
    with conn:
        conn.executemany("INSERT OR IGNORE INTO briefed (item_id, key) VALUES (?, ?)", pairs)


def save_item(conn, url, kind, caption="", creator=""):
    # "with conn" saves everything together, or nothing if one step fails.
    with conn:
        cursor = conn.execute(
            "INSERT INTO items (url, caption, creator) VALUES (?, ?, ?) "
            "ON CONFLICT(url) DO NOTHING",
            (url, caption, creator),
        )
        created = cursor.rowcount == 1
        item_id = conn.execute("SELECT id FROM items WHERE url = ?", (url,)).fetchone()["id"]
        if not created:
            conn.execute(
                "UPDATE items SET "
                "caption = CASE WHEN caption = '' THEN ? ELSE caption END, "
                "creator = CASE WHEN creator = '' THEN ? ELSE creator END "
                "WHERE id = ?",
                (caption, creator, item_id),
            )
        conn.execute(
            "INSERT INTO sources (item_id, kind, caption, creator) VALUES (?, ?, ?, ?)",
            (item_id, kind, caption, creator),
        )
    return item_id, created


def get_item(conn, item_id):
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    sources = conn.execute("SELECT * FROM sources WHERE item_id = ? ORDER BY id", (item_id,))
    item["sources"] = [dict(source) for source in sources]
    research = conn.execute("SELECT * FROM research WHERE item_id = ?", (item_id,)).fetchone()
    item["research"] = None
    if research is not None:
        item["research"] = {**dict(research), "record": json.loads(research["record"])}
    song = conn.execute("SELECT song, mood, sure FROM moods WHERE item_id = ? AND song IS NOT NULL", (item_id,)).fetchone()
    item["song"] = dict(song) if song else None
    return item


def list_items(conn, type=None, q=None):
    conditions = []
    values = []
    if type:
        conditions.append("type = ?")
        values.append(type)
    # Every word must appear somewhere, even inside a longer word.
    for word in fold(q or "").split():
        conditions.append("instr(fold(caption || ' ' || creator), ?) > 0")
        values.append(word)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    rows = conn.execute(f"SELECT * FROM items {where} ORDER BY created_at DESC, id DESC", values)
    return [dict(row) for row in rows]


def due_items(conn):
    rows = conn.execute(
        "SELECT * FROM items WHERE status = 'queued' AND next_attempt_at <= datetime('now') "
        "ORDER BY id"
    )
    return [dict(row) for row in rows]


def set_type(conn, item_id, type):
    if type not in TYPES:
        raise ValueError(f"unknown type: {type}")
    with conn:
        cursor = conn.execute(
            "UPDATE items SET type = ?, status = 'done' WHERE id = ?", (type, item_id)
        )
    if cursor.rowcount == 0:
        raise LookupError(f"no item with id {item_id}")


def fill_details(conn, item_id, caption, creator):
    # Fills empty fields only; a caption or creator already saved is never overwritten.
    with conn:
        conn.execute(
            "UPDATE items SET "
            "caption = CASE WHEN caption = '' THEN ? ELSE caption END, "
            "creator = CASE WHEN creator = '' THEN ? ELSE creator END "
            "WHERE id = ?",
            (caption, creator, item_id),
        )


def retry_later(conn, item_id, seconds):
    with conn:
        conn.execute(
            "UPDATE items SET attempts = attempts + 1, next_attempt_at = datetime('now', ?) "
            "WHERE id = ?",
            (f"+{int(seconds)} seconds", item_id),
        )


RESEARCH_TYPES = ("job", "hackathon")
MAX_RESEARCH_TRIES = 3


def research_due(conn, limit):
    """Jobs and hackathons not yet researched, or whose failed research may be tried again.

    Scout finds wait for the morning briefing: only links the owner saved are researched.
    """
    if limit <= 0:
        return []
    rows = conn.execute(
        "SELECT items.* , research.attempts AS research_attempts FROM items "
        "LEFT JOIN research ON research.item_id = items.id "
        "WHERE items.type IN ('job','hackathon') "
        "AND EXISTS (SELECT 1 FROM sources WHERE sources.item_id = items.id AND sources.kind != 'scout') AND ("
        "  research.item_id IS NULL OR (research.status = 'failed' AND research.attempts < ? "
        "  AND research.next_attempt_at <= datetime('now'))) "
        "ORDER BY items.id LIMIT ?",
        (MAX_RESEARCH_TRIES, limit),
    )
    return [dict(row) for row in rows]


def research_count_today(conn):
    # Each attempt counts towards the daily limit, so failures cannot burn through quota.
    return conn.execute(
        "SELECT count(*) FROM research_attempts WHERE at >= date('now')"
    ).fetchone()[0]


def _count_attempt(conn):
    conn.execute("INSERT INTO research_attempts DEFAULT VALUES")
    conn.execute("DELETE FROM research_attempts WHERE at < date('now', '-7 days')")


def save_research(conn, item_id, record):
    with conn:
        conn.execute(
            "INSERT INTO research (item_id, status, record) VALUES (?, 'done', ?) "
            "ON CONFLICT(item_id) DO UPDATE SET status = 'done', attempts = attempts + 1, "
            "record = excluded.record, researched_at = datetime('now')",
            (item_id, json.dumps(record)),
        )
        _count_attempt(conn)


def research_failed(conn, item_id, seconds):
    with conn:
        conn.execute(
            "INSERT INTO research (item_id, status, next_attempt_at) "
            "VALUES (?, 'failed', datetime('now', ?)) "
            "ON CONFLICT(item_id) DO UPDATE SET status = 'failed', attempts = attempts + 1, "
            "next_attempt_at = excluded.next_attempt_at, researched_at = datetime('now')",
            (item_id, f"+{int(seconds)} seconds"),
        )
        _count_attempt(conn)


def researched(conn):
    """(item, research record) for every finished research."""
    rows = conn.execute(
        "SELECT items.*, research.record AS research_record FROM research "
        "JOIN items ON items.id = research.item_id WHERE research.status = 'done' ORDER BY items.id"
    )
    return [(dict(row), json.loads(row["research_record"])) for row in rows]


def unalerted(conn):
    """(item, research record) for finished research whose alert has not been sent."""
    rows = conn.execute(
        "SELECT items.*, research.record AS research_record FROM research "
        "JOIN items ON items.id = research.item_id "
        "WHERE research.status = 'done' AND research.alerted_at IS NULL ORDER BY items.id"
    )
    return [(dict(row), json.loads(row["research_record"])) for row in rows]


def mark_alerted(conn, item_id):
    with conn:
        conn.execute("UPDATE research SET alerted_at = datetime('now') WHERE item_id = ?", (item_id,))


def mood_due(conn, limit=20):
    """Sorted videos whose mood has not been checked, or whose failed check may be tried again."""
    rows = conn.execute(
        "SELECT items.*, moods.tries AS mood_tries FROM items LEFT JOIN moods ON moods.item_id = items.id "
        "WHERE items.type = 'video' AND items.status = 'done' "
        "AND (moods.item_id IS NULL OR (moods.checked = 0 AND moods.next_try <= datetime('now'))) "
        "ORDER BY items.id LIMIT ?",
        (limit,),
    )
    return [dict(row) for row in rows]


def save_mood(conn, item_id, song, mood, sure):
    with conn:
        conn.execute(
            "INSERT INTO moods (item_id, checked, song, mood, sure) VALUES (?, 1, ?, ?, ?) "
            "ON CONFLICT(item_id) DO UPDATE SET checked = 1, song = excluded.song, "
            "mood = excluded.mood, sure = excluded.sure",
            (item_id, song, mood, int(sure)),
        )


def mood_failed(conn, item_id, seconds):
    with conn:
        conn.execute(
            "INSERT INTO moods (item_id, tries, next_try) VALUES (?, 1, datetime('now', ?)) "
            "ON CONFLICT(item_id) DO UPDATE SET tries = tries + 1, next_try = excluded.next_try",
            (item_id, f"+{int(seconds)} seconds"),
        )


def unasked_moods(conn):
    rows = conn.execute(
        "SELECT * FROM moods WHERE song IS NOT NULL AND sure = 0 AND asked = 0 ORDER BY item_id"
    )
    return [dict(row) for row in rows]


def mark_mood_asked(conn, item_id):
    with conn:
        conn.execute("UPDATE moods SET asked = 1 WHERE item_id = ?", (item_id,))


def set_mood(conn, item_id, mood):
    """The owner's choice. Returns False if the item is not a known song."""
    with conn:
        cursor = conn.execute(
            "UPDATE moods SET mood = ?, sure = 1 WHERE item_id = ? AND song IS NOT NULL", (mood, item_id)
        )
    return cursor.rowcount > 0
