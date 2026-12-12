// Player identity for the local game: an anonymous browser ID, a session ID,
// and an optional sign-in with made-up "dev" accounts.
//
// The dev sign-in stands in for Google sign-in. It issues an ID token with the
// same fields Google's has (iss, aud, sub, name, email, ...), signed with a
// published dev key, so code that reads or verifies tokens works the same way
// when a real identity provider replaces it. No real account is involved and
// nothing leaves the browser.
//
// Without a server, everything lives in this browser's local storage, so a
// signed-in account's progress doesn't follow you to another browser yet. The
// local game server will add that.

export interface Account {
  sub: string; // stable account ID: the key to use, never the email
  name: string;
  given_name: string;
  email: string; // always @example.com
  color: string; // avatar color; dev accounts have no picture
  token: string; // the ID token, as a server would receive it
}

export interface Link {
  browser_id: string;
  sub: string;
  linked_at: string;
  resolution: "carried_over" | "kept_device" | "kept_account" | "already_linked";
}

/** Published on purpose: dev tokens are for local testing only. */
const DEV_KEY = "gem-garden-dev-signing-key-not-a-secret";
export const DEV_ISSUER = "https://dev-auth.gem-garden.localhost";
export const DEV_AUDIENCE = "gem-garden-local";

const KEYS = {
  browser: "gem-garden.browser_id",
  account: "gem-garden.account",
  links: "gem-garden.identity_links",
};

export const PERSONAS: Omit<Account, "token">[] = [
  { sub: "dev-1001", name: "Avery Park", given_name: "Avery", email: "avery.park@example.com", color: "#e5484d" },
  { sub: "dev-1002", name: "Sam Okafor", given_name: "Sam", email: "sam.okafor@example.com", color: "#3e7bfa" },
  { sub: "dev-1003", name: "Riley Chen", given_name: "Riley", email: "riley.chen@example.com", color: "#30a46c" },
  { sub: "dev-1004", name: "Jordan Díaz", given_name: "Jordan", email: "jordan.diaz@example.com", color: "#c99a00" },
];

// ------------------------------------------------------------ storage

function read<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw === null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown): void {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage can be unavailable (private mode). Identity then lasts one visit.
  }
}

function randomId(): string {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16));
  return [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
}

// ------------------------------------------------------------ IDs

let memoryBrowserId: string | null = null;

/** The anonymous ID for this browser, like a first-party cookie. */
export function browserId(): string {
  let id = read<string | null>(KEYS.browser, null) ?? memoryBrowserId;
  if (!id) {
    id = randomId();
    write(KEYS.browser, id);
  }
  memoryBrowserId = id;
  return id;
}

/** A new ID each time the page loads. */
export const sessionId = randomId();

/** Forgets this browser's identity and sign-in, like clearing cookies. */
export function clearBrowserIdentity(): void {
  const old = browserId();
  write(KEYS.browser, null);
  write(KEYS.account, null);
  write(progressKey({ browser: old }), null);
  memoryBrowserId = null;
}

// ------------------------------------------------------------ tokens

function b64url(data: string | Uint8Array): string {
  const bytes = typeof data === "string" ? new TextEncoder().encode(data) : data;
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Builds an HS256 JWT with Google-style claims, signed with the dev key. */
async function mintToken(p: Omit<Account, "token">): Promise<string> {
  const now = Math.floor(Date.now() / 1000);
  const header = { alg: "HS256", typ: "JWT", kid: "dev" };
  const claims = {
    iss: DEV_ISSUER,
    aud: DEV_AUDIENCE,
    sub: p.sub,
    name: p.name,
    given_name: p.given_name,
    email: p.email,
    email_verified: true,
    iat: now,
    exp: now + 3600,
  };
  const body = `${b64url(JSON.stringify(header))}.${b64url(JSON.stringify(claims))}`;
  if (!crypto.subtle) return `${body}.`; // insecure context: unsigned
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(DEV_KEY),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(body)));
  return `${body}.${b64url(sig)}`;
}

/** Reads a token's claims without verifying it. Fine for display; a server
 * must verify the signature, audience and expiry before trusting it. */
export function decodeClaims(token: string): Record<string, unknown> {
  const part = token.split(".")[1] ?? "";
  const json = atob(part.replace(/-/g, "+").replace(/_/g, "/"));
  return JSON.parse(decodeURIComponent(escape(json)));
}

// ------------------------------------------------------------ accounts

export function currentAccount(): Account | null {
  return read<Account | null>(KEYS.account, null);
}

export function links(): Link[] {
  return read<Link[]>(KEYS.links, []);
}

