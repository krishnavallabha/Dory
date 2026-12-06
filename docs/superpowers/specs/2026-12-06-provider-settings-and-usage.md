# Provider settings and usage bars (task 2.1, with a small change to 1.6)

Status: proposal by B, for A to agree before any code.

## What the owner gets

A **Settings** page on the website with one card per AI provider (Groq first,
then Google Gemini). Each card has:

- an on/off switch and up/down arrows for the order,
- a model dropdown, limited to models we know can sort text,
- usage bars for the free limits: green plenty left, amber under 30%, red under 10%.

Same page: skills, eligibility details, interests and the daily research limit
(task 2.1 itself).

## Rules

- **Keys never leave `.env`.** The website changes order and model only. A slot
  can only be switched on if its `LLM_n_*` values exist in `.env`.
- The model dropdown lists only models in the limits table below. The backend
  checks the value on save, so a typed-in model name is refused.
- Limits live in one file, `backend/app/limits.py`, as plain data. Free tiers
  change; updating that file is the only edit needed.
- Limits apply to the whole provider account, not to this key. Dory only sees its
  own use, so a bar can show more left than there really is. The page says so.

## Storage (schema version 2, `PRAGMA user_version`)

```sql
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);  -- JSON text
CREATE TABLE usage (
  id INTEGER PRIMARY KEY,
  slot TEXT NOT NULL,            -- 'LLM_1'
  model TEXT NOT NULL,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  tokens_in INTEGER NOT NULL DEFAULT 0,
  tokens_out INTEGER NOT NULL DEFAULT 0,
  ok INTEGER NOT NULL            -- 0 for rate limit or error
);
```

`connect()` adds the tables and sets version 2 for older databases. Day and
minute use are counted over rolling 24 hours and 60 seconds from `usage`.
Rows older than 7 days are deleted by the worker.

## API (B writes)

```
GET /api/settings        -> {profile, providers: [{slot, enabled, model, models: [...], has_key}], research_daily_limit}
PUT /api/settings        -> same shape; 422 on unknown model, unknown slot, or a slot with no key
GET /api/usage           -> [{slot, model, limits: {...}, used: {...}, left_fraction: {...}}]
```

No auth change: same local-only host check as the rest of the API.

## Change to the router (A's file, 1.6)

Small, and the only part that touches A's code:

1. Read slot order, on/off and model from `settings` at call time (falls back to
   `.env` order and model when nothing is saved).
2. Before a call, skip a provider whose tracked day or minute limit is used up.
   The 429 handling stays as the safety net.
3. After each call, add a `usage` row from the reply's `usage` field.
4. If the reply has `x-ratelimit-remaining-*` headers (Groq does), keep the
   latest values as the more exact figure for the bar.

## Known limits (from the provider pages, 2026-12-06)

Groq free plan, chat models only (audio, voice and safety models cannot sort
text and are left out):

| Model | RPM | RPD | TPM | TPD |
|---|---|---|---|---|
| openai/gpt-oss-120b | 30 | 1K | 8K | 200K |
| openai/gpt-oss-20b | 30 | 1K | 8K | 200K |
| qwen/qwen3.8-27b | 30 | 1K | 8K | 200K |

Google AI Studio free plan, text models with a non-zero limit (read from the
owner's AI Studio limits page, 2026-12-06; the models shown with 0 are not on the
free plan and are left out, as are audio, image, live and embedding models).
Names are the display names; the exact API model id is confirmed from the
provider's model list before it goes into `limits.py`.

| Model | RPM | TPM | RPD |
|---|---|---|---|
| Gemini 3.5 Flash Lite | 15 | 250K | 500 |
| Gemini 3.1 Flash Lite | 15 | 250K | 500 |
| Gemini 2.5 Flash Lite | 10 | 250K | 20 |
| Gemini 4 Hydrogen, 3.8 Flash, 3.6 Flash, 3 Flash | 5 | 250K | 20 |
| Gemma 4 26B, Gemma 4 31B | 30 | 16K | 14.4K |

Slot 2 default: Gemini 3.5 Flash Lite (500 a day is enough for one person).
Gemma 4 26B has the most requests a day if that is ever not enough.

AgentRouter was tried as the second provider and rejected: it refuses
programs that are not its supported coding tools ("unauthorized client", HTTP
401), and Dory will not pretend to be one. It is not in the list.

## Open questions for A

1. OK to change the router as above, in B's PR after this one is agreed?
2. Rolling windows are simple but not identical to the providers' own resets.
   Acceptable for a bar, since the 429 fallback still protects the sorting?
