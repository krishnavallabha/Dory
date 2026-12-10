// Password login for the website. No Next.js imports, so the proxy, the server actions and
// the tests can all use it. Uses only Web Crypto, which every runtime here has.

export const COOKIE = "dory_session";
export const SESSION_SECONDS = 7 * 24 * 60 * 60;
export const MIN_SECRET = 32;

const encoder = new TextEncoder();

export type AuthConfig =
  | { mode: "open" } // no password set and not a production build: the laptop-only default
  | { mode: "misconfigured"; why: string }
  | { mode: "login"; password: string; secret: string };

// Fail closed: a production build never serves the site without a password.
export function authConfig(env: Record<string, string | undefined> = process.env): AuthConfig {
  const password = env.DORY_WEB_PASSWORD ?? "";
  const secret = env.DORY_SESSION_SECRET ?? "";
  if (!password) {
    return env.NODE_ENV === "production"
      ? { mode: "misconfigured", why: "DORY_WEB_PASSWORD is not set" }
      : { mode: "open" };
  }
  if (secret.length < MIN_SECRET) {
    return { mode: "misconfigured", why: `DORY_SESSION_SECRET must be at least ${MIN_SECRET} characters` };
  }
  return { mode: "login", password, secret };
}

const hex = (bytes: Uint8Array) => Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");

function fromHex(text: string): Uint8Array<ArrayBuffer> | null {
  if (!/^(?:[0-9a-f]{2})+$/.test(text)) return null;
  const bytes = new Uint8Array(text.length / 2);
  for (let i = 0; i < bytes.length; i++) bytes[i] = parseInt(text.slice(i * 2, i * 2 + 2), 16);
  return bytes;
}

const hmacKey = (secret: string, usage: KeyUsage) =>
  crypto.subtle.importKey("raw", encoder.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, [usage]);

// "<expiry in ms>.<signature>". The signature covers a version prefix and the expiry.
export async function makeToken(secret: string, now: number, seconds = SESSION_SECONDS): Promise<string> {
  const expires = String(now + seconds * 1000);
  const signature = await crypto.subtle.sign("HMAC", await hmacKey(secret, "sign"), encoder.encode(`v1.${expires}`));
  return `${expires}.${hex(new Uint8Array(signature))}`;
}

export async function verifyToken(token: string | undefined, secret: string, now: number): Promise<boolean> {
  if (!token || token.length > 200) return false;
  const [expires, signature, ...extra] = token.split(".");
  if (extra.length || !/^\d{1,16}$/.test(expires ?? "") || Number(expires) <= now) return false;
  const bytes = fromHex(signature ?? "");
  if (!bytes) return false;
  // subtle.verify compares in constant time.
  return crypto.subtle.verify("HMAC", await hmacKey(secret, "verify"), bytes, encoder.encode(`v1.${expires}`));
}

// Both sides are hashed first, so the comparison always sees equal lengths and takes equal time.
export async function samePassword(given: string, expected: string): Promise<boolean> {
  const [a, b] = await Promise.all(
    [given, expected].map(async (text) => new Uint8Array(await crypto.subtle.digest("SHA-256", encoder.encode(text)))),
  );
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i];
  return diff === 0;
}
