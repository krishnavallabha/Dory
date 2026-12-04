# Product Requirements Document (PRD)

## Dory — Personal Knowledge & Opportunity Intelligence Platform

**Status:** MVP specification\
**Version:** 1.0\
**Date:** 3 December 2026\
**Product name:** Dory
**Working tagline:** TBD (to be finalized after brand validation)

------------------------------------------------------------------------

## 1. Product Summary

Build a web-based platform that turns social-media content a user
deliberately shares into structured, searchable personal knowledge and
actionable information.

Users share individual posts from Instagram or X with the platform's
connected account. The system ingests the content it is legitimately
able to access, extracts useful information, classifies it, identifies
deadlines and other actions, finds relevant links, and saves a
structured record to the user's private knowledge base.

A lightweight recommendation engine uses the user's saved items,
interests, and feedback to surface relevant material already in their
knowledge base. Discovering arbitrary new Instagram or X content is
explicitly outside the MVP.

### Product promise

**Save less passively. Understand, retrieve, and act on what matters.**

### Core product loop

Capture → Extract → Structure → Classify → Detect actions → Confirm →
Store → Retrieve → Recommend

------------------------------------------------------------------------

## 2. Problem Statement

Useful information is scattered across social platforms. People
encounter opportunities, research, tools, products, events, and
educational material while scrolling, but later struggle to:

-   Find the original post again.
-   Remember why they saved it.
-   Extract the important details from long captions, threads, videos,
    or links.
-   Track application, registration, and event deadlines.
-   Find the official application, registration, or product page.
-   Connect new information to things they saved earlier.

Existing bookmarking tools can preserve links, but the product should go
further by turning saved content into structured knowledge and actions.

------------------------------------------------------------------------

## 3. Goals and Non-Goals

### 3.1 MVP goals

1.  Let a user submit an individual Instagram or X post with minimal
    friction.
2.  Reliably preserve the original source URL and available source
    metadata.
3.  Extract and normalize useful information into a consistent schema.
4.  Classify saved items into useful categories and tags.
5.  Detect dates, deadlines, and potential actions without inventing
    missing details.
6.  Extract and distinguish official links from the original social
    post.
7.  Save processed items to a private, searchable knowledge base.
8.  Provide a basic recommendation feed based on the user's existing
    saved knowledge.
9.  Let users correct inaccurate extraction, categories, dates, and
    links.
10. Keep user data isolated and provide account unlinking and deletion
    controls.

### 3.2 Non-goals for MVP

-   Automatically monitoring every post from followed Instagram or X
    accounts.
-   Crawling or scraping arbitrary social-media content.
-   Recommending arbitrary new Instagram or X posts from across those
    platforms.
-   A native iOS or Android application.
-   A complex multi-agent architecture.
-   A knowledge graph or advanced autonomous research agent.
-   Public social profiles, shared libraries, or collaborative
    workspaces.
-   Sponsored recommendations, advertising, or affiliate monetization.
-   Automatic submission of applications, purchases, or other
    consequential actions.
-   Guaranteed extraction of private, deleted, restricted, or
    inaccessible media.
-   Replacing a full task manager or calendar application.

------------------------------------------------------------------------

## 4. Target Users and Initial Use Cases

### Primary users

People who regularly discover useful information on social platforms and
need to organize, revisit, or act on it.

Initial high-value segments:

-   Students and researchers tracking scholarships, fellowships, papers,
    and conferences.
-   Early-career professionals tracking jobs, internships, and learning
    resources.
-   Builders and founders collecting tools, product ideas, and technical
    resources.
-   People who save educational, financial, technology, and creative
    content.

### Core use cases

1.  **Opportunity capture:** Save a fellowship post and extract
    eligibility, deadline, and official application link.
2.  **Research capture:** Save a post discussing a paper and preserve
    its title, authors if available, topic, and paper link.
3.  **Event capture:** Save a conference announcement and identify
    registration and event dates.
4.  **Product capture:** Save a product/tool post and extract its name,
    description, and official product URL.
5.  **Knowledge retrieval:** Search later for a previously saved item
    using a natural-language query or keyword.
6.  **Related knowledge:** See earlier saved items related to a newly
    captured item.
7.  **Action tracking:** See upcoming deadlines and confirmed calendar
    entries.

