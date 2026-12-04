# Dory — Task Plan

This file splits the MVP in [prd.md](prd.md) into phases and divides the
work equally between **Krishna** and **Siddharth**.

## How the work is split

Each person owns a track end to end, so neither waits on the other for
long and each can be held accountable for a clear area.

| Track | Owner | Owns |
|---|---|---|
| **Pipeline & Intelligence** | Krishna | Platform adapters, ingestion, job queue, content fetching, LLM extraction, classification, dates, search backend, recommendations engine, evaluation |
| **Platform & Experience** | Siddharth | Repo/infra, database schema, auth, tenant isolation, account linking, frontend (all pages), link validation, observability, calendar, privacy controls, deployment |

**Effort is measured in points** (1 ≈ half a day, 2 ≈ 1 day, 3 ≈ 2 days,
5 ≈ 3–4 days). Every phase is balanced so both people carry the same
number of points.

| Phase | Krishna | Siddharth | Target weeks |
|---|---|---|---|
| 0 — Feasibility spike | 11 | 11 | Week 1 |
| 1 — Foundation | 14 | 14 | Weeks 2–3 |
| 2 — Processing pipeline | 14 | 14 | Weeks 4–5 |
| 3 — Knowledge base | 13 | 13 | Weeks 6–7 |
| 4 — Actions and calendar | 11 | 11 | Week 8 |
| 5 — Basic recommendations | 10 | 10 | Week 9 |
| 6 — Hardening and private beta | 10 | 10 | Weeks 10–11 |
| **Total** | **83** | **83** | ~11 weeks |

### Working agreement

- One task = one branch = one pull request. Branch name: `<phase>-<task-id>-short-name`, e.g. `p1-k1-ingestion-api`.
- **Every PR is reviewed by the other person** before merging into `main`. This also keeps both people familiar with the whole codebase.
- A task is done only when its "Done when" line is true and CI is green.
- Shared contracts (marked 🤝) are agreed by both before either side builds on them. Write them down in `docs/contracts/`.
- Tick the checkbox when a task is merged. Re-balance points at the end of each phase if one side slipped.
- Short sync twice a week: what merged, what's blocked, what contract is changing.

### Shared contracts 🤝

| Contract | Defined by | Consumed by | Needed by |
|---|---|---|---|
| `NormalizedEvent` model (PRD §8.2) | Krishna | Siddharth (linking flow, URL submit) | Phase 1 |
| Database schema / ORM models (PRD §8.1) | Siddharth | Krishna (pipeline writes) | Phase 1 |
| `current_user` dependency + scoped repository helpers | Siddharth | Krishna (all APIs) | Phase 1 |
| LLM extraction output schema (PRD §8.3) | Krishna | Siddharth (item detail UI) | Phase 2 |
| Item list/detail API response shape | Krishna | Siddharth (frontend) | Phase 3 |
| Date review API (`PATCH /api/dates/{id}`) | Krishna | Siddharth (review UI, calendar) | Phase 4 |
| Recommendation API response (items + reason) | Krishna | Siddharth (feeds UI) | Phase 5 |

---

## Phase 0 — Feasibility spike (Week 1)

**Goal:** prove the capture paths work and lock the key decisions before
building. **Exit:** a tested capture path for Instagram and X (URL paste
accepted for X), and decisions Q1, Q2, Q4, Q7, Q8 recorded in
`docs/decisions.md`.

### Krishna — 11 pts

- [ ] **P0-K1 · Instagram webhook spike** (3) — Create the Instagram Professional account and Meta app, run a local webhook receiver behind a tunnel, share real posts and Reels to it, and record the exact payloads.
  *Done when:* `docs/spikes/instagram.md` lists which fields arrive for post, Reel, and carousel shares, with sample payloads (secrets removed).
- [ ] **P0-K2 · Meta permissions and App Review path** (2) — Identify required permissions, Instagram Login vs Facebook Login, tester-role limits for beta, and App Review requirements.
  *Done when:* the path to a 20-user beta and to public launch is written in `docs/spikes/instagram.md`.
- [ ] **P0-K3 · Extraction quality spike** (3) — Run 20 sample posts through two LLM providers with the draft schema (PRD §8.3); compare validity, accuracy, latency.
  *Done when:* a comparison table and a recommended provider (Q4) are in `docs/spikes/llm.md`.
