# Dory

**Save less passively. Understand, retrieve, and act on what matters.**

Dory turns the Instagram and X posts you deliberately share into a
private, searchable knowledge base. Share a post to Dory (or paste its
URL) and it extracts a summary, category, tags, deadlines, and official
links, keeps the original source, and helps you find and act on it later.

> **Status:** planning / pre-MVP. No application code yet.

## What it does

1. **Capture** — share a post or Reel to Dory's Instagram account, or paste an Instagram/X URL on the website.
2. **Extract** — pulls the text and links it is allowed to access; never pretends to have seen content it could not reach.
3. **Structure** — title, summary, key points, category, tags, entities.
4. **Detect actions** — deadlines and event dates, with the source wording as evidence. Nothing is scheduled without your confirmation.
5. **Retrieve** — browse, filter, and search your own library.
6. **Recommend** — related items from your own library, with a plain-language reason.

## Documents

| File | Purpose |
|---|---|
| [prd.md](prd.md) | Product requirements: scope, functional requirements, data model, architecture, risks |
| [tasks.md](tasks.md) | Phased task plan split between A and B |

## Planned stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend API | Python, FastAPI, Pydantic |
| Database | PostgreSQL (full-text search; pgvector later) |
| Jobs | Redis + Arq |
| AI | LLM API with structured output |
| Calendar | Google Calendar API, ICS export |

## Planned repository layout

```text
web/        Next.js frontend
api/        FastAPI backend (routes, adapters, models, migrations)
worker/     Background jobs (extraction pipeline)
eval/       Golden dataset and extraction evaluation
docs/       Spikes, decisions, contracts
```

## Getting started (once Phase 0 scaffold lands)

```bash
git clone https://github.com/krishnavallabha/Dory.git
cd Dory
cp .env.example .env      # fill in local values
docker compose up
```

## Google Calendar (optional)

Dory can add the deadline, start and end dates it researched for jobs and hackathons to your Google Calendar. Dates taken from the organiser's own page are added automatically, with reminders 3 days and 1 day before. Other dates are asked about in Telegram first; reply `/calendar <item number>` to add them.

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project and enable the **Google Calendar API**.
2. Create an OAuth client of type **Desktop app**. Put its values in `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.
3. From `backend/`, run `python scripts/google_login.py`. Sign in on Google's own page in the browser that opens; it asks only for permission to create calendar entries.
4. Paste the printed token into `.env` as `GOOGLE_REFRESH_TOKEN`.

With the three `GOOGLE_*` values empty, nothing is added. If Google starts refusing (token revoked, API not enabled), the worker logs it and tries again once an hour until you fix it. Each entry holds the item's title and links, so see the provider table below.

## Privacy

Dory runs on your own laptop, but to sort a saved item it sends the item's
caption and creator name to the AI providers set in `.env` (Groq first, then
Google Gemini). Nothing else leaves the machine for sorting.

When a saved Instagram reel has no caption (the extension cannot read it for
reels you scroll to), the worker reads it once with `yt-dlp`: a plain request
from your laptop to `instagram.com`, with no login and no cookies, and nothing
is downloaded. It only ever fetches `https://www.instagram.com/reel/<id>/` links,
and waits a few seconds between requests. Instagram may block it, and this is a
grey area under their rules, like the extension. Turn it off with
`DORY_ENRICH=off` in `.env`.

For saved jobs and hackathons, research sends the first line of the caption and
the creator name to Tavily as a web search, fetches the pages it finds (never
local or private addresses), and sends the start of those pages to the AI
providers. Leave `TAVILY_API_KEY` empty to search nothing; only links in the
caption are then read. The number of items researched per day is set on the
Settings page.

Once a day the opportunity scout looks for hackathons and jobs that match your
skills and interests. It reads Remotive and the public job boards of the
companies in `SCOUT_BOARDS` (Greenhouse, Lever and Ashby), and sends up to three
of your interests to Tavily as searches, which is also how it finds hackathons.
Devpost is not read, because its terms forbid scripts. It sends nothing else
about you. Finds are saved as "scout" items and are not researched or sent to
the AI until you save the same link yourself. With `SCOUT_PLACES` set, finds
that are online, remote or worldwide are still kept. The day is marked as done
before the scout starts, so a day when the laptop is offline at that moment is
skipped, not retried.

