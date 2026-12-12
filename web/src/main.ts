// Gem Garden in the browser. Input and HUD live here; the rules run in the
// Rust engine (./engine.ts) and the board only animates what it reports.
//
// It opens on a title screen. A link with ?level=2&seed=12345 skips it and
// opens that exact board.

import { Application } from "pixi.js";
import { BoardView } from "./board";
import { Engine, loadEngine, type GameEvent, type Move, type Pos, type View } from "./engine";
import { COLORS, shapeSvg } from "./tiles";
import * as identity from "./identity";
import { TIPS, mechanicsOn } from "./tips";
import * as audio from "./audio";
import * as economy from "./economy";
import { setSpeed, startTweens } from "./tween";
import "./style.css";

interface LevelFile {
  id: number;
  tier: string;
  json: string;
  moves: number;
  goals: { type: string; color?: number; count?: number; score?: number }[];
}

const files = import.meta.glob("../../engine/levels/*.json", { eager: true, query: "?raw", import: "default" });
const LEVELS: LevelFile[] = Object.values(files)
  .map((raw) => {
    const json = raw as string;
    const obj = JSON.parse(json);
    return { id: obj.id, tier: obj.tier ?? "normal", json, moves: obj.moves, goals: obj.goals };
  })
  .sort((a, b) => a.id - b.id);

const TIER_NAME: Record<string, string> = { hard: "Hard", super_hard: "Super hard" };

/** A small drawn coin (Windows fonts have no coin emoji). */
const COIN = '<span class="coin-icon" aria-label="coins"></span>';

/** Short goal names for the level menus, e.g. "Moss, 30 blue, obstacles". */
function shortGoal(g: LevelFile["goals"][number]): string {
  if (g.type === "clear_jelly") return "Moss";
  if (g.type === "collect_color") return `${g.count} ${COLORS[g.color ?? 0].name.toLowerCase()}`;
  if (g.type === "break_blockers") return "Obstacles";
  if (g.type === "collect_acorns") return `${g.count} acorns`;
  if (g.type === "catch_hummingbirds") return `${g.count} birds`;
  const s = g.score ?? 0;
  return s >= 1000 ? `${s / 1000}k pts` : `${s} pts`;
}

function levelLabel(l: LevelFile): string {
  const tier = TIER_NAME[l.tier] ? ` · ${TIER_NAME[l.tier]}` : "";
  return `Level ${l.id}${tier} · ${l.goals.map(shortGoal).join(", ")}`;
}

const CELL = 64;
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

let app: Application;
let board: BoardView;
let engine: Engine | null = null;
let view: View;
let levelIndex = 0;
let busy = false;
let hammer = false;
let selected: Pos | null = null;
let dragFrom: Pos | null = null;
// A power-up pressed and not dragged: firing it on release is a tap.
let pendingTap: Pos | null = null;
let dragStart = { x: 0, y: 0 };
const log: { move: Move; events: GameEvent[] }[] = [];

function randomSeed(): number {
  return crypto.getRandomValues(new Uint32Array(1))[0];
}

// ------------------------------------------------------------ game flow

/** The board's opening animation; a move waits for it to finish. */
let introDone: Promise<void> = Promise.resolve();

function newGame(index: number, seed = randomSeed()): void {
  levelIndex = Math.max(0, Math.min(LEVELS.length - 1, index));
  engine?.free();
  // A level starts with the hammers the player owns.
  const lv = LEVELS[levelIndex];
  const json = JSON.stringify({ ...JSON.parse(lv.json), hammers: identity.loadHammers() });
  engine = new Engine(json, seed);
  view = engine.view();
  board.build(view);
  app.renderer.resize(board.pixelWidth, board.pixelHeight);
  introDone = board.intro();
  selected = null;
  dragFrom = null;
  pendingTap = null;
  log.length = 0;
  goalsMet = new Set();
  setHammer(false);
  $("overlay").hidden = true;
  $<HTMLSelectElement>("level").value = String(levelIndex);
  $("seed").textContent = String(engine.seed);
  $("tier-badge").textContent = TIER_NAME[lv.tier] ?? "";
  $("tier-badge").className = `tier-badge ${lv.tier}`;
  const url = new URL(location.href);
  url.search = `?level=${LEVELS[levelIndex].id}&seed=${engine.seed}`;
  $<HTMLAnchorElement>("share").href = url.toString();
  updateHud();
  levelIntro();
  // Tips for anything new on this board, once the level banner has gone.
  window.clearTimeout(tipTimer);
  tipTimer = window.setTimeout(showTips, 1800);
  restartHintTimer();
}

let tipTimer: number | undefined;

/** A card explaining the mechanics on this board the player hasn't seen yet. */
function showTips(): void {
  if (!$("game").offsetParent) return;
  const seen = new Set(identity.loadOwned<string[]>("tips_seen", []));
  const fresh = mechanicsOn(view).filter((m) => !seen.has(m));
  if (fresh.length === 0) return;
  $("tip-list").innerHTML = fresh
    .map((m) => `<li>${TIPS[m].icon}<div><b>${TIPS[m].name}</b><span>${TIPS[m].text}</span></div></li>`)
    .join("");
  $("tip").hidden = false;
  identity.saveOwned("tips_seen", [...seen, ...fresh]);
}

