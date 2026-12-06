const API = "http://127.0.0.1:8000/api/capture";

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

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  // Only our own content script may ask for a save.
  if (sender.id !== chrome.runtime.id || message?.type !== "save") return;
  save(message.reel).then(sendResponse);
  return true; // answer asynchronously
});