------------------------------------------------------------------------

## 5. Product Scope and User Experience

### 5.1 Capture channels

The MVP supports: - Instagram: user shares an individual post or Reel
with the platform's Instagram Professional account through Instagram
messaging, subject to Meta's supported message payloads and
permissions. - X: user submits an individual post URL or shares a post
through a supported integration path, subject to X API access,
permissions, and cost validation. - Website fallback: user can paste a
public post URL into the website if a platform messaging flow is
unavailable.

**Important implementation constraint:** Do not assume Instagram and X
deliver identical share payloads. Validate each platform's actual
webhook/DM behavior before committing to the same capture UX. If X DM
ingestion is unavailable or uneconomical, launch X URL paste as the
fallback rather than delaying the entire product.

### 5.2 Account linking and onboarding

1.  User visits the website.
2.  User signs up using email or Google authentication.
3.  Website explains what data is collected and how it is used.
4.  User links the relevant Instagram and/or X identity using a secure
    linking flow.
5.  User receives a one-time linking token or equivalent
    platform-authorized connection process.
6.  User sends a test post or pastes a URL.
7.  System confirms successful capture and shows the resulting item.

Requirements: - A user can link more than one supported social identity
where platform rules permit. - A linked external identity must map to
exactly one internal user account per platform. - Linking tokens must be
single-use, short-lived, unpredictable, and rate-limited. - Users can
unlink an account. - Do not rely on an unverified social username or
email address to establish ownership.

### 5.3 Processing experience

After a user submits content:

1.  Acknowledge receipt quickly.
2.  Persist the incoming event and source metadata.
3.  Queue processing asynchronously.
4.  Retrieve only content and metadata permitted by the platform and
    accessible through approved means.
5.  Extract text, links, entities, dates, and relevant context.
6.  Generate a concise summary and structured record.
7.  Assign category and tags.
8.  Detect potential actions and deadlines.
9.  Validate dates and URLs.
10. Save the item, including its original source URL.
11. Show the user the processed result and any confirmation requests.

If content cannot be accessed, preserve the submitted URL and explain
that the post could not be fully processed. Never pretend that
inaccessible media was analyzed.

### 5.4 Website information architecture

Initial navigation:

-   **Dashboard**
    -   Recently saved
    -   Upcoming deadlines
    -   Recommended from your library
    -   Processing failures or items needing review
-   **All Items**
    -   List/grid of saved records
    -   Filters and sorting
-   **Opportunities**
    -   Scholarships, fellowships, internships, jobs, grants
-   **Research & Learning**
    -   Papers, courses, tutorials, lectures, technical resources
-   **Events & Deadlines**
    -   Events, registration deadlines, application deadlines
-   **Products & Tools**
    -   Software, products, services, useful websites
-   **Recommendations**
    -   Related and potentially useful items from the user's library
-   **Settings**
    -   Linked accounts
    -   Calendar connection
    -   Privacy and data controls
    -   Account deletion

The navigation may be simplified during implementation. Avoid building
empty sections solely to match this list.

------------------------------------------------------------------------

## 6. Functional Requirements

### FR-01: Content ingestion

**Priority:** P0

-   Accept a supported Instagram or X share event, or a user-submitted
    URL through the website.
-   Record platform, external sender ID, event ID, source post ID if
    available, original URL, received timestamp, and raw permitted
    payload.
-   Return an acknowledgement quickly; do not run lengthy AI processing
    inside the webhook request.
-   Process asynchronously.
-   Handle duplicate webhook deliveries idempotently.
-   Record processing status: `received`, `queued`, `processing`,
    `completed`, `needs_review`, or `failed`.

**Acceptance criteria** - A valid incoming event is persisted before
processing begins. - Repeated delivery of the same event does not create
duplicate records. - A failed processing job can be retried without
creating duplicate content items.

### FR-02: Content extraction

**Priority:** P0

Extract only what is available from the submitted post and permitted
sources.

Potential fields: - Post text/caption - Thread text, where available and
authorized - Author/account display name and handle, where available -
Media type - Post URL - External links - Video transcript or OCR text
only when legitimately accessible - Source publication date, if
available

