// Slows down password guessing. One owner, one process, so a single counter is enough.
// shortcut: it lives in memory, so restarting the website resets it.

export const FREE_TRIES = 5;
const BASE_MS = 30_000;
const MAX_MS = 15 * 60_000;

export function createThrottle() {
  let fails = 0;
  let lockedUntil = 0;
  return {
    /** Milliseconds left to wait before another try is allowed (0 if allowed now). */
    wait(now: number) {
      return Math.max(0, lockedUntil - now);
    },
    failed(now: number) {
      fails += 1;
      if (fails >= FREE_TRIES) lockedUntil = now + Math.min(MAX_MS, BASE_MS * 2 ** (fails - FREE_TRIES));
    },
    succeeded() {
      fails = 0;
      lockedUntil = 0;
    },
  };
}
