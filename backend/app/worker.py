"""Background worker: sorts queued items, researches jobs and hackathons, sends their alerts and the morning briefing,
and tags songs with a mood.

Run from backend/: python -m app.worker
"""

import logging
import time

import httpx

from app import alerts, briefing, config, db, eligibility, enrich, gcal, moods, research, scout, settings
from app.router import AllProvidersFailed
from app.sorting import sort_item

log = logging.getLogger(__name__)
MAX_DELAY = 3600
MAX_ENRICH_TRIES = 3
POLL_SECONDS = 5


def retry_delay(attempts):
    # 1, 2, 4, 8 ... minutes, at most one hour.
    return min(60 * 2 ** min(attempts, 10), MAX_DELAY)


def add_missing_details(conn, item, fetch):
    """Try to read the caption of an item that has none. Returns the item to sort,
    or None if it should wait and try again later."""
    if item["caption"].strip() or not enrich.enabled():
        return item
    details = fetch(item["url"])
    if details is None:
        if item["attempts"] + 1 < MAX_ENRICH_TRIES and enrich.REEL_URL.fullmatch(item["url"]):
            db.retry_later(conn, item["id"], retry_delay(item["attempts"]))
            return None
        return item  # give up: sort without a caption
    db.fill_details(conn, item["id"], details["caption"], details["creator"])
    return db.get_item(conn, item["id"])


def run_once(conn, client=None, fetch=enrich.fetch_details):
    """Sort every due item. Returns how many were sorted."""
    sorted_count = 0
    for item in db.due_items(conn):
        item = add_missing_details(conn, item, fetch)
        if item is None:
            continue
        try:
            item_type = sort_item(item, client)
        except AllProvidersFailed as error:
            delay = retry_delay(item["attempts"])
            log.warning(
                "item %s failed %s times, waits %ss: %s", item["id"], item["attempts"] + 1, delay, error
            )
            db.retry_later(conn, item["id"], delay)
            continue
        db.set_type(conn, item["id"], item_type)
        sorted_count += 1
    return sorted_count


def run_research(conn, client=None, **sources):
    """Research due jobs and hackathons, within the daily limit. Returns how many were done."""
    profile = settings.load(conn)
    left = profile["research_daily_limit"] - db.research_count_today(conn)
    done = 0
    for item in db.research_due(conn, left):
        try:
            record = research.research_item(item, client, **sources)
            record["eligibility_check"] = eligibility.check(record, profile, client)
        except Exception as error:
            # Any failure is saved and waits, so one bad item cannot be retried every pass.
            attempts = item["research_attempts"] or 0
            if isinstance(error, AllProvidersFailed):
                log.warning("research of item %s failed %s times: %s", item["id"], attempts + 1, error)
            else:
                log.exception("research of item %s failed %s times", item["id"], attempts + 1)
            db.research_failed(conn, item["id"], retry_delay(attempts))
            continue
        db.save_research(conn, item["id"], record)
        done += 1
    return done


def run_moods(conn, client=None):
    """Tag sorted videos that are songs with a mood. Returns how many were checked."""
    done = 0
    for item in db.mood_due(conn):
        try:
            song, mood, sure = moods.tag_item(item, client)
        except AllProvidersFailed as error:
            delay = retry_delay(item["mood_tries"] or 0)
            log.warning("mood of item %s failed, waits %ss: %s", item["id"], delay, error)
            db.mood_failed(conn, item["id"], delay)
            continue
        db.save_mood(conn, item["id"], song, mood, sure)
        done += 1
    return done


def main():
    logging.basicConfig(level=logging.INFO)
    conn = db.connect(config.database_path())
    log.info("worker running")
    with httpx.Client(timeout=30) as client:
        while True:
            # Each step on its own, so one failing step does not stop the others.
            for step in (lambda: run_once(conn, client), lambda: run_research(conn, client),
                         lambda: alerts.run_alerts(conn), lambda: gcal.run_calendar(conn),
                         lambda: scout.run_daily(conn), lambda: briefing.run_daily(conn),
                         lambda: run_moods(conn, client), lambda: moods.ask_unsure(conn)):
                try:
                    step()
                except Exception:
                    log.exception("worker step failed")
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
