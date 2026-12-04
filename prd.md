# Product Requirements Document (PRD)

## Dory — Personal Knowledge & Opportunity Intelligence Platform

| Field | Value |
|---|---|
| Status | MVP specification |
| Version | 1.1 |
| Last updated | 4 December 2026 |
| Product name | Dory |
| Working tagline | TBD (finalize after brand validation) |
| Owners | Krishna (Pipeline & Intelligence), Siddharth (Platform & Experience) |
| Execution plan | [tasks.md](tasks.md) |

### Changelog

| Version | Date | Change |
|---|---|---|
| 1.0 | 3 Dec 2026 | Initial MVP specification |
| 1.1 | 4 Dec 2026 | Fixed formatting; added requirement IDs to acceptance criteria, non-functional requirements, extraction schema, API surface, missing data-model tables, testing strategy, ownership, glossary |

------------------------------------------------------------------------

## 1. Product Summary

Dory is a web platform that turns social-media content a user
deliberately shares into structured, searchable personal knowledge and
actionable information.

Users share individual posts from Instagram or X with Dory's connected
account (or paste the post URL on the website). The system ingests the
content it is legitimately able to access, extracts useful information,
classifies it, identifies deadlines and other actions, finds relevant
links, and saves a structured record to the user's private knowledge
base.

A lightweight recommendation engine uses the user's saved items,
interests, and feedback to surface relevant material **already in their
knowledge base**. Discovering arbitrary new Instagram or X content is
explicitly outside the MVP.

### Product promise

**Save less passively. Understand, retrieve, and act on what matters.**

### Core product loop

```text
Capture → Extract → Structure → Classify → Detect actions → Confirm → Store → Retrieve → Recommend
```

------------------------------------------------------------------------

## 2. Problem Statement

Useful information is scattered across social platforms. People
encounter opportunities, research, tools, products, events, and
educational material while scrolling, but later struggle to:

- Find the original post again.
- Remember why they saved it.
- Extract the important details from long captions, threads, videos, or links.
- Track application, registration, and event deadlines.
- Find the official application, registration, or product page.
- Connect new information to things they saved earlier.

Native "save"/"bookmark" features and generic bookmarking tools preserve
a pointer to the post. Dory goes further: it turns saved content into
structured knowledge and confirmed actions.

------------------------------------------------------------------------

## 3. Goals and Non-Goals

### 3.1 MVP goals

1. Let a user submit an individual Instagram or X post with minimal friction.
2. Reliably preserve the original source URL and available source metadata.
3. Extract and normalize useful information into a consistent schema.
4. Classify saved items into useful categories and tags.
5. Detect dates, deadlines, and potential actions without inventing missing details.
6. Extract and distinguish official links from the original social post.
7. Save processed items to a private, searchable knowledge base.
8. Provide a basic recommendation feed based on the user's existing saved knowledge.
9. Let users correct inaccurate extraction, categories, dates, and links.
10. Keep user data isolated and provide account unlinking and deletion controls.

### 3.2 Non-goals for MVP

- Automatically monitoring every post from followed Instagram or X accounts.
- Crawling or scraping arbitrary social-media content.
- Recommending arbitrary new Instagram or X posts from across those platforms.
- A native iOS or Android application.
- A complex multi-agent architecture.
- A knowledge graph or advanced autonomous research agent.
- Public social profiles, shared libraries, or collaborative workspaces.
- Sponsored recommendations, advertising, or affiliate monetization.
- Automatic submission of applications, purchases, or other consequential actions.
- Guaranteed extraction of private, deleted, restricted, or inaccessible media.
- Replacing a full task manager or calendar application.

------------------------------------------------------------------------

## 4. Target Users and Initial Use Cases

### 4.1 Primary users

People who regularly discover useful information on social platforms and
need to organize, revisit, or act on it. Initial high-value segments:

- **Students and researchers** tracking scholarships, fellowships, papers, and conferences.
- **Early-career professionals** tracking jobs, internships, and learning resources.
- **Builders and founders** collecting tools, product ideas, and technical resources.
- **General learners** saving educational, financial, technology, and creative content.

**Beta focus (recommended default):** students tracking opportunities.
One segment keeps quality evaluation meaningful (see §17, Q6).

### 4.2 Core use cases

| ID | Use case | Example |
|---|---|---|
| UC-1 | Opportunity capture | Save a fellowship post; extract eligibility, deadline, and official application link. |
| UC-2 | Research capture | Save a post about a paper; preserve title, authors (if available), topic, and paper link. |
| UC-3 | Event capture | Save a conference announcement; identify registration deadline and event dates. |
| UC-4 | Product capture | Save a tool post; extract name, description, and official product URL. |
| UC-5 | Knowledge retrieval | Find a saved item later by keyword (semantic query later). |
| UC-6 | Related knowledge | See earlier saved items related to a newly captured item. |
| UC-7 | Action tracking | See upcoming deadlines and confirmed calendar entries. |

------------------------------------------------------------------------

## 5. Product Scope and User Experience

### 5.1 Capture channels

