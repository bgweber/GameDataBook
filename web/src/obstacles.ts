// Art for Gem Garden's obstacles and the pieces that sit on gems. All of it
// is original and drawn in code, so it stays sharp and prints well: each
// piece has its own outline and shape, not just a color, so it reads in
// black and white and for color-blind players.

import { Container, Graphics } from "pixi.js";
import type { Blocker } from "./engine";
import { COLORS } from "./tiles";

const INK = 0x3a2a1a;

/** Hits left, as small round pips along the top edge. */
function pips(g: Graphics, r: number, hp: number, fill: number): void {
  for (let i = 0; i < hp; i++) {
    const x = (i - (hp - 1) / 2) * r * 0.42;
    g.circle(x, -r * 0.86, r * 0.15).fill(fill).stroke({ width: 1.5, color: INK });
  }
}

/** A log: one to three stacked logs, so its strength shows at a glance. */
function log(g: Graphics, r: number, hp: number): void {
  const n = Math.max(1, Math.min(3, hp));
  const h = r * 0.52;
  const top = -((n - 1) * h) / 2;
  for (let i = n - 1; i >= 0; i--) {
    const y = top + i * h;
    g.roundRect(-r * 0.92, y - h * 0.48, r * 1.84, h * 0.96, h * 0.45).fill(0xa66a35).stroke({ width: 2.5, color: 0x5a3416 });
    g.moveTo(-r * 0.55, y - h * 0.12).lineTo(r * 0.3, y - h * 0.12).stroke({ width: 1.5, color: 0x7a4a22 });
    // The cut end, with its rings.
    g.ellipse(r * 0.7, y, h * 0.34, h * 0.42).fill(0xe2b77a).stroke({ width: 2, color: 0x5a3416 });
    g.ellipse(r * 0.7, y, h * 0.16, h * 0.2).stroke({ width: 1.2, color: 0xa66a35 });
  }
}

/** A stone: a grey rock that gets smaller and cracked as it weakens. */
function stone(g: Graphics, r: number, hp: number): void {
  const s = 0.62 + 0.13 * Math.max(1, Math.min(3, hp));
  const pts = [-0.9, 0.2, -0.6, -0.65, 0.05, -0.9, 0.75, -0.55, 0.92, 0.25, 0.5, 0.82, -0.45, 0.8].map((v) => v * r * s);
  g.poly(pts).fill(hp >= 3 ? 0x6f7680 : hp === 2 ? 0x8a9199 : 0xa5acb3).stroke({ width: 3, color: 0x33383d });
  g.poly([-0.5, -0.45, -0.1, -0.62, 0.3, -0.45, -0.1, -0.2].map((v) => v * r * s)).fill({ color: 0xffffff, alpha: 0.25 });
  if (hp <= 2) g.moveTo(-0.1 * r, -0.7 * r * s).lineTo(0.05 * r, -0.1 * r).lineTo(-0.2 * r, 0.35 * r).stroke({ width: 2, color: 0x33383d });
  if (hp <= 1) g.moveTo(0.6 * r * s, -0.2 * r).lineTo(0.15 * r, 0.1 * r).lineTo(0.3 * r, 0.6 * r * s).stroke({ width: 2, color: 0x33383d });
  pips(g, r, hp, 0xd9dee3);
}

/** A seed pod: a fat green pod with a seam, swelling with its strength. */
function seedPod(g: Graphics, r: number, hp: number): void {
  const s = 0.68 + 0.1 * Math.max(1, Math.min(3, hp));
  g.ellipse(0, r * 0.05, r * 0.62 * s, r * 0.86 * s).fill(0x6aa84f).stroke({ width: 3, color: 0x2c5a1b });
  g.moveTo(0, -r * 0.8 * s).quadraticCurveTo(r * 0.18, 0, 0, r * 0.9 * s).stroke({ width: 2, color: 0x2c5a1b });
  for (const y of [-0.38, 0.05, 0.48]) g.circle(-r * 0.22, y * r * s, r * 0.09).fill(0xf2e2a0).stroke({ width: 1, color: 0x2c5a1b });
  g.moveTo(0, -r * 0.82 * s).lineTo(r * 0.12, -r * 1.0).stroke({ width: 3, color: 0x2c5a1b });
  pips(g, r, hp, 0xb5e08f);
}

