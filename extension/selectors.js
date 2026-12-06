// Everything that depends on Instagram's page layout lives in this one file.
// Instagram changes its markup often. When saving stops finding the link,
// caption or creator, fix it here and nowhere else.
//
// Every function returns a string, or "" when it cannot tell.
// Check by hand in your own logged-in Chrome (see extension/README.md).

const DORY_SELECTORS = {
  // /reel/ID/ or /reels/ID/ (the same reel under two names).
  REEL_PATH: /^\/reels?\/([A-Za-z0-9_-]+)/,
  REEL_PATH_IN_URL: /\/reels?\/([A-Za-z0-9_-]+)/,

  // Links inside a post that point at a reel.
  REEL_LINK: 'a[href*="/reel/"], a[href*="/reels/"]',

  // The block that holds one post on the home feed.
  POST_CONTAINER: "article",

  // Link to the creator's profile. On a reel it is /username/reels/, elsewhere /username/.
  PROFILE_LINK: 'a[href^="/"]',
  PROFILE_PATH: /^\/([A-Za-z0-9._]+)\/(?:reels\/)?$/,
  NOT_A_PROFILE: ["reels", "reel", "explore", "direct", "accounts", "stories", "p"],

  // Page-level fallback. Instagram puts a summary in these tags:
  //   <meta property="og:description" content='4,203 likes, 14K comments - username on Date: "caption".'>
  // It describes the page as first loaded, so content.js only trusts it while
  // the address still matches that page.
  META_SUMMARY: /-\s*([A-Za-z0-9._]+)\s+on\s+[^:"]+:\s*["“]([\s\S]*)["”]\.?\s*$/,
  META_DESCRIPTION: 'meta[property="og:description"]',
  META_TITLE: 'meta[property="og:title"]',
};