| Channel | Mechanism | Status |
|---|---|---|
| Instagram | User shares a post or Reel to Dory's Instagram Professional account via DM, subject to Meta's supported message payloads and permissions. | Primary; validate in Phase 0 |
| X | User shares a post via DM to Dory's account **or** pastes the post URL, subject to X API access, permissions, and cost. | URL paste is the default until DM is proven |
| Website fallback | User pastes any supported public post URL into the website. | Always available |

**Implementation constraint:** do not assume Instagram and X deliver
identical share payloads. Validate each platform's actual webhook/DM
behavior before committing to the same capture UX. If X DM ingestion is
unavailable or uneconomical, launch X URL paste rather than delaying the
product.

### 5.2 Account linking and onboarding

1. User visits the website.
2. User signs up with email or Google.
3. Website explains what data is collected and how it is used.
4. User starts linking an Instagram and/or X identity.
5. Website shows a one-time linking code; the user sends it to Dory's account by DM (or completes a platform-authorized connection flow).
6. User sends a test post or pastes a URL.
7. System confirms capture and shows the resulting item.

Requirements:

- A user can link more than one supported social identity where platform rules permit.
- A linked external identity maps to exactly one internal user per platform.
- Linking codes are single-use, expire within 15 minutes, are generated with a CSPRNG, and are rate-limited.
- Users can unlink an account at any time.
- Never use an unverified social username or email address to establish ownership.
- Messages from an **unlinked** sender receive a reply explaining how to link; their content is not stored beyond the minimum needed to respond.

### 5.3 Processing experience

After a user submits content:

1. Acknowledge receipt quickly.
2. Persist the incoming event and source metadata.
3. Queue processing asynchronously.
4. Retrieve only content and metadata permitted by the platform through approved means.
5. Extract text, links, entities, dates, and relevant context.
6. Generate a concise summary and structured record.
7. Assign category and tags.
8. Detect potential actions and deadlines.
9. Validate dates and URLs.
10. Save the item, including its original source URL.
11. Show the processed result and any confirmation requests.

If content cannot be accessed, preserve the submitted URL and explain
that the post could not be fully processed. **Never pretend that
inaccessible media was analyzed.**

### 5.4 Website information architecture

| Section | Contents |
|---|---|
| Dashboard | Recently saved · Upcoming deadlines · Recommended from your library · Items needing review or failed |
| All Items | List/grid of saved records · filters and sorting · search |
| Opportunities | Scholarships, fellowships, internships, jobs, grants |
| Research & Learning | Papers, courses, tutorials, lectures, technical resources |
| Events & Deadlines | Events, registration deadlines, application deadlines |
| Products & Tools | Software, products, services, useful websites |
| Recommendations | Related and potentially useful items from the user's library |
| Settings | Linked accounts · Calendar connection · Privacy and data controls · Account deletion |

Category sections may be implemented as pre-filtered views of All Items.
Do not build empty sections solely to match this list.

------------------------------------------------------------------------

## 6. Functional Requirements

Priority: **P0** = required for private beta, **P1** = in MVP if it does
not delay P0, **P2** = post-MVP.

### FR-01: Content ingestion — P0

- Accept a supported Instagram or X share event, or a user-submitted URL through the website.
- Record platform, external sender ID, event ID, source post ID (if available), original URL, received timestamp, and the raw permitted payload.
- Acknowledge quickly; never run AI processing inside the webhook request.
- Process asynchronously.
- Handle duplicate webhook deliveries idempotently.
- Track processing status: `received` → `queued` → `processing` → `completed` | `needs_review` | `failed`.

Acceptance criteria:

- **AC-01.1** A valid incoming event is persisted before processing begins.
- **AC-01.2** Repeated delivery of the same event does not create duplicate records.
- **AC-01.3** Submitting the same post URL twice for the same user returns the existing item instead of creating a duplicate.
- **AC-01.4** A failed job can be retried without creating duplicate content items.

### FR-02: Content extraction — P0

Extract only what is available from the submitted post and permitted sources:

- Post text/caption
- Thread text, where available and authorized
- Author display name and handle, where available
- Media type
- Post URL
- External links
- Video transcript or OCR text, only when legitimately accessible
- Source publication date, if available

Acceptance criteria:

- **AC-02.1** The original URL is retained even if extraction fails.
- **AC-02.2** Each extracted field can be marked `unavailable` or `uncertain`.
- **AC-02.3** The system does not claim to have analyzed media it could not access.
- **AC-02.4** Unsupported, private, or deleted content produces a graceful partial record, not a fabricated summary.

### FR-03: Structured information extraction — P0

Produce a normalized record from the accessible content (schema in §8.2).

Core fields: title, short summary, key points, category, tags, named
entities (organizations, people, products, institutions), content type,
important dates, action items, extracted links, source URL,
confidence/review indicators.

Extraction must be **source-grounded**: for important facts (eligibility,
deadlines, prices, requirements) retain the supporting source text.

Acceptance criteria:

- **AC-03.1** Output conforms to a validated schema.
- **AC-03.2** Invalid model output is rejected or repaired through at most 2 retries, then marked `needs_review`.
- **AC-03.3** Missing values remain `null`; they are not guessed.
- **AC-03.4** The user can edit every generated field.

### FR-04: Classification and tagging — P0

Initial top-level categories:

1. Research & Academia
2. Opportunities
3. Education & Learning
4. Technology
5. Business & Startups
6. Finance
7. Events
8. Products & Tools
9. Creative Inspiration
10. General Knowledge

Requirements:

- Each item receives exactly one primary category and zero or more tags (max 8 auto-generated).
- Categories live in a table, not in code, so they can be extended without a deploy.
- Users can change the category and add/remove tags.
- Store the model's classification confidence internally.
- Normalize tags (lowercase, trimmed, de-duplicated per user) to avoid near-duplicate tags.

### FR-05: Date and action detection — P0

Date types: `application_deadline`, `registration_deadline`,
`event_date`, `program_start`, `interview_date`, `publication_date`,
`other`, `unclear`.

For each candidate date store: date or date range, date type, time (if
explicit), time zone (if explicit), original date wording, source
evidence, confidence, and whether user confirmation is required.

Rules:

- Never infer a deadline from vague wording ("soon", "closing shortly").
- Never silently create a calendar event.
- If the date, year, or time zone is ambiguous, flag it for review.
- Distinguish a deadline from an event date.
- Preserve the source's original date wording.
- Do not assume the user's local time zone is the event's time zone.
- A date that is already in the past at capture time is stored but not surfaced as "upcoming".

Acceptance criteria:

- **AC-05.1** A detected date is displayed with its type and source context.
- **AC-05.2** The user must confirm before a calendar event is created.
- **AC-05.3** Ambiguous or unsupported dates are flagged for review, not scheduled.

### FR-06: Link extraction and validation — P0

Link types: `source_post`, `application`, `registration`, `product`,
`paper`, `organization`, `other`.

Requirements:

- Preserve the original URL.
- Label each link with its type and where it was found (caption, bio, thread, page metadata).
- Resolve redirects and read page metadata where feasible, through the SSRF-safe fetcher (§11).
- Label a link `official` only with sufficient evidence (e.g. domain matches the named organization).
- Mark everything else `unverified`.
- Never fabricate URLs or fill missing links with guesses.

Acceptance criteria:

- **AC-06.1** Every displayed link is clickable and has a type.
- **AC-06.2** The original post remains accessible from the saved record.
- **AC-06.3** Unverified application/product links are visibly distinguished.

### FR-07: Personal knowledge base — P0

- Store each saved item under its owning user.
- Display summary, category, tags, dates, links, and source.
- Support list view, item detail view, filters, and sorting.
- Support editing and deletion.
- Keep original source information alongside AI-generated fields.
- Show processing status and allow retry of recoverable failures.

### FR-08: Search and retrieval — P0 keyword, P1 semantic

MVP:

- Search title, summary, extracted text, and tags (PostgreSQL full-text search).
- Filter by platform, category, content type, date range, and status.
- Sort by saved date and by relevant (deadline/event) date.

Later (P1/P2):

- Natural-language semantic search with embeddings (pgvector).
- Queries such as "research fellowships closing next month" or "the Python tool I saved for data visualization".

All search results are restricted to the authenticated user's records.

### FR-09: Basic recommendation engine — P1

Included in MVP only if it does not delay reliable capture and storage.
Recommends items **from the user's own knowledge base**; it never crawls
Instagram or X.

Candidates:

- Similar previously saved items.
- Items in categories/tags the user saves frequently.
- Saved items relevant to a newly captured item.
- Saved opportunities with upcoming confirmed deadlines.
- Older items the user has not revisited, where relevant.

Initial implementation:

1. Build a lightweight interest profile from saved categories, tags, and interactions.
2. Represent each item using title, summary, extracted text, category, and tags.
3. Use TF-IDF or keyword/category similarity first.
4. Add embeddings only when volume and retrieval quality justify them.
5. Rank with a transparent weighted score.
6. Exclude the current item, deleted items, and dismissed items.
7. Collect feedback: useful, not useful, save for later, dismiss.

```text
score(user, item) = w1·interest_match + w2·content_similarity + w3·recency
                  + w4·deadline_relevance + w5·feedback_signal
```

Weights are configuration, evaluated against feedback; do not assume
initial weights are optimal.

Guardrails:

- Do not show the same recommendation more than 3 times without interaction.
- Do not treat saving frequency as proof of a stable preference.
- Let users dismiss recommendations; dismissed items never return in "For you".
- Explain every recommendation in plain language, e.g. "Because you saved three items about Bayesian machine learning."
- Keep recommendations private to the user.

Acceptance criteria:

- **AC-09.1** A user with at least 10 saved items sees relevant related items.
- **AC-09.2** A user with fewer items sees an honest empty state, not random recommendations.
- **AC-09.3** Dismissed items are not resurfaced.
- **AC-09.4** Quality is measurable through impressions, clicks, saves, dismissals, and explicit feedback.

### FR-10: Calendar integration — P1

- Google Calendar connection through OAuth, with clear scope disclosure (least-privilege: `calendar.events`).
- Create an event only after explicit user confirmation.
- Include the title, date, relevant details, and source/application URL.
- Use all-day events for date-only deadlines.
- Let the user choose a reminder preference.
- Store the external event ID to prevent duplicates.
- ICS download is always available, and is the fallback if OAuth is deferred.

Acceptance criteria:

- **AC-10.1** No event is created without user confirmation.
- **AC-10.2** Retrying a request does not create duplicate events.
- **AC-10.3** The user can disconnect calendar access; stored tokens are deleted.
- **AC-10.4** Calendar permission is requested only when the user first adds an event.

### FR-11: User feedback and correction — P0 editing, P1 recommendation feedback

- Edit title, summary, category, tags, dates, and links.
- Mark an extracted date or link as incorrect.
- Retry processing where appropriate.
- Give recommendation feedback.
- Record each correction (field, old value, new value) in an audit table for evaluating extraction quality.

### FR-12: Privacy and account controls — P0

- Users can unlink connected social accounts.
- Users can disconnect Google Calendar.
- Users can delete individual saved items.
- Users can delete their account; all associated data is purged within 30 days.
- Never sell private user libraries or interest profiles.
- Never expose one user's content to another user.
- Explain what is stored, why, and which external services (LLM provider, hosting) process it.

------------------------------------------------------------------------

## 7. Recommendation Engine: MVP Design

### 7.1 Surfaces

1. **Related items** — on an item's detail page, similar items the user already saved.
2. **For you** — a small ranked dashboard section from the user's own library.
3. **Upcoming relevance** — saved opportunities/events approaching confirmed dates.

### 7.2 Signals

Category overlap · tag overlap · text similarity · saves and clicks ·
explicit feedback · recency · confirmed upcoming deadline relevance.

### 7.3 Cold start

For users with fewer than 10 saved items:

- Show recently saved items and capture guidance.
- Do not manufacture recommendations.
- Optionally let users pick a few broad interests during onboarding (never blocking).

### 7.4 Evaluation

Track impression, click, opened item, saved/bookmarked, dismissal, and
"useful"/"not useful" feedback.

Initial success is not a sophisticated model. It is evidence that users
repeatedly discover something useful in their own library.

------------------------------------------------------------------------

## 8. Data Model and Extraction Schema

### 8.1 Tables (PostgreSQL)

All tables have `id` (UUID primary key) and `created_at`. All
user-owned rows carry `user_id`; queries are scoped by it and protected
by row-level security where practical.

| Table | Key columns | Constraints / notes |
|---|---|---|
| `users` | `email`, `display_name`, `account_status`, `deleted_at` | `email` unique |
| `linked_accounts` | `user_id`, `platform`, `external_user_id`, `external_username`, `linked_at`, `status` | unique `(platform, external_user_id)` |
| `linking_tokens` | `user_id`, `platform`, `token_hash`, `expires_at`, `used_at` | store only the hash; single-use |
| `ingestion_events` | `platform`, `external_event_id`, `external_sender_id`, `user_id` (nullable until matched), `received_at`, `raw_payload`, `processing_status`, `attempts`, `error_code` | unique `(platform, external_event_id)` |
| `content_items` | `user_id`, `ingestion_event_id`, `platform`, `platform_post_id`, `original_url`, `title`, `source_text`, `extracted_text`, `summary`, `key_points` (jsonb), `primary_category_id`, `category_confidence`, `content_type`, `entities` (jsonb), `author_metadata` (jsonb), `field_status` (jsonb), `published_at`, `saved_at`, `processing_status`, `search_vector` (tsvector), `updated_at`, `deleted_at` | unique `(user_id, original_url)` where not deleted; GIN index on `search_vector` |
| `categories` | `slug`, `name`, `sort_order` | seeded with the 10 categories in FR-04 |
| `tags` | `user_id`, `name` | unique `(user_id, name)` |
| `content_item_tags` | `content_item_id`, `tag_id`, `source` (`ai`/`user`) | composite PK |
| `extracted_dates` | `content_item_id`, `date_type`, `start_at`, `end_at`, `is_all_day`, `timezone`, `original_date_text`, `evidence_text`, `confidence`, `needs_review`, `user_confirmed`, `marked_incorrect` | |
| `content_links` | `content_item_id`, `url`, `final_url`, `link_type`, `label`, `found_in`, `verification_status`, `evidence_text`, `marked_incorrect` | |
| `item_corrections` | `user_id`, `content_item_id`, `field`, `old_value`, `new_value` | audit trail for FR-11 |
| `calendar_connections` | `user_id`, `provider`, `encrypted_refresh_token`, `scopes`, `status` | tokens encrypted at rest |
| `calendar_events` | `user_id`, `content_item_id`, `extracted_date_id`, `provider`, `external_event_id`, `status` | unique `(extracted_date_id, provider)` |
| `user_feedback` | `user_id`, `content_item_id`, `feedback_type` | |
| `recommendation_impressions` | `user_id`, `content_item_id`, `surface`, `score`, `reason`, `shown_at`, `interaction_type` | |
| `llm_usage` | `content_item_id`, `provider`, `model`, `input_tokens`, `output_tokens`, `cost_usd`, `latency_ms` | cost tracking |

### 8.2 Normalized ingestion event

Platform adapters convert each platform payload into this shape. The
common pipeline never reads platform-specific fields.

```json
{
  "platform": "instagram",
  "external_event_id": "platform-event-id",
  "external_sender_id": "platform-user-id",
  "source_post_id": "post-id-if-available",
  "original_url": "https://...",
  "shared_content_type": "post",
  "text": null,
  "media_metadata": {},
  "received_at": "2026-12-04T10:00:00Z"
}
```