**Acceptance criteria** - The original URL is retained even if
extraction fails. - Each extracted field can be marked as unavailable or
uncertain. - The system does not claim to have analyzed media it could
not access. - Unsupported/private/deleted content produces a graceful
partial record rather than a fabricated summary.

### FR-03: Structured information extraction

**Priority:** P0

Produce a normalized record from the accessible content.

Core fields: - Title - Short summary - Key points - Category - Tags -
Named entities (organizations, people, products, institutions) - Content
type - Important dates - Action items - Extracted links - Source URL -
Confidence/review indicators

The extraction system must be source-grounded. For important facts such
as eligibility, deadlines, prices, and requirements, retain supporting
source text or evidence where possible.

**Acceptance criteria** - Output conforms to a validated schema. -
Invalid model output is rejected or repaired through a bounded retry. -
Missing values remain null/unknown; they are not guessed. - The user can
edit the generated fields.

### FR-04: Classification and tagging

**Priority:** P0

Initial top-level categories:

1.  Research & Academia
2.  Opportunities
3.  Education & Learning
4.  Technology
5.  Business & Startups
6.  Finance
7.  Events
8.  Products & Tools
9.  Creative Inspiration
10. General Knowledge

Requirements: - Each item receives one primary category and zero or more
tags. - Categories should be extensible, not hardcoded into a rigid
system. - Users can change the category and add/remove tags. - Store the
model's classification confidence internally. - Avoid creating a new
category for every small topic variation.

### FR-05: Date and action detection

**Priority:** P0

Identify date types separately:

-   Application deadline
-   Registration deadline
-   Event date
-   Course/program start date
-   Interview date
-   Publication date
-   Other date
-   Unclear date

For each candidate date, store: - Date or date range - Date type - Time,
if explicitly available - Time zone, if explicitly available - Source
evidence - Confidence - Whether user confirmation is required

Rules: - Never infer a deadline from vague wording. - Never silently
create a calendar event. - If date, year, or time zone is ambiguous, ask
the user to review it. - Distinguish a deadline from an event date. -
Preserve the source's original date wording. - Do not assume the user's
local time zone is the event's time zone.

**Acceptance criteria** - A detected date is displayed with its type and
source context. - User must confirm before calendar creation. -
Ambiguous or unsupported dates are flagged for review rather than
scheduled.

### FR-06: Link extraction and validation

**Priority:** P0

Extract and label: - Original social post URL - Official application
URL - Registration URL - Product/service URL - Paper/document URL -
Organization URL - Other relevant external links

Requirements: - Preserve the original URL. - Label link type and
extraction source. - Where feasible, resolve redirects and inspect page
metadata. - Do not label a link "official" unless there is sufficient
evidence. - Mark unverified links as unverified. - Do not fabricate URLs
or fill missing links using guesses.

**Acceptance criteria** - Every displayed link is clickable and
associated with a type. - The original post remains accessible from the
saved record. - Unverified application/product links are visibly
distinguished.

### FR-07: Personal knowledge base

**Priority:** P0

-   Store each saved item under its owning user.
-   Display summary, category, tags, dates, links, and source.
-   Support list view, item detail view, filters, and sorting.
-   Support editing and deletion.
-   Keep original source information alongside AI-generated fields.
-   Provide processing status and a way to retry recoverable failures.

### FR-08: Search and retrieval

**Priority:** P0 for keyword search; P1 for semantic search

MVP: - Search title, summary, extracted text, and tags. - Filter by
platform, category, content type, date, and status. - Sort by saved date
and relevant date.

Later: - Natural-language semantic search using embeddings. - Queries
such as "research fellowships closing next month" or "the Python tool I
saved for data visualization."

All search results must be restricted to the authenticated user's
records.

### FR-09: Basic recommendation engine

**Priority:** P1, included in MVP if it does not delay reliable capture
and storage

The first version recommends items **from the user's own knowledge
base**. It does not crawl Instagram or X to find arbitrary new posts.

Recommendation candidates: - Similar previously saved items. - Items in
categories/tags the user frequently saves. - Saved items that may be
relevant to a newly captured item. - Saved opportunities with upcoming
deadlines. - Older items the user has not revisited, where relevant.