/** A flower bud: four petals, one per gem color (top red, right blue, bottom
 * green, left yellow). Open petals show their color and shape; closed ones
 * are folded green. */
function flower(g: Graphics, r: number, petals: number): void {
  const spots = [
    [0, -0.55],
    [0.55, 0],
    [0, 0.55],
    [-0.55, 0],
  ];
  for (let k = 0; k < 4; k++) {
    const [x, y] = spots[k];
    const open = (petals & (1 << k)) !== 0;
    const st = COLORS[k];
    if (open) {
      g.circle(x * r, y * r, r * 0.36).fill(st.fill).stroke({ width: 2.5, color: st.edge });
    } else {
      g.ellipse(x * r, y * r, r * (y === 0 ? 0.36 : 0.22), r * (y === 0 ? 0.22 : 0.36)).fill(0x7fb069).stroke({ width: 2, color: 0x2c5a1b });
      // A small mark of the color this petal needs.
      g.circle(x * r, y * r, r * 0.08).fill(st.fill);
    }
  }
  g.circle(0, 0, r * 0.3).fill(0xffd23f).stroke({ width: 2.5, color: 0x8a6a00 });
}

/** A weed: a tuft of dark, spiky leaves. */
function weed(g: Graphics, r: number): void {
  const blades = [-0.7, -0.35, 0, 0.35, 0.7];
  for (const [i, x] of blades.entries()) {
    const h = i % 2 === 0 ? 0.95 : 0.7;
    g.poly([x * r - r * 0.16, r * 0.75, x * r + r * 0.1 * (x < 0 ? -1 : 1), -h * r, x * r + r * 0.16, r * 0.75])
      .fill(i % 2 === 0 ? 0x2f6b1f : 0x3f8a2a)
      .stroke({ width: 2, color: 0x173d0f });
  }
  g.roundRect(-r * 0.85, r * 0.62, r * 1.7, r * 0.26, r * 0.1).fill(0x6b4a2a);
}

/** One obstacle in one cell (planter boxes are drawn whole by makePlanter). */
export function makeObstacle(b: Blocker, size: number): Container {
  const r = size * 0.47;
  const c = new Container();
  const g = new Graphics();
  // A plate filling the cell, so it reads as taken, not as a gem.
  const plate: Record<string, [number, number]> = {
    log: [0xd9b88a, 0x8a5a2b],
    stone: [0xc3cad1, 0x5d646b],
    seed_pod: [0xc2e0a8, 0x4f7f2a],
    flower: [0xf6e7a8, 0xb08a2a],
    weed: [0x9cbf78, 0x2f5a17],
  };
  const [fill, edge] = plate[b.kind] ?? [0xdddddd, 0x666666];
  g.roundRect(-size * 0.48, -size * 0.48, size * 0.96, size * 0.96, size * 0.16).fill(fill).stroke({ width: 2.5, color: edge });
  if (b.kind === "log") log(g, r, b.hp);
  else if (b.kind === "stone") stone(g, r, b.hp);
  else if (b.kind === "seed_pod") seedPod(g, r, b.hp);
  else if (b.kind === "flower") flower(g, r, b.petals);
  else if (b.kind === "weed") weed(g, r);
  c.addChild(g);
  return c;
}

/** A planter box covering `cols` x `rows` cells, drawn from its top-left
 * corner: a wooden box of soil with its hits left on a little sign. */