### 8.3 LLM extraction output

The model must return JSON matching this schema (validated with
Pydantic). `null` means "not present in the source".

```json
{
  "title": "string",
  "summary": "string (≤ 60 words)",
  "key_points": ["string"],
  "content_type": "opportunity | paper | event | product | tutorial | news | other",
  "primary_category": "category slug from §6 FR-04",
  "category_confidence": 0.0,
  "tags": ["string"],
  "entities": [{ "name": "string", "type": "organization | person | product | institution" }],
  "dates": [{
    "date_type": "application_deadline | registration_deadline | event_date | program_start | interview_date | publication_date | other | unclear",
    "start": "YYYY-MM-DD or ISO-8601 datetime or null",
    "end": "same or null",
    "timezone": "IANA zone or null",
    "original_text": "exact wording from source",
    "evidence": "sentence containing the date",
    "confidence": 0.0
  }],
  "links": [{
    "url": "string (must appear in source)",
    "link_type": "application | registration | product | paper | organization | other",
    "evidence": "string"
  }],
  "action_items": ["string"],
  "needs_review_reasons": ["string"]
}
```

Post-validation rules (code, not prompt):

- Any `links[].url` not present in the source text or fetched page is dropped.
- Any date whose `original_text` is not found in the source is dropped.
- Any date with a missing year or time zone ambiguity sets `needs_review`.

------------------------------------------------------------------------

## 9. Technical Architecture

### 9.1 Stack

| Layer | Technology | Rationale |
|---|---|---|
| Web frontend | Next.js + React + TypeScript | Dashboard and authenticated web experience |
| Backend API | Python + FastAPI + Pydantic | Typed APIs; straightforward AI/data processing |
| Database | PostgreSQL (+ Alembic migrations) | Core relational data, full-text search, row-level security |
| Vector search | pgvector (later) | Semantic retrieval when justified |
| Background jobs | Redis + Arq | Async extraction, retries, scheduled jobs |
| AI extraction | LLM API with structured output | Summarization, classification, entity/date/link extraction |
| Similarity baseline | PostgreSQL FTS / TF-IDF | Low-cost baseline |
| Authentication | Managed auth provider (chosen in Phase 0) | Reduce custom auth risk |
| Calendar | Google Calendar API + ICS export | User-authorized events |
| Hosting | Managed app + managed Postgres/Redis | Minimal operations |
| Object storage | Only if permitted media must be retained | Avoid storage and copyright risk |

No Kubernetes, microservices, multi-agent framework, or custom model
training for the MVP.

### 9.2 High-level architecture

```text
Instagram Messaging API ─┐
X integration / URL form ┴─> Platform adapters ─> Ingestion API ─> Event persistence
                                                                        │
                                                                        v
                                                               Async job queue
                                                                        │
                                                                        v
                                                             Content extraction
                                                                        │
                                                                        v
                                                          Structured AI processing
                                                                        │
                                         ┌──────────────────────────────┼──────────────────────┐
                                         v                              v                      v
                                  Classification             Date/action detection     Link extraction
                                         └──────────────────────────────┼──────────────────────┘
                                                                        v
                                                             Validation and review
                                                                        │
                                                                        v
                                                               PostgreSQL store
                                                                        │
                                         ┌──────────────────────────────┼──────────────────────┐
                                         v                              v                      v
                                   Web dashboard                     Search             Recommendations
                                         │
                                         v
                              User-confirmed actions ─> Google Calendar API / ICS
```

### 9.3 Platform adapter design

Instagram and X are separate adapters implementing one interface:

```python
class PlatformAdapter(Protocol):
    platform: str
    def verify_signature(self, headers: dict, body: bytes) -> bool: ...
    def normalize(self, payload: dict) -> list[NormalizedEvent]: ...
    async def fetch_content(self, event: NormalizedEvent) -> FetchedContent: ...
    async def reply(self, external_sender_id: str, text: str) -> None: ...
```

### 9.4 API surface (MVP)

All `/api/*` routes require authentication except webhooks, which require
a valid platform signature.

| Method | Path | Purpose | FR |
|---|---|---|---|
| GET/POST | `/webhooks/instagram` | Verification handshake / incoming events | FR-01 |
| POST | `/webhooks/x` | Incoming X events (if DM path is enabled) | FR-01 |
| POST | `/api/items` | Submit a post URL | FR-01 |
| GET | `/api/items` | List with filters, sort, pagination, `q` search | FR-07, FR-08 |
| GET | `/api/items/{id}` | Item detail with dates, links, tags | FR-07 |
| PATCH | `/api/items/{id}` | Edit fields (writes `item_corrections`) | FR-11 |
| DELETE | `/api/items/{id}` | Delete item | FR-12 |
| POST | `/api/items/{id}/retry` | Retry failed processing | FR-07 |
| PATCH | `/api/dates/{id}` | Confirm, edit, or mark a date incorrect | FR-05 |
| PATCH | `/api/links/{id}` | Edit or mark a link incorrect | FR-06 |
| GET | `/api/dates/upcoming` | Upcoming confirmed deadlines/events | FR-05 |
| GET | `/api/dates/{id}/ics` | ICS download | FR-10 |
| POST | `/api/dates/{id}/calendar-event` | Create Google Calendar event (idempotent) | FR-10 |
| GET/POST/DELETE | `/api/calendar/connection` | Connect / status / disconnect Google Calendar | FR-10 |
| POST | `/api/linking-tokens` | Create a one-time linking code | §5.2 |
| GET/DELETE | `/api/linked-accounts[/{id}]` | List / unlink | FR-12 |
| GET | `/api/items/{id}/related` | Related items | FR-09 |
| GET | `/api/recommendations` | "For you" feed | FR-09 |
| POST | `/api/recommendations/{id}/feedback` | Useful / not useful / dismiss / save | FR-09 |
| GET/PATCH | `/api/tags`, `/api/categories` | Manage tags; list categories | FR-04 |
| DELETE | `/api/account` | Delete account and data | FR-12 |

