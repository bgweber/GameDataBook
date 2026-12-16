// Draws the board and plays the engine's event list as animation. The board
// never decides anything about the rules: it moves sprites where the events
// say, then checks itself against the engine's view.

import { Container, Graphics, Rectangle, Text } from "pixi.js";
import type { CellView, ClearedTile, GameEvent, Pos, Special, Tile, View } from "./engine";
import { COLORS, makeButterfly, makeTile } from "./tiles";
import { makeBird, makeExit, makeObstacle, makePlanter, makeVines } from "./obstacles";
import { sfx } from "./audio";
import { animate, easeInQuad, easeOutBack, easeOutCubic, isTweening, stopTweens, tween, wait, easeFall } from "./tween";

const PAD = 10;
const MOSS_THIN = 0xe8b84a; // gold
const MOSS_THICK = 0xc0582a; // rust
// Effect timing, shared by the drawing and by when each tile pops.
const HOSE_MS = 34; // per cell, as the jet sprays out both ways
const SPLASH_MS = 60; // the splash lands...
const SPLASH_RING_MS = 70; // ...then spreads one ring at a time
const RAINBOW_MS = 140; // the Rainbow flares...
const RAINBOW_CELL_MS = 38; // ...then its beams reach out, nearest first

type TileSprite = Container & { tile?: Tile };

const key = (p: Pos) => `${p[0]},${p[1]}`;

/** What the board tells the page while it plays a move, so the page can
 * fly pieces to the goals and cheer big cascades. Positions are in board
 * pixels. */
export interface BoardHooks {
  cleared?(t: ClearedTile, x: number, y: number): void;
  moss?(x: number, y: number): void;
  obstacle?(kind: string, x: number, y: number): void;
  acorn?(x: number, y: number): void;
  bird?(x: number, y: number): void;
  cascade?(n: number): void;
}

export class BoardView extends Container {
  hooks: BoardHooks = {};
  readonly cell: number;
  rows = 0;
  cols = 0;
  private cells: CellView[][] = [];
  private bg = new Graphics();
  private jelly = new Graphics();
  private tiles = new Container();
  private fx = new Container();
  private mask_ = new Graphics();
  private selection = new Graphics();
  private hint = new Graphics();
  private hover = new Graphics();
  /** The gold outline on a dragged swap that has locked in. */
  private lockGlow = new Graphics();
  /** Obstacles, under the gems; vines, birds and exits, over them. */
  private obstLayer = new Container();
  private overLayer = new Container();
  private lifted: TileSprite | null = null;
  private sprites = new Map<string, TileSprite>();

  constructor(cell: number) {
    super();
    this.cell = cell;
    this.addChild(this.bg, this.jelly, this.obstLayer, this.hover, this.selection, this.tiles, this.hint, this.lockGlow, this.overLayer, this.fx, this.mask_);
    this.tiles.mask = this.mask_;
    this.eventMode = "static";
    // Now and then a resting gem catches the light.
    window.setInterval(() => this.twinkle(), 1400);
  }

  private playing = false;
  /** Fall speed multiplier. Stays at 1: long chains used to speed up after
      the second cascade, but Ben found it broke the flow (Dec 14), and big
      clears should take their time. */
  private pace = 1;

  /** A quick four-point glint on a random gem, while the board is at rest. */
  private twinkle(): void {
    if (this.playing || document.hidden || this.sprites.size === 0) return;
    const plain = [...this.sprites.values()].filter((sp) => !sp.destroyed && sp.tile?.special === "none");
    if (plain.length === 0) return;
    const sp = plain[Math.floor(Math.random() * plain.length)];
    const s = this.cell;
    const g = new Graphics();
    const r = s * 0.16;
    g.poly([0, -r, r * 0.22, -r * 0.22, r, 0, r * 0.22, r * 0.22, 0, r, -r * 0.22, r * 0.22, -r, 0, -r * 0.22, -r * 0.22]).fill(0xffffff);
    g.x = sp.x - s * 0.14;
    g.y = sp.y - s * 0.2;
    g.scale.set(0);
    this.fx.addChild(g);
    void tween(g, { scale: 1, rotation: 0.8 }, 220, easeOutCubic)
      .then(() => tween(g, { scale: 0, rotation: 1.6 }, 260, easeInQuad))
      .then(() => g.destroy());
  }

  /** A level starts: the gems rain in from above, bottom rows first. */
  async intro(): Promise<void> {
    const anims: Promise<void>[] = [];
    const drop = (this.rows + 1) * this.cell;
    for (const [k, sp] of this.sprites) {
      const [r, c] = k.split(",").map(Number);
      const y = sp.y;
      sp.y = y - drop;
      const delay = (this.rows - 1 - r) * 55 + ((c * 37) % 5) * 18;
      anims.push(wait(delay).then(() => tween(sp, { y }, 420 + r * 18, easeFall)));
    }
    this.playing = true;
    try {
      await Promise.all(anims);
    } finally {
      this.playing = false;
    }
  }

  /** A win: the gems do a wave across the board, with sparkles. */
  async celebrate(): Promise<void> {
    const anims: Promise<void>[] = [];
    let longest = 0;
    for (const [k, sp] of this.sprites) {
      if (sp.destroyed) continue;
      const [r, c] = k.split(",").map(Number);
      const delay = (r + c) * 45;
      longest = Math.max(longest, delay);
      const y = this.cy(r);
      anims.push(
        wait(delay).then(async () => {
          if (sp.destroyed) return;
          if ((r + c) % 3 === 0) this.burst(sp.x, sp.y, [0xffffff, 0xffe066], 3, this.cell * 0.6);
          await tween(sp, { y: y - this.cell * 0.22, scale: 1.12 }, 150, easeOutCubic);
          await tween(sp, { y, scale: 1 }, 220, easeOutBack);
        }),
      );
    }
    await Promise.all(anims);
  }

  get pixelWidth() {
    return this.cols * this.cell + PAD * 2;
  }

  get pixelHeight() {
    return this.rows * this.cell + PAD * 2;
  }

  private cx(c: number) {
    return PAD + c * this.cell + this.cell / 2;
  }

  private cy(r: number) {
    return PAD + r * this.cell + this.cell / 2;
  }

  /** The cell under a point in board coordinates, or null. */
  cellAt(x: number, y: number): Pos | null {
    const c = Math.floor((x - PAD) / this.cell);
    const r = Math.floor((y - PAD) / this.cell);
    if (!Number.isFinite(r) || !Number.isFinite(c)) return null; // pointer over a hidden board
    if (r < 0 || c < 0 || r >= this.rows || c >= this.cols) return null;
    if (!this.cells[r][c].playable) return null;
    return [r, c];
  }

  // ------------------------------------------------------------ building

