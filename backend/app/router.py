"""Send a chat request to the first AI provider that gives a usable answer.

Providers come from .env as LLM_1_*, LLM_2_*, ... and are tried in that order.
Each must speak the OpenAI-style chat completions API.
"""

import logging

import httpx

from app import config

log = logging.getLogger(__name__)
MAX_PROVIDERS = 9


class AllProvidersFailed(Exception):
    pass


def providers():
    found = []
    for n in range(1, MAX_PROVIDERS + 1):
        base_url = config.get(f"LLM_{n}_BASE_URL")
        api_key = config.get(f"LLM_{n}_API_KEY")
        model = config.get(f"LLM_{n}_MODEL")
        if base_url and api_key and model:  # a half-filled slot is skipped
            found.append(
                {"name": f"LLM_{n}", "base_url": base_url, "api_key": api_key, "model": model}
            )
    return found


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
    raise AllProvidersFailed("; ".join(errors) or "no AI provider configured in .env")
