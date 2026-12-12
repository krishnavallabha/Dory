"""Google Calendar entries for the dates found by research.

A date taken from the organiser's own page is added automatically, with reminders 3 days
and 1 day before. Any other date (not from the organiser, or the year was unsure) is asked
about in Telegram first and added only when the owner sends /calendar <item number>.

Each entry has an id made from the item, label and date, so Google refuses a second copy,
and the calendar_events table remembers what was added or asked, so nothing repeats.
Nothing happens until the three GOOGLE_* values are set in .env (see scripts/google_login.py).
"""

import hashlib
import json
import logging
from datetime import date, timedelta
from urllib.parse import urlsplit

import httpx

from app import alerts, config

log = logging.getLogger(__name__)

TOKEN_URL = "https://oauth2.googleapis.com/token"
EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
REMINDERS = (3 * 24 * 60, 24 * 60)  # minutes before the day starts
LABELS = ("deadline", "start", "end", "event")  # "other" is often just a posting date


def configured():
    return all(config.get(k) for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"))


def _host(url):
    host = (urlsplit(url or "").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def is_official(fact, record):
    """True when the date's page is the organiser's page or the listing it links to."""
    host = _host(fact.get("source"))
    return bool(host) and not fact.get("unsure") and host in {_host(record.get("official_url")), _host(record.get("apply_url"))}


def candidates(record, today=None):
    """Future dates worth a calendar entry, as (label, day, fact)."""
    today = today or date.today()
    found = {}
    for fact in record.get("dates", []):
        if fact.get("label") not in LABELS:
            continue
        try:
            day = date.fromisoformat(fact["date"])
        except (KeyError, ValueError):
            continue
        if day >= today:
            found.setdefault((fact["label"], day.isoformat()), fact)
    return [(label, day, fact) for (label, day), fact in sorted(found.items(), key=lambda kv: kv[0][1])]


def event_id(item_id, label, day):
    # Google allows only a-v and 0-9 in an id; hex digits fit.
    return "dory" + hashlib.sha1(f"{item_id}|{label}|{day}".encode()).hexdigest()[:32]


def _access_token(client):
    response = client.post(TOKEN_URL, data={
        "client_id": config.get("GOOGLE_CLIENT_ID"), "client_secret": config.get("GOOGLE_CLIENT_SECRET"),
        "refresh_token": config.get("GOOGLE_REFRESH_TOKEN"), "grant_type": "refresh_token"})
    if response.status_code in (400, 401, 403):  # revoked or wrong refresh token or client
        raise GoogleRefused(f"Google refused the login ({response.status_code})")
    response.raise_for_status()
    return response.json()["access_token"]


class GoogleRefused(Exception):
    """Google refused the login or the request for every entry (401/403): stop this pass."""


def add_event(item, record, label, day, client, token=None):
    """Create the entry. A copy that already exists counts as success.
    Pass a token to reuse one; otherwise a fresh one is fetched."""
    when = date.fromisoformat(day)
    body = {
        "id": event_id(item["id"], label, day),
        "summary": f"{label.capitalize()}: {alerts.title(item)}"[:200],
        "description": "\n".join(filter(None, [record.get("apply_url") or record.get("official_url"), item["url"]])),
        "start": {"date": day},
        "end": {"date": (when + timedelta(days=1)).isoformat()},
        "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": m} for m in REMINDERS]},
    }
    response = client.post(EVENTS_URL, json=body, headers={"Authorization": f"Bearer {token or _access_token(client)}"})
    if response.status_code == 409:
        return True
    if response.status_code in (401, 403):
        raise GoogleRefused(f"Google answered {response.status_code}")
    response.raise_for_status()
    return True


def _remember(conn, item_id, label, day, status):
    with conn:
        conn.execute(
            "INSERT INTO calendar_events (item_id, label, day, status) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(item_id, label, day) DO UPDATE SET status = excluded.status",
            (item_id, label, day, status))


def _known(conn, item_id):
    return {(r["label"], r["day"]): r["status"] for r in
            conn.execute("SELECT label, day, status FROM calendar_events WHERE item_id = ?", (item_id,))}


