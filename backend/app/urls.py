import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
REEL_PATH = re.compile(r"/reels?/([A-Za-z0-9_-]+)/?")
TRACKING = {"igsh", "igshid", "si"}


def clean_url(raw):
    """Return one standard form of a link, so the same reel saved twice is one item.

    Raises ValueError for anything that is not an http(s) link.
    """
    parts = urlsplit(raw.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").rstrip(".")  # lowercase; drops user:password@ and a trailing dot
    if scheme not in ("http", "https") or not host:
        raise ValueError("not an http(s) URL")

    if host in INSTAGRAM_HOSTS:
        reel = REEL_PATH.fullmatch(parts.path)
        if reel:
            return f"https://www.instagram.com/reel/{reel[1]}/"

    if ":" in host:  # IPv6 needs its brackets back
        host = f"[{host}]"
    netloc = host if parts.port is None else f"{host}:{parts.port}"  # .port raises ValueError if bad
    query = urlencode(
        [
            (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if not key.lower().startswith("utm_") and key.lower() not in TRACKING
        ]
    )
    return urlunsplit((scheme, netloc, parts.path or "/", query, ""))
