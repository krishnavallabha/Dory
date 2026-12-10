"""Daily opportunity scout: finds hackathons and jobs that match the owner's profile.

Only sources that offer public APIs or search are used: Devpost, the Greenhouse,
Lever and Ashby job boards of companies listed in SCOUT_BOARDS, Remotive, and
Tavily web search. No Instagram or X feeds. Finds are saved already sorted, as
source "scout", and wait for the morning briefing: they are not researched or
alerted unless the owner saves the same link.
"""

import json
import logging
import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote

from app import config, db, research, settings
from app.fetch import safe_get
from app.urls import clean_url

log = logging.getLogger(__name__)

DEVPOST = "https://devpost.com/api/hackathons?status[]=open&page={page}"
DEVPOST_PAGES = 3  # 9 hackathons a page
BOARDS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
    "lever": "https://api.lever.co/v0/postings/{slug}?mode=json&limit=200",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{slug}",
}
SLUG = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
# Remotive asks for only a few calls a day: one, matched here.
REMOTIVE = "https://remotive.com/api/remote-jobs?limit=200"
SEARCH_INTERESTS = 3  # two Tavily searches each a day
API_BYTES = 30_000_000  # big job boards answer with every description (OpenAI: 15 MB)
MAX_FINDS = 30  # new finds saved per day
PER_SOURCE = 8  # so one big source cannot crowd out the others

# Dory's owner is a student: job titles for experienced staff or for non-technical
# roles are skipped, even when they name an interest ("Account Executive, AI Sales").
# shortcut: a fixed word list; move it to the Settings page if the owner's level changes.
NOT_FOR_STUDENTS = re.compile(
    r"\b(senior|sr|staff|principal|lead|leader|director|head|manager|vp|vice president|chief|"
    r"architect|ii|iii|iv|experienced|sales|account executive|account manager|business development|"
    r"recruit\w*|counsel|attorney|paralegal|marketing|content reviewer)\b",
    re.IGNORECASE,
)
ANYWHERE = ("online", "worldwide", "anywhere", "global")


@dataclass
class Find:
    url: str
    type: str  # "job" or "hackathon"
    title: str
    organiser: str
    about: str  # themes, team, location: matched against the profile together with the title
    where: str = ""  # location as the source gives it; empty when unknown


def _json(url, get):
    page = get(url, max_bytes=API_BYTES)
    if page.status != 200:
        raise ValueError(f"status {page.status}")
    return json.loads(page.text)


def devpost(get):
    finds = []
    for page in range(1, DEVPOST_PAGES + 1):
        for h in _json(DEVPOST.format(page=page), get)["hackathons"]:
            if h.get("invite_only"):
                continue
            themes = " ".join(t["name"] for t in h.get("themes", []))
            where = (h.get("displayed_location") or {}).get("location", "")
            prize = re.sub(r"<[^>]+>", "", h.get("prize_amount") or "")
            about = f"{themes} | {where} | {h.get('submission_period_dates', '')} | prizes {prize}"
            finds.append(Find(h["url"], "hackathon", h["title"], h.get("organization_name") or "", about, where))
    return finds


def board(kind, slug, get):
    data = _json(BOARDS[kind].format(slug=quote(slug)), get)
    finds = []
    if kind == "greenhouse":
        for j in data["jobs"]:
            where = (j.get("location") or {}).get("name", "")
            finds.append(Find(j["absolute_url"], "job", j["title"], j.get("company_name") or slug, where, where))
    elif kind == "lever":
        for j in data:
            c = j.get("categories") or {}
            about = f"{c.get('team', '')} | {c.get('commitment', '')} | {c.get('location', '')}"
            finds.append(Find(j["hostedUrl"], "job", j["text"], slug, about, c.get("location", "")))
    else:
        for j in data["jobs"]:
            if j.get("isListed") is False:
                continue
            about = f"{j.get('department', '')} | {j.get('employmentType', '')} | {j.get('location', '')}"
            finds.append(Find(j["jobUrl"], "job", j["title"], slug, about, str(j.get("location") or "")))
    return finds