Initial implementation: 1. Build a lightweight user interest profile
from saved categories, tags, and interactions. 2. Represent each item
using title, summary, extracted text, category, and tags. 3. Use TF-IDF
or simple keyword/category similarity initially. 4. Add embeddings when
volume and retrieval quality justify them. 5. Rank candidates using a
transparent weighted score. 6. Exclude the current item, deleted items,
and items already dismissed. 7. Collect simple feedback: useful, not
useful, save for later, dismiss.

Example ranking function:

`score(user, item) = w1 * interest_match + w2 * content_similarity + w3 * recency + w4 * deadline_relevance + w5 * feedback_signal`

Weights should be configurable and evaluated against user feedback; do
not assume arbitrary weights are optimal.

Guardrails: - Do not recommend the same item repeatedly. - Do not treat
frequency of saving as proof of a stable personal preference. - Allow
users to dismiss recommendations. - Explain the reason for a
recommendation in plain language, e.g. "Because you saved three items
about Bayesian machine learning." - Keep recommendations private to the
user.

**Acceptance criteria** - A user with enough saved content sees relevant
related items. - A new user with too little data sees an honest empty
state, not random recommendations. - Dismissed items are not repeatedly
surfaced. - Recommendation quality can be measured through clicks,
saves, dismissals, and explicit feedback.

### FR-10: Calendar integration

**Priority:** P1

-   Offer Google Calendar connection through OAuth, with clear scope
    disclosure.
-   Create an event only after explicit user confirmation.
-   Include the opportunity/event title, date, relevant details, and
    source/application URL.
-   Support all-day events for date-only deadlines.
-   Allow the user to choose a reminder preference.
-   Store the external calendar event ID to prevent duplicate creation.
-   Provide an alternative calendar export or downloadable ICS if full
    OAuth integration is deferred.

**Acceptance criteria** - No event is created without user
confirmation. - Retrying a request does not create duplicate events. -
User can disconnect calendar access. - Calendar permissions are
requested only when needed.

### FR-11: User feedback and correction

**Priority:** P0 for basic editing; P1 for recommendation feedback

-   Edit title, summary, category, tags, dates, and links.
-   Mark an extracted date or link as incorrect.
-   Retry processing where appropriate.
-   Provide recommendation feedback.
-   Preserve an audit trail of user corrections where useful for
    evaluation.

### FR-12: Privacy and account controls

**Priority:** P0

-   Users can unlink connected social accounts.
-   Users can disconnect Google Calendar.
-   Users can delete individual saved items.
-   Users can request deletion of their account and associated data.
-   Do not sell private user libraries or personal interest profiles.
-   Do not expose one user's saved content to another user.
-   Explain what is stored, why it is stored, and which external
    services process it.

------------------------------------------------------------------------

## 7. Recommendation Engine: MVP Design

### 7.1 Recommendation surfaces

1.  **Related items:** On an item's detail page, show similar items
    already saved by the user.
2.  **For you:** Dashboard section containing a small ranked set from
    the user's own library.
3.  **Upcoming relevance:** Surface saved opportunities or events
    approaching their confirmed dates.

### 7.2 Signals

-   Category overlap
-   Tag overlap
-   Text similarity
-   User saves and clicks
-   User feedback
-   Recency
-   Confirmed upcoming deadline relevance

### 7.3 Cold-start behavior

For users with very few saved items: - Show recently saved items and
useful dashboard guidance. - Do not manufacture recommendations. -
Optionally let users select a few broad interests during onboarding, but
do not make this a blocking requirement.

### 7.4 Evaluation

Track: - Recommendation impression - Recommendation click - Opened
item - Saved/bookmarked item - Dismissal - "Useful" / "Not useful"
feedback

Initial success is not a sophisticated model. It is evidence that users
repeatedly discover something useful in their own library.

------------------------------------------------------------------------

## 8. Data Model (Initial)

A relational database such as PostgreSQL is recommended.

### `users`

-   `id`
-   `email`
-   `display_name`
-   `created_at`
-   `account_status`

### `linked_accounts`

-   `id`
-   `user_id`
-   `platform`
-   `external_user_id`
-   `external_username`
-   `linked_at`
-   `status`

Unique constraint: `(platform, external_user_id)`.

### `ingestion_events`

-   `id`
-   `platform`
-   `external_event_id`
-   `external_sender_id`
-   `user_id`
-   `received_at`
-   `raw_payload`
-   `processing_status`
-   `error_code`

