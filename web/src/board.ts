// Draws the board and plays the engine's event list as animation. The board
// never decides anything about the rules: it moves sprites where the events
// say, then checks itself against the engine's view.

import { Container, Graphics, Rectangle } from "pixi.js";
import type { CellView, ClearedTile, GameEvent, Pos, Tile, View } from "./engine";
import { makePropeller, makeTile } from "./tiles";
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
    this.bg.roundRect(0, 0, this.pixelWidth, this.pixelHeight, 16).fill({ color: 0x1b2a20, alpha: 0.9 });
    this.mask_.clear();
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (!this.cells[r][c].playable) continue;
        const shade = (r + c) % 2 === 0 ? 0x3b5443 : 0x344b3c;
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
      .stroke({ width: 3, color: 0xffffff, alpha: 0.95 });
  }

  showHint(cells: Pos[] | null): void {
    this.hint.clear();
    if (!cells) return;
    const s = this.cell;
    for (const p of cells) {
      this.hint.roundRect(PAD + p[1] * s + 4, PAD + p[0] * s + 4, s - 8, s - 8, 10).fill({ color: 0xffffff, alpha: 0.22 });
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
    for (const e of events) {
      switch (e.type) {
        case "swapped":
          await this.animSwap(e.a, e.b);
          break;
        case "hammered":
          await this.animHammer(e.cell);
          break;
        case "matched":
          break;
        case "special_activated":
          effects.push(this.animActivation(e.cell, e.special));
          break;
        case "propeller_launched":
          effects.push(this.animPropeller(e.from, e.to, effects.length * 60));
          break;
        case "cleared":
          await Promise.all(effects);
          effects = [];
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

  private async animActivation(p: Pos, special: string): Promise<void> {
    const g = new Graphics();
    const s = this.cell;
    if (special === "line_row") {
      g.roundRect(PAD, PAD + p[0] * s + s * 0.3, this.cols * s, s * 0.4, s * 0.2).fill({ color: 0xffffff, alpha: 0.85 });
    } else if (special === "line_col") {
      g.roundRect(PAD + p[1] * s + s * 0.3, PAD, s * 0.4, this.rows * s, s * 0.2).fill({ color: 0xffffff, alpha: 0.85 });
    } else if (special === "propeller") {
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.rect(-s * 1.5, -s * 0.3, s * 3, s * 0.6).fill({ color: 0x7fd1ff, alpha: 0.6 });
      g.rect(-s * 0.3, -s * 1.5, s * 0.6, s * 3).fill({ color: 0x7fd1ff, alpha: 0.6 });
      this.fx.addChild(g);
      await tween(g, { alpha: 0 }, 260, easeInQuad);
      g.destroy();
      return;
    } else if (special === "bomb") {
      g.x = this.cx(p[1]);
      g.y = this.cy(p[0]);
      g.roundRect(-s * 1.5, -s * 1.5, s * 3, s * 3, s * 0.3).fill({ color: 0xffd447, alpha: 0.55 });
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

  /** A propeller lifts off its cell and flies to its target. */
  private async animPropeller(from: Pos, to: Pos, delay: number): Promise<void> {
    await wait(delay);
    const p = makePropeller(this.cell);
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
