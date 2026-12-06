"""Background worker: sorts queued items.

Run from backend/: python -m app.worker
"""

import logging
import time

import httpx

from app import config, db
from app.router import AllProvidersFailed
from app.sorting import sort_item

log = logging.getLogger(__name__)
MAX_DELAY = 3600
POLL_SECONDS = 5


def retry_delay(attempts):
    # 1, 2, 4, 8 ... minutes, at most one hour.
    return min(60 * 2 ** min(attempts, 10), MAX_DELAY)


def run_once(conn, client=None):
    """Sort every due item. Returns how many were sorted."""
    sorted_count = 0
    for item in db.due_items(conn):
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


def main():
    logging.basicConfig(level=logging.INFO)
    conn = db.connect(config.database_path())
    log.info("worker running")
    with httpx.Client(timeout=30) as client:
        while True:
            try:
                run_once(conn, client)
            except Exception:
                log.exception("worker pass failed")
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