- [ ] **P0-K4 · LLM cost estimate** (1) — Tokens per item × price, plus retry overhead.
  *Done when:* cost per item and monthly cost at 100/1,000 users are in `docs/spikes/llm.md`; feeds Q7.
- [ ] **P0-K5 · Golden dataset, Instagram half** (2) — Collect and hand-label 30 public Instagram posts (category, dates with type, links).
  *Done when:* `eval/golden/instagram.jsonl` has 30 labelled entries covering all 10 categories where possible.

### Siddharth — 11 pts

- [ ] **P0-S1 · X API spike** (3) — Check current access tiers and pricing, DM event delivery, and post lookup by URL/ID.
  *Done when:* `docs/spikes/x.md` recommends DM capture or URL paste (Q2) with the monthly cost at 100/1,000 users.
- [ ] **P0-S2 · Repository scaffold** (3) — Monorepo with `web/` (Next.js + TS), `api/` (FastAPI), `worker/` (Arq), `docker-compose.yml` (Postgres, Redis), linting, formatting, type-checking, and CI on pull requests.
  *Done when:* `docker compose up` starts everything locally and CI runs on a test PR.
- [ ] **P0-S3 · Hosting and auth decision** (2) — Compare 2–3 managed hosting options and 2–3 managed auth providers on cost, Python/Next.js support, and data residency.
  *Done when:* Q8 is recorded in `docs/decisions.md` with a monthly cost estimate.
- [ ] **P0-S4 · Calendar requirements** (1) — Google OAuth scope, verification requirements, and ICS fallback.
  *Done when:* `docs/spikes/calendar.md` exists and gives a recommendation for Q3.
- [ ] **P0-S5 · Golden dataset, X half** (2) — Collect and hand-label 30 public X posts using the same labelling format as P0-K5.
  *Done when:* `eval/golden/x.jsonl` has 30 labelled entries.

### Together

- [ ] Agree the budget (Q7) and record all Phase 0 decisions in `docs/decisions.md`.

---

## Phase 1 — Foundation (Weeks 2–3)

**Goal:** a shared post or pasted URL creates a persisted event under
the right user. **Exit:** end-to-end demo from DM/URL to a row in
`ingestion_events` linked to the correct user, with duplicates ignored.

### Krishna — 14 pts

- [ ] **P1-K1 · Adapter interface + `NormalizedEvent`** 🤝 (3) — `PlatformAdapter` protocol (PRD §9.3), Instagram adapter (`verify_signature`, `normalize`), X URL adapter.
  *Done when:* unit tests turn every sample payload from P0-K1 into the right `NormalizedEvent`.
- [ ] **P1-K2 · Webhook ingestion API** (5) — `GET/POST /webhooks/instagram` (verification handshake, signature check), persist event before acknowledging, idempotency on `(platform, external_event_id)`, match sender to linked user, reply to unlinked senders with linking instructions.
  *Done when:* duplicate deliveries create one row; invalid signatures return 401; acknowledgement p95 < 2 s locally.
- [ ] **P1-K3 · Job queue and status machine** (3) — Arq worker, enqueue on ingestion, status transitions `received → queued → processing → completed | needs_review | failed`, attempt counter.
  *Done when:* a test event moves through statuses and a crashed job can be re-run without duplicates.
- [ ] **P1-K4 · URL submission backend + SSRF-safe fetcher** (3) — `POST /api/items` (validate supported Instagram/X URL, dedupe per user), shared `safe_fetch()` utility (PRD §11.1 rules).
  *Done when:* tests prove localhost, private IPs, metadata IPs, and redirect-to-private are blocked.

### Siddharth — 14 pts

- [ ] **P1-S1 · Database schema and migrations** 🤝 (3) — Alembic migrations and ORM models for all tables in PRD §8.1; seed `categories`.
  *Done when:* `alembic upgrade head` builds the schema from empty, and models are importable by the worker.
- [ ] **P1-S2 · Authentication** (3) — Integrate the chosen auth provider in `web/` (sign up, sign in, sign out, email + Google) and token verification in `api/` exposing `current_user`.
  *Done when:* a signed-in user can call `GET /api/me`; anonymous calls get 401.