async function play(move: Move): Promise<void> {
  if (!engine || busy || view.status !== "in_progress") return;
  busy = true;
  selected = null;
  board.select(null);
  try {
    let events: GameEvent[];
    try {
      events = engine.step(move);
    } catch {
      if (move.type === "swap") {
        audio.sfx.invalid();
        await board.bump(move.a, move.b);
      }
      return;
    }
    log.push({ move, events });
    economy.attemptStarted();
    // The move counter drops the moment the move is made.
    const after = engine.view();
    bumpText("moves", String(after.moves_left));
    if (after.status === "in_progress" && after.moves_left === 5 && view.moves_left === 6) {
      banner(`<div class="banner-title">5 moves left!</div>`, "warn", 1100);
    }
    await introDone;
    // The engine has already applied the move; the animation only shows it.
    // If an animation ever fails or hangs, the board snaps to the engine's
    // state instead of freezing.
    try {
      const cascades = events.filter((e) => e.type === "cascade_end").length;
      await Promise.race([board.play(events), new Promise((r) => setTimeout(r, 15000 + 4000 * cascades))]);
    } catch (err) {
      console.error("board animation failed", err);
    }
    view = engine.view();
    board.reconcile(view);
    updateHud();
    showEvents(move, events);
    identity.saveHammers(view.hammers_left);
    if (view.status === "won") {
      const lv = LEVELS[levelIndex];
      const first = !identity.loadProgress()[lv.id];
      if (first) identity.saveHammers(view.hammers_left + identity.FIRST_WIN_HAMMERS);
      lastPaid = economy.wonLevel(lv.tier, first);
      identity.saveWin(lv.id, view.score);
      updateWallet();
    } else if (view.status !== "in_progress") {
      economy.endAttempt();
      updateWallet();
    }
    if (view.status === "won") await board.celebrate();
    else if (view.status === "lost") await new Promise((r) => setTimeout(r, 450));
    if (view.status !== "in_progress") showOverlay();
  } finally {
    busy = false;
    restartHintTimer();
  }
}

function adjacent(a: Pos, b: Pos): boolean {
  return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) === 1;
}

function setHammer(on: boolean): void {
  hammer = on;
  $("hammer").classList.toggle("active", on);
  document.body.classList.toggle("hammer-mode", on);
}

// ------------------------------------------------------------ title screen

function showTitle(): void {
  const progress = identity.loadProgress();
  const select = $<HTMLSelectElement>("title-level");
  select.innerHTML = LEVELS.map((l, i) => {
    const done = progress[l.id];
    return `<option value="${i}">${levelLabel(l)}${done ? ` ✓ best ${done.best.toLocaleString()}` : ""}</option>`;
  }).join("");
  // Start on the first level not yet won.
  const next = LEVELS.findIndex((l) => !progress[l.id]);
  select.value = String(next >= 0 ? next : levelIndex);
  $("overlay").hidden = true;
  $("game").hidden = true;
  $("title").hidden = false;
  renderAccount();
}

// ------------------------------------------------------------ sign-in

function avatar(a: { name: string; color: string } | null, px = 26): string {
  if (!a) return `<span class="avatar guest" style="width:${px}px;height:${px}px">?</span>`;
  const initials = a.name.split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
  return `<span class="avatar" style="width:${px}px;height:${px}px;background:${a.color}">${initials}</span>`;
}

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);

function renderAccount(): void {
  const a = identity.currentAccount();
  $("account-chip").innerHTML = a ? `${avatar(a, 22)} ${esc(a.given_name)}` : `${avatar(null, 22)} Guest`;
  $("title-account").innerHTML = a
    ? `${avatar(a)} <span>Hi ${esc(a.given_name)}!</span> <button id="title-switch" class="link-button">Switch</button> <button id="title-signout" class="link-button">Sign out</button>`
    : `<span>Playing as a guest.</span> <button id="title-signin" class="link-button">Sign in</button> <span class="small">to keep progress with an account</span>`;
  document.getElementById("title-signin")?.addEventListener("click", openSignIn);
  document.getElementById("title-switch")?.addEventListener("click", openSignIn);
  document.getElementById("title-signout")?.addEventListener("click", () => {
    identity.signOut();
    afterIdentityChange();
  });
  renderIdentityPanel();
}

function renderIdentityPanel(): void {
  const a = identity.currentAccount();
  const info = {
    browser_id: identity.browserId(),
    session_id: identity.sessionId,
    account: a ? { sub: a.sub, email: a.email } : null,
    token_claims: a ? identity.decodeClaims(a.token) : null,
    links: identity.links(),
  };
  $("identity").textContent = JSON.stringify(info, null, 1);
}

function afterIdentityChange(): void {
  economy.settleAbandoned();
  if (!$("title").hidden) showTitle();
  else renderAccount();
}

function openSignIn(): void {
  const a = identity.currentAccount();
  $("signed-in-as").innerHTML = a
    ? `<p>Signed in as <b>${esc(a.name)}</b> (${esc(a.email)}). <button id="modal-signout" class="link-button">Sign out</button></p>`
    : "";
  document.getElementById("modal-signout")?.addEventListener("click", () => {
    identity.signOut();
    $("signin").hidden = true;
    afterIdentityChange();
  });
  $("personas").innerHTML = identity.PERSONAS.map(
    (p, i) =>
      `<button class="persona" data-i="${i}" ${a?.sub === p.sub ? "disabled" : ""}>${avatar(p, 32)}<span><b>${esc(p.name)}</b><br><span class="small">${esc(p.email)}</span></span></button>`,
  ).join("");
  $("personas")
    .querySelectorAll<HTMLButtonElement>(".persona")
    .forEach((b) => b.addEventListener("click", () => void finishSignIn(identity.PERSONAS[Number(b.dataset.i)])));
  $<HTMLInputElement>("new-name").value = "";
  $("signin").hidden = false;
}

