const API = "http://127.0.0.1:8000/api/capture";
const KEYWORDS = "http://127.0.0.1:8000/api/keywords";

async function save(reel) {
  const { token } = await chrome.storage.local.get("token");
  if (!token) return { ok: false, text: "Set your token in the extension options" };
  let response;
  try {
    response = await fetch(API, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify(reel),
    });
  } catch {
    return { ok: false, text: "Dory is not running" };
  }
  if (response.status === 201) return { ok: true, text: "Saved" };
  if (response.status === 200) return { ok: true, text: "Already saved" };
  if (response.status === 401) return { ok: false, text: "Wrong token" };
  if (response.status === 422) return { ok: false, text: "Dory refused this link" };
  return { ok: false, text: `Dory error (${response.status})` };
}

// The words to look for, from the website's Settings page. Only the words and
// the on/off switch come back; nothing else from the profile.
async function keywords() {
  const { token } = await chrome.storage.local.get("token");
  if (!token) return { auto_match: false, keywords: [] };
  try {
    const response = await fetch(KEYWORDS, { headers: { Authorization: `Bearer ${token}` } });
    if (!response.ok) return { auto_match: false, keywords: [] };
    const data = await response.json();
    return {
      auto_match: data.auto_match === true,
      keywords: Array.isArray(data.keywords) ? data.keywords.filter((k) => typeof k === "string") : [],
    };
  } catch {
    return { auto_match: false, keywords: [] }; // Dory is not running: do nothing
  }
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  // Only our own content script may ask.
  if (sender.id !== chrome.runtime.id) return;
  if (message?.type === "save") save(message.reel).then(sendResponse);
  else if (message?.type === "keywords") keywords().then(sendResponse);
  else return;
  return true; // answer asynchronously
});
