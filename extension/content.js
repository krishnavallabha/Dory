// Adds a floating "Save to Dory" button. It reads the page and never
// scrolls or clicks anything on it.

const S = DORY_SELECTORS;

// The reel that takes up most of the visible screen, or null.
function mostVisibleVideo() {
  let best = null;
  let bestArea = 0;
  for (const video of document.querySelectorAll("video")) {
    const r = video.getBoundingClientRect();
    const w = Math.min(r.right, innerWidth) - Math.max(r.left, 0);
    const h = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0);
    const area = Math.max(w, 0) * Math.max(h, 0);
    if (area > bestArea) {
      best = video;
      bestArea = area;
    }
  }
  return best;
}

function reelUrl(id) {
  return `https://www.instagram.com/reel/${id}/`;
}

function readLink(container) {
  // On a single reel page the address bar already names the right reel.
  const here = location.pathname.match(S.REEL_PATH);
  if (here) return reelUrl(here[1]);
  if (container) {
    for (const a of container.querySelectorAll(S.REEL_LINK)) {
      const m = new URL(a.href, location.href).pathname.match(S.REEL_PATH);
      if (m) return reelUrl(m[1]);
    }
  }
  return "";
}

// The page summary only describes the reel the page was first opened on.
// After scrolling to the next reel it is out of date, so check before using it.
function pageSummary(url) {
  const opened = performance.getEntriesByType("navigation")[0]?.name || "";
  const id = url.match(S.REEL_PATH_IN_URL)?.[1];
  if (!id || !opened.includes(id)) return null;
  const text = document.querySelector(S.META_DESCRIPTION)?.content || "";
  const m = text.match(S.META_SUMMARY);
  return m ? { creator: m[1], caption: m[2].trim() } : null;
}

// The nearest block around the video that also holds the creator's profile link.
// It never grows past one post, so it cannot pick up a neighbour or the sidebar.
function postRoot(video) {
  for (let el = video, i = 0; el && i < 12; el = el.parentElement, i++) {
    if (el.matches(S.PAGE_AREA) || el.querySelectorAll("video").length > 1) break;
    if (readProfile(el)) return el;
    if (el.matches(S.POST_CONTAINER)) break;
  }
  return null;
}

function readProfile(container) {
  for (const a of container.querySelectorAll(S.PROFILE_LINK)) {
    const m = a.getAttribute("href").match(S.PROFILE_PATH);
    if (m && !S.NOT_A_PROFILE.includes(m[1])) return m[1];
  }
  return "";
}

function readReel() {
  const video = mostVisibleVideo();
  const root = video ? postRoot(video) : null;
  const url = readLink(root || (video && video.parentElement));
  const summary = url ? pageSummary(url) : null;
  const creator = (root && readProfile(root)) || summary?.creator || "";
  // The caption is only trusted from the page summary. Reading it from page text
  // picked up usernames and button labels, so an unknown caption is sent empty.
  const caption = summary?.caption || "";
  return { url, caption, creator };
}

// ---- the button, inside a shadow root so Instagram's CSS cannot touch it ----
const host = document.createElement("div");
host.style.cssText = "position:fixed;right:20px;bottom:20px;z-index:2147483647";
const root = host.attachShadow({ mode: "closed" });
root.innerHTML = `
  <style>
    button { font: 600 14px system-ui, sans-serif; padding: 10px 16px; border: 0; border-radius: 999px;
             background: #1f1b16; color: #fff; cursor: pointer; box-shadow: 0 2px 10px #0006; }
    button:disabled { opacity: .7; cursor: wait; }
    button.ok { background: #1a7f4b; } button.warn { background: #b4441f; }
  </style>
  <button type="button">Save to Dory</button>`;
const button = root.querySelector("button");
document.documentElement.append(host);

let resetTimer;
function show(text, kind) {
  button.textContent = text;
  button.className = kind || "";
  clearTimeout(resetTimer);
  resetTimer = setTimeout(() => show("Save to Dory", ""), 3500);
}

button.addEventListener("click", async () => {
  const reel = readReel();
  if (!reel.url) {
    show("Can't find the reel link", "warn");
    return;
  }
  button.disabled = true;
  button.textContent = "Saving…";
  try {
    const reply = await chrome.runtime.sendMessage({ type: "save", reel });
    const note = reply.ok && reply.text === "Saved" && !reel.caption ? "Saved (no caption)" : reply.text;
    show(note, reply.ok ? "ok" : "warn");
  } catch {
    show("Extension error, reload the page", "warn");
  }
  button.disabled = false;
});

// ---- auto-matching: save a watched reel whose caption has one of your keywords ----
// It only looks at the page. A reel counts as watched when it has been playing on
// screen for WATCHED_TICKS checks in a row. Each reel is looked at once per page load.
const CHECK_MS = 2000;
const WATCHED_TICKS = 2;
const KEYWORDS_MS = 5 * 60 * 1000;

let wanted = { auto_match: false, keywords: [] };
let lastAsked = 0;
let seenUrl = "";
let seenTicks = 0;
const looked = new Set();

async function refreshKeywords() {
  lastAsked = Date.now();
  try {
    const reply = await chrome.runtime.sendMessage({ type: "keywords" });
    if (reply) wanted = reply;
  } catch {
    wanted = { auto_match: false, keywords: [] };
  }
}

async function autoCheck() {
  if (Date.now() - lastAsked > KEYWORDS_MS) await refreshKeywords();
  if (!wanted.auto_match || !wanted.keywords.length || document.visibilityState !== "visible") return;
  const video = mostVisibleVideo();
  if (!video || video.paused) {
    seenTicks = 0;
    return;
  }
  const reel = readReel();
  if (!reel.url || looked.has(reel.url)) return;
  seenTicks = reel.url === seenUrl ? seenTicks + 1 : 1;
  seenUrl = reel.url;
  if (seenTicks < WATCHED_TICKS) return;
  looked.add(reel.url);
  // A caption that could not be read matches nothing, so nothing is sent.
  if (!doryMatches(reel.caption, wanted.keywords)) return;
  try {
    const reply = await chrome.runtime.sendMessage({ type: "save", reel });
    if (reply?.ok) show(reply.text === "Saved" ? "Auto-saved" : reply.text, "ok");
  } catch {
    /* extension reloaded: stay quiet */
  }
}

refreshKeywords();
setInterval(() => autoCheck().catch(() => {}), CHECK_MS);