------------------------------------------------------------------------

## 10. API and Platform Feasibility Constraints

These are product risks; validate them in the Phase 0 spike before
treating the timeline as committed.

### Instagram

- Use Meta's supported Instagram messaging/business APIs and documented shared-post payloads.
- An eligible Instagram Professional account and correct app permissions are required.
- Public launch may require App Review and advanced access; during beta, testers are added as app roles.
- Validate the current Instagram Login vs. Facebook Login path for messaging permissions.
- A shared URL or attachment does not guarantee access to the full caption, media, transcript, or content behind the post.
- Private, deleted, or restricted content may only be stored as a link with a partial record.
- Do not scrape Instagram pages or bypass access controls.
- Do not promise automatic monitoring of arbitrary accounts.
- Respect the messaging window: do not use Instagram DMs for long-delayed reminders; use the website, email, or calendar.

### X

- Validate current API access tiers, endpoint permissions, DM event behavior, and pricing before committing to DM capture.
- Test whether a shared post arrives as a usable event and whether the post can be resolved through permitted endpoints.
- Keep URL paste as the fallback.
- Do not assume account monitoring is affordable or permitted.
- Put API usage behind the adapter with a monthly usage budget, so pricing changes do not require redesign.

### Calendar

- Requires user authorization and appropriate OAuth scopes; use the least-privilege scope.
- Sensitive scopes may require Google verification before public launch; ICS export ships first if this delays the MVP.

### Cost principle

Some Meta API paths have no direct usage fee; that does **not** make
the product free to operate. Hosting, database, LLM inference,
monitoring, email, and paid platform APIs all cost money. Set a per-user
and per-item cost budget before public launch (§17, Q7).

------------------------------------------------------------------------

## 11. Security, Privacy, and Reliability

### 11.1 Security

- HTTPS for all production traffic.
- Encrypt secrets and OAuth tokens at rest.
- Never log access tokens, passwords, or unnecessary personal data.
- Validate webhook signatures (Meta `X-Hub-Signature-256`, X CRC/signature).
- Verify OAuth `state` and redirect URIs.
- Rate-limit linking, ingestion, and authentication endpoints.
- Enforce authorization on every user-owned resource; automated cross-user access tests in CI.
- Short-lived, single-use, hashed account-linking tokens.
- **SSRF protection** for every server-side fetch of a user-submitted URL: allow only `http`/`https`, resolve DNS and block private, loopback, link-local and cloud metadata ranges, re-check on every redirect (max 5), cap response size and time.
- Treat fetched page and post text as untrusted input to the LLM (prompt-injection aware: the model output is validated, never executed).
- Validate file types and size limits if uploads are added later.

### 11.2 Reliability

- Persist incoming events before acknowledging them.
- Idempotency keys and deduplication on events, items, and calendar events.
- Retry transient failures with bounded exponential backoff (max 3 attempts).
- Move permanently failed jobs to `failed` with an error code visible to the user.
- Track job duration, failure rate, API usage, and LLM cost.
- Daily database backups; restore tested before beta.
- Show a user-visible status when an item is partially processed or failed.

### 11.3 Privacy principles

- Private by default.
- Collect only what is necessary.
- Retain source URLs and only the content needed for the service.
- Respect platform terms, user permissions, and content rights.
- Do not train models on private user content without explicit, informed opt-in and a lawful basis; choose an LLM provider whose API terms exclude training on submitted data.
- Publish a clear deletion and retention policy.

------------------------------------------------------------------------

## 12. Non-Functional Requirements

Targets for the private beta; revisit after real usage.

| ID | Requirement | Target |
|---|---|---|
| NFR-1 | Webhook acknowledgement latency | p95 < 2 s |
| NFR-2 | Time from submission to completed item | p95 < 60 s |
| NFR-3 | Page load (dashboard, list) | p95 < 1.5 s on broadband |
| NFR-4 | Keyword search response | p95 < 500 ms for ≤ 5,000 items per user |
| NFR-5 | Availability | Best effort; no event lost (persist-first) |
| NFR-6 | LLM cost per processed item | Budget set in Phase 0; alert at 2× budget |
| NFR-7 | Accessibility | WCAG 2.1 AA for core flows (keyboard navigation, contrast, labels) |
| NFR-8 | Browser support | Latest two versions of Chrome, Safari, Firefox, Edge; responsive down to 375 px |
| NFR-9 | Data deletion | Account data purged within 30 days of request |