def remotive(get):
    return [
        Find(j["url"], "job", j["title"], j.get("company_name", ""),
             f"{j.get('category', '')} | {' '.join(j.get('tags') or [])} | remote: {j.get('candidate_required_location', '')}",
             j.get("candidate_required_location") or "")
        for j in _json(REMOTIVE, get)["jobs"]
    ]


def web(interests, find, today):
    finds = []
    for interest in interests[:SEARCH_INTERESTS]:
        for type, words in (("hackathon", "hackathon registration open"), ("job", "internship or job opening apply")):
            for r in find(f"{interest} {words}"):
                title = (r.get("title") or "").strip()
                about = (r.get("content") or "")[:300]
                years = [int(y) for y in re.findall(r"\b20\d\d\b", f"{title} {about}")]
                if years and max(years) < today.year:
                    continue  # an old article about a past edition
                finds.append(Find(r["url"], type, title, "", about))
    return finds


def boards_setting():
    """SCOUT_BOARDS, e.g. "greenhouse:stripe, lever:palantir, ashby:openai"."""
    pairs = []
    for entry in config.get("SCOUT_BOARDS").split(","):
        kind, _, slug = entry.strip().partition(":")
        if kind in BOARDS and SLUG.match(slug):
            pairs.append((kind, slug))
        elif entry.strip():
            log.warning("SCOUT_BOARDS entry not understood: %s", entry.strip())
    return pairs


def places_setting():
    """SCOUT_PLACES, e.g. "India, Bengaluru". Empty: any place."""
    return [p.strip().casefold() for p in config.get("SCOUT_PLACES").split(",") if p.strip()]


def fits(find, places):
    """False for jobs meant for experienced staff or non-technical roles, and for finds in other places."""
    if find.type == "job" and NOT_FOR_STUDENTS.search(find.title):
        return False
    where = find.where.casefold()
    return not (places and where and not any(p in where for p in (*places, *ANYWHERE)))


def matches(find, terms):
    text = f"{find.title} | {find.about}".casefold()
    return any(re.search(rf"(?<!\w){re.escape(term.casefold())}(?!\w)", text) for term in terms)


def _recent(query):
    return research.tavily(query, time_range="month")


def run(conn, get=safe_get, find=_recent, today=None):
    """Check every source once and save the new finds that match the profile. Returns how many."""
    profile = settings.load(conn)
    terms = profile["skills"] + profile["interests"]
    if not terms:
        log.info("scout skipped: add skills or interests on the Settings page")
        return 0
    today = today or date.today()
    places = places_setting()
    # Company boards first: the owner picked them.
    sources = [(f"{kind}:{slug}", lambda kind=kind, slug=slug: board(kind, slug, get)) for kind, slug in boards_setting()]
    sources += [("devpost", lambda: devpost(get)), ("remotive", lambda: remotive(get)),
                ("web search", lambda: web(profile["interests"] or profile["skills"], find, today))]
    saved = 0
    for name, gather in sources:
        try:
            finds = gather()
        except Exception as error:  # one source down or changed must not stop the others
            log.warning("scout source %s failed: %s", name, type(error).__name__)
            continue
        from_source = 0
        for f in finds:
            if saved >= MAX_FINDS:
                return saved
            if from_source >= PER_SOURCE:
                break
            if not (fits(f, places) and matches(f, terms)):
                continue
            try:
                url = clean_url(f.url)
            except ValueError:
                continue
            caption = f"{f.title}\n{f.about}"[:5000]
            if db.save_find(conn, url, f.type, caption, f.organiser[:200]):
                saved += 1
                from_source += 1
    return saved


def run_daily(conn, today=None, **sources):
    """Run the scout once a day. Returns how many finds were saved (0 if it already ran today)."""
    today = (today or date.today()).isoformat()
    if db.scout_ran_on(conn) == today:
        return 0
    # Marked first, so a source that keeps failing is not retried every worker pass.
    db.set_scout_ran_on(conn, today)
    saved = run(conn, today=date.fromisoformat(today), **sources)
    log.info("scout saved %s new finds", saved)
    return saved
