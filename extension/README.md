# Save to Dory (Chrome extension)

Adds a "Save to Dory" button on Instagram. It sends the reel on screen to your
local Dory backend. It never scrolls or clicks on the page.

## Install

1. Start the backend (`uvicorn app.main:app` in `backend/`) with `CAPTURE_TOKEN` set in `.env`.
2. Chrome: open `chrome://extensions`, turn on Developer mode, **Load unpacked**, choose this `extension/` folder.
3. Open the extension's **Details → Extension options** and paste the same token.
4. Open Instagram, log in yourself, open a reel, press **Save to Dory**.

## Messages on the button

Saved · Already saved · Wrong token · Dory is not running · Can't find the reel link

## When Instagram changes its layout

All selectors are in `selectors.js`. If the link, caption or creator stop being
found, fix them there. A caption or creator that cannot be read is sent empty;
a link that cannot be read sends nothing.

## Auto-saving matching reels

On the website's Settings page, "Auto-saving reels" holds the on/off switch and
your keywords (your interests count too). While it is on, a reel that has been
playing on screen for a few seconds is saved if its caption has one of the words
(whole words only, so "AI" does not match "paid"). The extension fetches only the
words and the switch from the backend, every 5 minutes. It never scrolls or clicks.

Limit: the caption is only trusted from the page summary (see `content.js`), which
describes the reel the page was first opened on. After scrolling on, the caption
reads empty, so that reel is skipped rather than guessed.

Tests for the matching: `node --test extension/match.test.js`.
