"""Telegram bot: save links the owner sends or forwards.

Run from backend/: python -m app.telegram
"""

import logging
import re
import time

import httpx

from app import config, db, gcal, moods, questions
from app.urls import clean_url

log = logging.getLogger(__name__)
# httpx logs each request URL, and Telegram puts the bot token in the URL.
logging.getLogger("httpx").setLevel(logging.WARNING)

LINK = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
TRAILING = ".,;:!?)]}'\""
MAX_CAPTION = 5000


def handle_update(conn, update, owner_chat_id, ask=None):
    """Save the links in one update, or answer a question. Returns (chat_id, reply text), or None to stay silent."""
    message = update.get("message")
    if not message:
        return None
    chat_id = message.get("chat", {}).get("id")
    # Anyone can message a bot; only the owner gets an answer or a save.
    if not owner_chat_id or str(chat_id) != owner_chat_id:
        return None

    text = message.get("text") or message.get("caption") or ""
    entities = message.get("entities") or message.get("caption_entities") or []
    links = [link.rstrip(TRAILING) for link in LINK.findall(text)]
    # A forwarded post can hide a link behind words.
    links += [e["url"] for e in entities if e.get("type") == "text_link" and e.get("url")]
    caption = " ".join(LINK.sub(" ", text).split())[:MAX_CAPTION]

    urls = []
    for link in links:
        try:
            urls.append(clean_url(link))
        except ValueError:
            pass
    urls = list(dict.fromkeys(urls))
    if not urls:
        command = re.fullmatch(r"/calendar\s+(\d+)", text.strip())
        if command:
            return chat_id, gcal.add_asked(conn, int(command.group(1)))
        words = text.split()
        if words and re.fullmatch(r"/mood(@\w+)?", words[0]):
            if len(words) == 3 and words[1].isdigit():
                return chat_id, moods.change(conn, int(words[1]), words[2])
            return chat_id, f"Change a song's mood with /mood <item number> <mood>. Moods: {', '.join(moods.MOODS)}."
        if text.strip().startswith("/"):  # /start, /help
            return chat_id, questions.HELP
        if not text.strip():
            return chat_id, "No link found."
        return chat_id, (ask or questions.answer)(conn, text.strip())

    created = [db.save_item(conn, url, "telegram", caption)[1] for url in urls]
    if len(urls) > 1:
        return chat_id, f"Saved {len(urls)} links."
    return chat_id, "Saved." if created[0] else "Already saved."


def send(text, client=None):
    """Send a plain-text message to the owner. Returns True if Telegram accepted it."""
    token = config.get("TELEGRAM_BOT_TOKEN")
    owner = config.get("TELEGRAM_OWNER_CHAT_ID")
    if not token or not owner:
        return False
    own = client is None
    client = client or httpx.Client(timeout=20)
    try:
        response = client.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": owner, "text": text[:4096], "disable_web_page_preview": True},
        )
        return response.status_code == 200
    except httpx.HTTPError as error:
        log.warning("sendMessage failed: %s", type(error).__name__)
        return False
    finally:
        if own:
            client.close()


def main():
    logging.basicConfig(level=logging.INFO)
    token = config.get("TELEGRAM_BOT_TOKEN")
    owner = config.get("TELEGRAM_OWNER_CHAT_ID")
    if not token or not owner:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_OWNER_CHAT_ID in .env")
    api = f"https://api.telegram.org/bot{token}/"
    conn = db.connect(config.database_path())
    offset = None
    log.info("Telegram bot running")
    with httpx.Client(timeout=40) as client:
        while True:
            params = {"timeout": 30, "allowed_updates": '["message"]'}
            if offset is not None:
                params["offset"] = offset
            try:
                response = client.get(api + "getUpdates", params=params)
                response.raise_for_status()
                updates = response.json()["result"]
            except (httpx.HTTPError, ValueError, KeyError) as error:
                log.warning("getUpdates failed: %s", type(error).__name__)
                time.sleep(5)
                continue
            for update in updates:
                try:
                    reply = handle_update(conn, update, owner)
                except Exception:
                    # One bad message must not block the ones after it.
                    log.exception("could not handle update %s", update.get("update_id"))
                    # Tell the owner, so a failed save (e.g. database locked) is not silently lost.
                    reply = (owner, "Couldn't save that. Please send it again.")
                offset = update["update_id"] + 1
                if reply:
                    try:
                        client.post(api + "sendMessage", json={"chat_id": reply[0], "text": reply[1]})
                    except httpx.HTTPError as error:
                        log.warning("sendMessage failed: %s", type(error).__name__)


if __name__ == "__main__":
    main()
