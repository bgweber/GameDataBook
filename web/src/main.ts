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
import { setSpeed, startTweens } from "./tween";
import "./style.css";

interface LevelFile {
  id: number;
  sandbox?: boolean;
  json: string;
  moves: number;
  goals: { type: string; color?: number; count?: number; score?: number }[];
}

const files = import.meta.glob("../../engine/levels/*.json", { eager: true, query: "?raw", import: "default" });
const LEVELS: LevelFile[] = Object.values(files)
  .map((raw) => {
    const json = raw as string;
    const obj = JSON.parse(json);
    return { id: obj.id, json, moves: obj.moves, goals: obj.goals };
  })
  .sort((a, b) => a.id - b.id);

// The Sandbox: level 1's board with no goals and unlimited moves and
// hammers, for trying out the rules. Listed last, as level id 0.
{
  const first = JSON.parse(LEVELS[0].json);
  const sandbox = { ...first, id: 0, goals: [], sandbox: true };
  LEVELS.push({ id: 0, sandbox: true, json: JSON.stringify(sandbox), moves: first.moves, goals: [] });
}

function levelLabel(l: LevelFile): string {
  if (l.sandbox) return "Sandbox: level 1 board, no goals, unlimited moves";
  return `Level ${l.id}: ${l.goals.map(goalText).join(" + ").replace(/<[^>]+>/g, "").trim()}`;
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

function goalText(g: LevelFile["goals"][number]): string {
  if (g.type === "clear_jelly") return "Clear the jelly";
  if (g.type === "collect_color") {
    const st = COLORS[g.color ?? 0];
    return `Collect ${g.count} ${st.name.toLowerCase()} ${st.shape}s`;
  }
  return `Score ${g.score}`;
}

// ------------------------------------------------------------ game flow

function newGame(index: number, seed = randomSeed()): void {
  levelIndex = Math.max(0, Math.min(LEVELS.length - 1, index));
  engine?.free();
  engine = new Engine(LEVELS[levelIndex].json, seed);
  view = engine.view();
  board.build(view);
  app.renderer.resize(board.pixelWidth, board.pixelHeight);
  selected = null;
  dragFrom = null;
  pendingTap = null;
  log.length = 0;
  setHammer(false);
  $("overlay").hidden = true;
  $<HTMLSelectElement>("level").value = String(levelIndex);
  $("seed").textContent = String(engine.seed);
  const url = new URL(location.href);
  url.search = `?level=${LEVELS[levelIndex].id}&seed=${engine.seed}`;
  $<HTMLAnchorElement>("share").href = url.toString();
  updateHud();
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
      if (move.type === "swap") await board.bump(move.a, move.b);
      return;
    }
    log.push({ move, events });
    await board.play(events);
    view = engine.view();
    board.reconcile(view);
    updateHud();
    showEvents(move, events);
    if (view.status === "won") identity.saveWin(LEVELS[levelIndex].id, view.score);
    if (view.status !== "in_progress") showOverlay();
  } finally {
    busy = false;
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
  const next = LEVELS.findIndex((l) => !l.sandbox && !progress[l.id]);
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

function startLevel(index: number, seed?: number): void {
  $("title").hidden = true;
  $("game").hidden = false;
  newGame(index, seed);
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

function onDown(x: number, y: number): void {
  if (busy) return;
  const p = board.cellAt(x, y);
  if (!p) return;
  if (hammer) {
    setHammer(false);
    void play({ type: "hammer", cell: p });
    return;
  }
  if (selected && adjacent(selected, p)) {
    const from = selected;
    void play({ type: "swap", a: from, b: p });
    return;
  }
  const t = view.board[p[0]][p[1]].tile;
  pendingTap = t && t.special !== "none" ? p : null;
  selected = p;
  board.select(p);
  dragFrom = p;
  dragStart = { x, y };
}

function onUp(): void {
  dragFrom = null;
  const p = pendingTap;
  pendingTap = null;
  if (p && !busy) void play({ type: "tap", cell: p });
}

function onMove(x: number, y: number): void {
  if (!dragFrom || busy) return;
  const dx = x - dragStart.x;
  const dy = y - dragStart.y;
  if (Math.max(Math.abs(dx), Math.abs(dy)) < CELL * 0.4) return;
  const to: Pos =
    Math.abs(dx) > Math.abs(dy)
      ? [dragFrom[0], dragFrom[1] + Math.sign(dx)]
      : [dragFrom[0] + Math.sign(dy), dragFrom[1]];
  const from = dragFrom;
  dragFrom = null;
  pendingTap = null;
  if (to[0] < 0 || to[1] < 0 || to[0] >= board.rows || to[1] >= board.cols) return;
  void play({ type: "swap", a: from, b: to });
}

// ------------------------------------------------------------ HUD

function updateHud(): void {
  $("moves").textContent = view.sandbox ? "∞" : String(view.moves_left);
  const hammers = view.sandbox ? "∞" : String(view.hammers_left);
  $("hammer").textContent = `🔨 Hammer ×${hammers}`;
  $<HTMLButtonElement>("hammer").disabled = !view.sandbox && view.hammers_left === 0;
  if (!view.sandbox && view.hammers_left === 0 && hammer) setHammer(false);
  $("score").textContent = view.score.toLocaleString();
  $("goals").innerHTML = view.goals
    .map((g) => {
      let label = "";
      if (g.type === "clear_jelly") label = `Jelly left: <b>${g.jelly_left}</b>`;
      else if (g.type === "collect_color")
        label = `${shapeSvg(g.color)} <b>${Math.min(g.collected, g.count)}</b> / ${g.count}`;
      else label = `Score <b>${view.score.toLocaleString()}</b> / ${g.score.toLocaleString()}`;
      return `<li class="${g.met ? "met" : ""}">${label}${g.met ? " ✓" : ""}</li>`;
    })
    .join("");
}

function showEvents(move: Move, events: GameEvent[]): void {
  const cascades = events.filter((e) => e.type === "cascade_end").length;
  $("events-summary").textContent = `Last move's events (${events.length} events, ${cascades} cascade${cascades === 1 ? "" : "s"})`;
  $("events").textContent = JSON.stringify({ move, events }, null, 1);
}

function showOverlay(): void {
  const won = view.status === "won";
  $("overlay-title").textContent = won ? "Level complete!" : "Out of moves";
  $("overlay-text").textContent = won
    ? `Score ${view.score.toLocaleString()} with ${view.moves_left} moves to spare.`
    : `Score ${view.score.toLocaleString()}. Try again with a new board?`;
  $("next").hidden = !won || levelIndex >= LEVELS.length - 1 || !!LEVELS[levelIndex + 1].sandbox;
  $("overlay").hidden = false;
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
  board.on("pointerupoutside", () => {
    dragFrom = null;
    pendingTap = null;
  });

  const select = $<HTMLSelectElement>("level");
  select.innerHTML = LEVELS.map(
    (l, i) => `<option value="${i}">${levelLabel(l)}</option>`,
  ).join("");
  select.addEventListener("change", () => newGame(Number(select.value)));
  $("new").addEventListener("click", () => newGame(levelIndex));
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
  $("play").addEventListener("click", () => startLevel(Number($<HTMLSelectElement>("title-level").value)));
  $("menu").addEventListener("click", () => !busy && showTitle());
  $("to-menu").addEventListener("click", showTitle);
  $("again").addEventListener("click", () => newGame(levelIndex));
  $("next").addEventListener("click", () => newGame(levelIndex + 1));
  $("hammer").addEventListener("click", () => !busy && setHammer(!hammer));
  $("hint").addEventListener("click", () => {
    if (!engine || busy) return;
    const swaps = engine.legalSwaps().filter((m) => m.type === "swap");
    const m = swaps[Math.floor(Math.random() * swaps.length)];
    if (m && m.type === "swap") board.showHint([m.a, m.b]);
  });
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
