"""Morning briefing: one short Telegram message a day, and never the same news twice.

It has two parts, both plain text:
- deadlines coming within a week, shown once when they come into the week and once
  more when they are two days away or less;
- new finds from the daily scout, which are otherwise saved silently.

What it has told you is remembered in the `briefed` table. When there is nothing new
the day is skipped without a message, so it cannot become noise.
"""

from datetime import date, datetime

from app import alerts, config, db, telegram

DEFAULT_HOUR = 8
SOON_DAYS = 7  # deadlines this close are worth a mention
URGENT_DAYS = 2  # and a second one this close
PER_SECTION = 5  # the rest wait for tomorrow


def hour():
    """Hour of the day (0 to 23) after which the briefing is sent, or None when it is off.

    Set BRIEFING_HOUR=off to turn it off. The laptop may be asleep at the set hour, so it is
    sent on the first pass after it, once a day.
    """
    value = (config.get("BRIEFING_HOUR") or str(DEFAULT_HOUR)).lower()
    if value == "off":
        return None
    try:
        return min(max(int(value), 0), 23)
    except ValueError:
        return DEFAULT_HOUR


def _when(left):
    return "today" if left == 0 else "tomorrow" if left == 1 else f"in {left} days"


def due_soon(conn, today):
    """Deadlines to mention now: (days left, date, fact, item, link), earliest first."""
    found = []
    seen = set()
    for item, record in db.researched(conn):
        for fact in record.get("dates", []):
            if fact["label"] != "deadline":
                continue
            try:
                day = date.fromisoformat(fact["date"])
            except ValueError:
                continue
            left = (day - today).days
            if not 0 <= left <= SOON_DAYS:
                continue
            key = f"due:{day.isoformat()}:{'urgent' if left <= URGENT_DAYS else 'soon'}"
            if (item["id"], key) in seen or db.is_briefed(conn, item["id"], key):
                continue
            seen.add((item["id"], key))
            link = record.get("apply_url") or record.get("official_url") or item["url"]
            found.append((left, day, fact, item, link, key))
    return sorted(found, key=lambda f: (f[0], f[3]["id"]))


def build(conn, today):
    """(message, pairs to remember once it is sent), or None when there is nothing to say."""
    pairs = []
    sections = []

    due = due_soon(conn, today)
    if due:
        lines = ["Closing soon:"]
        for left, day, fact, item, link, key in due[:PER_SECTION]:
            note = ", check the year" if fact.get("unsure") else ""
            lines.append(f"- {day.strftime('%a %d %b')} ({_when(left)}{note}): {alerts.title(item)}\n  {link}")
            pairs.append((item["id"], key))
        if len(due) > PER_SECTION:
            lines.append(f"- {len(due) - PER_SECTION} more tomorrow.")
        sections.append("\n".join(lines))

    finds = db.new_finds(conn)
    if finds:
        lines = ["New finds from the scout:"]
        for item in finds[:PER_SECTION]:
            lines.append(f"- {item['type'] or 'find'}: {alerts.title(item)}\n  {item['url']}")
            pairs.append((item["id"], "find"))
        if len(finds) > PER_SECTION:
            lines.append(f"- {len(finds) - PER_SECTION} more tomorrow.")
        sections.append("\n".join(lines))

    if not sections:
        return None
    return f"Good morning, {today.strftime('%a %d %b')}.\n\n" + "\n\n".join(sections), pairs


def run_daily(conn, now=None, send=telegram.send):
    """Send today's briefing if it is time and it has not gone out yet. Returns 1 if one was sent."""
    now = now or datetime.now()
    start = hour()
    if start is None or now.hour < start:
        return 0
    day = now.date().isoformat()
    if db.briefing_ran_on(conn) == day:
        return 0
    built = build(conn, now.date())
    if built is not None:
        message, pairs = built
        if not send(message):
            return 0  # Telegram not set up or not answering: try again on the next pass
        db.mark_briefed(conn, pairs)
    db.set_briefing_ran_on(conn, day)  # also when there was nothing to say
    return 1 if built else 0
