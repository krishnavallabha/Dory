import sqlite3
import unicodedata

TYPES = ("job", "hackathon", "movie", "video", "other")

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

CREATE TABLE IF NOT EXISTS sources (
  id          INTEGER PRIMARY KEY,
  item_id     INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  kind        TEXT NOT NULL CHECK (kind IN ('extension','telegram')),
  caption     TEXT NOT NULL DEFAULT '',
  creator     TEXT NOT NULL DEFAULT '',
  received_at TEXT NOT NULL DEFAULT (datetime('now'))
);

"""


def fold(text):
    # Lets search ignore capitals in any language, and read stylised letters as normal ones.
    return unicodedata.normalize("NFKC", text).casefold()


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.create_function("fold", 1, fold, deterministic=True)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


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
        conn.execute("UPDATE items SET type = ?, status = 'done' WHERE id = ?", (type, item_id))


def retry_later(conn, item_id, seconds):
    with conn:
        conn.execute(
            "UPDATE items SET attempts = attempts + 1, next_attempt_at = datetime('now', ?) "
            "WHERE id = ?",
            (f"+{int(seconds)} seconds", item_id),
        )