export function newPersona(name: string): Omit<Account, "token"> {
  const clean = name.trim().replace(/\s+/g, " ").slice(0, 40) || "New Player";
  const slug = clean.toLowerCase().normalize("NFD").replace(/[^a-z0-9]+/g, ".").replace(/^\.|\.$/g, "");
  const n = crypto.getRandomValues(new Uint32Array(1))[0] % 9000 + 2000;
  const colors = ["#9b5de5", "#f7853b", "#30a46c", "#3e7bfa", "#e5484d"];
  return {
    sub: `dev-${n}`,
    name: clean,
    given_name: clean.split(" ")[0],
    email: `${slug || "player"}.${n}@example.com`,
    color: colors[n % colors.length],
  };
}

// ------------------------------------------------------------ progress

export type Progress = Record<number, { best: number }>;

type Owner = { browser: string } | { sub: string };

function progressKey(owner: Owner): string {
  return "browser" in owner ? `gem-garden.progress.browser.${owner.browser}` : `gem-garden.progress.account.${owner.sub}`;
}

function currentOwner(): Owner {
  const a = currentAccount();
  return a ? { sub: a.sub } : { browser: browserId() };
}

export function loadProgress(owner: Owner = currentOwner()): Progress {
  return read<Progress>(progressKey(owner), {});
}

export function saveWin(levelId: number, score: number): void {
  const owner = currentOwner();
  const p = loadProgress(owner);
  p[levelId] = { best: Math.max(score, p[levelId]?.best ?? 0) };
  write(progressKey(owner), p);
}

// ------------------------------------------------------------ hammers

/** Hammers a new player starts with, and the reward for a level's first win.
 * Placeholders until the economy is tuned (Ch 23). */
export const STARTING_HAMMERS = 3;
export const FIRST_WIN_HAMMERS = 1;

function hammersKey(owner: Owner): string {
  return "browser" in owner ? `gem-garden.hammers.browser.${owner.browser}` : `gem-garden.hammers.account.${owner.sub}`;
}

/** The player's hammer inventory, which carries from level to level. Kept in
 * the browser until the game server (Ch 7) holds it. */
export function loadHammers(): number {
  return read<number>(hammersKey(currentOwner()), STARTING_HAMMERS);
}

export function saveHammers(n: number): void {
  write(hammersKey(currentOwner()), Math.max(0, n));
}

/** Any other per-player value (the wallet: lives and coins), kept the same
 * way as hammers: per guest browser or per signed-in account. */
export function loadOwned<T>(name: string, fallback: T): T {
  const owner = currentOwner();
  const key = "browser" in owner ? `gem-garden.${name}.browser.${owner.browser}` : `gem-garden.${name}.account.${owner.sub}`;
  return read<T>(key, fallback);
}

export function saveOwned<T>(name: string, value: T): void {
  const owner = currentOwner();
  const key = "browser" in owner ? `gem-garden.${name}.browser.${owner.browser}` : `gem-garden.${name}.account.${owner.sub}`;
  write(key, value);
}

/** Highest level won, for describing a save in the conflict prompt. */
export function describeProgress(p: Progress): string {
  const won = Object.keys(p).map(Number);
  return won.length === 0 ? "no levels won" : `${won.length} level${won.length === 1 ? "" : "s"} won, up to level ${Math.max(...won)}`;
}

/**
 * Signs in and links this browser to the account. If both this browser's
 * guest progress and the account have progress, `chooseSave` decides which to
 * keep, the way games ask "keep this device's progress or the account's?".
 */
export async function signIn(
  persona: Omit<Account, "token">,
  chooseSave: (device: Progress, account: Progress) => Promise<"device" | "account">,
): Promise<Account> {
  const account: Account = { ...persona, token: await mintToken(persona) };
  const browser = browserId();
  const device = loadProgress({ browser });
  const acct = loadProgress({ sub: account.sub });
  const already = links().some((l) => l.browser_id === browser && l.sub === account.sub);

  let resolution: Link["resolution"];
  if (Object.keys(device).length === 0) {
    resolution = already ? "already_linked" : "carried_over";
  } else if (Object.keys(acct).length === 0) {
    write(progressKey({ sub: account.sub }), device);
    resolution = "carried_over";
  } else {
    const keep = await chooseSave(device, acct);
    if (keep === "device") write(progressKey({ sub: account.sub }), device);
    resolution = keep === "device" ? "kept_device" : "kept_account";
  }
  // Guest progress now lives with the account.
  write(progressKey({ browser }), null);

  if (resolution !== "already_linked") {
    const all = links();
    all.push({ browser_id: browser, sub: account.sub, linked_at: new Date().toISOString(), resolution });
    write(KEYS.links, all);
  }
  write(KEYS.account, account);
  return account;
}

export function signOut(): void {
  write(KEYS.account, null);
}
