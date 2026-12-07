"""Fill in a missing caption and creator for a saved Instagram reel, using yt-dlp.

Only used when an item has no caption (the extension cannot read it for reels
you scroll to). Security rules, all checked by tests:
- Only one URL shape is ever fetched: https://www.instagram.com/reel/<id>/.
  Anything else (localhost, private addresses, other sites) makes no request.
- No login, no cookies, no config file. Nothing leaves this computer except the
  request to Instagram itself.
- yt-dlp runs as a separate process with no shell, a time limit and a cap on
  how much output is read. Nothing is downloaded.
- What comes back is untrusted text: it is cut to length and the creator must
  look like a username. It is stored and shown as plain text only.
"""

import json
import logging
import re
import subprocess
import sys
import time

from app import config

log = logging.getLogger(__name__)

# The cleaned reel link that urls.clean_url produces. Nothing else is allowed.
REEL_URL = re.compile(r"https://www\.instagram\.com/reel/[A-Za-z0-9_-]{1,64}/")
USERNAME = re.compile(r"[A-Za-z0-9._]{1,30}")
MAX_CAPTION = 5000
MAX_OUTPUT = 200_000  # bytes of yt-dlp output we are willing to read
TIMEOUT = 45
MIN_GAP = 3.0  # seconds between two requests to Instagram

_last_request = 0.0


def enabled():
    return config.get("DORY_ENRICH").lower() != "off"


def fetch_details(url, run=subprocess.run, now=time.monotonic, sleep=time.sleep):
    """Return {"caption": str, "creator": str} for a reel, or None if it could not be read.

    An empty caption in the answer means the reel really has none.
    """
    global _last_request
    if not enabled() or not REEL_URL.fullmatch(url):
        return None
    wait = MIN_GAP - (now() - _last_request)
    if wait > 0:
        sleep(wait)  # go gently: never hammer Instagram
    command = [
        sys.executable, "-m", "yt_dlp",
        "--ignore-config", "--no-playlist", "--skip-download", "--no-warnings",
        "--socket-timeout", "20", "--retries", "1",
        "--print", "%(.{channel,description})j",
        "--", url,  # "--" so a link can never be read as an option
    ]
    try:
        _last_request = now()
        result = run(command, capture_output=True, timeout=TIMEOUT, shell=False, stdin=subprocess.DEVNULL)
    except (subprocess.TimeoutExpired, OSError) as error:
        log.warning("yt-dlp did not finish: %s", type(error).__name__)
        return None
    if result.returncode != 0 or len(result.stdout) > MAX_OUTPUT:
        log.warning("yt-dlp could not read the reel (exit %s)", result.returncode)
        return None
    try:
        data = json.loads(result.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        caption = data.get("description") or ""
        creator = data.get("channel") or ""
        if not isinstance(caption, str) or not isinstance(creator, str):
            return None
    except (ValueError, IndexError, AttributeError):
        return None
    return {
        "caption": caption.strip()[:MAX_CAPTION],
        "creator": creator.strip() if USERNAME.fullmatch(creator.strip()) else "",
    }
