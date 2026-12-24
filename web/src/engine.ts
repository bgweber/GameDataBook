// Typed wrapper around the Rust engine compiled to WebAssembly.
// Every rule runs in the engine; this file only converts JSON.

import init, { Game as WasmGame, generateHard as wasmGenerateHard, rules_version } from "./wasm/match3_wasm.js";

export type Pos = [number, number]; // [row, col]
export type Special = "none" | "line_row" | "line_col" | "bomb" | "rainbow" | "propeller" | "acorn";

export interface Tile {
  color: number; // 255 for a power-up (special) or an acorn, which have no color
  special: Special;
  storm?: number; // a storm cloud's moves left on this gem
}

export type BlockerKind = "log" | "stone" | "seed_pod" | "flower" | "planter" | "weed";

export interface Blocker {
  kind: BlockerKind;
  hp: number;
  petals: number; // a flower's open petals, bits for colors 0-3
  group: number; // a planter box's id
}

export interface CellView {
  playable: boolean;
  jelly: number;
  tile: Tile | null;
  blocker?: Blocker | null;
  vines?: boolean;
  bird?: boolean;
  exit?: boolean; // an acorn collected here (bottom row of an acorn level)
}

export type Status = "in_progress" | "won" | "lost";

export type GoalView =
  | { type: "clear_jelly"; jelly_left: number; met: boolean }
  | { type: "collect_color"; color: number; count: number; collected: number; met: boolean }
  | { type: "score"; score: number; current: number; met: boolean }
  | { type: "break_blockers"; left: number; met: boolean }
  | { type: "collect_acorns"; count: number; collected: number; met: boolean }
  | { type: "catch_hummingbirds"; count: number; caught: number; met: boolean };

export interface View {
  level_id: number;
  rows: number;
  cols: number;
  board: CellView[][];
  moves_left: number;
  hammers_left: number;
  moves_made: number;
  score: number;
  status: Status;
  lost_to_storm?: boolean;
  /** Nothing at all can be played (weeds grew over the board). */
  stuck?: boolean;
  goals: GoalView[];
  rules_version: number;
}

export type Move =
  | { type: "swap"; a: Pos; b: Pos }
  | { type: "tap"; cell: Pos }
  | { type: "hammer"; cell: Pos };

export interface ClearedTile {
  cell: Pos;
  color: number;
  special: Special;
}

export type GameEvent =
  | { type: "swapped"; a: Pos; b: Pos }
  | { type: "tapped"; cell: Pos }
  | { type: "combined"; cell: Pos; other: Pos; specials: [Special, Special] }
  | { type: "hammered"; cell: Pos }
  | { type: "matched"; cascade: number; color: number; cells: Pos[] }
  | { type: "special_created"; cascade: number; cell: Pos; special: Special; color: number }
  | { type: "special_activated"; cascade: number; cell: Pos; special: Special; target_color: number | null }
  | { type: "propeller_launched"; cascade: number; from: Pos; to: Pos; payload: Special }
  | { type: "cleared"; cascade: number; tiles: ClearedTile[] }
  | { type: "jelly_hit"; cell: Pos; strength: number }
  | { type: "fell"; from: Pos; to: Pos }
  | { type: "spawned"; cell: Pos; color: number; special?: Special }
  | { type: "cascade_end"; cascade: number }
  | { type: "shuffled"; tiles: ClearedTile[] }
  | { type: "blocker_hit"; cascade: number; cell: Pos; kind: BlockerKind; hp: number; petals: number }
  | { type: "seed_pod_burst"; cascade: number; cell: Pos }
  | { type: "vines_broken"; cascade: number; cell: Pos }
  | { type: "acorn_collected"; cascade: number; cell: Pos }
  | { type: "bird_caught"; cascade: number; cell: Pos }
  | { type: "weed_spread"; from: Pos; to: Pos }
  | { type: "storm_tick"; cell: Pos; left: number }
  | { type: "bird_hopped"; from: Pos; to: Pos }
  | { type: "move_end"; moves_left: number; score: number; status: Status };

let ready: Promise<number> | null = null;

/** Loads the WebAssembly module once; returns the engine's rules version. */
export function loadEngine(): Promise<number> {
  ready ??= init().then(() => rules_version());
  return ready;
}

/** What the generator's bot playouts found (core/src/generate.rs). */
export interface TuneReport {
  games: number;
  finished: number;
  moves_needed: number[];
  moves: number;
  bot_win: number;
}

/** The "Generate level" button: a random hard level that the engine's
 * skill-1 bot can finish, with the move limit set so it wins about 60%.
 * The same seed always gives the same level. Takes a second or two. */
export function generateHard(seed: number): { level: Record<string, unknown>; report: TuneReport } {
  return JSON.parse(wasmGenerateHard(seed >>> 0));
}

export class Engine {
  private game: WasmGame;
  readonly seed: number;

  constructor(levelJson: string, seed: number) {
    this.seed = seed >>> 0;
    this.game = new WasmGame(levelJson, this.seed);
  }

  view(): View {
    return JSON.parse(this.game.view());
  }

  legalSwaps(): Move[] {
    return JSON.parse(this.game.legalSwaps());
  }

  /** Plays a move. Throws if it's illegal, and the game is unchanged. */
  step(move: Move): GameEvent[] {
    return JSON.parse(this.game.step(JSON.stringify(move)));
  }

  stateHash(): string {
    return this.game.stateHash();
  }

  free(): void {
    this.game.free();
  }
}