- [ ] **P1-S3 · Tenant isolation** 🤝 (3) — User-scoped repository helpers, PostgreSQL RLS policies on user-owned tables, and a reusable cross-user test fixture.
  *Done when:* a test with a second user's token gets 404 on another user's rows; the fixture is documented for Krishna's APIs.
- [ ] **P1-S4 · Account linking flow** (3) — `POST /api/linking-tokens` (CSPRNG code, hashed, 15-minute TTL, single-use, rate-limited), DM code redemption hook called by the Instagram adapter, Settings → Linked accounts page with unlink.
  *Done when:* sending the code by DM links the account; reused or expired codes are rejected.
- [ ] **P1-S5 · Onboarding and URL submit UI** (2) — Onboarding screens (data-use explanation, link account, send test post) and a "Paste a post URL" form calling `POST /api/items`.
  *Done when:* a new user can go from sign-up to a submitted URL without help.

---

## Phase 2 — Processing pipeline (Weeks 4–5)

**Goal:** turn events into valid structured items. **Exit:** ≥ 85% of
golden-set items produce a valid record; inaccessible posts produce
honest partial records.

### Krishna — 14 pts

- [ ] **P2-K1 · Content fetching** (5) — Per-adapter `fetch_content()` using only permitted APIs; set `field_status` (`available` / `unavailable` / `uncertain`) per field; create a partial record when content is inaccessible.
  *Done when:* private/deleted test posts produce partial items that keep the original URL (AC-02.1–02.4).
- [ ] **P2-K2 · LLM structured extraction** 🤝 (5) — Prompt + Pydantic schema (PRD §8.3), max 2 repair retries, post-validation (drop links/dates not in source), write item, tags, dates, links; record `llm_usage`.
  *Done when:* invalid output is repaired or the item becomes `needs_review`; no field is guessed (AC-03.1–03.3).
- [ ] **P2-K3 · Classification and tags** (2) — Map to category slugs, store confidence, normalize and de-duplicate tags per user, cap at 8.
  *Done when:* every completed item has exactly one category.
- [ ] **P2-K4 · Evaluation harness** (2) — `eval/run.py` runs the pipeline on the golden dataset and prints category accuracy, link precision, valid-record rate, and hallucinated-field count.
  *Done when:* the report runs in one command and the result is pasted into the Phase 2 PR.

### Siddharth — 14 pts

- [ ] **P2-S1 · Link extraction and validation** (3) — Resolve redirects through `safe_fetch()`, read page title/metadata, assign link type and `found_in`, mark `official` only with evidence (domain matches named organization), otherwise `unverified`.
  *Done when:* unit tests cover official, unverified, broken, and redirect-chain links (AC-06.1–06.3).
- [ ] **P2-S2 · Retries, backoff, and failure handling** (3) — Exponential backoff (max 3), terminal `failed` state with error code, `POST /api/items/{id}/retry`.
  *Done when:* a forced transient error retries and succeeds; a permanent one fails visibly; retry never duplicates (AC-01.4).
- [ ] **P2-S3 · Observability and cost tracking** (3) — Structured logs (no tokens/PII), job duration and failure-rate metrics, LLM cost per item from `llm_usage`, alert when cost exceeds 2× budget.
  *Done when:* a simple internal view or query shows failures and cost per item for the last 7 days.
- [ ] **P2-S4 · Item detail read API** (2) — `GET /api/items/{id}` returning item, tags, dates, links, and status.
  *Done when:* response matches the agreed contract and passes the cross-user test.
- [ ] **P2-S5 · Processing status UI** (2) — Show `queued / processing / needs_review / failed` on newly submitted items with a retry button.
  *Done when:* a user sees their item progress and can retry a failure.
- [ ] **P2-S6 · Tags and categories API** (1) — `GET/PATCH /api/tags`, `GET /api/categories`.
  *Done when:* endpoints are scoped and tested.

---

## Phase 3 — Knowledge base (Weeks 6–7)

**Goal:** a usable personal library. **Exit:** a user can browse, filter,
search, edit, and delete their items.

### Krishna — 13 pts

- [ ] **P3-K1 · Items list API** 🤝 (3) — `GET /api/items` with filters (platform, category, content type, date range, status), sort (saved date, relevant date), and cursor pagination.
  *Done when:* every filter and sort is covered by a test.
