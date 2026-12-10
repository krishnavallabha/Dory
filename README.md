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

Questions sent to the Telegram bot (any message without a link, such as "what
closes this week?") go to the AI providers to be turned into a lookup. The answer
itself is built from your saved items on your laptop; the items are not sent.
A mistyped link that is not recognised as a link is sent as a question too.
Questions about dates and deadlines only cover researched items, so scout finds
appear there once you save them.

Free tiers may use
submitted data for training, so check each provider's terms before saving
anything private.

## Team

| Person | Track |
|---|---|
| A | Pipeline & Intelligence — adapters, ingestion, LLM extraction, dates, search, recommendations |
| B | Platform & Experience — infrastructure, auth, data model, frontend, calendar, privacy, deployment |

## Contributing

- Branch per task: `<phase>-<task-id>-short-name` (e.g. `p1-k1-ingestion-api`).
- Open a pull request into `main`; the other person reviews it.
- CI (lint, type-check, tests) must pass before merging.
