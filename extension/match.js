// Whole-word, case-insensitive keyword matching, so "AI" does not match "paid".
// Digits may follow the word, so #hackathon2027 matches "hackathon".
// Used by content.js and tested by match.test.js.

function doryMatches(caption, keywords) {
  const text = String(caption || "").toLowerCase();
  if (!text) return false;
  return keywords.some((word) => {
    const w = String(word).trim().toLowerCase();
    if (!w) return false;
    const escaped = w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(?<![\\p{L}\\p{N}_])${escaped}(?![\\p{L}_])`, "u").test(text);
  });
}

if (typeof module !== "undefined") module.exports = { doryMatches };