export function makePlanter(cols: number, rows: number, hp: number, cell: number): Container {
  const c = new Container();
  const g = new Graphics();
  const w = cols * cell - 6;
  const h = rows * cell - 6;
  g.roundRect(3, 3, w, h, 10).fill(0x9c6b3c).stroke({ width: 3, color: 0x5a3416 });
  g.roundRect(11, 11, w - 16, h - 16, 6).fill(0x5b3a1e);
  for (let i = 1; i < rows; i++) g.moveTo(5, 3 + (h * i) / rows).lineTo(3 + w - 2, 3 + (h * i) / rows).stroke({ width: 1.5, color: 0x7a4a22, alpha: 0.6 });
  // Sprouts in the soil.
  for (let k = 0; k < cols * 2; k++) {
    const x = 18 + ((w - 30) * (k + 0.5)) / (cols * 2);
    const y = 16 + ((k * 37) % Math.max(10, h - 34));
    g.ellipse(x - 4, y, 5, 2.6).fill(0x6aa84f);
    g.ellipse(x + 4, y, 5, 2.6).fill(0x6aa84f);
  }
  // The sign with the hits left.
  g.roundRect(w / 2 - 14, h - 22, 34, 22, 5).fill(0xf3e3c8).stroke({ width: 2, color: 0x5a3416 });
  c.addChild(g);
  const label = new Graphics();
  // Hits as pips on the sign: up to 8, in two rows.
  for (let i = 0; i < hp; i++) {
    const col = i % 4;
    const row = Math.floor(i / 4);
    label.circle(w / 2 - 6 + col * 6.5, h - 16 + row * 8, 2.4).fill(0x5a3416);
  }
  c.addChild(label);
  return c;
}

/** Thorny vines wrapped over a gem. */
export function makeVines(size: number): Container {
  const r = size * 0.46;
  const c = new Container();
  const g = new Graphics();
  for (const s of [-1, 1]) {
    g.moveTo(-r, -r * 0.8 * s).bezierCurveTo(-r * 0.3, r * 0.4 * s, r * 0.3, -r * 0.4 * s, r, r * 0.8 * s).stroke({ width: 5, color: 0x2c5a1b, alpha: 0.95 });
    g.moveTo(-r, -r * 0.8 * s).bezierCurveTo(-r * 0.3, r * 0.4 * s, r * 0.3, -r * 0.4 * s, r, r * 0.8 * s).stroke({ width: 2.5, color: 0x6aa84f });
  }
  for (const [x, y] of [
    [-0.55, -0.32],
    [0.55, 0.32],
    [-0.55, 0.32],
    [0.55, -0.32],
    [0, 0],
  ]) {
    g.poly([x * r - 4, y * r, x * r, y * r - 7, x * r + 4, y * r]).fill(0x8b2e2e);
  }
  c.addChild(g);
  return c;
}

/** A small hummingbird, drawn facing right, about `size` across. */
export function makeBird(size: number): Container {
  const r = size * 0.3;
  const c = new Container();
  const g = new Graphics();
  g.ellipse(-r * 0.2, -r * 0.55, r * 0.55, r * 0.22).fill(0x9fdcff).stroke({ width: 1.5, color: 0x1b4f72 });
  g.ellipse(0, 0, r * 0.75, r * 0.42).fill(0x1fa37a).stroke({ width: 2, color: 0x0e4d3a });
  g.circle(r * 0.62, -r * 0.18, r * 0.3).fill(0x1fa37a).stroke({ width: 2, color: 0x0e4d3a });
  g.ellipse(r * 0.45, r * 0.12, r * 0.22, r * 0.14).fill(0xe5484d);
  g.moveTo(r * 0.9, -r * 0.2).lineTo(r * 1.55, -r * 0.1).stroke({ width: 2, color: INK });
  g.circle(r * 0.7, -r * 0.24, r * 0.07).fill(INK);
  g.poly([-r * 0.7, 0, -r * 1.2, -r * 0.25, -r * 1.15, r * 0.25]).fill(0x0e4d3a);
  c.addChild(g);
  return c;
}

/** An acorn: a tan nut under a cross-hatched cap. */
export function drawAcorn(g: Graphics, r: number): void {
  g.ellipse(0, r * 0.22, r * 0.62, r * 0.72).fill(0xc9893f).stroke({ width: 3, color: 0x5a3416 });
  g.ellipse(-r * 0.18, r * 0.05, r * 0.14, r * 0.3).fill({ color: 0xffffff, alpha: 0.3 });
  g.roundRect(-r * 0.78, -r * 0.62, r * 1.56, r * 0.6, r * 0.3).fill(0x7a4a22).stroke({ width: 3, color: 0x3a2412 });
  for (let i = -2; i <= 2; i++) g.moveTo(i * r * 0.28, -r * 0.6).lineTo(i * r * 0.28 + r * 0.14, -r * 0.05).stroke({ width: 1.2, color: 0x3a2412 });
  g.moveTo(0, -r * 0.62).lineTo(r * 0.1, -r * 0.92).stroke({ width: 3, color: 0x3a2412 });
}