def _researched_items(conn):
    rows = conn.execute(
        "SELECT items.*, research.record AS research_record FROM research "
        "JOIN items ON items.id = research.item_id WHERE research.status = 'done' ORDER BY items.id")
    return [(dict(r), json.loads(r["research_record"])) for r in rows]


def _paused(conn):
    return conn.execute(
        "SELECT 1 FROM settings WHERE key = 'calendar_paused_until' AND value > datetime('now')").fetchone() is not None


def _pause(conn):
    # After a refusal the worker would otherwise ask Google again every few seconds.
    with conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES ('calendar_paused_until', datetime('now', '+1 hour')) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value")


def run_calendar(conn, send=None, client=None, today=None):
    """Add official dates and ask about the others. Returns how many entries were added."""
    if not configured() or _paused(conn):
        return 0
    if send is None:
        from app import telegram  # here, because telegram imports this module for /calendar
        send = telegram.send
    own = client is None
    client = client or httpx.Client(timeout=20)
    added = 0
    token = None
    try:
        for item, record in _researched_items(conn):
            if item["type"] not in ("job", "hackathon"):
                continue
            known = _known(conn, item["id"])
            to_ask = []
            for label, day, fact in candidates(record, today):
                if (label, day) in known:
                    continue
                if is_official(fact, record):
                    try:
                        token = token or _access_token(client)
                        add_event(item, record, label, day, client, token)
                    except GoogleRefused as error:
                        log.warning("calendar paused for an hour: %s", error)
                        _pause(conn)
                        return added
                    except httpx.HTTPError as error:
                        log.warning("calendar entry for item %s failed: %s", item["id"], type(error).__name__)
                        continue  # leave it unremembered so a later pass retries just this one
                    _remember(conn, item["id"], label, day, "added")
                    added += 1
                else:
                    to_ask.append((label, day))
            if to_ask:
                lines = [f"{alerts.title(item)}", "These dates are not confirmed by the organiser's own page:"]
                lines += [f"{label.capitalize()}: {date.fromisoformat(day):%d %b %Y}" for label, day in to_ask]
                lines.append(f"Add them to your calendar? Send /calendar {item['id']}")
                if not send("\n".join(lines)):
                    break  # Telegram not answering: ask again on the next pass
                for label, day in to_ask:
                    _remember(conn, item["id"], label, day, "asked")
    finally:
        if own:
            client.close()
    return added


def add_asked(conn, item_id, client=None, today=None):
    """The owner said yes: add the dates asked about for this item. Returns a reply text."""
    if not configured():
        return "Google Calendar is not set up yet."
    row = conn.execute(
        "SELECT items.*, research.record AS research_record FROM research "
        "JOIN items ON items.id = research.item_id WHERE items.id = ? AND research.status = 'done'",
        (item_id,)).fetchone()
    if not row:
        return "No researched item with that number."
    item, record = dict(row), json.loads(row["research_record"])
    today = today or date.today()
    asked = [(label, day) for (label, day), status in _known(conn, item_id).items()
             if status == "asked" and date.fromisoformat(day) >= today]
    if not asked:
        return "Nothing waiting to be added for that item."
    own = client is None
    client = client or httpx.Client(timeout=20)
    added, failed = 0, 0
    try:
        token = _access_token(client)
        for label, day in asked:
            try:
                add_event(item, record, label, day, client, token)
            except httpx.HTTPError as error:
                log.warning("calendar add failed: %s", type(error).__name__)
                failed += 1
                continue
            _remember(conn, item_id, label, day, "added")
            added += 1
    except GoogleRefused as error:
        log.warning("calendar refused: %s", error)
        return "Google refused the request. Run scripts/google_login.py again and check the Calendar API is enabled."
    except httpx.HTTPError as error:
        log.warning("calendar add failed: %s", type(error).__name__)
        return "Couldn't reach Google Calendar. Try again in a bit."
    finally:
        if own:
            client.close()
    if failed:
        return f"Added {added} date(s); {failed} failed. Send the command again to retry."
    return f"Added {added} date(s) to your calendar."
