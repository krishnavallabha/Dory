"""Owner settings saved from the website: profile, research limit, provider order and model.

API keys never come through here; they stay in .env. The website can only pick
the order, switch a provider off, and choose a model from the known list.
"""

import json
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from app import config

MAX_SLOTS = 9
KEY = "owner"

# Models the website offers, by the host in the slot's base URL. They must be able
# to sort text. The model set in .env is always offered as well.
KNOWN = {
    "api.groq.com": ("groq", ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]),
    "generativelanguage.googleapis.com": (
        "google",
        [
            "gemini-3.5-flash-lite", "gemini-3.1-flash-lite",
            "gemini-3.6-flash", "gemini-3.8-flash", "gemini-4-hydrogen",
            "gemma-4-26b-a4b-it", "gemma-4-31b-it",
        ],
    ),
}


class ProviderChoice(BaseModel):
    slot: str = Field(pattern=r"^LLM_[1-9]$")
    enabled: bool = True
    model: str = Field(max_length=100)


def _clean_list(values):
    seen, result = set(), []
    for value in values:
        value = " ".join(str(value).split())[:50]
        if value and value.lower() not in seen:
            seen.add(value.lower())
            result.append(value)
    return result


class Settings(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=50)
    interests: list[str] = Field(default_factory=list, max_length=50)
    # Words the extension looks for in captions of reels you watch, besides your interests.
    keywords: list[str] = Field(default_factory=list, max_length=50)
    auto_match: bool = False
    eligibility_notes: str = Field("", max_length=2000)
    research_daily_limit: int = Field(5, ge=0, le=50)
    providers: list[ProviderChoice] = Field(default_factory=list, max_length=MAX_SLOTS)

    @field_validator("skills", "interests", "keywords")
    @classmethod
    def tidy(cls, values):
        return _clean_list(values)

    @field_validator("eligibility_notes")
    @classmethod
    def trim(cls, value):
        return value.strip()


def env_slots():
    """Every complete slot in .env: {slot: {base_url, api_key, model}}."""
    found = {}
    for n in range(1, MAX_SLOTS + 1):
        slot = f"LLM_{n}"
        info = {part: config.get(f"{slot}_{part.upper()}") for part in ("base_url", "api_key", "model")}
        if all(info.values()):  # a half-filled slot is skipped
            found[slot] = info
    return found


def provider_name(info):
    host = urlsplit(info["base_url"]).hostname or ""
    return KNOWN.get(host, ("other", []))[0]


def models_for(info):
    host = urlsplit(info["base_url"]).hostname or ""
    known = KNOWN.get(host, ("other", []))[1]
    return known if info["model"] in known else [info["model"], *known]


def validate_providers(choices):
    """Raise ValueError with a plain message if the choice cannot be honoured."""
    slots = env_slots()
    seen = set()
    for choice in choices:
        if choice.slot in seen:
            raise ValueError(f"{choice.slot} is listed twice")
        seen.add(choice.slot)
        info = slots.get(choice.slot)
        if info is None:
            raise ValueError(f"{choice.slot} has no key in .env")
        if choice.model not in models_for(info):
            raise ValueError(f"{choice.model} is not a known model for {choice.slot}")


def load(conn):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (KEY,)).fetchone()
    saved = {}
    if row:
        try:
            saved = Settings.model_validate(json.loads(row["value"])).model_dump()
        except ValueError:
            saved = {}  # unreadable or old data: fall back to defaults, never crash
    return _with_current_slots(saved)


def _with_current_slots(saved):
    """Keep the saved order, drop slots no longer in .env, add new ones at the end."""
    slots = env_slots()
    providers = [p for p in saved.get("providers", []) if p["slot"] in slots]
    for p in providers:
        # The slot may point at another provider now: then use the .env model.
        if p["model"] not in models_for(slots[p["slot"]]):
            p["model"] = slots[p["slot"]]["model"]
    known = {p["slot"] for p in providers}
    for slot, info in slots.items():
        if slot not in known:
            providers.append({"slot": slot, "enabled": True, "model": info["model"]})
    saved["providers"] = providers
    return Settings(**{**Settings().model_dump(), **saved}).model_dump()


def save(conn, new):
    validate_providers(new.providers)
    with conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (KEY, new.model_dump_json()),
        )
    return load(conn)


def describe(conn):
    """Settings plus what the cards need. API keys are never included."""
    current = load(conn)
    slots = env_slots()
    cards = []
    for choice in current["providers"]:
        info = slots[choice["slot"]]
        models = models_for(info)
        cards.append(
            {
                **choice,
                "provider": provider_name(info),
                "models": models,
                "can_change_model": len(models) > 1,
            }
        )
    return {**current, "providers": cards}