- [ ] **P3-K2 · Keyword search** (3) — `search_vector` (title, summary, extracted text, tags) with a GIN index, kept up to date on write, exposed as `q` on the list API.
  *Done when:* search p95 < 500 ms on 5,000 seeded items (NFR-4).
- [ ] **P3-K3 · Edit API + corrections audit** (3) — `PATCH /api/items/{id}`, `PATCH /api/links/{id}`; every change writes `item_corrections`.
  *Done when:* edits persist and the audit row records old and new values (FR-11).
- [ ] **P3-K4 · Delete and purge** (2) — `DELETE /api/items/{id}` (soft delete) and a scheduled job that hard-deletes after the retention period.
  *Done when:* deleted items disappear from list, search, and recommendations immediately.
- [ ] **P3-K5 · Search bar and results page** (2) — Search input in the header and a results view reusing Siddharth's item card.
  *Done when:* typing a query shows matching items with the active filters.

### Siddharth — 13 pts

- [ ] **P3-S1 · Dashboard** (3) — Recently saved, items needing review/failed, placeholders for deadlines and recommendations.
  *Done when:* dashboard loads in < 1.5 s (NFR-3) with real data.
- [ ] **P3-S2 · All Items page + item card** (3) — List/grid toggle, filter and sort controls, card per PRD §13; category pages as pre-filtered views.
  *Done when:* filters and sort map to the list API and survive page reload (in the URL).
- [ ] **P3-S3 · Item detail page** (3) — Original post link, summary, key points, extracted content, category, tags, dates with evidence, links with verification labels.
  *Done when:* every field from the detail API is displayed; unverified links are visibly distinct.
- [ ] **P3-S4 · Edit and delete UI** (3) — Inline editing of title, summary, category, tags, dates, links; mark date/link incorrect; delete with confirmation.
  *Done when:* every editable field round-trips through the API.
- [ ] **P3-S5 · Empty and failure states** (1) — All states from PRD §13 with clear copy.
  *Done when:* each state is reachable and reviewed by Krishna.

---

## Phase 4 — Actions and calendar (Week 8)

**Goal:** deadlines the user can trust and act on. **Exit:** confirmed
dates reach a calendar; nothing is scheduled without confirmation; date
precision ≥ 95% on the golden set.

### Krishna — 11 pts

- [ ] **P4-K1 · Date extraction** (5) — Date types, ranges, explicit time and time zone, original wording, evidence, confidence; missing year or ambiguous zone → `needs_review`; past dates not marked upcoming.
  *Done when:* unit tests cover ranges, missing year, time zones, and "deadline vs event date".
- [ ] **P4-K2 · Date evaluation** (2) — Extend the eval harness with date precision/recall by type.
  *Done when:* deadline precision ≥ 95% on the golden set, or the gap is documented with a fix plan.
- [ ] **P4-K3 · Date review API** 🤝 (2) — `PATCH /api/dates/{id}` (confirm, edit, mark incorrect) and `GET /api/dates/upcoming`.
  *Done when:* only confirmed, future dates are returned as upcoming.
- [ ] **P4-K4 · ICS export** (2) — `GET /api/dates/{id}/ics`, all-day for date-only, includes title, details, and source URL.
  *Done when:* the file imports correctly into Google Calendar and Apple Calendar.

### Siddharth — 11 pts

- [ ] **P4-S1 · Date review UI** (3) — Show each date with type, original wording, evidence, and confidence; confirm / edit / mark incorrect.
  *Done when:* an ambiguous date cannot be added to a calendar until reviewed (AC-05.3).
- [ ] **P4-S2 · Google Calendar connection** (3) — OAuth with `state` check, least-privilege scope, encrypted refresh token, connect/disconnect in Settings; permission asked only on first use.
  *Done when:* disconnect deletes stored tokens (AC-10.3, AC-10.4).
- [ ] **P4-S3 · Create calendar event** (3) — `POST /api/dates/{id}/calendar-event`: only for confirmed dates, idempotent via `calendar_events` unique key, all-day support, reminder preference.
  *Done when:* double-clicking or retrying creates one event (AC-10.1, AC-10.2).
- [ ] **P4-S4 · Deadline badges and upcoming section** (2) — Badges on cards (confirmed vs unconfirmed) and the dashboard "Upcoming deadlines" section.
  *Done when:* badges and section use `GET /api/dates/upcoming`.

---

