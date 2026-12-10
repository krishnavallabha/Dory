// Run with: node --test extension/match.test.js
const test = require("node:test");
const assert = require("node:assert");
const { doryMatches } = require("./match.js");

test("matches whole words, ignoring case", () => {
  assert.ok(doryMatches("Join the AI Hackathon today!", ["hackathon"]));
  assert.ok(doryMatches("join the ai hackathon", ["AI"]));
  assert.ok(doryMatches("#internship season", ["internship"]));
});

test("does not match inside other words", () => {
  assert.ok(!doryMatches("paid promotion", ["AI"]));
  assert.ok(!doryMatches("hackathons everywhere", ["hackathon"]));
});

test("digits after a word still match (hashtags like #hackathon2027)", () => {
  assert.ok(doryMatches("see you #hackathon2027", ["hackathon"]));
  assert.ok(!doryMatches("2027hackathon", ["hackathon"]));
});

test("keywords with symbols and other scripts", () => {
  assert.ok(doryMatches("we use C++ daily", ["c++"]));
  assert.ok(doryMatches("नौकरी की खबर", ["नौकरी"]));
});

test("empty caption, empty keywords and blank words match nothing", () => {
  assert.ok(!doryMatches("", ["ai"]));
  assert.ok(!doryMatches("hello", []));
  assert.ok(!doryMatches("hello", ["", "  "]));
});
