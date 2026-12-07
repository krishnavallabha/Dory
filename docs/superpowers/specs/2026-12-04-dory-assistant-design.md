# Dory personal assistant: design

Date: 4 December 2026. Status: draft, waiting for approval.

This is a single-user assistant, built by A and B. `tasks.md`
follows this design. `prd.md` still describes the earlier multi-user product.

Items marked **(my call)** were proposed by the assistant and not yet confirmed.

## Intent

A Jarvis-style personal assistant (Iron Man is the main inspiration). It notices
or receives things its owner cares about, researches them, organises them, and
speaks up before it is too late. Built for one person, to be open sourced later
if it turns out well. Over time it should take on more everyday tasks.

## Goals

- Capture a reel with a save button in a browser extension.
- Automatically pick up watched reels that match the owner's interests.
- Research jobs and hackathons: official page, dates, eligibility, pay or prizes,
  apply link, warning signs, and whether the owner qualifies.
- Sort movies, videos and other interests into shelves.
- Website for shelves, search and settings. Telegram for alerts and questions.
- Google Calendar reminders.
- Morning briefing and memory of skills, interests and past choices **(my call)**.

## Non-goals for version one

Auto-scrolling, using Instagram or X passwords, applying, posting or paying for
the owner, X auto-capture, voice notes, always-listening desktop voice, video
transcription, other users, general everyday tasks beyond the above.

## Anti-goals

It has failed if it sends so many alerts they get ignored, invents a date or
link, or is a pile of saves nobody retrieves.

## Approaches

| Approach | Trade-off |
|---|---|
| Own code (**chosen**) | Full control, owned by the builder, slower to start |
| n8n for everything | Fast demo, but website and extension still need code |
| Own code plus n8n | Easy to add tasks, but two systems to run |

Building on an existing agent such as OpenClaw was also mentioned as a shortcut;
own code was preferred.

## Parts

**Extension** (Chrome, laptop, Instagram web). Reads link, caption and creator of
the reel on screen. Save button always captures. Auto mode runs a keyword match
on the caption and sends only matches. Sends to the backend with a secret token.
It never scrolls, clicks or collects reels that were not shown.

**Instagram DM capture.** A Business or Creator account for Dory; the owner DMs
it a reel (works from the phone). Needs a web address Meta can reach, so a tunnel
while it runs on the laptop. Only the owner's sender ID is accepted. Test what a
shared reel actually sends before relying on it.

**Daily opportunity scout.** Once a day, checks hackathon sites, company career
pages and job boards that permit automated access, keeps what matches the
owner's profile, and puts it in the morning briefing. No Instagram or X feed
reading.

**YouTube** **(my call on the details)**. Songs (saved from YouTube, or named on
a reel) are given a mood tag the owner can change, and added to a playlist per
mood through the YouTube Data API. If the match is unsure, ask. Videos saved to
finish go on a "to watch" shelf; the extension records progress for those videos
when watched in the laptop browser, and reminds in the briefing. No reliance on
the account's watch history or Watch Later. Watches on the phone are not seen, so
the owner can mark a video done in Telegram.

**Backend** (Python, FastAPI). Deduplicates by URL, queues work, sorts into
`job`, `hackathon`, `movie`, `video`, `other`, researches, stores, schedules
reminders and the briefing.

**Caption fill-in** **(my call)**. A saved reel with no caption is read once by
the worker with `yt-dlp` (no login, no cookies, no download) before it is sorted.
Only `https://www.instagram.com/reel/<id>/` links are ever fetched, it is only
used when the caption is empty, and it can be switched off with
`DORY_ENRICH=off`. If Instagram blocks it, the item is sorted without a caption
after three tries. Apify was considered and rejected: paid, and it sends saved
links to a third party.

**Model router.** Ordered, editable provider list: Groq, then a second free API.
Moves to the next on rate limit or failure. If all fail, the item waits
and is retried. Output is validated against a schema.

**Research** (jobs and hackathons only). Web search plus page fetch. Every date
and link keeps its source. Unknown stays empty.

**Storage** **(my call)**: SQLite with search, and an in-process
scheduler. Simpler for one person than the PRD's PostgreSQL and Redis, and
easier for others to run.

**Website** (Next.js). Shelves, item page with sources, search, settings
(profile, interests, keywords, daily limit, provider order).

**Telegram bot.** Alerts, briefing, forwarded links (works from the phone), and
questions such as "what closes this week?". Answers only the owner's chat ID.

## Rules

- A date found on the official page is added to Calendar automatically, with
  reminders 3 days and 1 day before. A date only from the reel, or unclear, is
  asked about first.
- "Official" means the page is on the organiser's own domain or the listing the
  organiser links to. If unsure, ask **(my call)**.
- Jobs and hackathons alert. Everything else stays quiet until asked.
- Daily limit on automatic research, set in settings.
- Missing eligibility information is reported as "unknown", not "you qualify".

## Constraints and safety

- Auto-capture is a grey area under Instagram's rules. It can be switched off,
  and the README must say so.
- Capture from the extension is laptop only.
- Captions and web pages are untrusted input: they can never trigger actions.
- Page fetches block local and private network addresses. The reel caption
  fill-in is stricter still: one fixed link shape on one host (anything else
  makes no request), output cut to length and shown as plain text.
- Keys live in `.env`; profile and database are never committed.
- The website gets a password before it is ever reachable from outside the
  laptop. A tunnel exposes only the webhook path.
- Free AI tiers change and may use data for training. Check terms.
- **(my call)** Runs on the laptop first. Telegram messages and the briefing only
  arrive while it is running; Google Calendar reminders still fire. Hosting can
  come later.

## Build order

1. Backend, save button, Telegram link capture, sorting, shelves.
2. Job and hackathon research, eligibility, Calendar, alerts, Instagram DM
   capture.
3. Auto-matching, daily opportunity scout, morning briefing, questions in
   Telegram.
4. YouTube mood playlists and finish-watching reminders.
5. Later: voice notes, transcription, X, more tasks.

Each step gets its own plan and must work before the next starts.

## Left to the builder

Second free AI provider, web search service, router library (for example
LiteLLM), database schema, page design, licence (suggest MIT).

## Done means

A saved or matched job reel produces a record with sourced details, a Telegram
alert and, when the date is official, a calendar entry, with no duplicates when
the same reel is seen again.