Unique constraint on platform event identity where available.

### `content_items`

-   `id`
-   `user_id`
-   `platform`
-   `platform_post_id`
-   `original_url`
-   `title`
-   `source_text`
-   `extracted_text`
-   `summary`
-   `key_points`
-   `primary_category`
-   `content_type`
-   `author_metadata`
-   `published_at`
-   `saved_at`
-   `processing_status`
-   `created_at`
-   `updated_at`

### `content_tags`

-   `id`
-   `user_id`
-   `name`

### `content_item_tags`

-   `content_item_id`
-   `tag_id`

### `extracted_dates`

-   `id`
-   `content_item_id`
-   `date_type`
-   `start_at`
-   `end_at`
-   `timezone`
-   `original_date_text`
-   `evidence_text`
-   `confidence`
-   `user_confirmed`

### `content_links`

-   `id`
-   `content_item_id`
-   `url`
-   `link_type`
-   `label`
-   `verification_status`
-   `evidence_text`

### `calendar_events`

-   `id`
-   `user_id`
-   `content_item_id`
-   `provider`
-   `external_event_id`
-   `date_record_id`
-   `created_at`
-   `status`

### `user_feedback`

-   `id`
-   `user_id`
-   `content_item_id`
-   `feedback_type`
-   `created_at`

### `recommendation_impressions`

-   `id`
-   `user_id`
-   `content_item_id`
-   `score`
-   `reason`
-   `shown_at`
-   `interaction_type`

All user-owned records must be scoped by `user_id`. Enforce tenant
isolation in application queries and, where practical, PostgreSQL
row-level security.

------------------------------------------------------------------------

## 9. Technical Architecture

### 9.1 Proposed stack

  -----------------------------------------------------------------------
  Layer                   Proposed technology     Rationale
  ----------------------- ----------------------- -----------------------
  Web frontend            Next.js + React +       Dashboard and
                          TypeScript              authenticated web
                                                  experience

  Backend API             Python + FastAPI        Typed APIs and
                                                  straightforward AI/data
                                                  processing

  Database                PostgreSQL              Core relational data
                                                  and user isolation

  Vector search           pgvector, later         Semantic retrieval when
                                                  justified

  Background jobs         Redis + worker (RQ,     Asynchronous extraction
                          Celery, or Arq)         and retries

  AI extraction           LLM API with structured Summarization,
                          output                  classification,
                                                  entity/date/link
                                                  extraction

  Initial similarity      PostgreSQL full-text    Low-cost baseline
                          search / TF-IDF         

  Authentication          Managed auth or secure  Reduce custom auth risk
                          OAuth/email flow        

  Calendar                Google Calendar API     User-authorized
                                                  calendar events

  Hosting                 Managed                 Minimize infrastructure
                          application/database    operations
                          hosting                 

  Object storage          Only if permitted       Avoid unnecessary
                          media/assets need       storage and copyright
                          retention               risk
  -----------------------------------------------------------------------

Do not introduce Kubernetes, microservices, a multi-agent framework, or
a custom model-training pipeline for the MVP.

### 9.2 High-level architecture

``` text
Instagram Messaging API ─┐
                         ├─> Platform adapters
X integration / URL form ┘
                                  |
                                  v
                         Ingestion API
                                  |
                                  v
                       Event persistence layer
                                  |
                                  v
                         Async job queue
                                  |
                                  v
                       Content extraction
                                  |
                                  v
                     Structured AI processing
                                  |
                  ┌───────────────┼────────────────┐
                  v               v                v
             Classification   Date/action      Link extraction
                  |             detection            |
                  └───────────────┼────────────────┘
                                  |
                                  v
                       Validation and review
                                  |
                                  v
                         PostgreSQL store
                                  |
                  ┌───────────────┼────────────────┐
                  v               v                v
              Web dashboard    Search         Recommendations
                                  |
                                  v
                         User-confirmed actions
                                  |
                                  v
                         Google Calendar API
```

### 9.3 Platform adapter design

Implement Instagram and X as separate adapters that normalize incoming
events into a common internal format.

Example normalized event:

