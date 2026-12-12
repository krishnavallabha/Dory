"""Telegram alert for each researched job or hackathon, sent once.

The message is plain text (no Markdown or HTML), so captions and page quotes
cannot change how it looks or hide a link.
"""

from datetime import date
from urllib.parse import urlsplit

from app import db, telegram

VERDICT = {
    "likely": "you seem to meet the rules",
    "unlikely": "you seem not to meet the rules",
    "unknown": "unknown",
}


def _host(url):
    return urlsplit(url).hostname or url


def title(item):
    """First line of the caption, or the link when there is no caption."""
    return item["caption"].strip().splitlines()[0][:120] if item["caption"].strip() else item["url"]


def format_alert(item, record, today=None):
    today = today or date.today()
    dates = [fact for fact in record.get("dates", []) if fact["label"] != "other"]  # often just posting dates
    closed = any(f["label"] == "deadline" and date.fromisoformat(f["date"]) < today for f in dates)
    lines = [f"New {item['type']}{' (closed)' if closed else ''}: {title(item)}"]
    for fact in dates:
        day = date.fromisoformat(fact["date"])
        note = ", check the year" if fact.get("unsure") else ""
        passed = ", already passed" if day < today else ""
        lines.append(f"{fact['label'].capitalize()}: {day.strftime('%d %b %Y')} (from {_host(fact['source'])}{note}{passed})")
    check = record.get("eligibility_check")
    if check:
        reason = f" ({check['reasons'][0]})" if check.get("reasons") else ""
        lines.append(f"Eligibility: {VERDICT.get(check['verdict'], 'unknown')}{reason}")
    for fact in record.get("pay_or_prizes", [])[:2]:
        lines.append(f"Pay or prizes: {fact['quote'][:200]}")
    if record.get("apply_url"):
        lines.append(f"Apply: {record['apply_url']}")
    elif record.get("official_url"):
        lines.append(f"Official page: {record['official_url']}")
    for warning in record.get("warnings", [])[:3]:
        lines.append(f"Warning: {warning}")
    lines.append(f"Saved post: {item['url']}")
    return "\n".join(lines)


def run_alerts(conn, send=None):
    """Send every alert not sent yet. Returns how many were sent."""
    send = send or telegram.send  # looked up here: telegram may still be loading when this module is
    sent = 0
    for item, record in db.unalerted(conn):
        if not send(format_alert(item, record)):
            break  # Telegram not set up or not answering: try again on the next pass
        db.mark_alerted(conn, item["id"])
        sent += 1
    return sent