  build(view: View): void {
    this.rows = view.rows;
    this.cols = view.cols;
    this.cells = view.board.map((row) => row.map((c) => ({ ...c })));
    this.hitArea = new Rectangle(0, 0, this.pixelWidth, this.pixelHeight);

    const s = this.cell;
    this.bg.clear();
    // A wooden planter frame: dark edge, a lighter bevel, and a soil-dark bed.
    const W = this.pixelWidth;
    const H = this.pixelHeight;
    this.bg.roundRect(0, 4, W, H, 18).fill({ color: 0x3b230f, alpha: 0.35 }); // drop shadow
    this.bg.roundRect(0, 0, W, H, 18).fill(0x8b5a2b).stroke({ width: 4, color: 0x5a3416 });
    this.bg.roundRect(3, 3, W - 6, H - 6, 15).stroke({ width: 2, color: 0xc08a52, alpha: 0.8 });
    this.bg.roundRect(PAD - 3, PAD - 3, W - 2 * PAD + 6, H - 2 * PAD + 6, 12).fill(0x5e3a1a);
    this.mask_.clear();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (!this.cells[r][c].playable) continue;
        const light = (r + c) % 2 === 0;
        const x = PAD + c * s + 1.5;
        const y = PAD + r * s + 1.5;
        // A darker lip under each cell gives it depth.
        this.bg.roundRect(x, y + 2, s - 3, s - 3, 9).fill(light ? 0x7fb865 : 0x74ad5a);
        this.bg.roundRect(x, y, s - 3, s - 3, 9).fill(light ? 0xb4e09a : 0xa6d68b);
        this.bg.roundRect(x + 4, y + 3, s - 11, (s - 3) * 0.32, 7).fill({ color: 0xffffff, alpha: 0.12 });
        this.mask_.rect(PAD + c * s, PAD + r * s, s, s).fill(0xffffff);
      }
    }
    this.drawJelly();
    this.drawObstacles();

    for (const sp of this.sprites.values()) sp.destroy();
    this.sprites.clear();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const t = this.cells[r][c].tile;
        if (t) this.addTile([r, c], t);
      }
    }
    this.select(null);
    this.showHint(null);
  }

  private drawJelly(): void {
    const s = this.cell;
    this.jelly.clear();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const j = this.cells[r][c].jelly;
        if (j <= 0) continue;
        // Warm colors so it stands out on the green cells: thin moss is
        // gold, thick moss is a deep rust with a second ring.
        const thick = j >= 2;
        this.jelly
          .roundRect(PAD + c * s + 3, PAD + r * s + 3, s - 6, s - 6, 10)
          .fill({ color: thick ? MOSS_THICK : MOSS_THIN, alpha: thick ? 0.92 : 0.8 })
          .stroke({ width: thick ? 3.5 : 2.5, color: thick ? 0x6e2a0c : 0x9a6a10 });
        if (thick) {
          this.jelly.roundRect(PAD + c * s + 8, PAD + r * s + 8, s - 16, s - 16, 7).stroke({ width: 2, color: 0xffd9a8, alpha: 0.8 });
        }
        // Moss texture: a few soft dots.
        for (const [dx, dy] of [
          [0.25, 0.3],
          [0.7, 0.22],
          [0.45, 0.62],
          [0.78, 0.75],
          [0.2, 0.8],
        ]) {
          this.jelly.circle(PAD + c * s + dx * s, PAD + r * s + dy * s, s * 0.05).fill({ color: thick ? 0xf0a868 : 0xfff0b8, alpha: 0.85 });
        }
      }
    }
  }
  /** Draws every obstacle and the pieces that sit on gems from this.cells. */
  private drawObstacles(): void {
    for (const l of [this.obstLayer, this.overLayer]) {
      for (const ch of l.removeChildren()) ch.destroy({ children: true });
    }
    const s = this.cell;
    const planters = new Map<number, { r0: number; c0: number; r1: number; c1: number; hp: number }>();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const cell = this.cells[r][c];
        const bl = cell.blocker;
        if (bl && bl.kind === "planter") {
          const box = planters.get(bl.group) ?? { r0: r, c0: c, r1: r, c1: c, hp: bl.hp };
          box.r0 = Math.min(box.r0, r);
          box.c0 = Math.min(box.c0, c);
          box.r1 = Math.max(box.r1, r);
          box.c1 = Math.max(box.c1, c);
          planters.set(bl.group, box);
        } else if (bl) {
          const o = makeObstacle(bl, s);
          o.x = this.cx(c);
          o.y = this.cy(r);
          this.obstLayer.addChild(o);
        }
        if (cell.vines) {
          const v = makeVines(s);
          v.x = this.cx(c);
          v.y = this.cy(r);
          this.overLayer.addChild(v);
        }
        if (cell.bird) {
          const bird = makeBird(s);
          bird.x = this.cx(c) + s * 0.18;
          bird.y = this.cy(r) - s * 0.22;
          this.overLayer.addChild(bird);
        }
        if (cell.exit) {
          const e = makeExit(s);
          e.x = this.cx(c);
          e.y = this.cy(r) + s * 0.42;
          this.overLayer.addChild(e);
        }
      }
    }
    for (const box of planters.values()) {
      const p = makePlanter(box.c1 - box.c0 + 1, box.r1 - box.r0 + 1, box.hp, s);
      p.x = PAD + box.c0 * s;
      p.y = PAD + box.r0 * s;
      this.obstLayer.addChild(p);
    }
  }


  private addTile(p: Pos, t: Tile, y?: number): TileSprite {
    const old = this.sprites.get(key(p));
    if (old) old.destroy();
    const sp: TileSprite = makeTile(t, this.cell);
    sp.tile = { ...t };
    sp.x = this.cx(p[1]);
    sp.y = y ?? this.cy(p[0]);
    this.tiles.addChild(sp);
    this.sprites.set(key(p), sp);
    return sp;
  }

  // ------------------------------------------------------------ selection

  select(p: Pos | null): void {
    this.selection.clear();
    if (this.lifted && !this.lifted.destroyed) {
      stopTweens(this.lifted, ["scale"]);
      void tween(this.lifted, { scale: 1 }, 90);
    }
    this.lifted = null;
    if (!p) return;
    const s = this.cell;
    this.selection
      .roundRect(PAD + p[1] * s + 2, PAD + p[0] * s + 2, s - 4, s - 4, 10)
      .stroke({ width: 3, color: 0x14401a, alpha: 0.95 });
    // The selected tile lifts a little, so the player sees it's picked up.
    const sp = this.sprites.get(key(p));
    if (sp) {
      this.lifted = sp;
      stopTweens(sp, ["scale"]);
      void tween(sp, { scale: 1.12 }, 110, easeOutBack);
    }
  }

  /** A soft highlight on the tile under the mouse (desktop). */
  hoverAt(p: Pos | null): void {
    this.hover.clear();
    if (!p) return;
    const s = this.cell;
    this.hover.roundRect(PAD + p[1] * s + 2, PAD + p[0] * s + 2, s - 4, s - 4, 10).fill({ color: 0xffffff, alpha: 0.28 });
  }

  private hintCells: Pos[] = [];
  private hintFrame = 0;

  /** Point out a swap: a pulsing white ring around both gems, drawn above
      them, and the two gems nudging toward each other so it's clear which
      pair to swap. null puts the gems back and clears it. */
  showHint(cells: Pos[] | null): void {
    cancelAnimationFrame(this.hintFrame);
    for (const p of this.hintCells) {
      const sp = this.sprites.get(key(p));
      if (sp && !sp.destroyed) {
        sp.x = this.cx(p[1]);
        sp.y = this.cy(p[0]);
      }
    }
    this.hintCells = [];
    this.hint.clear();
    if (!cells || cells.length !== 2) return;
    this.hintCells = cells;
    const s = this.cell;
    const [a, b] = cells;
    for (const p of cells) {
      const x = PAD + p[1] * s + 3, y = PAD + p[0] * s + 3;
      // White with a dark green edge: stands out on grass, gold moss and wood.
      this.hint.roundRect(x, y, s - 6, s - 6, 12).stroke({ color: 0x14401a, width: 8, alignment: 1 });
      this.hint.roundRect(x + 2, y + 2, s - 10, s - 10, 10).stroke({ color: 0xffffff, width: 4, alignment: 1 });
    }
    const start = performance.now();
    const step = (now: number) => {
      const sa = this.sprites.get(key(a)), sb = this.sprites.get(key(b));
      if (!sa || !sb || sa.destroyed || sb.destroyed) return this.showHint(null);
      const t = (now - start) / 1000;
      // The ring breathes; the gems give two quick nudges, then rest.
      this.hint.alpha = 0.7 + 0.3 * Math.sin(t * Math.PI * 2);
      const phase = (t % 1.4) / 1.4;
      const bump = phase < 0.4 ? Math.abs(Math.sin((phase / 0.4) * 2 * Math.PI)) : 0;
      const d = 0.14 * s * bump;
      const dx = Math.sign(b[1] - a[1]), dy = Math.sign(b[0] - a[0]);
      sa.x = this.cx(a[1]) + dx * d;
      sa.y = this.cy(a[0]) + dy * d;
      sb.x = this.cx(b[1]) - dx * d;
      sb.y = this.cy(b[0]) - dy * d;
      this.hintFrame = requestAnimationFrame(step);
    };
    this.hintFrame = requestAnimationFrame(step);
  }

  /** The center of a cell, in board coordinates. */
  centerOf(p: Pos): { x: number; y: number } {
    return { x: this.cx(p[1]), y: this.cy(p[0]) };
  }

  private previewed: Pos[] = [];

  /** While the player drags, the two tiles lean toward each other to show
   * the swap, but nothing is played until the pointer is released. Pass
   * null to put them back (the drag was undone). */
  preview(a: Pos | null, b: Pos | null): void {
    this.unlock();
    for (const p of this.previewed) {
      const sp = this.sprites.get(key(p));
      if (!sp) continue;
      stopTweens(sp, ["x", "y"]);
      void tween(sp, { x: this.cx(p[1]), y: this.cy(p[0]) }, 90);
    }
    this.previewed = [];
    if (!a || !b) return;
    const lean = 0.4;
    for (const [p, q] of [
      [a, b],
      [b, a],
    ]) {
      const sp = this.sprites.get(key(p));
      if (!sp) continue;
      stopTweens(sp, ["x", "y"]);
      void tween(
        sp,
        {
          x: this.cx(p[1]) + (this.cx(q[1]) - this.cx(p[1])) * lean,
          y: this.cy(p[0]) + (this.cy(q[0]) - this.cy(p[0])) * lean,
        },
        90,
      );
    }
    this.previewed = [a, b];
  }

  /** A swap being dragged: the gem at a sits t of the way into b's cell
   * (0 at home, 1 all the way), and b's gem the same distance toward a, so
   * the two trade places under the player's finger. Called on every pointer
   * move; nothing is played until release. A different pair, or null, sends
   * the previous pair home. */
  drag(a: Pos | null, b: Pos | null, t: number): void {
    this.unlock();
    const same =
      a && b && this.previewed.length === 2 && this.previewed[0].join() === a.join() && this.previewed[1].join() === b.join();
    if (!same) this.preview(null, null);
    if (!a || !b) return;
    const k = Math.min(1, Math.max(0, t));
    const sa = this.sprites.get(key(a));
    const sb = this.sprites.get(key(b));
    for (const [sp, p, q] of [
      [sa, a, b],
      [sb, b, a],
    ] as const) {
      if (!sp) continue;
      stopTweens(sp, ["x", "y"]);
      sp.x = this.cx(p[1]) + (this.cx(q[1]) - this.cx(p[1])) * k;
      sp.y = this.cy(p[0]) + (this.cy(q[0]) - this.cy(p[0])) * k;
    }
    // The dragged gem passes over its neighbor, not under it.
    if (sa && !same) this.tiles.addChild(sa);
    this.previewed = [a, b];
  }

  /** A dragged swap far enough across, and legal, locks in: the two gems
   * snap the rest of the way into each other's cells with a small pop, and a
   * gold outline marks both cells, so the player knows that letting go now
   * plays the swap. drag() or preview() releases the lock. */
  lockIn(a: Pos, b: Pos): void {
    this.previewed = [a, b];
    for (const [p, q] of [
      [a, b],
      [b, a],
    ] as const) {
      const sp = this.sprites.get(key(p));
      if (!sp || sp.destroyed) continue;
      const s0 = sp === this.lifted ? 1.12 : 1;
      stopTweens(sp, ["x", "y", "scale"]);
      void tween(sp, { x: this.cx(q[1]), y: this.cy(q[0]) }, 110, easeOutBack).then(async () => {
        if (sp.destroyed || this.previewed.length === 0) return;
        await tween(sp, { scale: s0 * 1.05 }, 70);
        if (!sp.destroyed) await tween(sp, { scale: s0 }, 120);
      });
    }
    const s = this.cell;
    const g = this.lockGlow;
    g.clear();
    for (const p of [a, b]) {
      const x = PAD + p[1] * s + 3, y = PAD + p[0] * s + 3;
      // A thin, soft gold line (Ben, Dec 15: subtler than the hint's outline).
      g.roundRect(x + 1, y + 1, s - 8, s - 8, 11).stroke({ color: 0xf2c94c, width: 2.5, alignment: 1 });
    }
    stopTweens(g, ["alpha"]);
    g.alpha = 0;
    void tween(g, { alpha: 0.75 }, 90);
  }

  /** Takes the lock-in outline away (the drag fell back, or ended). */
  unlock(): void {
    stopTweens(this.lockGlow, ["alpha"]);
    this.lockGlow.clear();
  }

  /** The previewed swap is being played: leave the tiles where they lean and
   * let the swap animation take them from there. */
  commitPreview(): void {
    this.unlock();
    for (const p of this.previewed) {
      const sp = this.sprites.get(key(p));
      if (sp) stopTweens(sp, ["x", "y"]);
    }
    this.previewed = [];
  }

  /** Send the gems in these cells home (a previewed swap that won't play). */
  home(cells: Pos[]): void {
    for (const p of cells) {
      const sp = this.sprites.get(key(p));
      if (!sp || sp.destroyed) continue;
      stopTweens(sp, ["x", "y", "scale"]);
      void tween(sp, { x: this.cx(p[1]), y: this.cy(p[0]), scale: sp === this.lifted ? 1.12 : 1 }, 120);
    }
  }

  /** Gems resting away from their cell while nothing is moving them. */
  strays(): TileSprite[] {
    if (this.playing || this.hintCells.length > 0 || this.previewed.length > 0) return [];
    const out: TileSprite[] = [];
    for (const [k, sp] of this.sprites) {
      if (sp.destroyed || isTweening(sp)) continue;
      const [r, c] = k.split(",").map(Number);
      const scale = sp === this.lifted ? 1.12 : 1;
      if (Math.abs(sp.x - this.cx(c)) > 0.5 || Math.abs(sp.y - this.cy(r)) > 0.5 || Math.abs(sp.scale.x - scale) > 0.01 || sp.alpha < 0.99)
        out.push(sp);
    }
    return out;
  }

  /** Safety net, run while the game is idle: any gem left away from its cell
      goes back. Should never fire; the count is logged so a bug shows. */
  tidied = 0;
  tidy(): void {
    const stray = this.strays();
    if (stray.length === 0) return;
    for (const [k, sp] of this.sprites) {
      if (!stray.includes(sp)) continue;
      const [r, c] = k.split(",").map(Number);
      void tween(sp, { x: this.cx(c), y: this.cy(r), scale: sp === this.lifted ? 1.12 : 1, alpha: 1 }, 150);
    }
    this.tidied += stray.length;
    console.warn(`board: put back ${stray.length} gem(s) left away from their cell`);
  }

  /** A rejected swap: the two tiles nudge toward each other and back. */
  async bump(a: Pos, b: Pos): Promise<void> {
    // Either cell may hold no gem (an obstacle): nudge what's there, and
    // always end with both back home, wherever a drag left them leaning.
    const sa = this.sprites.get(key(a));
    const sb = this.sprites.get(key(b));
    for (const sp of [sa, sb]) if (sp) stopTweens(sp, ["x", "y"]);
    const dx = (this.cx(b[1]) - this.cx(a[1])) * 0.25;
    const dy = (this.cy(b[0]) - this.cy(a[0])) * 0.25;
    await Promise.all([
      sa ? tween(sa, { x: this.cx(a[1]) + dx, y: this.cy(a[0]) + dy }, 90) : Promise.resolve(),
      sb ? tween(sb, { x: this.cx(b[1]) - dx, y: this.cy(b[0]) - dy }, 90) : Promise.resolve(),
    ]);
    await Promise.all([
      sa ? tween(sa, { x: this.cx(a[1]), y: this.cy(a[0]) }, 140) : Promise.resolve(),
      sb ? tween(sb, { x: this.cx(b[1]), y: this.cy(b[0]) }, 140) : Promise.resolve(),
    ]);
  }

  // ------------------------------------------------------------ playback

  async play(events: GameEvent[]): Promise<void> {
    this.playing = true;
    this.pace = 1;
    try {
      await this.playEvents(events);
    } finally {
      this.playing = false;
    }
  }

  private async playEvents(events: GameEvent[]): Promise<void> {
    // Every effect plays in the order the engine reports it, and each tile
    // pops at the moment its blast reaches it: a hose's jet as it passes, a
    // splash as its ring spreads, a Rainbow's beam as it lands, a Butterfly
    // as it lands. A power-up hit by another goes off when it's reached, so
    // chains ripple outward. Obstacles take their hits the same way.
    let effects: Promise<void>[] = [];
    let falls: { from: Pos; to: Pos }[] = [];
    let spawns: { cell: Pos; color: number; special?: Special }[] = [];
    let converting = false;
    let inCombo = false;
    let swarm = false;
    let bigSplash = false;
    let fired = 0;
    let launches = 0;
    // A Butterfly carrying a hose or Sprinkler: the carried power-up waits
    // until the Butterfly lands on its target.
    const landing = new Map<string, Promise<void>>();
    // What each cascade clears, looked up ahead.
    const clearedBy = new Map<number, Map<string, ClearedTile>>();
    for (const ev of events) {
      if (ev.type === "cleared") clearedBy.set(ev.cascade, new Map(ev.tiles.map((t) => [key(t.cell), t])));
    }
    // Matches that make a power-up: their gems slide together into the cell
    // where it appears, and it pops in once they've merged.
    const createdAt = events.filter((ev) => ev.type === "special_created") as { cascade: number; cell: Pos }[];
    const merged = new Map<string, Promise<void>>();
    // Cells some effect of this cascade will reach, and the ones reached so far.
    let covered = new Set<string>();
    let reached = new Set<string>();
    let waiting = new Map<string, (() => void)[]>();
    let nearMatch = new Set<string>();
    let lateObstacles: GameEvent[] = [];
    const tookOff = new Set<string>();
    const whenReached = (p: Pos): Promise<void> =>
      reached.has(key(p)) ? Promise.resolve() : new Promise((r) => waiting.set(key(p), [...(waiting.get(key(p)) ?? []), r]));
    const reach = (p: Pos, cascade: number): Promise<void> => {
      const k = key(p);
      reached.add(k);
      for (const r of waiting.get(k) ?? []) r();
      waiting.delete(k);
      const t = clearedBy.get(cascade)?.get(k);
      return t && t.special === "none" ? this.animClear([t]) : Promise.resolve();
    };
    let matchedCells: Pos[] = [];
    let matchedPoints = 0;
    let matchedCascade = 1;
    let cheered = 1;
    this.hoverAt(null);
    for (const e of events) {
      switch (e.type) {
        case "swapped":
          sfx.swap();
          await this.animSwap(e.a, e.b);
          break;
        case "hammered":
          sfx.hammer();
          await this.animHammer(e.cell);
          break;
        case "tapped":
          sfx.tap();
          await this.animTap(e.cell);
          break;
        case "combined": {
          // The swell builds while the pieces meet; the blasts land on the impact.
          const build = sfx.combo(e.specials);
          await this.animCombined(e.cell, e.other, e.specials);
          if (build > 260) await wait(build - 260);
          // The impact: the board shakes, harder for bigger combos.
          const big = e.specials.includes("rainbow") ? 2 : e.specials.includes("bomb") ? 1.4 : 1;
          void this.shake(5 * big, 260 + 120 * big);
          bigSplash = e.specials[0] === "bomb" && e.specials[1] === "bomb";
          swarm = e.specials.includes("rainbow") && e.specials.includes("propeller");
          inCombo = true;
          break;
        }
        case "matched": {
          sfx.match(e.cascade);
          if (e.cascade >= 2 && e.cascade !== cheered) {
            cheered = e.cascade;
            this.hooks.cascade?.(e.cascade);
          }
          // A match pops right away; obstacles beside it crack with it.
          matchedCells.push(...e.cells);
          matchedPoints += 10 * e.cascade * e.cells.length;
          matchedCascade = e.cascade;
          const cl = clearedBy.get(e.cascade);
          const tiles = e.cells.map((c) => cl?.get(key(c))).filter((t): t is ClearedTile => !!t && t.special === "none");
          const made = createdAt.find((s) => s.cascade === e.cascade && e.cells.some((c) => key(c) === key(s.cell)));
          if (made) {
            const done = this.animMerge(tiles, made.cell);
            merged.set(key(made.cell), Promise.all([merged.get(key(made.cell)), done]).then(() => undefined));
            effects.push(done);
          } else {
            effects.push(this.animClear(tiles));
          }
          for (const [r, c] of e.cells) {
            for (const q of [[r, c], [r - 1, c], [r + 1, c], [r, c - 1], [r, c + 1]] as Pos[]) nearMatch.add(key(q));
          }
          if (matchedPoints > 0) this.popScore(matchedCells, matchedPoints, matchedCascade);
          matchedCells = [];
          matchedPoints = 0;
          break;
        }
        case "special_activated": {
          if (converting) {
            // Let the player see the board full of new power-ups first.
            await wait(850);
            converting = false;
          }
          const sound =
            e.special === "line_row" || e.special === "line_col"
              ? sfx.hose
              : e.special === "bomb"
                ? sfx.sprinkler
                : e.special === "rainbow"
                  ? sfx.rainbow
                  : null;
          const cascade = e.cascade;
          const cell = e.cell;
          const special = e.special;
          const big = special === "bomb" && bigSplash;
          if (special === "bomb") bigSplash = false;
          // When does it go off? Carried: when its Butterfly lands. Hit by
          // another blast: when that blast reaches it. Otherwise right away,
          // a little after the one before.
          const wasCovered = covered.has(key(cell));
          const carried = landing.get(key(cell));
          let start: Promise<void>;
          if (carried) {
            landing.delete(key(cell));
            start = carried;
          } else if (wasCovered) {
            start = whenReached(cell);
          } else {
            start = wait(Math.min(fired * 45, 1400));
          }
          fired++;
          const hits = this.effectReach(special, cell, e.target_color, clearedBy.get(cascade), big);
          for (const h of hits) covered.add(key(h.cell));
          effects.push(
            start.then(async () => {
              sound?.();
              // The power-up itself is spent as it fires (a Butterfly flies off instead).
              const own = clearedBy.get(cascade)?.get(key(cell));
              const spent = own && special !== "propeller" ? this.animClear([own]) : Promise.resolve();
              await Promise.all([
                spent,
                this.animActivation(cell, special, 0, big),
                ...hits.map((h) =>
                  wait(h.t).then(() => {
                    if (special === "rainbow") this.beam(cell, h.cell);
                    return reach(h.cell, cascade);
                  }),
                ),
              ]);
            }),
          );
          break;
        }
        case "propeller_launched": {
          // Butterflies take off one after another, so each flight shows.
          const delay = Math.min(launches * 110, 2600);
          launches++;
          window.setTimeout(sfx.butterfly, delay);
          const flight = this.animPropeller(e.from, e.to, delay, e.payload);
          if (e.payload !== "none") landing.set(key(e.to), flight);
          const cascade = e.cascade;
          const to = e.to;
          covered.add(key(to));
          effects.push(flight.then(() => reach(to, cascade)));
          // 12, 3, 6 and 9 o'clock around it clear as it lifts off (once per
          // Butterfly, even when it sends three).
          if (!swarm && !tookOff.has(key(e.from))) {
            tookOff.add(key(e.from));
            const [r, c] = e.from;
            const around = [[r - 1, c], [r, c + 1], [r + 1, c], [r, c - 1]] as Pos[];
            if (clearedBy.get(cascade)?.has(key(around[0])) || clearedBy.get(cascade)?.has(key(around[1])) ||
                clearedBy.get(cascade)?.has(key(around[2])) || clearedBy.get(cascade)?.has(key(around[3]))) {
              for (const q of around) covered.add(key(q));
              effects.push(wait(delay).then(() => Promise.all(around.map((q) => reach(q, cascade)))).then(() => undefined));
            }
          }
          break;
        }
        case "blocker_hit":
        case "seed_pod_burst":
        case "vines_broken":
        case "bird_caught": {
          // Hit when the blast gets there, or with the match beside it.
          const ev = e;
          if (covered.has(key(e.cell))) effects.push(whenReached(e.cell).then(() => this.animObstacles([ev])));
          else if (nearMatch.has(key(e.cell))) effects.push(this.animObstacles([ev]));
          else lateObstacles.push(ev);
          break;
        }
        case "acorn_collected":
          // The engine collects acorns between refills of one cascade, so
          // the gems that fell so far land first, then the acorn leaves,
          // then the next refill comes as its own batch.
          await Promise.all(effects);
          effects = [];
          await this.animFall(falls, spawns);
          falls = [];
          spawns = [];
          await this.animAcorn(e.cell);
          break;
        case "weed_spread":
        case "storm_tick":
        case "bird_hopped":
          await this.animEndOfMove(e);
          break;
        case "cleared":
          await Promise.all(effects);
          effects = [];
          if (lateObstacles.length > 0) await this.animObstacles(lateObstacles);
          lateObstacles = [];
          // Anything no effect reached (rare) pops now.
          await this.animClear(e.tiles);
          if (matchedPoints > 0) this.popScore(matchedCells, matchedPoints, matchedCascade);
          matchedCells = [];
          matchedPoints = 0;
          converting = false;
          inCombo = false;
          swarm = false;
          fired = 0;
          launches = 0;
          landing.clear();
          // Release anything still waiting, then start fresh for the next cascade.
          for (const list of waiting.values()) for (const r of list) r();
          covered = new Set();
          reached = new Set();
          waiting = new Map();
          nearMatch = new Set();
          break;
        case "jelly_hit": {
          if (e.strength < this.cells[e.cell[0]][e.cell[1]].jelly) this.hooks.moss?.(this.cx(e.cell[1]), this.cy(e.cell[0]));
          this.cells[e.cell[0]][e.cell[1]].jelly = e.strength;
          this.drawJelly();
          // A puff of moss as a layer breaks.
          this.burst(this.cx(e.cell[1]), this.cy(e.cell[0]), [MOSS_THIN, MOSS_THICK, 0xfff0b8], 4, this.cell * 0.55);
          break;
        }
        case "special_created": {
          const sp = this.addTile(e.cell, { color: e.color, special: e.special });
          const combo = inCombo;
          const appear = () => {
            sp.scale.set(0.2);
            void tween(sp, { scale: 1 }, 320, easeOutBack);
            if (combo) return;
            // A new power-up: a ring of light and a few sparkles.
            const ring = new Graphics().circle(0, 0, this.cell * 0.45).stroke({ width: 4, color: 0xfff3b0 });
            ring.x = sp.x;
            ring.y = sp.y;
            ring.scale.set(0.4);
            this.fx.addChild(ring);
            void Promise.all([tween(ring, { scale: 1.5 }, 380, easeOutCubic), tween(ring, { alpha: 0 }, 380, easeInQuad)]).then(() => ring.destroy());
            this.burst(sp.x, sp.y, [0xffffff, 0xfff3b0, 0xffd23f], 8, this.cell * 0.8);
            sfx.created();
          };
          const waitFor = merged.get(key(e.cell));
          if (waitFor) {
            // Hidden until the match's gems have slid in.
            sp.scale.set(0);
            effects.push(waitFor.then(appear));
          } else {
            appear();
          }
          if (inCombo) converting = true;
          break;
        }
        case "fell":
          falls.push(e);
          break;
        case "spawned":
          spawns.push(e);
          break;
        case "cascade_end":
          await Promise.all(effects);
          effects = [];
          await this.animFall(falls, spawns);
          falls = [];
          spawns = [];
          break;
        case "shuffled":
          await this.animShuffle(e.tiles);
          break;
        case "move_end":
          break;
      }
    }
  }

  /** The cells an activation reaches and when (ms after it fires). */
  private effectReach(
    special: string,
    p: Pos,
    target: number | null,
    cleared: Map<string, ClearedTile> | undefined,
    big: boolean,
  ): { cell: Pos; t: number }[] {
    const out: { cell: Pos; t: number }[] = [];
    const [r0, c0] = p;
    if (special === "line_row") {
      for (let c = 0; c < this.cols; c++) if (c !== c0) out.push({ cell: [r0, c], t: Math.abs(c - c0) * HOSE_MS });
    } else if (special === "line_col") {
      for (let r = 0; r < this.rows; r++) if (r !== r0) out.push({ cell: [r, c0], t: Math.abs(r - r0) * HOSE_MS });
    } else if (special === "bomb") {
      const rad = big ? 3 : 2; // 7x7 for two Sprinklers, else 5x5 (rules v8)
      for (let r = r0 - rad; r <= r0 + rad; r++) {
        for (let c = c0 - rad; c <= c0 + rad; c++) {
          if (r < 0 || c < 0 || r >= this.rows || c >= this.cols || (r === r0 && c === c0)) continue;
          out.push({ cell: [r, c], t: SPLASH_MS + Math.max(Math.abs(r - r0), Math.abs(c - c0)) * SPLASH_RING_MS });
        }
      }
    } else if (special === "rainbow" && cleared) {
      for (const t of cleared.values()) {
        if (t.cell[0] === r0 && t.cell[1] === c0) continue;
        if (target !== null && t.color !== target) continue;
        out.push({ cell: t.cell, t: RAINBOW_MS + Math.hypot(t.cell[0] - r0, t.cell[1] - c0) * RAINBOW_CELL_MS });
      }
    }
    return out;
  }

  /** A Rainbow's beam to a gem it takes. Not awaited. */
  private beam(from: Pos, to: Pos): void {
    const g = new Graphics();
    g.moveTo(this.cx(from[1]), this.cy(from[0]))
      .lineTo(this.cx(to[1]), this.cy(to[0]))
      .stroke({ width: 4, color: 0xffffff, alpha: 0.85 });
    this.fx.addChild(g);
    void tween(g, { alpha: 0 }, 220, easeInQuad).then(() => g.destroy());
  }

  /** Makes the sprites match the engine's view exactly. Returns the number
   * of cells it had to fix, which should always be 0. */
  reconcile(view: View): number {
    let fixed = 0;
    for (let r = 0; r < view.rows; r++) {
      for (let c = 0; c < view.cols; c++) {
        const want = view.board[r][c];
        this.cells[r][c].jelly = want.jelly;
        this.cells[r][c].blocker = want.blocker ?? null;
        this.cells[r][c].vines = want.vines;
        this.cells[r][c].bird = want.bird;
        const sp = this.sprites.get(key([r, c]));
        const have = sp?.tile;
        // A sprite that was destroyed, hidden or taken off the board by an
        // animation doesn't count, even if the map still points at it.
        const live = !!sp && !sp.destroyed && sp.parent === this.tiles && sp.visible;
        const same =
          (!want.tile && !sp) ||
          (want.tile &&
            live &&
            have &&
            want.tile.color === have.color &&
            want.tile.special === have.special &&
            (want.tile.storm ?? 0) === (have.storm ?? 0));
        if (!same) {
          fixed++;
          if (sp) {
            if (!sp.destroyed) sp.destroy();
            this.sprites.delete(key([r, c]));
          }
          if (want.tile) this.addTile([r, c], want.tile);
        } else if (sp) {
          sp.x = this.cx(c);
          sp.y = this.cy(r);
          sp.scale.set(1);
          sp.alpha = 1;
        }
      }
    }
    // Sprites left on the board that no cell owns (a gem left mid-flight).
    const owned = new Set<TileSprite>(this.sprites.values());
    for (const child of [...this.tiles.children]) {
      if (!owned.has(child as TileSprite)) {
        child.destroy();
        fixed++;
      }
    }
    this.drawJelly();
    this.drawObstacles();
    if (fixed > 0) console.warn(`board: reconciled ${fixed} cells with the engine view`);
    return fixed;
  }

  private async animSwap(a: Pos, b: Pos): Promise<void> {
    const sa = this.sprites.get(key(a));
    const sb = this.sprites.get(key(b));
    this.select(null);
    this.showHint(null);
    await Promise.all([
      sa ? tween(sa, { x: this.cx(b[1]), y: this.cy(b[0]), scale: 1 }, 140, easeOutCubic) : Promise.resolve(),
      sb ? tween(sb, { x: this.cx(a[1]), y: this.cy(a[0]), scale: 1 }, 140, easeOutCubic) : Promise.resolve(),
    ]);
    this.sprites.delete(key(a));
    this.sprites.delete(key(b));
    if (sa) this.sprites.set(key(b), sa);
    if (sb) this.sprites.set(key(a), sb);
  }

  private async animHammer(p: Pos): Promise<void> {
    this.select(null);
    const g = new Graphics();
    g.x = this.cx(p[1]);
    g.y = this.cy(p[0]);
    g.circle(0, 0, this.cell * 0.45).stroke({ width: 5, color: 0xffe08a });
    g.scale.set(1.6);
    this.fx.addChild(g);
    await tween(g, { scale: 0.7 }, 160, easeInQuad);
    g.destroy();
  }

  private async animTap(p: Pos): Promise<void> {
    this.select(null);
    this.showHint(null);
    const g = new Graphics();
    g.x = this.cx(p[1]);
    g.y = this.cy(p[0]);
    g.circle(0, 0, this.cell * 0.42).stroke({ width: 4, color: 0xffffff });
    this.fx.addChild(g);
    await Promise.all([tween(g, { scale: 1.5 }, 160), tween(g, { alpha: 0 }, 160, easeInQuad)]);
    g.destroy();
  }

  /** Two power-ups meet at the swap cell, and the combo starts there. */
  private async animCombined(cell: Pos, other: Pos, specials: [string, string]): Promise<void> {
    this.select(null);
    this.showHint(null);
    const s = this.cell;
    const sp = this.sprites.get(key(other));
    if (sp) await tween(sp, { x: this.cx(cell[1]), y: this.cy(cell[0]) }, 140);
    const g = new Graphics();
    g.x = this.cx(cell[1]);
    g.y = this.cy(cell[0]);
    g.circle(0, 0, s * 0.5).stroke({ width: 6, color: 0xffe066 });
    this.fx.addChild(g);
    const ring = Promise.all([tween(g, { scale: 2.2 }, 260), tween(g, { alpha: 0 }, 260, easeInQuad)]).then(() =>
      g.destroy(),
    );
    if (specials[0] === "bomb" && specials[1] === "bomb") {
      const big = new Graphics();
      big.x = this.cx(cell[1]);
      big.y = this.cy(cell[0]);
      big.roundRect(-s * 2.5, -s * 2.5, s * 5, s * 5, s * 0.4).fill({ color: 0x5bc0f8, alpha: 0.5 });
      big.scale.set(0.2);
      this.fx.addChild(big);
      await tween(big, { scale: 1 }, 220);
      void tween(big, { alpha: 0 }, 260, easeInQuad).then(() => big.destroy());
    } else if (specials[0] === "rainbow" && specials[1] === "rainbow") {
      const flash = new Graphics();
      flash.rect(0, 0, this.pixelWidth, this.pixelHeight).fill({ color: 0xffffff, alpha: 0.7 });
      this.fx.addChild(flash);
      void tween(flash, { alpha: 0 }, 420, easeInQuad).then(() => flash.destroy());
    }
    await ring;
  }

  private async animActivation(p: Pos, special: string, delay = 0, big = false): Promise<void> {
    if (delay > 0) await wait(delay);
    const g = new Graphics();
    const s = this.cell;
    if (special === "line_row" || special === "line_col") {
      // A Garden Hose: two jets spray out from it both ways, along its row
      // or column, at the speed the tiles pop.
      const row = special === "line_row";
      const n = row ? this.cols : this.rows;
      const at = row ? p[1] : p[0];
      const far = Math.max(at, n - 1 - at);
      this.fx.addChild(g);
      const w = s * 0.42;
      await animate(Math.max(1, far) * HOSE_MS, (t) => {
        const d = t * far * s;
        const lo = Math.max(PAD, PAD + at * s + s / 2 - d - s / 2);
        const hi = Math.min(PAD + n * s, PAD + at * s + s / 2 + d + s / 2);
        const mid = PAD + (row ? p[0] : p[1]) * s + s / 2;
        g.clear();
        if (row) {
          g.roundRect(lo, mid - w / 2, hi - lo, w, w / 2).fill({ color: 0x5bc0f8, alpha: 0.85 });
          g.circle(lo + w / 2, mid, s * 0.3).fill({ color: 0xdff4ff, alpha: 0.95 });
          g.circle(hi - w / 2, mid, s * 0.3).fill({ color: 0xdff4ff, alpha: 0.95 });
        } else {
          g.roundRect(mid - w / 2, lo, w, hi - lo, w / 2).fill({ color: 0x5bc0f8, alpha: 0.85 });
          g.circle(mid, lo + w / 2, s * 0.3).fill({ color: 0xdff4ff, alpha: 0.95 });
          g.circle(mid, hi - w / 2, s * 0.3).fill({ color: 0xdff4ff, alpha: 0.95 });
        }
      });
      await tween(g, { alpha: 0 }, 180, easeInQuad);
      g.destroy();
      return;
    } else if (special === "propeller") {
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.rect(-s * 1.5, -s * 0.3, s * 3, s * 0.6).fill({ color: 0xfff6c8, alpha: 0.7 });
      g.rect(-s * 0.3, -s * 1.5, s * 0.6, s * 3).fill({ color: 0xfff6c8, alpha: 0.7 });
      this.fx.addChild(g);
      await tween(g, { alpha: 0 }, 260, easeInQuad);
      g.destroy();
      return;
    } else if (special === "bomb") {
      // A splash: water fills the 5x5 (7x7 for two Sprinklers), a ring spreads, and drops fly out.
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      const half = (big ? 3.5 : 2.5) * s;
      g.roundRect(-half, -half, half * 2, half * 2, s * 0.35).fill({ color: 0x5bc0f8, alpha: 0.55 });
      g.scale.set(0.3);
      this.fx.addChild(g);
      const ring = new Graphics();
      ring.x = g.x;
      ring.y = g.y;
      ring.circle(0, 0, s * 0.8).stroke({ width: 5, color: 0xdff4ff, alpha: 0.95 });
      ring.scale.set(0.4);
      this.fx.addChild(ring);
      this.burst(g.x, g.y, [0x5bc0f8, 0xdff4ff, 0x9fdcff], big ? 20 : 14, s * (big ? 3.6 : 2.6));
      await Promise.all([
        tween(g, { scale: 1 }, SPLASH_MS + (big ? 3 : 2) * SPLASH_RING_MS, easeOutCubic),
        tween(ring, { scale: big ? 4.6 : 3.3 }, 360, easeOutCubic),
        tween(ring, { alpha: 0 }, 320, easeInQuad),
      ]);
      await tween(g, { alpha: 0 }, 160, easeInQuad);
      g.destroy();
      ring.destroy();
      return;
    } else {
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.circle(0, 0, s * 0.5).stroke({ width: 6, color: 0xffffff });
      g.scale.set(0.5);
      this.fx.addChild(g);
      await Promise.all([tween(g, { scale: 4 }, 360), tween(g, { alpha: 0 }, 360)]);
      g.destroy();
      return;
    }
    this.fx.addChild(g);
    await tween(g, { alpha: 0 }, 260, easeInQuad);
    g.destroy();
  }

  /** A Butterfly (propeller) flies to its target on a curved path that
   * varies each time. It grows to its largest halfway there, then shrinks
   * back to normal size as it lands, flapping its wings the whole way. */
  private async animPropeller(from: Pos, to: Pos, delay: number, payload = "none"): Promise<void> {
    await wait(delay);
    // The Butterfly lifts off its own tile (the tile empties as it goes).
    // In a combo it picks up the other power-up and carries it, so that
    // piece leaves the board too.
    for (const sp of this.sprites.values()) {
      if (Math.abs(sp.x - this.cx(from[1])) < 2 && Math.abs(sp.y - this.cy(from[0])) < 2) {
        if (sp.tile?.special === "propeller" || (payload !== "none" && sp.tile?.special === payload)) sp.alpha = 0;
      }
    }
    const p = makeButterfly(this.cell);
    if (payload !== "none" && payload !== "propeller") {
      const cargo = makeTile({ color: 255, special: payload as Tile["special"] }, this.cell * 0.55);
      cargo.y = this.cell * 0.32;
      p.addChild(cargo);
    }
    const x0 = this.cx(from[1]);
    const y0 = this.cy(from[0]);
    const x2 = this.cx(to[1]);
    const y2 = this.cy(to[0]);
    p.x = x0;
    p.y = y0;
    this.fx.addChild(p);
    // A random bend to one side, more for longer flights.
    const dx = x2 - x0;
    const dy = y2 - y0;
    const len = Math.hypot(dx, dy) || 1;
    const bend = (Math.random() < 0.5 ? -1 : 1) * (0.6 * this.cell + Math.random() * 0.35 * len);
    const x1 = (x0 + x2) / 2 + (-dy / len) * bend;
    const y1 = (y0 + y2) / 2 + (dx / len) * bend;
    const ms = 360 + 45 * (len / this.cell);
    const peak = 1.9;
    await animate(ms, (t) => {
      const u = 1 - t;
      p.x = u * u * x0 + 2 * u * t * x1 + t * t * x2;
      p.y = u * u * y0 + 2 * u * t * y1 + t * t * y2;
      // Face along the path (the art faces up).
      const tx = 2 * u * (x1 - x0) + 2 * t * (x2 - x1);
      const ty = 2 * u * (y1 - y0) + 2 * t * (y2 - y1);
      p.rotation = Math.atan2(ty, tx) + Math.PI / 2;
      const size = 1 + (peak - 1) * Math.sin(Math.PI * t);
      const flap = 0.7 + 0.3 * Math.abs(Math.cos(t * ms * 0.035));
      p.scale.set(size * flap, size);
    });
    await tween(p, { scale: 0, alpha: 0.3 }, 120, easeInQuad);
    p.destroy();
  }

  private async animClear(tiles: ClearedTile[]): Promise<void> {
    const anims: Promise<void>[] = [];
    // Fewer sparks each when a lot clears at once, so big combos stay smooth.
    const sparks = tiles.length > 30 ? 2 : tiles.length > 12 ? 3 : 5;
    for (const t of tiles) {
      const sp = this.sprites.get(key(t.cell));
      if (!sp) continue;
      this.sprites.delete(key(t.cell));
      if (sp === this.lifted) this.lifted = null;
      const color = t.special === "none" && COLORS[t.color] ? COLORS[t.color].fill : 0xffe066;
      this.burst(sp.x, sp.y, [color, 0xffffff], sparks, this.cell * 0.7);
      this.hooks.cleared?.(t, sp.x, sp.y);
      anims.push(
        (async () => {
          stopTweens(sp);
          await tween(sp, { scale: 1.2 }, 50, easeOutCubic);
          await Promise.all([tween(sp, { scale: 0 }, 120, easeInQuad), tween(sp, { alpha: 0 }, 120)]);
          sp.destroy();
        })(),
      );
    }
    await Promise.all(anims);
  }

  /** A match that makes a power-up: its gems slide into the cell where the
   * power-up will appear, shrinking as they go, and merge with a flash. */
  private async animMerge(tiles: ClearedTile[], at: Pos): Promise<void> {
    const x = this.cx(at[1]);
    const y = this.cy(at[0]);
    const anims: Promise<void>[] = [];
    for (const t of tiles) {
      const sp = this.sprites.get(key(t.cell));
      if (!sp) continue;
      this.sprites.delete(key(t.cell));
      if (sp === this.lifted) this.lifted = null;
      this.hooks.cleared?.(t, sp.x, sp.y);
      const home = key(t.cell) === key(at);
      // Draw the sliding gems above the rest, the farthest ones a touch later.
      this.tiles.addChild(sp);
      const far = Math.abs(t.cell[0] - at[0]) + Math.abs(t.cell[1] - at[1]);
      anims.push(
        (async () => {
          stopTweens(sp);
          if (home) {
            await tween(sp, { scale: 1.18 }, 120, easeOutCubic);
            await wait(90);
          } else {
            await tween(sp, { scale: 1.08 }, 60, easeOutCubic);
            await Promise.all([
              tween(sp, { x, y }, 150 + 25 * far, easeInQuad),
              tween(sp, { scale: 0.55 }, 150 + 25 * far, easeInQuad),
            ]);
          }
          sp.destroy();
        })(),
      );
    }
    await Promise.all(anims);
    const color = tiles[0] && COLORS[tiles[0].color] ? COLORS[tiles[0].color].fill : 0xffe066;
    this.burst(x, y, [color, 0xffffff], 6, this.cell * 0.6);
  }

  /** Small sparks flying out from a point and fading. Not awaited. */
  private burst(x: number, y: number, colors: number[], n: number, reach: number): void {
    for (let i = 0; i < n; i++) {
      const a = (Math.PI * 2 * i) / n + Math.random() * 0.6;
      const d = reach * (0.55 + Math.random() * 0.45);
      const dot = new Graphics().circle(0, 0, 2.5 + Math.random() * 2.5).fill(colors[i % colors.length]);
      dot.x = x;
      dot.y = y;
      this.fx.addChild(dot);
      void Promise.all([
        tween(dot, { x: x + Math.cos(a) * d, y: y + Math.sin(a) * d }, 320, easeOutCubic),
        tween(dot, { alpha: 0 }, 320, easeInQuad),
      ]).then(() => dot.destroy());
    }
  }

  /** Points float up from the middle of a match. Not awaited. */
  private popScore(cells: Pos[], points: number, cascade: number): void {
    if (cells.length === 0) return;
    const x = cells.reduce((sum, p) => sum + this.cx(p[1]), 0) / cells.length;
    const y = cells.reduce((sum, p) => sum + this.cy(p[0]), 0) / cells.length;
    const t = new Text({
      text: `+${points}`,
      style: {
        fontFamily: "Trebuchet MS, Segoe UI, sans-serif",
        fontSize: 20 + Math.min(cascade - 1, 4) * 3,
        fontWeight: "900",
        fill: 0xffffff,
        stroke: { color: 0x2f7d32, width: 5 },
      },
    });
    t.anchor.set(0.5);
    t.x = x;
    t.y = y;
    this.fx.addChild(t);
    void (async () => {
      t.scale.set(0.6);
      await tween(t, { scale: 1 }, 120, easeOutBack);
      await Promise.all([tween(t, { y: y - this.cell * 0.8 }, 520, easeOutCubic), tween(t, { alpha: 0 }, 520, easeInQuad)]);
      t.destroy();
    })();
  }

  /** Shakes the whole board for a moment: the weight of a combo. Moves the
   * canvas on the page, so the board's edges never get clipped. */
  private async shake(amount: number, ms: number): Promise<void> {
    const canvas = document.querySelector<HTMLCanvasElement>("#stage canvas");
    if (!canvas || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    await animate(ms, (t) => {
      const k = amount * (1 - t);
      canvas.style.transform = `translate(${(Math.random() * 2 - 1) * k}px, ${(Math.random() * 2 - 1) * k}px)`;
    });
    canvas.style.transform = "";
  }

  private async animFall(falls: { from: Pos; to: Pos }[], spawns: { cell: Pos; color: number; special?: Special }[]): Promise<void> {
    const anims: Promise<void>[] = [];
    // Slow enough to watch: a big clear should take a moment to rain down.
    // Lower gems start first, so each column pours in from the bottom up.
    const ms = (rows: number) => (230 + 150 * Math.sqrt(rows)) * this.pace;
    const lag = (row: number) => (this.rows - 1 - row) * 28 * this.pace;
    const fall = (sp: TileSprite, to: { x?: number; y: number }, rows: number, row: number) =>
      wait(lag(row)).then(() => tween(sp, to, ms(rows), easeFall));
    // Take every falling sprite out of the map first, then put them back.
    const moving = falls.map((f) => ({ f, sp: this.sprites.get(key(f.from)) }));
    for (const { f } of moving) this.sprites.delete(key(f.from));
    for (const { f, sp } of moving) {
      if (!sp) continue;
      this.sprites.set(key(f.to), sp);
      anims.push(fall(sp, { x: this.cx(f.to[1]), y: this.cy(f.to[0]) }, Math.max(1, f.to[0] - f.from[0]), f.to[0]));
    }
    // New tiles drop in from above, each column as a stack.
    const perCol = new Map<number, number>();
    for (const s of spawns) perCol.set(s.cell[1], (perCol.get(s.cell[1]) ?? 0) + 1);
    for (const s of spawns) {
      const drop = perCol.get(s.cell[1])!;
      const sp = this.addTile(s.cell, { color: s.color, special: s.special ?? "none" }, this.cy(s.cell[0] - drop));
      anims.push(fall(sp, { y: this.cy(s.cell[0]) }, drop, s.cell[0]));
    }
    await Promise.all(anims);
  }

  /** Obstacles take their hits: the state updates and the hit shows. */
  private async animObstacles(list: GameEvent[]): Promise<void> {
    const s = this.cell;
    for (const e of list) {
      if (e.type === "blocker_hit") {
        const cell = this.cells[e.cell[0]][e.cell[1]];
        const was = cell.blocker;
        cell.blocker = e.hp > 0 && was ? { ...was, hp: e.hp, petals: e.petals } : null;
        const colors: Record<string, number[]> = {
          log: [0xa66a35, 0xe2b77a],
          stone: [0x8a9199, 0xd9dee3],
          seed_pod: [0x6aa84f, 0xf2e2a0],
          flower: [0xffd23f, 0xffffff],
          planter: [0x9c6b3c, 0x5b3a1e],
          weed: [0x2f6b1f, 0x6aa84f],
        };
        this.burst(this.cx(e.cell[1]), this.cy(e.cell[0]), colors[e.kind] ?? [0xffffff], e.hp === 0 ? 9 : 5, s * (e.hp === 0 ? 0.9 : 0.6));
        if (e.hp === 0) this.hooks.obstacle?.(e.kind, this.cx(e.cell[1]), this.cy(e.cell[0]));
        sfx.obstacle(e.kind, e.hp === 0);
      } else if (e.type === "seed_pod_burst") {
        const g = new Graphics();
        g.x = this.cx(e.cell[1]);
        g.y = this.cy(e.cell[0]);
        g.roundRect(-s * 1.5, -s * 1.5, s * 3, s * 3, s * 0.4).fill({ color: 0x6aa84f, alpha: 0.5 });
        g.scale.set(0.3);
        this.fx.addChild(g);
        this.burst(g.x, g.y, [0x6aa84f, 0xf2e2a0, 0x2c5a1b], 12, s * 1.6);
        sfx.sprinkler();
        void tween(g, { scale: 1 }, 160, easeOutCubic).then(() => tween(g, { alpha: 0 }, 200, easeInQuad)).then(() => g.destroy());
      } else if (e.type === "vines_broken") {
        this.cells[e.cell[0]][e.cell[1]].vines = false;
        this.hooks.obstacle?.("vines", this.cx(e.cell[1]), this.cy(e.cell[0]));
        this.burst(this.cx(e.cell[1]), this.cy(e.cell[0]), [0x2c5a1b, 0x6aa84f, 0x8b2e2e], 6, s * 0.7);
        sfx.obstacle("vines", true);
      } else if (e.type === "bird_caught") {
        this.cells[e.cell[0]][e.cell[1]].bird = false;
        this.hooks.bird?.(this.cx(e.cell[1]), this.cy(e.cell[0]));
        const bird = makeBird(s);
        bird.x = this.cx(e.cell[1]) + s * 0.18;
        bird.y = this.cy(e.cell[0]) - s * 0.22;
        this.fx.addChild(bird);
        sfx.bird(true);
        void Promise.all([
          tween(bird, { y: bird.y - s * 1.6, scale: 1.6 }, 520, easeOutCubic),
          tween(bird, { alpha: 0 }, 520, easeInQuad),
        ]).then(() => bird.destroy());
      }
    }
    this.drawObstacles();
    await wait(160);
  }

  /** An acorn reaches the bottom row: it drops out of the board. */
  private async animAcorn(p: Pos): Promise<void> {
    const sp = this.sprites.get(key(p));
    this.sprites.delete(key(p));
    sfx.acorn();
    this.hooks.acorn?.(this.cx(p[1]), this.cy(p[0]));
    if (!sp) return;
    await Promise.all([tween(sp, { y: sp.y + this.cell * 0.9, scale: 0.6 }, 320, easeInQuad), tween(sp, { alpha: 0 }, 320)]);
    sp.destroy();
  }

  /** End-of-move rules: a weed grows, a storm counts down, a bird hops. */
  private async animEndOfMove(e: GameEvent): Promise<void> {
    const s = this.cell;
    if (e.type === "weed_spread") {
      const sp = this.sprites.get(key(e.to));
      this.sprites.delete(key(e.to));
      sfx.obstacle("weed", false);
      if (sp) await Promise.all([tween(sp, { scale: 0 }, 220, easeInQuad), tween(sp, { alpha: 0 }, 220)]).then(() => sp.destroy());
      this.cells[e.to[0]][e.to[1]].blocker = { kind: "weed", hp: 1, petals: 0, group: 0 };
      this.drawObstacles();
    } else if (e.type === "storm_tick") {
      const sp = this.sprites.get(key(e.cell));
      if (sp?.tile) {
        const fresh = this.addTile(e.cell, { ...sp.tile, storm: e.left });
        fresh.scale.set(1.25);
        void tween(fresh, { scale: 1 }, 220, easeOutBack);
        if (e.left <= 3) {
          // A warning shake.
          const x = fresh.x;
          void (async () => {
            for (const dx of [-5, 5, -4, 4, -2, 0]) await tween(fresh, { x: x + dx }, 40);
          })();
        }
      }
      sfx.storm(e.left);
      if (e.left <= 3) await wait(120);
    } else if (e.type === "bird_hopped") {
      this.cells[e.from[0]][e.from[1]].bird = false;
      this.drawObstacles();
      const bird = makeBird(s);
      bird.x = this.cx(e.from[1]) + s * 0.18;
      bird.y = this.cy(e.from[0]) - s * 0.22;
      if (e.to[1] < e.from[1]) bird.scale.x = -1;
      this.fx.addChild(bird);
      sfx.bird(false);
      await tween(bird, { x: this.cx(e.to[1]) + s * 0.18, y: this.cy(e.to[0]) - s * 0.22 }, 320, easeOutCubic);
      bird.destroy();
      this.cells[e.to[0]][e.to[1]].bird = true;
      this.drawObstacles();
    }
  }

  private async animShuffle(tiles: ClearedTile[]): Promise<void> {
    await Promise.all([...this.sprites.values()].map((sp) => tween(sp, { scale: 0 }, 200, easeInQuad)));
    for (const sp of this.sprites.values()) sp.destroy();
    this.sprites.clear();
    const anims: Promise<void>[] = [];
    for (const t of tiles) {
      const sp = this.addTile(t.cell, { color: t.color, special: t.special });
      sp.scale.set(0);
      anims.push(tween(sp, { scale: 1 }, 260, easeOutBack));
    }
    await Promise.all(anims);
  }
}