``` json
{
  "platform": "instagram",
  "external_event_id": "platform-event-id",
  "external_sender_id": "platform-user-id",
  "source_post_id": "post-id-if-available",
  "original_url": "https://...",
  "shared_content_type": "post",
  "text": null,
  "media_metadata": {},
  "received_at": "ISO-8601 timestamp"
}
```

The common pipeline should not depend on platform-specific webhook
fields.

------------------------------------------------------------------------

## 10. API and Platform Feasibility Constraints

These are product risks and must be validated in a technical spike
before the MVP timeline is treated as committed.

### Instagram

-   Use Meta's supported Instagram messaging/business APIs and
    documented shared-post payloads.
-   An eligible Instagram Professional account and correct app
    permissions are required.
-   Public launch may require App Review and the appropriate access
    level.
-   Validate the current Instagram Login or Facebook Login path for the
    required messaging permissions.
-   A shared URL or attachment does not guarantee access to the full
    caption, media, transcript, or content behind the post.
-   Private, deleted, restricted, or otherwise inaccessible content may
    only be stored as a link with a partial record.
-   Do not scrape Instagram pages or bypass platform access controls.
-   Do not promise automatic monitoring of arbitrary Instagram accounts.
-   Do not use Instagram DMs as the mechanism for long-delayed
    reminders; use the website, email, or authorized calendar
    notifications.

### X

-   Validate current X API access tiers, endpoint permissions, DM event
    behavior, and consumption-based pricing before committing to native
    DM capture.
-   Test whether a user-shared post arrives as a usable event and
    whether the post ID/URL can be resolved through the permitted
    endpoints.
-   Keep the website URL-paste path available as a fallback.
-   Do not assume account monitoring is affordable or permitted for the
    MVP.
-   Put API usage behind an adapter and usage budget so pricing changes
    do not require redesigning the product.

### Calendar

-   Google Calendar access requires user authorization and appropriate
    OAuth scopes.
-   Use the least-privilege scopes possible.
-   If OAuth review or integration effort delays the MVP, support ICS
    export first.

### Cost principle

The platform API itself may have no direct usage fee in some Meta API
paths, but that does **not** make the product free to operate. Hosting,
database, LLM inference, monitoring, email, and any paid platform API
usage can create costs. Establish a per-user and per-item cost budget
before public launch.

------------------------------------------------------------------------

## 11. Security, Privacy, and Reliability

### Security requirements

-   HTTPS for all production traffic.
-   Encrypt secrets and tokens at rest.
-   Never log access tokens, passwords, or unnecessary personal data.
-   Validate webhook signatures where the platform supports them.
-   Verify OAuth state and redirect URIs.
-   Rate-limit linking, ingestion, and authentication endpoints.
-   Apply strict authorization checks to every user-owned resource.
-   Use short-lived, single-use account-linking tokens.
-   Protect against SSRF when fetching user-submitted URLs: block
    private IP ranges, localhost, metadata endpoints, unsafe redirects,
    and unsupported schemes.
-   Validate file types and size limits if uploads are added later.

### Reliability requirements

-   Persist incoming events before acknowledging them.
-   Use idempotency keys and deduplication.
-   Retry transient failures with bounded exponential backoff.
-   Send permanently failed jobs to a dead-letter/review state.
-   Track job duration, failure rate, API usage, and LLM cost.
-   Maintain backups and test restoration.
-   Provide a user-visible status when an item is partially processed or
    failed.

### Privacy principles

-   Private by default.
-   Collect only what is necessary.
-   Retain source URLs and only the content needed for the service.
-   Respect platform terms, user permissions, and content rights.
-   Do not train models on private user content unless there is an
    explicit, informed opt-in and a lawful basis.
-   Provide a clear deletion and retention policy.

------------------------------------------------------------------------

## 12. UX Requirements

### Saved item card

Each card should show: - Title - Primary category - Short summary -
Platform/source indicator - Saved date - Relevant deadline badge, if
confirmed or clearly marked as unconfirmed - One or two useful tags -
Processing/review status

### Saved item detail page

Show: - Original post link - Summary and key points - Extracted
content - Category and tags - Important dates with evidence and
confidence - Official/relevant links with verification labels - Related
saved items - Edit and delete controls - Calendar action, where
applicable

### Empty and failure states