------------------------------------------------------------------------

## 13. UX Requirements

### Saved item card

- Title
- Primary category
- Short summary
- Platform/source indicator
- Saved date
- Deadline badge (confirmed, or clearly marked unconfirmed)
- One or two tags
- Processing/review status

### Saved item detail page

- Original post link
- Summary and key points
- Extracted content
- Category and tags
- Important dates with evidence and confidence
- Links with verification labels
- Related saved items
- Edit and delete controls
- Calendar / ICS action, where applicable

### Empty and failure states

| State | Behavior |
|---|---|
| No saved items | Explain how to capture the first item (DM or paste URL). |
| No recommendations | Explain that more saved content is needed. |
| Inaccessible post | Show the source link and explain the extraction limitation. |
| Ambiguous deadline | Request review; do not schedule. |
| Failed job | Show the reason and a retry button; retry never duplicates. |

------------------------------------------------------------------------

## 14. Testing and Quality Strategy

- **Golden dataset:** at least 60 real, public posts (30 Instagram, 30 X) across all categories, hand-labelled with expected category, dates (type + value), and links. Stored in `eval/golden/`.
- **Extraction evaluation:** a script runs the pipeline over the golden set and reports category accuracy, date precision/recall, link precision, and hallucinated-field count. Run before every prompt or model change.
- **Date precision bar:** ≥ 95% precision on `application_deadline` and `registration_deadline` before beta; recall is secondary.
- **Unit tests:** adapters (payload → normalized event), schema validation, date parsing, SSRF guard, ranking function.
- **Integration tests:** webhook → persisted event → job → item, with the LLM mocked; idempotency (duplicate delivery) tests.
- **Authorization tests:** every `/api/*` route tested with a second user's token must return 404.
- **End-to-end tests:** sign up → submit URL → see item → edit → delete (Playwright).
- **CI:** lint, type-check, unit and integration tests on every pull request; each PR is reviewed by the other owner.

------------------------------------------------------------------------

## 15. Metrics and Validation

### North-star metric

**Weekly Useful Knowledge Actions (WUKA):** distinct saved items per
active user that are later retrieved, acted on, or explicitly marked
useful. Preferable to raw saves, which do not prove value.

### MVP metrics

| Group | Metrics |
|---|---|
| Activation | % of signups who link an account or submit a URL · % who save a first item · time from signup to first processed item |
| Capture quality | Ingestion success rate by platform · processing completion rate · % of records with usable title, summary, category, and source link · date extraction precision · link extraction accuracy · user correction rate per field |
| Engagement | Weekly active users · items saved per active user · search usage · % of saved items reopened · recommendation CTR and usefulness · calendar confirmations |
| Retention | Week 1/4/8 retention · % of users who retrieve an older item · % active on multiple days per week |
| Cost | AI cost per processed item · infrastructure cost per active user · platform API cost per active user · cost of failed/retried processing |

### Initial validation targets (hypotheses, not promises)

- ≥ 90% of supported test submissions ingested successfully.
- ≥ 85% of test items receive a valid structured record.
- Critical date extraction evaluated on the golden dataset; precision over recall.
- Zero calendar events created without explicit confirmation.
- ≥ 30% of activated beta users return in week four.
- Users retrieve a previously saved item successfully in a short usability test.

Do not inflate these numbers by counting failed or meaningless
interactions as success.

------------------------------------------------------------------------

## 16. MVP Release Plan

Detailed tasks, owners, and estimates are in [tasks.md](tasks.md).

| Phase | Name | Scope | Exit condition |
|---|---|---|---|
| 0 | Feasibility spike | Instagram webhook payloads, Meta permissions/App Review path, X DM vs URL feasibility and cost, extraction quality on sample posts, hosting/LLM/auth decisions, repo scaffold, golden dataset | A tested capture path exists for Instagram and X (URL paste accepted for X) |
| 1 | Foundation | Auth, data model, tenant isolation, ingestion API, adapters, job queue, account linking, URL submission | A shared post or pasted URL creates a persisted event under the right user |
| 2 | Processing pipeline | Content fetch, structured LLM output, validation, summary, category/tags, links, statuses, retries, cost tracking | ≥ 85% of golden-set items produce a valid record |
| 3 | Knowledge base | Dashboard, list, detail, filters, keyword search, editing, deletion, retry | A user can find, edit, and delete their items |
| 4 | Actions and calendar | Date extraction, evidence display, confirmation flow, ICS export, Google Calendar | Confirmed dates reach a calendar; none without confirmation |
| 5 | Basic recommendations | Interest profile, similarity, related items, "For you", feedback, metrics | Release criterion 11 passes |
| 6 | Hardening and private beta | Security review, privacy controls, production deploy, beta with target users | §17 release criteria all pass |

------------------------------------------------------------------------

## 17. Release Criteria

The MVP is ready for private beta when:

1. A user can create an account and submit a supported Instagram item.
2. A user can submit an X URL through a verified supported path.
3. Each item is stored under the correct user.
4. Duplicate events do not create duplicate saved items.
5. The system produces a valid structured record or a clear partial-processing explanation.
6. Original source URLs are retained.
7. Categories, tags, dates, and links can be corrected.
8. Ambiguous dates are not silently scheduled.
9. Calendar events require explicit user confirmation.
10. Users can browse and search their own saved items.
11. Related-item recommendations work for users with sufficient saved content.
12. Cross-user data access tests pass.
13. Users can unlink accounts and delete saved data.
14. Platform permissions and applicable terms have been reviewed.
15. Backups exist and a restore has been tested.

------------------------------------------------------------------------

## 18. Key Risks and Mitigations

| Risk | Impact | Mitigation | Owner |
|---|---|---|---|
| Instagram API or review limitations | Capture cannot launch for all users | Validate permissions early; small beta with tester roles; URL-paste fallback | Krishna |
| X API cost or DM limitations | X capture expensive or unreliable | Start with URL paste; meter usage; enforce budget | Siddharth |
| Shared post exposes only a URL or limited metadata | Weak summaries | Partial records; never claim inaccessible media was processed | Krishna |
| Incorrect deadline extraction | Users miss opportunities or get wrong reminders | Evidence, precision-first evaluation, confirmation required | Krishna |
| Incorrect "official" link | User visits a wrong or malicious site | Verification labels; never fabricate links | Siddharth |
| Users do not share posts consistently | Weak retention | Fast capture; measure repeat capture before expanding | Both |
| Users save but never retrieve | Another bookmark graveyard | Measure retrieval and useful actions, not saves | Both |
| Irrelevant recommendations | Loss of trust | Library-only recommendations, explanations, feedback | Krishna |
| LLM and API cost growth | Unsustainable unit economics | Cost per item tracked; usage limits; alerts | Siddharth |
| Cross-user data leakage | Severe privacy breach | Tenant isolation, RLS, authorization tests in CI | Siddharth |
| Prompt injection via post text | Corrupted records, bad links | Output validated against source; links/dates must appear in source | Krishna |
| Scope expansion | Delayed launch | Monitoring, discovery, mobile, advanced AI stay out of MVP | Both |

------------------------------------------------------------------------

## 19. Decisions and Open Questions

These need validation; they do not block the first prototype unless noted.

| # | Question | Decide by | Owner |
|---|---|---|---|
| Q1 | Instagram capture mode: confirm manual sharing of individual posts. | End of Phase 0 | Krishna |
| Q2 | X capture mode: native DM vs URL paste, after testing access and pricing. | End of Phase 0 | Siddharth |
| Q3 | Calendar scope: Google Calendar OAuth in beta, or ICS only. | Start of Phase 4 | Siddharth |
| Q4 | AI provider: structured-output reliability, latency, privacy terms, cost. | End of Phase 0 | Krishna |
| Q5 | Content retention: which source text/media metadata is kept and for how long. | End of Phase 1 | Siddharth |
| Q6 | Initial audience: one primary beta segment. | Start of Phase 6 | Both |
| Q7 | Budget: maximum monthly spend and maximum cost per item. | End of Phase 0 | Both |
| Q8 | Auth provider and hosting provider. | End of Phase 0 | Siddharth |

### Recommended defaults

- Manual, user-initiated sharing only.
- Instagram messaging integration, subject to Meta's supported API path and review.
- X URL paste until native DM feasibility is proven.
- Calendar events only after user confirmation; ICS export is an acceptable first release.
- One primary category plus flexible tags.
- Keyword search first; semantic search later.
- Recommendations from the user's own library only.
- No automatic account monitoring, platform crawling, or sponsored recommendations.

------------------------------------------------------------------------

## 20. Future Roadmap (Not MVP Commitments)

Prioritized only after evidence of repeated usage:

- Semantic search and conversational retrieval.
- Richer personalized interest profiles.
- Recommendations from additional sources with legitimate APIs or partnerships.
- Email/newsletter and browser-extension capture.
- WhatsApp or other capture channels, subject to platform feasibility.
- User-defined collections and workflows.
- Cross-item entity linking and knowledge graph.
- Digest emails for upcoming deadlines and newly saved material.
- Collaborative collections and shared workspaces.
- Mobile application.
- Clearly labelled affiliate or sponsored recommendations, only if they do not compromise trust.

------------------------------------------------------------------------

## 21. Glossary

| Term | Meaning |
|---|---|
| Item | One saved post and its structured record (`content_items`). |
| Ingestion event | A raw incoming share/webhook or URL submission before processing. |
| Adapter | Platform-specific code that converts payloads into the normalized event. |
| Partial record | An item saved with the source URL but incomplete extraction because content was inaccessible. |
| Evidence | The exact source text supporting an extracted fact. |
| Golden dataset | Hand-labelled posts used to measure extraction quality. |
| WUKA | Weekly Useful Knowledge Actions, the north-star metric. |
| RLS | PostgreSQL row-level security. |
| SSRF | Server-side request forgery; tricking the server into fetching internal addresses. |

------------------------------------------------------------------------

## 22. Product Principle

Dory should not become an AI wrapper that summarizes everything a user
shares. Its value is the reliable conversion of scattered discoveries
into information a person can find, understand, connect, and act on
later.

**The first proof of value is not that the system can summarize a post.
It is that a user can recover something important they would otherwise
have lost — and take the right action at the right time.**
