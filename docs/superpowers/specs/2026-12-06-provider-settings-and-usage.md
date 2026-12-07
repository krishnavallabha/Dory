# Provider settings (task 2.1, with a small change to 1.6)

Status: agreed by A and B. Usage tracking is left for later.

## What the owner gets

A **Settings** page on the website with one card per AI provider (Groq first,
then Google Gemini). Each card has:

- an on/off switch and up/down arrows for the order,
- a model dropdown, limited to models we expect can sort text.

Same page: skills, eligibility details, interests and the daily research limit.

## Rules

- **Keys never leave `.env`.** The website changes order, on/off and model only.
  A provider appears only if its `LLM_n_*` values are all set in `.env`.
- The dropdown lists the known models for that provider plus the one in `.env`.
  The backend checks the value on save, so any other name is refused.
- The known model names live in `backend/app/settings.py`.

## Storage (schema version 2, `PRAGMA user_version`)

```sql
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);  -- JSON text
```

## API

```
GET /api/settings -> {skills, interests, eligibility_notes, research_daily_limit,
                      providers: [{slot, enabled, model, provider, models, can_change_model}]}
PUT /api/settings <- {skills, interests, eligibility_notes, research_daily_limit,
                      providers: [{slot, enabled, model}]}
                     422 on an unknown model or slot, or a slot listed twice
```

No auth change: same local-only host check as the rest of the API.

## Change to the router (1.6)

Read order, on/off and model from `settings` at call time, falling back to `.env`
when nothing is saved. A rate limit (429) still moves on to the next provider.

## Later, only if limits start blocking us

Usage table, usage bars, a limits file and reading rate-limit headers. Dory only
sees its own requests, not the whole account's, so bars would be estimates.

## Note

AgentRouter was tried as the second provider and rejected: it refuses programs
that are not its supported coding tools ("unauthorized client", HTTP 401), and
Dory will not pretend to be one.