-   No saved items: explain how to capture the first item.
-   No recommendations: explain that more saved content is needed.
-   Inaccessible post: show the source link and explain the extraction
    limitation.
-   Ambiguous deadline: request review; do not schedule.
-   Failed job: show retry option and avoid duplicate records.

------------------------------------------------------------------------

## 13. Metrics and Validation

### North-star metric

**Weekly Useful Knowledge Actions (WUKA):** number of distinct saved
items per active user that are later retrieved, acted on, or explicitly
marked useful.

This is preferable to raw saves because saving alone does not prove the
product creates value.

### MVP metrics

Activation: - Percentage of signups who link an account or submit a
URL. - Percentage who successfully save their first item. - Time from
signup to first successfully processed item.

Capture quality: - Successful ingestion rate by platform. - Processing
completion rate. - Percentage of records with usable title, summary,
category, and source link. - Date extraction precision on a manually
reviewed test set. - Link extraction accuracy.

Engagement: - Weekly active users. - Items saved per active user. -
Search usage. - Percentage of saved items reopened. - Recommendation
click-through and usefulness feedback. - Calendar confirmations and
successful event creation.

Retention: - Week 1, week 4, and week 8 retention. - Percentage of users
who return to retrieve an older item. - Percentage of users who use the
product on multiple days per week.

Cost: - AI cost per successfully processed item. - Infrastructure cost
per active user. - Platform API cost per active user. - Cost of
failed/retried processing.

### Initial validation targets

Treat these as hypotheses, not promises: - At least 90% of supported
test submissions are ingested successfully. - At least 85% of test items
receive a valid structured record. - Critical date extraction is
evaluated on a manually labelled dataset; prioritize precision over
recall. - No calendar event is created without explicit confirmation. -
At least 30% of activated beta users return in week four. - Users can
retrieve a previously saved item successfully in a short usability test.

Do not optimize these numbers by counting failed or meaningless
interactions as success.

------------------------------------------------------------------------

## 14. MVP Release Plan

### Phase 0 --- Feasibility spike

Deliverables: - Verify Instagram Professional account setup and
shared-post webhook payload. - Verify required Meta permissions and App
Review path. - Test X URL capture and native DM feasibility, including
current API cost. - Test extraction quality on a representative set of
posts, threads, and Reels. - Confirm hosting and LLM cost assumptions.

**Exit condition:** a tested capture path exists for Instagram and X. If
X DM is not feasible, URL paste is accepted as the initial X path.

### Phase 1 --- Foundation

-   Authentication.
-   User and linked-account data model.
-   Tenant isolation.
-   Ingestion API and event persistence.
-   Platform adapter interfaces.
-   Website URL submission.

### Phase 2 --- Processing pipeline

-   Content extraction.
-   Structured LLM output.
-   Schema validation.
-   Summary and key points.
-   Category and tags.
-   Link extraction.
-   Processing status, retries, and failure handling.

### Phase 3 --- Knowledge base

-   Dashboard.
-   All Items list.
-   Item detail view.
-   Filters and keyword search.
-   Editing, deletion, and retry controls.

### Phase 4 --- Actions and calendar

-   Date type extraction.
-   Evidence and confidence display.
-   User confirmation flow.
-   Google Calendar integration or ICS export.

### Phase 5 --- Basic recommendations

-   Interest profile from saved items.
-   Similarity baseline.
-   Related-items section.
-   Small dashboard recommendation feed.
-   Dismiss/useful feedback and basic metrics.

### Phase 6 --- Private beta

-   Invite a small group of target users.
-   Observe real capture behavior.
-   Review extraction errors.
-   Measure retrieval and retention.
-   Fix reliability and onboarding friction before adding features.

------------------------------------------------------------------------

## 15. Release Criteria

The MVP is ready for a private beta when:

1.  A user can create an account and submit a supported Instagram item.
2.  A user can submit an X URL through a verified supported path.
3.  Each item is stored under the correct user.
4.  Duplicate events do not create duplicate saved items.
5.  The system produces a valid structured record or a clear
    partial-processing explanation.
6.  Original source URLs are retained.
7.  Categories, tags, dates, and links can be corrected.
8.  Ambiguous dates are not silently scheduled.
9.  Calendar events require explicit user confirmation.
10. Users can browse and search their own saved items.
11. Related-item recommendations work for users with sufficient saved
    content.