async function finishSignIn(persona: Omit<identity.Account, "token">): Promise<void> {
  $("signin").hidden = true;
  if (identity.currentAccount()) identity.signOut();
  await identity.signIn(persona, (device, account) => {
    $("conflict-text").textContent =
      `This browser has guest progress (${identity.describeProgress(device)}), and ${persona.given_name}'s account ` +
      `already has progress (${identity.describeProgress(account)}).`;
    $("conflict").hidden = false;
    return new Promise((resolve) => {
      $("keep-device").onclick = () => {
        $("conflict").hidden = true;
        resolve("device");
      };
      $("keep-account").onclick = () => {
        $("conflict").hidden = true;
        resolve("account");
      };
    });
  });
  afterIdentityChange();
}

/** Leaving now would quit a level under way. */
function quitting(): boolean {
  return inLevel() && economy.inAttempt();
}

let onQuit: (() => void) | null = null;

function confirmQuit(then: () => void): void {
  const w = economy.wallet();
  $("quit-text").textContent = `You'll lose a life: ❤ ${w.lives} → ${Math.max(0, w.lives - 1)}.`;
  onQuit = then;
  $("quit").hidden = false;
}

function leaveToMenu(): void {
  if (busy) return;
  if (quitting()) confirmQuit(leaveToMenu);
  else showTitle();
}

function startLevel(index: number, seed?: number): void {
  if (!economy.canStartLevel()) {
    showNoLives();
    return;
  }
  $("title").hidden = true;
  $("game").hidden = false;
  tryNewGame(index, seed);
}

/** Starting a level is free but needs a life. Leaving one under way is a
 * quit and costs a life, so ask first. */
function tryNewGame(index: number, seed?: number): boolean {
  if (quitting()) {
    confirmQuit(() => tryNewGame(index, seed));
    return false;
  }
  if (!economy.canStartLevel()) {
    showNoLives();
    return false;
  }
  lastPaid = 0;
  newGame(index, seed);
  updateWallet();
  return true;
}

// ------------------------------------------------------------ lives, coins, store

let lastPaid = 0;