## Phase 5 — Basic recommendations (Week 9)

**Goal:** users rediscover useful items from their own library.
**Exit:** release criterion 11 passes; cold-start users see an honest
empty state.

### Krishna — 10 pts

- [ ] **P5-K1 · Interest profile** (2) — Category and tag weights from saves, opens, and feedback, with time decay.
  *Done when:* profile is computed per user and unit-tested.
- [ ] **P5-K2 · Similarity and related items** (3) — TF-IDF / FTS similarity, `GET /api/items/{id}/related` excluding the current, deleted, and dismissed items.
  *Done when:* related items for golden-set examples are judged sensible by both owners.
- [ ] **P5-K3 · Ranking and "For you"** 🤝 (3) — Weighted score (PRD FR-09) with weights in config, plain-language reasons, max 3 impressions without interaction, `GET /api/recommendations`; empty for users with < 10 items.
  *Done when:* AC-09.1–09.3 pass in tests.
- [ ] **P5-K4 · Recommendation event logging** (2) — Write `recommendation_impressions` and interactions; `POST /api/recommendations/{id}/feedback`.
  *Done when:* every shown recommendation is logged with surface, score, and reason.

### Siddharth — 10 pts

- [ ] **P5-S1 · Related items UI** (2) — Section on item detail with the reason text.
  *Done when:* clicking a related item logs a click.
- [ ] **P5-S2 · "For you" feed + cold start** (3) — Dashboard feed and Recommendations page; cold-start empty state with capture guidance; optional interest picker during onboarding.
  *Done when:* a new user sees guidance, not random items (AC-09.2).
- [ ] **P5-S3 · Feedback controls** (3) — Useful / not useful / save for later / dismiss on each recommendation, optimistic UI.
  *Done when:* dismissed items disappear and never return (AC-09.3).
- [ ] **P5-S4 · Metrics views** (2) — Internal page or SQL views for activation, WUKA, retention, recommendation CTR, and cost per item (PRD §15).
  *Done when:* both owners can read the beta metrics without writing SQL.

---

## Phase 6 — Hardening and private beta (Weeks 10–11)

**Goal:** safe to put in front of real users. **Exit:** all PRD §17
release criteria pass and 10–20 target users are onboarded.

### Krishna — 10 pts

- [ ] **P6-K1 · Pipeline security pass** (3) — Webhook signature tests, rate limits on ingestion, SSRF test suite, prompt-injection tests (malicious captions cannot add fake links/dates), audit that no tokens or PII are logged.
  *Done when:* all checks are automated in CI.
- [ ] **P6-K2 · Instagram beta access** (2) — Add beta testers as app roles or complete the required review; update the capture guide.
  *Done when:* every beta user can share a post that reaches Dory.
- [ ] **P6-K3 · Extraction error triage** (3) — Review `item_corrections` and `needs_review` items from beta weekly; fix prompts/rules; re-run the eval harness after each change.
  *Done when:* the top 5 error types are fixed or documented.
- [ ] **P6-K4 · Load and restore test** (2) — Simulate a burst of 500 events; restore a backup into a fresh database.
  *Done when:* no events lost under burst and restore is documented step by step.

### Siddharth — 10 pts

- [ ] **P6-S1 · Privacy controls end to end** (3) — Unlink accounts, disconnect calendar, delete account (purge within 30 days, NFR-9).
  *Done when:* a deleted test account leaves no rows behind after the purge job.
- [ ] **P6-S2 · Privacy and data-use pages** (2) — Privacy policy, data-use explanation, list of external processors, retention policy (Q5).
  *Done when:* pages are linked from onboarding and Settings.
- [ ] **P6-S3 · Production deployment** (3) — Hosting, HTTPS, managed Postgres/Redis, secrets management, daily backups, uptime and error alerts.
  *Done when:* production runs from `main` with one documented deploy command or pipeline.
- [ ] **P6-S4 · Beta onboarding and usability test** (2) — Invite 10–20 users from the chosen segment (Q6), run a "find something you saved last week" usability test, track week-1 retention.
  *Done when:* results are written up in `docs/beta-report.md`.

### Together

- [ ] Walk through every PRD §17 release criterion and tick it with evidence (link to test, PR, or screenshot).
- [ ] Decide what to build after beta based on the metrics, not on the roadmap wish list.