/** A storm cloud badge with its moves left, for the top of a gem. */
export function makeStormBadge(left: number, size: number): Container {
  // A dark storm cloud over the gem with the moves left in it, and a
  // lightning bolt underneath. It turns red when 3 or fewer moves remain.
  const r = size * 0.26;
  const c = new Container();
  const g = new Graphics();
  const cloud = left <= 3 ? 0xb03a2e : 0x3d4654;
  const edge = left <= 3 ? 0x6e1f17 : 0x1f252e;
  g.poly([r * 0.05, r * 0.45, r * 0.5, r * 0.45, r * 0.2, r * 1.05, r * 0.6, r * 1.05, -r * 0.1, r * 1.95, r * 0.05, r * 1.25, -r * 0.35, r * 1.25])
    .fill(0xffd23f)
    .stroke({ width: 1.5, color: 0x8a6d00 });
  g.circle(-r * 0.75, r * 0.05, r * 0.6).fill(cloud).stroke({ width: 2, color: edge });
  g.circle(r * 0.8, r * 0.05, r * 0.6).fill(cloud).stroke({ width: 2, color: edge });
  g.circle(0, -r * 0.3, r * 0.85).fill(cloud).stroke({ width: 2, color: edge });
  g.roundRect(-r * 1.3, -r * 0.05, r * 2.6, r * 0.7, r * 0.35).fill(cloud);
  g.circle(-r * 0.75, r * 0.05, r * 0.56).fill(cloud);
  g.circle(r * 0.8, r * 0.05, r * 0.56).fill(cloud);
  g.circle(0, -r * 0.3, r * 0.8).fill(cloud);
  c.addChild(g);
  const d = digits(left, r * 1.12, 3);
  d.y = r * 0.22;
  c.addChild(d);
  return c;
}

/** A small number drawn with strokes (no font, so it looks the same
 * everywhere and needs no text rendering). */
function digits(n: number, r: number, width = 2): Graphics {
  const g = new Graphics();
  const segs: Record<string, number[][]> = {
    "0": [[0, 0, 1, 0], [1, 0, 1, 2], [1, 2, 0, 2], [0, 2, 0, 0]],
    "1": [[0.5, 0, 0.5, 2]],
    "2": [[0, 0, 1, 0], [1, 0, 1, 1], [1, 1, 0, 1], [0, 1, 0, 2], [0, 2, 1, 2]],
    "3": [[0, 0, 1, 0], [1, 0, 1, 2], [0, 1, 1, 1], [0, 2, 1, 2]],
    "4": [[0, 0, 0, 1], [0, 1, 1, 1], [1, 0, 1, 2]],
    "5": [[1, 0, 0, 0], [0, 0, 0, 1], [0, 1, 1, 1], [1, 1, 1, 2], [1, 2, 0, 2]],
    "6": [[1, 0, 0, 0], [0, 0, 0, 2], [0, 2, 1, 2], [1, 2, 1, 1], [1, 1, 0, 1]],
    "7": [[0, 0, 1, 0], [1, 0, 1, 2]],
    "8": [[0, 0, 1, 0], [1, 0, 1, 2], [1, 2, 0, 2], [0, 2, 0, 0], [0, 1, 1, 1]],
    "9": [[1, 1, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 1, 2], [1, 2, 0, 2]],
  };
  const text = String(Math.max(0, n));
  const w = r * 0.5;
  const h = r * 0.42;
  const total = text.length * w * 1.6;
  [...text].forEach((ch, i) => {
    const x0 = -total / 2 + i * w * 1.6 + w * 0.3;
    for (const [x1, y1, x2, y2] of segs[ch]) {
      g.moveTo(x0 + x1 * w, -r * 0.55 + y1 * h).lineTo(x0 + x2 * w, -r * 0.55 + y2 * h);
    }
  });
  g.stroke({ width, color: 0xffffff, cap: "round", join: "round" });
  return g;
}

/** The exit marker under an acorn level's bottom row. */
export function makeExit(size: number): Container {
  const c = new Container();
  const g = new Graphics();
  const r = size * 0.16;
  g.poly([-r, 0, r, 0, 0, r * 0.9]).fill({ color: 0x7a4a22, alpha: 0.75 });
  c.addChild(g);
  return c;
}