Each morning (after the hour in `BRIEFING_HOUR`, default 8, once the worker is running) one short Telegram message lists deadlines closing within a week and new scout finds. A deadline is mentioned when it comes into the week and once more at two days or less; a find is mentioned once. Nothing is sent on a day with nothing new. It is built on your laptop from saved items and sends nothing to the AI providers.

Saved videos that are music get a mood: chill, happy, energetic, focus, sad or
romantic. The caption, creator and link go to the AI providers, as for sorting.
When the AI is unsure, the bot asks once; reply `/mood <item number> <mood>`, which
also changes any song's mood later (or `PUT /api/items/{id}/mood`). YouTube links
saved without a caption are not tagged yet: their titles come with the YouTube
connection (task 4.1), which will also put songs into mood playlists.

Questions sent to the Telegram bot (any message without a link, such as "what
closes this week?") go to the AI providers to be turned into a lookup. The answer
itself is built from your saved items on your laptop; the items are not sent.
A mistyped link that is not recognised as a link is sent as a question too.
Questions about dates and deadlines only cover researched items, so scout finds
appear there once you save them.

### What the providers do with your data

Checked on 10 December 2026. Terms change, so read them again before relying on this.

| Provider | Used for | Trains on your data? | Kept for |
|---|---|---|---|
| [Groq](https://console.groq.com/docs/your-data) | sorting, research, eligibility, questions | Its data page does not say it trains on inputs; it says nothing about training at all | Not kept by default; logs up to 30 days for troubleshooting or abuse checks. Turn on Zero Data Retention in Groq's Data Controls to stop even that. |
| [Google Gemini, free tier](https://aistudio.google.com/docs/terms) | the same, as the second provider | **Yes.** Unpaid use may be used to improve Google's products, and human reviewers may read it | No period stated |
| Google Gemini, paid tier | — | No | A limited period, for abuse checks only |
| [Tavily](https://tavily.com/privacy) | web search for research and the scout | It "may use certain portions of your query data to improve" its responses | No set period |
| [Google Calendar](https://policies.google.com/privacy) | calendar entries for researched dates | Not used for training by this app; Google handles it under its own privacy policy | Until you delete the entry. Each entry holds the item's title and its links (the organiser's page and your saved post). |

So: with the free Gemini tier, assume anything Dory sends to Gemini (captions,
creator names, the start of web pages, your questions, and the skills and
eligibility details used for the eligibility check) can be read by Google. Leave
`LLM_2_API_KEY` empty, or use a paid Gemini key, if that matters for what you save.

### Instagram's rules

Instagram's terms do not allow collecting content by automated means. Dory stays
on the careful side, but parts of it are a grey area:

- The extension only reads the reel you are looking at when you press Save. It
  never scrolls, clicks or opens reels by itself. This is the safest way to use Dory.
- Caption fill-in reads a saved reel's public page once with `yt-dlp` (see above).
  Turn it off with `DORY_ENRICH=off`.
- Auto mode (planned, task 3.1) would read captions of reels you watch and send
  matches by itself. That is closer to automated collection. It will be off by
  default; leave it off, or remove the extension, to avoid it.

Instagram may limit or block an account it thinks is automated. Use Dory with
your own account at your own risk.

## Team

| Person | Track |
|---|---|
| A | Pipeline & Intelligence — adapters, ingestion, LLM extraction, dates, search, recommendations |
| B | Platform & Experience — infrastructure, auth, data model, frontend, calendar, privacy, deployment |

## Contributing

- Branch per task: `<phase>-<task-id>-short-name` (e.g. `p1-k1-ingestion-api`).
- Open a pull request into `main`; the other person reviews it.
- CI (lint, type-check, tests) must pass before merging.