function clock(ms: number): string {
  const s = Math.ceil(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function updateWallet(): void {
  const w = economy.wallet();
  const next = economy.msToNextLife();
  $("lives").textContent = `❤ ${w.lives}`;
  $("life-timer").textContent = next === null ? "full" : clock(next);
  $("coins").innerHTML = `${COIN}${w.coins.toLocaleString()}`;
  if (!$("no-lives").hidden) {
    $("no-lives-timer").textContent = next === null ? "now" : clock(next);
    if (w.lives > 0) $("no-lives").hidden = true;
  }
  if (!$("store").hidden) renderStore();
}

function inLevel(): boolean {
  return !$("game").hidden && !!engine && view?.status === "in_progress";
}

function renderStore(): void {
  const w = economy.wallet();
  const refill = $<HTMLButtonElement>("buy-refill");
  refill.disabled = w.lives >= economy.MAX_LIVES || w.coins < economy.REFILL_COINS;
  refill.innerHTML = w.lives >= economy.MAX_LIVES ? "Lives are full" : `Refill ❤ to ${economy.MAX_LIVES} · ${COIN}${economy.REFILL_COINS}`;
  const hammers = $<HTMLButtonElement>("buy-hammers");
  hammers.disabled = w.coins < economy.HAMMER_PACK.coins || inLevel();
  hammers.innerHTML = `${economy.HAMMER_PACK.hammers} 🔨 hammers · ${COIN}${economy.HAMMER_PACK.coins}`;
  $("hammer-note").hidden = !inLevel();
  $("store-hammers-owned").textContent = `You have ${identity.loadHammers()}.`;
  $("store-balance").innerHTML = `You have ${COIN}${w.coins.toLocaleString()} and ❤ ${w.lives}.`;
}

function openStore(): void {
  $("no-lives").hidden = true;
  renderStore();
  $("store").hidden = false;
}

function showNoLives(): void {
  updateWallet();
  const w = economy.wallet();
  $<HTMLButtonElement>("no-lives-refill").disabled = w.coins < economy.REFILL_COINS;
  $("no-lives-refill").innerHTML = `Refill ❤ to ${economy.MAX_LIVES} · ${COIN}${economy.REFILL_COINS}`;
  $("no-lives").hidden = false;
  updateWallet();
}

/** A simple leaf for the title screen's drifting background. */
function leafSvg(i: number, px: number): string {
  const fills = ["#8dc63f", "#3fae49", "#7cb83a", "#f2c14e"];
  const f = fills[i % fills.length];
  return `<svg width="${px}" height="${px}" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 17 C3 8 9 3 17 3 C17 11 12 17 3 17 Z" fill="${f}" stroke="#2f7d32" stroke-width="1.2"/><path d="M3 17 L13 7" stroke="#2f7d32" stroke-width="1"/></svg>`;
}

function decorateTitle(): void {
  document.querySelector(".logo-gems")!.innerHTML = [0, 1, 2, 3]
    .map((c, i) => `<span style="animation-delay:${i * 0.15}s">${shapeSvg(c, 44)}</span>`)
    .join("");
  const floaters: string[] = [];
  for (let i = 0; i < 18; i++) {
    const left = (i * 53) % 100;
    const delay = -((i * 1.7) % 14);
    const dur = 12 + (i % 5) * 2;
    const size = 18 + (i % 4) * 8;
    floaters.push(
      `<span style="left:${left}%;animation-delay:${delay}s;animation-duration:${dur}s">${leafSvg(i, size)}</span>`,
    );
  }
  document.querySelector(".floaters")!.innerHTML = floaters.join("");
}

// ------------------------------------------------------------ input

// A swap only happens when the pointer is released. While dragging, the two
// tiles lean toward each other; dragging back (or releasing off the board)
// undoes it. That matters most on phones, where players test a swap before
// committing to it.

let dragTarget: Pos | null = null;

function onDown(x: number, y: number): void {
  if (busy) return;
  restartHintTimer();
  board.showHint(null);
  const p = board.cellAt(x, y);
  if (!p) return;
  if (hammer) {
    setHammer(false);
    void play({ type: "hammer", cell: p });
    return;
  }
  if (selected && adjacent(selected, p) && view.board[p[0]][p[1]].tile) {
    // Second tap on a neighbor: show the swap, play it on release.
    dragFrom = selected;
    dragTarget = p;
    pendingTap = null;
    dragStart = board.centerOf(selected);
    board.preview(selected, p);
    return;
  }
  const t = view.board[p[0]][p[1]].tile;
  pendingTap = t && t.special !== "none" && t.special !== "acorn" ? p : null;
  selected = p;
  board.select(p);
  dragFrom = p;
  dragTarget = null;
  dragStart = { x, y };
}

function onMove(x: number, y: number): void {
  if (!dragFrom && !busy && engine && view.status === "in_progress") board.hoverAt(board.cellAt(x, y));
  if (!dragFrom || busy) return;
  board.hoverAt(null);
  const dx = x - dragStart.x;
  const dy = y - dragStart.y;
  const dist = Math.max(Math.abs(dx), Math.abs(dy));
  // The target is the neighbor under the pointer, or else the neighbor in
  // the direction of the drag once it's far enough. Back near the starting
  // tile, there's no target (undo).
  let to: Pos | null = null;
  const under = board.cellAt(x, y);
  if (under && adjacent(dragFrom, under) && view.board[under[0]][under[1]].tile) {
    to = under;
  } else if (dist >= CELL * 0.35) {
    const cand: Pos =
      Math.abs(dx) > Math.abs(dy)
        ? [dragFrom[0], dragFrom[1] + Math.sign(dx)]
        : [dragFrom[0] + Math.sign(dy), dragFrom[1]];
    const onBoard = cand[0] >= 0 && cand[1] >= 0 && cand[0] < board.rows && cand[1] < board.cols;
    if (onBoard && view.board[cand[0]][cand[1]].tile) to = cand;
  }
  // A tap is a press and release on the same tile. Leaving the tile or
  // pulling toward a neighbor makes it a drag, so a power-up being dragged
  // never fires on release (jitter inside the tile still counts as a tap).
  if (to || !under || under.join() !== dragFrom.join()) pendingTap = null;
  if ((to?.join() ?? "") !== (dragTarget?.join() ?? "")) {
    dragTarget = to;
    board.preview(to ? dragFrom : null, to);
  }
}

function onUp(): void {
  const from = dragFrom;
  const to = dragTarget;
  const tap = pendingTap;
  dragFrom = null;
  dragTarget = null;
  pendingTap = null;
  if (busy) return;
  if (from && to) {
    board.commitPreview();
    void play({ type: "swap", a: from, b: to });
  } else if (tap) {
    void play({ type: "tap", cell: tap });
  }
}

/** Released off the board: undo whatever was being dragged. */
function onCancel(): void {
  if (dragTarget) board.preview(null, null);
  dragFrom = null;
  dragTarget = null;
  pendingTap = null;
}

// ------------------------------------------------------------ hints

// After a few seconds without a move, the game points out a swap, as most
// match-3 games do. Any input resets the timer.
const IDLE_HINT_MS = 6000;
let hintTimer: number | undefined;

function showHintNow(): void {
  if (!engine || busy || view.status !== "in_progress") return;
  const swaps = engine.legalSwaps().filter((m) => m.type === "swap");
  const m = swaps[Math.floor(Math.random() * swaps.length)];
  if (m && m.type === "swap") board.showHint([m.a, m.b]);
}

function restartHintTimer(): void {
  window.clearTimeout(hintTimer);
  hintTimer = window.setTimeout(() => {
    if (!$("game").hidden && !dragFrom) showHintNow();
  }, IDLE_HINT_MS);
}

// ------------------------------------------------------------ HUD

let goalsMet = new Set<number>();

// Small goal icons, drawn to match the board's art.
const ICON = {
  moss: `<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="3" y="3" width="24" height="24" rx="6" fill="#e8b84a" stroke="#9a6a10" stroke-width="2"/><circle cx="10" cy="10" r="2" fill="#fff0b8"/><circle cx="20" cy="9" r="1.7" fill="#fff0b8"/><circle cx="14" cy="17" r="2.2" fill="#fff0b8"/><circle cx="21" cy="21" r="1.8" fill="#fff0b8"/><circle cx="8" cy="22" r="1.6" fill="#fff0b8"/></svg>`,
  obstacles: `<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="2" y="9" width="24" height="12" rx="6" fill="#a66a35" stroke="#5a3416" stroke-width="2"/><ellipse cx="24" cy="15" rx="4.5" ry="6" fill="#e2b77a" stroke="#5a3416" stroke-width="2"/><ellipse cx="24" cy="15" rx="2" ry="2.8" fill="none" stroke="#a66a35" stroke-width="1.4"/><line x1="6" y1="13" x2="15" y2="13" stroke="#7a4a20" stroke-width="1.4" stroke-linecap="round"/></svg>`,
  acorn: `<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><path d="M8 13h14v3a7 8 0 0 1-14 0z" fill="#d9a45c" stroke="#6e4420" stroke-width="2"/><path d="M6 13a9 6 0 0 1 18 0z" fill="#7a4a20" stroke="#4a2a10" stroke-width="2"/><line x1="15" y1="7" x2="16" y2="3" stroke="#4a2a10" stroke-width="2" stroke-linecap="round"/></svg>`,
  bird: `<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><ellipse cx="14" cy="17" rx="8" ry="5.5" fill="#2fa36b" stroke="#14532f" stroke-width="2"/><circle cx="20" cy="13" r="4" fill="#2fa36b" stroke="#14532f" stroke-width="2"/><line x1="23.5" y1="12" x2="29" y2="10" stroke="#3a2a1a" stroke-width="1.8" stroke-linecap="round"/><path d="M10 15l-6-7 9 4z" fill="#7fd1a8" stroke="#14532f" stroke-width="1.5"/><circle cx="20.5" cy="12" r="1" fill="#111"/></svg>`,
  hammer: `<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="12" height="7" rx="2" fill="#d9dee3" stroke="#3a3f45" stroke-width="1.8" transform="rotate(-30 9 7.5)"/><line x1="11" y1="11" x2="19" y2="21" stroke="#8a5a2b" stroke-width="3.2" stroke-linecap="round"/></svg>`,
  bulb: `<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z" fill="#ffe27a" stroke="#8a6a00" stroke-width="1.8"/><rect x="9" y="17.5" width="6" height="3" rx="1" fill="#d9dee3" stroke="#3a3f45" stroke-width="1.4"/></svg>`,
};

// ------------------------------------------------------------ juice

const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

/** A point on the board, in page coordinates. */
function boardToPage(x: number, y: number): [number, number] {
  const r = app.canvas.getBoundingClientRect();
  const k = r.width / board.pixelWidth;
  return [r.left + x * k, r.top + y * k];
}

let flyers = 0;

function flyToGoalOf(type: string, icon: string, x: number, y: number): void {
  const i = view.goals.findIndex((g) => g.type === type);
  if (i >= 0) flyToGoal(i, icon, x, y);
}

/** A collected piece arcs from the board to its goal card; the card's
 * count ticks down and bumps as it lands. */
function flyToGoal(goal: number, icon: string, x: number, y: number): void {
  const card = $("goals").children[goal] as HTMLElement | undefined;
  if (!card) return;
  const land = () => {
    const count = card.querySelector(".gcount");
    if (count && /^\d+$/.test(count.textContent ?? "")) count.textContent = String(Math.max(0, Number(count.textContent) - 1));
    card.classList.remove("bump");
    void card.offsetWidth;
    card.classList.add("bump");
    audio.sfx.collect();
  };
  if (flyers > 36 || reducedMotion) {
    window.setTimeout(land, 300);
    return;
  }
  const [sx, sy] = boardToPage(x, y);
  const target = (card.querySelector(".gicon") ?? card).getBoundingClientRect();
  const dx = target.left + target.width / 2 - sx;
  const dy = target.top + target.height / 2 - sy;
  const el = document.createElement("div");
  el.className = "flyer";
  el.innerHTML = icon;
  el.style.left = `${sx + window.scrollX}px`;
  el.style.top = `${sy + window.scrollY}px`;
  document.body.appendChild(el);
  flyers++;
  const lift = -50 - Math.random() * 40;
  const anim = el.animate(
    [
      { transform: "translate(-50%, -50%) scale(1)" },
      { transform: `translate(calc(-50% + ${dx * 0.3}px), calc(-50% + ${dy * 0.3 + lift}px)) scale(1.4)`, offset: 0.35 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(0.85)` },
    ],
    { duration: 560 + Math.random() * 160, delay: Math.random() * 80, easing: "cubic-bezier(0.45, 0, 0.6, 1)", fill: "both" },
  );
  anim.onfinish = () => {
    el.remove();
    flyers--;
    land();
  };
}

// Big cascades get a word of praise over the board.
const PRAISE = ["", "", "Sweet!", "Lovely!", "Blooming!", "Garden party!"];

function praise(cascade: number): void {
  // Past the top word, every further cascade adds an exclamation point.
  const extra = Math.max(0, cascade - (PRAISE.length - 1));
  const word = PRAISE[Math.min(cascade, PRAISE.length - 1)] + "!".repeat(Math.min(extra, 12));
  const el = $("praise");
  el.textContent = word;
  el.className = `praise level-${Math.min(cascade, 5)}`;
  el.hidden = false;
  void el.offsetWidth;
  el.classList.add("show");
  audio.sfx.praise(cascade - 2);
  window.clearTimeout(praiseTimer);
  praiseTimer = window.setTimeout(() => (el.hidden = true), 1100);
}
let praiseTimer: number | undefined;

/** A banner over the board for a moment: the level and its goals, or a warning. */
function banner(html: string, kind: "intro" | "warn", ms: number): void {
  const el = $("banner");
  el.innerHTML = html;
  el.className = `banner ${kind}`;
  el.hidden = false;
  void el.offsetWidth;
  el.classList.add("show");
  window.clearTimeout(bannerTimer);
  bannerTimer = window.setTimeout(() => {
    el.classList.remove("show");
    el.classList.add("leave");
    bannerTimer = window.setTimeout(() => (el.hidden = true), 400);
  }, ms);
}
let bannerTimer: number | undefined;

function levelIntro(): void {
  const lv = LEVELS[levelIndex];
  banner(
    `<div class="banner-title">Level ${lv.id}</div><ul class="result-goals">${goalCards()}</ul>`,
    "intro",
    1500,
  );
}

/** The score rolls up to its new value instead of jumping. */
let shownScore = 0;
let scoreFrame = 0;
function countUp(to: number): void {
  const el = $("score");
  cancelAnimationFrame(scoreFrame);
  const from = to < shownScore || reducedMotion ? to : shownScore;
  if (from === to) {
    shownScore = to;
    el.textContent = to.toLocaleString();
    return;
  }
  const start = performance.now();
  const ms = Math.min(900, 250 + (to - from) / 8);
  el.classList.remove("bump");
  void el.offsetWidth;
  el.classList.add("bump");
  const step = (now: number) => {
    const t = Math.min(1, (now - start) / ms);
    shownScore = Math.round(from + (to - from) * (1 - Math.pow(1 - t, 3)));
    el.textContent = shownScore.toLocaleString();
    if (t < 1) scoreFrame = requestAnimationFrame(step);
  };
  scoreFrame = requestAnimationFrame(step);
}

/** Sets a counter's text and bumps it when the value changes. */
function bumpText(id: string, text: string): void {
  const el = $(id);
  if (el.textContent === text) return;
  const had = el.textContent !== "" && el.textContent !== "0";
  el.textContent = text;
  if (!had) return;
  el.classList.remove("bump");
  void el.offsetWidth;
  el.classList.add("bump");
}

/** The goals as cards: an icon and how many are left, ticked when done. */
function goalCards(): string {
  return view.goals
    .map((g) => {
      let icon = "";
      let left = 0;
      let what = "";
      if (g.type === "clear_jelly") [icon, left, what] = [ICON.moss, g.jelly_left, "moss to clear"];
      else if (g.type === "collect_color")
        [icon, left, what] = [shapeSvg(g.color, 30), Math.max(0, g.count - g.collected), `${COLORS[g.color]?.name.toLowerCase() ?? ""} gems to collect`];
      else if (g.type === "break_blockers") [icon, left, what] = [ICON.obstacles, g.left, "obstacles to clear"];
      else if (g.type === "collect_acorns") [icon, left, what] = [ICON.acorn, Math.max(0, g.count - g.collected), "acorns to bring down"];
      else if (g.type === "catch_hummingbirds") [icon, left, what] = [ICON.bird, Math.max(0, g.count - g.caught), "hummingbirds to catch"];
      else [icon, left, what] = ["★", Math.max(0, g.score - view.score), "points to score"];
      return `<li class="goal${g.met ? " met" : ""}" title="${left} ${what}"><span class="gicon">${icon}</span><span class="gcount">${g.met ? "✓" : left}</span></li>`;
    })
    .join("");
}

/** The storm warning under the goals: moves until the nearest cloud breaks. */
function stormLine(): string {
  let least = Infinity;
  for (const row of view.board) for (const cell of row) if (cell.tile?.storm) least = Math.min(least, cell.tile.storm);
  if (!Number.isFinite(least)) return "";
  const when = least === 1 ? "breaks after this move" : `breaks in <b>${least}</b> moves`;
  return `<li class="storm${least <= 3 ? " danger" : ""}">⚡ Storm ${when}</li>`;
}

function updateHud(): void {
  bumpText("moves", String(view.moves_left));
  $("moves").classList.toggle("low", view.status === "in_progress" && view.moves_left <= 5);
  $("hammer").innerHTML = `${ICON.hammer}<span>Hammer</span><b class="count">${view.hammers_left}</b>`;
  $("hint").innerHTML = `${ICON.bulb}<span>Hint</span>`;
  $<HTMLButtonElement>("hammer").disabled = view.hammers_left === 0;
  if (view.hammers_left === 0 && hammer) setHammer(false);
  countUp(view.score);
  const newlyMet = view.goals.map((g, i) => (g.met && !goalsMet.has(i) ? i : -1)).filter((i) => i >= 0);
  view.goals.forEach((g, i) => g.met && goalsMet.add(i));
  const before = [...$("goals").querySelectorAll(".gcount")].map((e) => e.textContent);
  $("goals").innerHTML = goalCards() + stormLine();
  // A goal whose count just changed gives a little bump.
  $("goals").querySelectorAll(".gcount").forEach((e, i) => {
    if (before[i] !== undefined && before[i] !== e.textContent) e.parentElement?.classList.add("bump");
  });
  for (const i of newlyMet) $("goals").children[i]?.classList.add("just-met");
}

function showEvents(move: Move, events: GameEvent[]): void {
  const cascades = events.filter((e) => e.type === "cascade_end").length;
  $("events-summary").textContent = `Last move's events (${events.length} events, ${cascades} cascade${cascades === 1 ? "" : "s"})`;
  $("events").textContent = JSON.stringify({ move, events }, null, 1);
}

function showOverlay(): void {
  const won = view.status === "won";
  $("overlay").classList.toggle("won", won);
  $("overlay").classList.toggle("lost", !won);
  $("overlay-goals").innerHTML = goalCards();
  // Confetti for a win: pieces in the gem colors, each with its own fall.
  const conf = $("overlay").querySelector<HTMLElement>(".confetti")!;
  conf.innerHTML = won
    ? Array.from({ length: 60 }, (_, i) => {
        const c = ["#e5484d", "#3e7bfa", "#30a46c", "#f5c518", "#ffffff", "#f7853b"][i % 6];
        const left = Math.random() * 100;
        const delay = Math.random() * 0.6;
        const dur = 1.8 + Math.random() * 1.4;
        const spin = Math.random() < 0.5 ? -1 : 1;
        return `<i style="left:${left}%;background:${c};animation-delay:${delay}s;animation-duration:${dur}s;--spin:${spin}"></i>`;
      }).join("")
    : "";
  $("overlay-title").textContent = won ? "Level complete!" : view.lost_to_storm ? "The storm broke" : view.stuck ? "The garden is overgrown" : "Out of moves";
  const w = economy.wallet();
  $("overlay-text").innerHTML = won
    ? `Score ${view.score.toLocaleString()} with ${view.moves_left} moves to spare.` +
      (lastPaid ? ` First win: +${COIN}${lastPaid}.` : "")
    : `Score ${view.score.toLocaleString()}. You lost a life: ❤ ${w.lives} left.`;
  $("next").hidden = !won || levelIndex >= LEVELS.length - 1;
  // After a loss, trying again is the main choice.
  $("again").classList.toggle("primary", !won);
  $("again").textContent = won ? "Play again" : "Try again";
  $("overlay").hidden = false;
  if (won) audio.sfx.win();
  else audio.sfx.lose();
}

function downloadLog(): void {
  if (!engine) return;
  const record = {
    rules_version: view.rules_version,
    level: LEVELS[levelIndex].id,
    seed: engine.seed,
    moves: log.map((l) => l.move),
    final: { score: view.score, status: view.status, moves_left: view.moves_left },
    state_hash: engine.stateHash(),
  };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }));
  a.download = `gem-garden-level${record.level}-seed${record.seed}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

// ------------------------------------------------------------ start

async function main(): Promise<void> {
  const rules = await loadEngine();
  $("rules").textContent = `rules v${rules}`;

  app = new Application();
  await app.init({ width: 600, height: 600, backgroundAlpha: 0, antialias: true, resolution: devicePixelRatio, autoDensity: true });
  $("stage").appendChild(app.canvas);
  startTweens(app.ticker);
  board = new BoardView(CELL);
  board.hooks = {
    cleared: (t, x, y) => {
      if (t.special !== "none") return;
      const i = view.goals.findIndex((g) => g.type === "collect_color" && g.color === t.color);
      if (i >= 0) flyToGoal(i, shapeSvg(t.color, 30), x, y);
    },
    moss: (x, y) => flyToGoalOf("clear_jelly", ICON.moss, x, y),
    obstacle: (_kind, x, y) => flyToGoalOf("break_blockers", ICON.obstacles, x, y),
    acorn: (x, y) => flyToGoalOf("collect_acorns", ICON.acorn, x, y),
    bird: (x, y) => flyToGoalOf("catch_hummingbirds", ICON.bird, x, y),
    cascade: (n) => praise(n),
  };
  app.stage.addChild(board);

  board.on("pointerdown", (e) => {
    const p = e.getLocalPosition(board);
    onDown(p.x, p.y);
  });
  board.on("globalpointermove", (e) => {
    const p = e.getLocalPosition(board);
    onMove(p.x, p.y);
  });
  board.on("pointerup", onUp);
  board.on("pointerupoutside", onCancel);

  const select = $<HTMLSelectElement>("level");
  select.innerHTML = LEVELS.map(
    (l, i) => `<option value="${i}">${levelLabel(l)}</option>`,
  ).join("");
  select.addEventListener("change", () => {
    const want = Number(select.value);
    select.value = String(levelIndex);
    tryNewGame(want);
  });
  $("new").addEventListener("click", () => !busy && tryNewGame(levelIndex));
  $("account-chip").addEventListener("click", openSignIn);
  $("signin-cancel").addEventListener("click", () => ($("signin").hidden = true));
  $("new-persona").addEventListener("submit", (e) => {
    e.preventDefault();
    const name = $<HTMLInputElement>("new-name").value;
    if (name.trim()) void finishSignIn(identity.newPersona(name));
  });
  $("clear-identity").addEventListener("click", () => {
    identity.clearBrowserIdentity();
    afterIdentityChange();
  });
  // Sound: browsers allow audio only after the first click or tap.
  document.addEventListener("pointerdown", () => audio.unlock(), { capture: true });
  const syncAudio = () => {
    $("music-toggle").classList.toggle("off", !audio.settings.music);
    $("sfx-toggle").classList.toggle("off", !audio.settings.sfx);
    $("music-toggle").setAttribute("aria-pressed", String(audio.settings.music));
    $("music-toggle").title = `Music ${audio.settings.music ? "on" : "off"}: “${audio.trackName()}”`;
    $("jukebox").title = `Next song (now playing “${audio.trackName()}”)`;
    $("sfx-toggle").setAttribute("aria-pressed", String(audio.settings.sfx));
  };
  syncAudio();
  // The jukebox: the next song, in order.
  let nowPlayingTimer: number | undefined;
  $("jukebox").addEventListener("click", () => {
    audio.unlock();
    const name = audio.nextTrack();
    syncAudio();
    const tag = $("now-playing");
    tag.textContent = `♪ ${name}`;
    tag.hidden = false;
    tag.style.animation = "none";
    void tag.offsetWidth; // restart the fade
    tag.style.animation = "";
    window.clearTimeout(nowPlayingTimer);
    nowPlayingTimer = window.setTimeout(() => (tag.hidden = true), 2400);
  });
  $("music-toggle").addEventListener("click", () => {
    audio.setMusic(!audio.settings.music);
    syncAudio();
  });
  $("sfx-toggle").addEventListener("click", () => {
    audio.setSfx(!audio.settings.sfx);
    syncAudio();
  });
  $("play").addEventListener("click", () => startLevel(Number($<HTMLSelectElement>("title-level").value)));
  $("menu").addEventListener("click", leaveToMenu);
  $("tip-ok").addEventListener("click", () => {
    $("tip").hidden = true;
    restartHintTimer();
  });
  $("reset-tips").addEventListener("click", () => {
    identity.saveOwned("tips_seen", []);
    showTips();
  });
  $("quit-yes").addEventListener("click", () => {
    $("quit").hidden = true;
    economy.endAttempt();
    updateWallet();
    const then = onQuit;
    onQuit = null;
    then?.();
  });
  $("quit-no").addEventListener("click", () => {
    $("quit").hidden = true;
    onQuit = null;
  });
  $("to-menu").addEventListener("click", showTitle);
  $("again").addEventListener("click", () => tryNewGame(levelIndex));
  $("next").addEventListener("click", () => tryNewGame(levelIndex + 1));
  $("store-open").addEventListener("click", openStore);
  $("store-close").addEventListener("click", () => ($("store").hidden = true));
  $("buy-refill").addEventListener("click", () => {
    if (economy.refillLives()) audio.sfx.created();
    updateWallet();
  });
  $("buy-hammers").addEventListener("click", () => {
    if (economy.buyHammers()) audio.sfx.created();
    updateWallet();
  });
  $("coin-packs").innerHTML = economy.COIN_PACKS.map(
    (p) => `<button class="coin-pack" data-pack="${p.id}">${COIN}${p.coins.toLocaleString()}<br><b>${p.price}</b></button>`,
  ).join("");
  $("coin-packs")
    .querySelectorAll<HTMLButtonElement>(".coin-pack")
    .forEach((btn) =>
      btn.addEventListener("click", () => {
        if (economy.buyCoinsDemo(btn.dataset.pack!)) audio.sfx.win();
        updateWallet();
      }),
    );
  $("no-lives-refill").addEventListener("click", () => {
    if (economy.refillLives()) {
      audio.sfx.created();
      $("no-lives").hidden = true;
    }
    updateWallet();
  });
  $("no-lives-store").addEventListener("click", openStore);
  $("no-lives-close").addEventListener("click", () => ($("no-lives").hidden = true));
  economy.settleAbandoned();
  updateWallet();
  window.setInterval(updateWallet, 1000);
  $("hammer").addEventListener("click", () => !busy && setHammer(!hammer));
  $("hint").addEventListener("click", showHintNow);
  $("download").addEventListener("click", downloadLog);
  $<HTMLInputElement>("fast").addEventListener("change", (e) =>
    setSpeed((e.target as HTMLInputElement).checked ? 0.35 : 1),
  );
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      setHammer(false);
      selected = null;
      board.select(null);
    }
  });

  decorateTitle();
  renderAccount();
  // A link with ?level=&seed= opens that exact board; otherwise the title screen.
  const params = new URLSearchParams(location.search);
  const seed = params.get("seed");
  if (seed !== null) {
    const id = Number(params.get("level") ?? LEVELS[0].id);
    startLevel(Math.max(0, LEVELS.findIndex((l) => l.id === id)), Number(seed) >>> 0);
  } else {
    showTitle();
  }

  // For automated tests and curious readers: window.gemGarden.
  Object.assign(window, { gemGarden: { play, startLevel, showTitle, identity, view: () => view, engine: () => engine, board: () => board } });
}

main().catch((err) => {
  $("stage").textContent = `Couldn't start the game: ${err}`;
  console.error(err);
});
