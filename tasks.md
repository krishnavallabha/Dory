# Dory — Task Plan

Tasks for the single-user, Jarvis-style assistant described in
[the design](docs/superpowers/specs/2026-12-04-dory-assistant-design.md).

## Who does what

Built together by **A** and **B**.
A takes the pipeline and intelligence side; B takes the app and the
connections to other services. Points show effort (1 is about half a day) and are
equal in every stage.

| Stage | A | B |
|---|---|---|
| 1 — Save, sort, shelve | 10 | 10 |
| 2 — Research, alerts, reminders | 10 | 10 |
| 3 — Notices things by itself | 8 | 8 |
| 4 — YouTube | 6 | 6 |
| **Total** | **34** | **34** |

## Working rules

- Finish a stage and see it work before starting the next. Each stage gets its own detailed plan first.
- A task is done only when its "Done when" line is true.
- Tick the box when done.
- One task, one branch, one pull request. The other person reviews it before it is merged.
- Agree shared things first: the database schema (1.2), the capture API (1.3) and the research record (2.3).
- Never: auto-scroll, use Instagram or X passwords, or apply, post or pay for the owner.
- Never invent a date or link. Unknown stays empty.
- Captions and web pages are untrusted input and can never trigger actions.
- Keys live in `.env`. The profile and database are never committed.

---

## Stage 1 — Save, sort, shelve

**Goal:** save a reel or link and find it again on the right shelf.

- [x] **1.1 · Project setup** (B, 2) — Git repo, Python + FastAPI backend, Next.js website, `.env.example`, `.gitignore`.
  *Done when:* backend and website both start on the laptop, and `.env` and the database are ignored by Git.
- [x] **1.2 · Storage** (B, 2) — SQLite with search; schema for items and sources.
  *Done when:* an item can be stored and found by a word in its caption.
- [x] **1.3 · Capture API** (A, 3) — Receives links from the extension with a secret token, removes duplicates by URL, queues the work.
  *Done when:* a wrong token is rejected and the same URL sent twice makes one item.
- [x] **1.4 · Browser extension, save button** (B, 3) — Chrome, Instagram web. Reads link, caption and creator of the reel on screen.
  *Done when:* pressing save on a reel creates an item. It never scrolls or clicks.
- [x] **1.5 · Telegram link capture** (A, 2) — Bot accepts forwarded links, only from the owner's chat ID.
  *Done when:* a link sent from the phone is saved, and a message from any other chat is ignored.
- [x] **1.6 · Model router** (A, 3) — Ordered, editable provider list (Groq first, then a second free API). Moves on after a rate limit or failure; output checked against a schema.
  *Done when:* with the first provider switched off the next one answers, and with all off the item waits and is retried.
- [x] **1.7 · Sorting** (A, 2) — Classify into `job`, `hackathon`, `movie`, `video`, `other`.
  *Done when:* every processed item has exactly one type.
- [x] **1.8 · Website** (B, 3) — Shelves, item page with sources, search.
  *Done when:* a saved item can be browsed on its shelf and found by search.

## Stage 2 — Research, alerts, reminders

**Goal:** a job or hackathon save comes back with checked facts before it is too late.

- [ ] **2.1 · Profile and settings** (B, 2) — Skills, eligibility details, interests, daily research limit, provider order.
  *Done when:* changes made on the website are used by the backend.
- [x] **2.2 · Safe page fetch** (A, 2) — Blocks localhost, private and metadata addresses, including through redirects.
  *Done when:* tests prove each of these is blocked.
- [x] **2.3 · Research** (A, 5) — For jobs and hackathons only: official page, dates, eligibility, pay or prizes, apply link, warning signs. Each date and link keeps its source. Respects the daily limit.
  *Done when:* a real job and a real hackathon give sourced records, and missing facts stay empty.
- [x] **2.4 · Eligibility check** (A, 2) — Compare with the profile.
  *Done when:* missing information shows "unknown", never "you qualify".
- [x] **2.5 · Telegram alerts** (A, 1) — For jobs and hackathons only.
  *Done when:* one alert per item, and no duplicate when the same reel is seen again.
- [ ] **2.6 · Google Calendar** (B, 3) — A date from the official page is added automatically with reminders 3 days and 1 day before. A date only from the reel, or unclear, is asked about first. "Official" means the organiser's own domain or a listing they link to; if unsure, ask.
  *Done when:* both cases work and no event is created twice.
- [ ] **2.7 · Instagram DM capture** (B, 5) — Business or Creator account for Dory, webhook behind a tunnel, only the owner's sender ID. First test what a shared reel actually sends.
  *Done when:* a reel shared from the phone is saved, and the tunnel exposes only the webhook path.

## Stage 3 — Notices things by itself

**Goal:** Dory finds and reports things without being asked, without becoming noisy.

- [ ] **3.1 · Auto-matching** (B, 3) — Extension keyword-matches captions of watched reels and sends only matches. Can be switched off.
  *Done when:* a matching reel is saved, a non-matching one sends nothing, and the off switch works.
- [ ] **3.2 · Keyword settings** (B, 2) — Edit interests and keywords on the website.
  *Done when:* the extension uses the new keywords.
- [x] **3.3 · Daily opportunity scout** (A, 5) — Once a day, checks hackathon sites, career pages and job boards that permit automated access; keeps what matches the profile. No Instagram or X feed reading.
  *Done when:* a run produces matches with no repeats from earlier days.
- [x] **3.4 · Morning briefing** (B, 3) — New finds, coming deadlines; remembers past choices.
  *Done when:* one short briefing arrives on Telegram each morning while the laptop is running.
- [x] **3.5 · Questions in Telegram** (A, 3) — For example "what closes this week?".
  *Done when:* answers come only from stored items and only to the owner.

## Stage 4 — YouTube

**Goal:** mood playlists and no more half-watched videos.

- [ ] **4.1 · Connect YouTube** (B, 2) — YouTube Data API sign-in; tokens kept out of Git.
  *Done when:* Dory can create a playlist and add a video.
- [ ] **4.2 · Mood playlists** (A, 5) — Songs saved from YouTube or named on a reel get a mood tag the owner can change. If the match is unsure, ask.
  *Done when:* a song lands in the right playlist once, and changing its mood moves it.
  *Mood tagging done (A); playlists wait for 4.1.*
- [ ] **4.3 · "To watch" shelf** (B, 4) — Extension records progress for saved videos watched in the laptop browser. Watched-on-phone videos can be marked done in Telegram.
  *Done when:* progress updates, and done videos leave the shelf.
- [ ] **4.4 · Finish-watching reminders** (A, 1) — In the morning briefing.
  *Done when:* unfinished videos are listed and finished ones are not.

## Before it is reachable from outside or open sourced

- [x] **B:** Website has a password (needed before it is ever reachable outside the laptop).
- [x] **A:** README says auto-capture is a grey area under Instagram's rules and how to switch it off.
- [x] **A:** Terms of the free AI providers checked, including use of data for training.
- [ ] **B:** Licence added (MIT suggested).
- [x] **Both:** No keys, profile or database in the Git history. *(A checked all branches on 11 Dec 2026; check again just before going public.)*

## Later

Voice notes, video transcription, X capture, more everyday tasks. Hosting beyond the laptop.