12. Cross-user data access tests pass.
13. Users can unlink accounts and delete saved data.
14. Platform permissions and applicable terms have been reviewed before
    public launch.

------------------------------------------------------------------------

## 16. Key Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                    Impact                  Mitigation
  ----------------------- ----------------------- -----------------------
  Instagram API or review Capture cannot launch   Validate permissions
  limitations             for all users           early; use a small beta
                                                  and supported fallback

  X API cost or DM        X capture becomes       Start with URL paste;
  limitations             expensive or unreliable meter usage and enforce
                                                  budget

  Shared post exposes     Weak summaries and      Support partial
  only a URL or limited   extraction              records; never claim
  metadata                                        inaccessible media was
                                                  processed

  Incorrect deadline      Users miss              Preserve evidence,
  extraction              opportunities or        prioritize precision,
                          receive wrong reminders require confirmation

  Incorrect "official"    User visits wrong or    Label verification
  link                    malicious destination   status; never fabricate
                                                  links

  Users do not            Weak retention          Make capture fast;
  consistently share                              measure repeated
  posts                                           capture behavior before
                                                  expanding

  Users save but never    Product becomes another Measure retrieval and
  retrieve                bookmark graveyard      useful actions, not
                                                  just saves

  Recommendation feed is  Loss of trust           Start with
  irrelevant                                      saved-library
                                                  recommendations and
                                                  explicit feedback

  LLM and API costs grow  Unsustainable unit      Track cost per item and
                          economics               set usage limits

  Cross-user data leakage Severe privacy breach   Tenant isolation,
                                                  authorization tests,
                                                  row-level security
                                                  where practical

  Scope expansion         Delayed launch          Keep monitoring,
                                                  discovery, mobile, and
                                                  advanced AI out of MVP
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 17. Decisions and Open Questions

These require validation; they should not block writing the first
prototype unless noted.

1.  **Instagram capture mode:** Confirm manual sharing of individual
    posts to the platform account. Automatic monitoring of selected
    accounts is not part of MVP.
2.  **X capture mode:** Decide native DM capture versus URL paste after
    testing API access and pricing.
3.  **Calendar scope:** Decide whether Google Calendar OAuth is included
    in beta or ICS export is sufficient.
4.  **AI provider:** Select a provider based on structured-output
    reliability, latency, privacy terms, and cost.
5.  **Content retention:** Define exactly which source text/media
    metadata is retained and for how long.
6.  **Initial audience:** Select one primary beta segment (for example,
    students tracking opportunities) to make quality evaluation
    meaningful.
7.  **Budget:** Set a maximum monthly infrastructure/API spend and
    maximum processing cost per item.

### Recommended defaults

-   Manual, user-initiated sharing only.
-   Instagram messaging integration, subject to Meta's supported API
    path and review.
-   X URL-paste fallback until native DM feasibility is proven.
-   Google Calendar only after user confirmation; ICS export is an
    acceptable first release.
-   One primary category plus flexible tags.
-   Keyword search first; semantic search later.
-   Recommendations from the user's own saved library only.
-   No automatic account monitoring, arbitrary platform crawling, or
    sponsored recommendations.

------------------------------------------------------------------------

## 18. Future Roadmap (Not MVP Commitments)

Potential later capabilities, prioritized only after evidence of
repeated usage:

-   Semantic search and conversational retrieval.
-   Better personalized interest profiles.
-   Recommendations from additional sources with legitimate APIs or
    partnerships.
-   Email/newsletter and browser-extension capture.
-   WhatsApp or other capture channels, subject to platform feasibility.
-   User-defined collections and workflows.
-   Cross-item entity linking and knowledge graph.
-   Digest emails for upcoming deadlines and newly saved material.
-   Collaborative collections and shared workspaces.
-   Mobile application.
-   Carefully labelled affiliate or sponsored recommendations, only if
    they do not compromise trust.

------------------------------------------------------------------------

## 19. Product Principle

The product should not become an AI wrapper that summarizes everything a
user shares. Its value is the reliable conversion of scattered
discoveries into information a person can find, understand, connect, and
act on later.

**The first proof of value is not that the system can summarize a post.
It is that a user can recover something important they would otherwise
have lost --- and take the right action at the right time.**
