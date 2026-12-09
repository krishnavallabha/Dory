"""Send a chat request to the first AI provider that gives a usable answer.

Providers come from .env as LLM_1_*, LLM_2_*, ... The website settings can reorder
them, switch one off or pick its model; with nothing saved, .env decides.
Each must speak the OpenAI-style chat completions API.
"""

import logging

import httpx

from app import config, db, settings

log = logging.getLogger(__name__)
MAX_PROVIDERS = settings.MAX_SLOTS


def reply_text(text):
    """The answer part of a model reply: drops a leading <thought> block (Gemma) and code fences."""
    text = text.strip()
    if text.startswith("<thought>"):
        text = text.rsplit("</thought>", 1)[-1]
    return text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()


class AllProvidersFailed(Exception):
    pass


def providers():
    """The providers to try, in order."""
    slots = settings.env_slots()
    conn = db.connect(config.database_path())
    try:
        choices = settings.load(conn)["providers"]
    finally:
        conn.close()
    return [
        {**slots[c["slot"]], "name": c["slot"], "model": c["model"]}
        for c in choices
        if c["enabled"]
    ]


def complete(messages, parse, client=None, timeout=30):
    """Return parse(reply text) from the first provider whose reply parses.

    parse must raise ValueError for a reply that does not fit the expected schema;
    the next provider is then tried. A timeout, error or rate limit also moves on.
    """
    errors = []
    own_client = client is None
    client = client or httpx.Client(timeout=timeout)
    try:
        for provider in providers():
            try:
                response = client.post(
                    provider["base_url"].rstrip("/") + "/chat/completions",
                    headers={"Authorization": f"Bearer {provider['api_key']}"},
                    json={"model": provider["model"], "messages": messages, "temperature": 0},
                )
                response.raise_for_status()
                text = response.json()["choices"][0]["message"]["content"]
                return parse(text)
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
                status = getattr(getattr(error, "response", None), "status_code", "")
                # Log only the error kind, never the key or the reply.
                errors.append(f"{provider['name']}: {type(error).__name__} {status}".strip())
                log.warning("provider failed: %s", errors[-1])
    finally:
        if own_client:
            client.close()
    raise AllProvidersFailed("; ".join(errors) or "no AI provider configured in .env or switched on")
