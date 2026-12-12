// Draws the board and plays the engine's event list as animation. The board
// never decides anything about the rules: it moves sprites where the events
// say, then checks itself against the engine's view.

import { Container, Graphics, Rectangle } from "pixi.js";
import type { CellView, ClearedTile, GameEvent, Pos, Tile, View } from "./engine";
import { makeDaisy, makeTile } from "./tiles";
import { easeInQuad, easeOutBack, easeOutBounce, tween, wait } from "./tween";

const PAD = 10;

type TileSprite = Container & { tile?: Tile };

const key = (p: Pos) => `${p[0]},${p[1]}`;

export class BoardView extends Container {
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
  private sprites = new Map<string, TileSprite>();

  constructor(cell: number) {
    super();
    this.cell = cell;
    this.addChild(this.bg, this.jelly, this.selection, this.hint, this.tiles, this.fx, this.mask_);
    this.tiles.mask = this.mask_;
    this.eventMode = "static";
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
    this.bg.roundRect(0, 0, this.pixelWidth, this.pixelHeight, 16).fill(0x8b5a2b).stroke({ width: 4, color: 0x5a3416 });
    this.mask_.clear();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (!this.cells[r][c].playable) continue;
        const shade = (r + c) % 2 === 0 ? 0xa8d98f : 0x9bcf80;
        this.bg.roundRect(PAD + c * s + 1, PAD + r * s + 1, s - 2, s - 2, 8).fill(shade);
        this.mask_.rect(PAD + c * s, PAD + r * s, s, s).fill(0xffffff);
      }
    }
    this.drawJelly();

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
        this.jelly
          .roundRect(PAD + c * s + 3, PAD + r * s + 3, s - 6, s - 6, 10)
          .fill({ color: 0xf28fb5, alpha: j >= 2 ? 0.85 : 0.45 })
          .stroke({ width: j >= 2 ? 3 : 2, color: 0xffc2da, alpha: 0.9 });
      }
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
    if (!p) return;
    const s = this.cell;
    this.selection
      .roundRect(PAD + p[1] * s + 2, PAD + p[0] * s + 2, s - 4, s - 4, 10)
      .stroke({ width: 3, color: 0x14401a, alpha: 0.95 });
  }

  showHint(cells: Pos[] | null): void {
    this.hint.clear();
    if (!cells) return;
    const s = this.cell;
    for (const p of cells) {
      this.hint.roundRect(PAD + p[1] * s + 4, PAD + p[0] * s + 4, s - 8, s - 8, 10).fill({ color: 0x14401a, alpha: 0.22 });
    }
  }

  /** A rejected swap: the two tiles nudge toward each other and back. */
  async bump(a: Pos, b: Pos): Promise<void> {
    const sa = this.sprites.get(key(a));
    const sb = this.sprites.get(key(b));
    if (!sa || !sb) return;
    const dx = (this.cx(b[1]) - this.cx(a[1])) * 0.25;
    const dy = (this.cy(b[0]) - this.cy(a[0])) * 0.25;
    await Promise.all([tween(sa, { x: sa.x + dx, y: sa.y + dy }, 90), tween(sb, { x: sb.x - dx, y: sb.y - dy }, 90)]);
    await Promise.all([
      tween(sa, { x: this.cx(a[1]), y: this.cy(a[0]) }, 140),
      tween(sb, { x: this.cx(b[1]), y: this.cy(b[0]) }, 140),
    ]);
  }

  // ------------------------------------------------------------ playback

  async play(events: GameEvent[]): Promise<void> {
    let effects: Promise<void>[] = [];
    let falls: { from: Pos; to: Pos }[] = [];
    let spawns: { cell: Pos; color: number }[] = [];
    // A combo: power-ups made by a Rainbow show for a beat before they fire,
    // and activations ripple out one after another.
    let inCombo = false;
    let converting = false;
    let fired = 0;
    for (const e of events) {
      switch (e.type) {
        case "swapped":
          await this.animSwap(e.a, e.b);
          break;
        case "hammered":
          await this.animHammer(e.cell);
          break;
        case "tapped":
          await this.animTap(e.cell);
          break;
        case "combined":
          await this.animCombined(e.cell, e.other, e.specials);
          inCombo = true;
          break;
        case "matched":
          break;
        case "special_activated":
          if (converting) {
            await wait(450);
            converting = false;
          }
          effects.push(this.animActivation(e.cell, e.special, Math.min(fired * 45, 1400)));
          fired++;
          break;
        case "propeller_launched":
          effects.push(this.animPropeller(e.from, e.to, effects.length * 60));
          break;
        case "cleared":
          await Promise.all(effects);
          effects = [];
          inCombo = false;
          converting = false;
          fired = 0;
          await this.animClear(e.tiles);
          break;
        case "jelly_hit":
          this.cells[e.cell[0]][e.cell[1]].jelly = e.strength;
          this.drawJelly();
          break;
        case "special_created": {
          const sp = this.addTile(e.cell, { color: e.color, special: e.special });
          sp.scale.set(0.2);
          void tween(sp, { scale: 1 }, 260, easeOutBack);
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
          await this.animFall(falls, spawns);
          falls = [];
          spawns = [];
          await wait(40);
          break;
        case "shuffled":
          await this.animShuffle(e.tiles);
          break;
        case "move_end":
          break;
      }
    }
  }

  /** Makes the sprites match the engine's view exactly. Returns the number
   * of cells it had to fix, which should always be 0. */
  reconcile(view: View): number {
    let fixed = 0;
    for (let r = 0; r < view.rows; r++) {
      for (let c = 0; c < view.cols; c++) {
        const want = view.board[r][c];
        this.cells[r][c].jelly = want.jelly;
        const sp = this.sprites.get(key([r, c]));
        const have = sp?.tile;
        const same =
          (!want.tile && !sp) ||
          (want.tile && have && want.tile.color === have.color && want.tile.special === have.special);
        if (!same) {
          fixed++;
          if (sp) {
            sp.destroy();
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
    this.drawJelly();
    if (fixed > 0) console.warn(`board: reconciled ${fixed} cells with the engine view`);
    return fixed;
  }

  private async animSwap(a: Pos, b: Pos): Promise<void> {
    const sa = this.sprites.get(key(a));
    const sb = this.sprites.get(key(b));
    this.select(null);
    this.showHint(null);
    await Promise.all([
      sa ? tween(sa, { x: this.cx(b[1]), y: this.cy(b[0]) }, 170) : Promise.resolve(),
      sb ? tween(sb, { x: this.cx(a[1]), y: this.cy(a[0]) }, 170) : Promise.resolve(),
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

  private async animActivation(p: Pos, special: string, delay = 0): Promise<void> {
    if (delay > 0) await wait(delay);
    const g = new Graphics();
    const s = this.cell;
    if (special === "line_row" || special === "line_col") {
      // A Garden Hose: a jet of water sweeps left to right, or top to bottom.
      const row = special === "line_row";
      const n = row ? this.cols : this.rows;
      this.fx.addChild(g);
      for (let k = 1; k <= n; k++) {
        g.clear();
        if (row) {
          g.roundRect(PAD, PAD + p[0] * s + s * 0.3, k * s, s * 0.4, s * 0.2).fill({ color: 0x5bc0f8, alpha: 0.85 });
          g.circle(PAD + k * s, PAD + p[0] * s + s * 0.5, s * 0.28).fill({ color: 0xdff4ff, alpha: 0.9 });
        } else {
          g.roundRect(PAD + p[1] * s + s * 0.3, PAD, s * 0.4, k * s, s * 0.2).fill({ color: 0x5bc0f8, alpha: 0.85 });
          g.circle(PAD + p[1] * s + s * 0.5, PAD + k * s, s * 0.28).fill({ color: 0xdff4ff, alpha: 0.9 });
        }
        await wait(16);
      }
      await tween(g, { alpha: 0 }, 220, easeInQuad);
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
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.roundRect(-s * 1.5, -s * 1.5, s * 3, s * 3, s * 0.3).fill({ color: 0x5bc0f8, alpha: 0.5 });
      g.scale.set(0.3);
      this.fx.addChild(g);
      await tween(g, { scale: 1 }, 180);
      await tween(g, { alpha: 0 }, 180, easeInQuad);
      g.destroy();
      return;
    } else {
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.circle(0, 0, s * 0.5).stroke({ width: 6, color: 0xffffff });
      g.scale.set(0.5);
      this.fx.addChild(g);
      await Promise.all([tween(g, { scale: 4 }, 320), tween(g, { alpha: 0 }, 320)]);
      g.destroy();
      return;
    }
    this.fx.addChild(g);
    await tween(g, { alpha: 0 }, 260, easeInQuad);
    g.destroy();
  }

  /** A Daisy (propeller) lifts off its cell and flies to its target. */
  private async animPropeller(from: Pos, to: Pos, delay: number): Promise<void> {
    await wait(delay);
    const p = makeDaisy(this.cell);
    p.x = this.cx(from[1]);
    p.y = this.cy(from[0]);
    this.fx.addChild(p);
    await tween(p, { scale: 1.3 }, 120);
    const dist = Math.hypot(to[0] - from[0], to[1] - from[1]);
    await Promise.all([
      tween(p, { x: this.cx(to[1]), y: this.cy(to[0]) }, 220 + 40 * dist),
      tween(p, { rotation: Math.PI * 2 * (2 + dist / 3) }, 220 + 40 * dist),
    ]);
    await tween(p, { scale: 0, alpha: 0.3 }, 120, easeInQuad);
    p.destroy();
  }

  private async animClear(tiles: ClearedTile[]): Promise<void> {
    const anims: Promise<void>[] = [];
    for (const t of tiles) {
      const sp = this.sprites.get(key(t.cell));
      if (!sp) continue;
      this.sprites.delete(key(t.cell));
      anims.push(
        Promise.all([tween(sp, { scale: 0 }, 190, easeInQuad), tween(sp, { alpha: 0.2 }, 190)]).then(() =>
          sp.destroy(),
        ),
      );
    }
    await Promise.all(anims);
  }

  private async animFall(falls: { from: Pos; to: Pos }[], spawns: { cell: Pos; color: number }[]): Promise<void> {
    const anims: Promise<void>[] = [];
    const ms = (rows: number) => 120 + 55 * Math.sqrt(rows) * 2;
    // Take every falling sprite out of the map first, then put them back.
    const moving = falls.map((f) => ({ f, sp: this.sprites.get(key(f.from)) }));
    for (const { f } of moving) this.sprites.delete(key(f.from));
    for (const { f, sp } of moving) {
      if (!sp) continue;
      this.sprites.set(key(f.to), sp);
      anims.push(tween(sp, { y: this.cy(f.to[0]) }, ms(f.to[0] - f.from[0]), easeOutBounce));
    }
    // New tiles drop in from above, each column as a stack.
    const perCol = new Map<number, number>();
    for (const s of spawns) perCol.set(s.cell[1], (perCol.get(s.cell[1]) ?? 0) + 1);
    for (const s of spawns) {
      const drop = perCol.get(s.cell[1])!;
      const sp = this.addTile(s.cell, { color: s.color, special: "none" }, this.cy(s.cell[0] - drop));
      anims.push(tween(sp, { y: this.cy(s.cell[0]) }, ms(drop), easeOutBounce));
    }
    await Promise.all(anims);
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
