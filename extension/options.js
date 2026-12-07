const input = document.getElementById("token");
const msg = document.getElementById("msg");

chrome.storage.local.get("token").then(({ token }) => {
  if (token) input.value = token;
});

document.getElementById("save").addEventListener("click", async () => {
  await chrome.storage.local.set({ token: input.value.trim() });
  msg.textContent = "Saved";
  setTimeout(() => (msg.textContent = ""), 2000);
});
