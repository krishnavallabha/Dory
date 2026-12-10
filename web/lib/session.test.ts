// Run with: node --test lib/session.test.ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { authConfig, makeToken, MIN_SECRET, samePassword, verifyToken } from "./session.ts";
import { createThrottle, FREE_TRIES } from "./throttle.ts";

const SECRET = "s".repeat(MIN_SECRET);
const NOW = 1_800_000_000_000;

test("a fresh token is accepted", async () => {
  assert.equal(await verifyToken(await makeToken(SECRET, NOW), SECRET, NOW + 1000), true);
});

test("an expired token is refused", async () => {
  const token = await makeToken(SECRET, NOW, 60);
  assert.equal(await verifyToken(token, SECRET, NOW + 59_000), true);
  assert.equal(await verifyToken(token, SECRET, NOW + 60_000), false);
});

test("a token made with another secret is refused", async () => {
  assert.equal(await verifyToken(await makeToken("x".repeat(MIN_SECRET), NOW), SECRET, NOW), false);
});

test("a token with a changed expiry is refused", async () => {
  const [, signature] = (await makeToken(SECRET, NOW, 60)).split(".");
  assert.equal(await verifyToken(`${NOW + 10 ** 12}.${signature}`, SECRET, NOW), false);
});

test("garbage is refused", async () => {
  for (const bad of [undefined, "", "abc", ".", "1.", `${NOW + 1000}.zz`, `${NOW + 1000}.ab.cd`, "9".repeat(300)]) {
    assert.equal(await verifyToken(bad, SECRET, NOW), false, String(bad).slice(0, 20));
  }
});

test("passwords compare exactly", async () => {
  assert.equal(await samePassword("correct horse", "correct horse"), true);
  assert.equal(await samePassword("correct horse", "correct horsf"), false);
  assert.equal(await samePassword("", "correct horse"), false);
});

test("no password is open for development and locked for production", () => {
  assert.equal(authConfig({}).mode, "open");
  assert.equal(authConfig({ NODE_ENV: "development" }).mode, "open");
  assert.equal(authConfig({ NODE_ENV: "production" }).mode, "misconfigured");
});

test("a password needs a long enough secret", () => {
  assert.equal(authConfig({ DORY_WEB_PASSWORD: "pw" }).mode, "misconfigured");
  assert.equal(authConfig({ DORY_WEB_PASSWORD: "pw", DORY_SESSION_SECRET: "short" }).mode, "misconfigured");
  assert.deepEqual(authConfig({ DORY_WEB_PASSWORD: "pw", DORY_SESSION_SECRET: SECRET }), {
    mode: "login", password: "pw", secret: SECRET,
  });
});

test("wrong tries are free at first, then locked, then reset by a good login", () => {
  const throttle = createThrottle();
  for (let i = 0; i < FREE_TRIES - 1; i++) {
    throttle.failed(NOW);
    assert.equal(throttle.wait(NOW), 0);
  }
  throttle.failed(NOW);
  assert.equal(throttle.wait(NOW), 30_000);
  assert.equal(throttle.wait(NOW + 30_000), 0);
  throttle.failed(NOW + 30_000);
  assert.equal(throttle.wait(NOW + 30_000), 60_000); // doubles
  throttle.succeeded();
  assert.equal(throttle.wait(NOW + 30_000), 0);
});

test("the lock never exceeds fifteen minutes", () => {
  const throttle = createThrottle();
  for (let i = 0; i < 40; i++) throttle.failed(NOW);
  assert.equal(throttle.wait(NOW), 15 * 60_000);
});
