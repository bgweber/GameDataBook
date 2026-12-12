// How each tile looks. Every color has its own shape, so the board reads in
// black and white (the print edition) and for color-blind players.

import { Container, Graphics } from "pixi.js";
import type { Tile } from "./engine";

export interface ColorStyle {
  name: string;
  shape: "circle" | "star" | "square" | "diamond" | "triangle" | "hexagon";
  fill: number;
  edge: number;
  css: string;
}

// The book's levels use the first four. The engine allows up to six.
export const COLORS: ColorStyle[] = [
  { name: "Red", shape: "circle", fill: 0xe5484d, edge: 0x8f1d22, css: "#e5484d" },
  { name: "Blue", shape: "star", fill: 0x3e7bfa, edge: 0x173a8a, css: "#3e7bfa" },
  { name: "Green", shape: "square", fill: 0x30a46c, edge: 0x14532f, css: "#30a46c" },
  { name: "Yellow", shape: "diamond", fill: 0xf5c518, edge: 0x8a6a00, css: "#f5c518" },
  { name: "Purple", shape: "triangle", fill: 0x9b5de5, edge: 0x4b1f7a, css: "#9b5de5" },
  { name: "Orange", shape: "hexagon", fill: 0xf7853b, edge: 0x8a3a0a, css: "#f7853b" },
];

function shapePath(g: Graphics, shape: ColorStyle["shape"], r: number): Graphics {
  switch (shape) {
    case "circle":
      return g.circle(0, 0, r);
    case "star":
      return g.star(0, 0, 5, r * 1.12, r * 0.52);
    case "square":
      return g.roundRect(-r * 0.86, -r * 0.86, r * 1.72, r * 1.72, r * 0.22);
    case "diamond":
      return g.poly([0, -r * 1.12, r * 1.02, 0, 0, r * 1.12, -r * 1.02, 0]);
    case "triangle":
      return g.poly([0, -r * 1.05, r * 1.05, r * 0.8, -r * 1.05, r * 0.8]);
    case "hexagon": {
      const pts: number[] = [];
      for (let i = 0; i < 6; i++) {
        const a = (Math.PI / 3) * i + Math.PI / 6;
        pts.push(Math.cos(a) * r, Math.sin(a) * r);
      }
      return g.poly(pts);
    }
  }
}

/** A tile drawn around (0, 0), about `size` pixels across. Power-ups have
 * no color: a Sprinkler (bomb), a Daisy (propeller), a Garden Hose (line) and a
 * rainbow. Each has its own outline, so they read in black and white too. */
export function makeTile(tile: Tile, size: number): Container {
  const c = new Container();
  const r = size * 0.4;
  if (tile.special === "bomb") {
    c.addChild(makeSprinkler(size));
    return c;
  }
  if (tile.special === "propeller") {
    c.addChild(makeDaisy(size));
    return c;
  }
  if (tile.special === "line_row" || tile.special === "line_col") {
    c.addChild(makeHose(size, tile.special === "line_col"));
    return c;
  }
  const g = new Graphics();
  if (tile.special === "rainbow") {
    g.circle(0, 0, r * 1.05).fill(0x2a2238).stroke({ width: 3, color: 0xffffff, alpha: 0.85 });
    for (let i = 0; i < 4; i++) {
      const a = (Math.PI / 2) * i + Math.PI / 4;
      g.circle(Math.cos(a) * r * 0.5, Math.sin(a) * r * 0.5, r * 0.22).fill(COLORS[i].fill);
    }
    g.star(0, 0, 4, r * 0.32, r * 0.12).fill(0xffffff);
    c.addChild(g);
    return c;
  }
  const style = COLORS[tile.color] ?? COLORS[0];
  shapePath(g, style.shape, r).fill(style.fill).stroke({ width: 3, color: style.edge });
  // A soft highlight so the shapes look like gems.
  g.ellipse(-r * 0.3, -r * 0.38, r * 0.3, r * 0.16).fill({ color: 0xffffff, alpha: 0.38 });
  c.addChild(g);
  return c;
}

/** A Daisy (the propeller): white petals around a gold center. Also used
 * for its flight. */
export function makeDaisy(size: number): Container {
  const r = size * 0.4;
  const c = new Container();
  const petals = new Graphics();
  for (let i = 0; i < 10; i++) {
    const a = (Math.PI * 2 * i) / 10;
    const p = new Graphics()
      .ellipse(0, 0, r * 0.52, r * 0.2)
      .fill(0xffffff)
      .stroke({ width: 1.5, color: 0x9aa7b0 });
    p.x = Math.cos(a) * r * 0.55;
    p.y = Math.sin(a) * r * 0.55;
    p.rotation = a;
    petals.addChild(p);
  }
  const center = new Graphics()
    .circle(0, 0, r * 0.36)
    .fill(0xf5b81c)
    .stroke({ width: 2, color: 0x9a6a00 });
  center.circle(-r * 0.1, -r * 0.1, r * 0.1).fill({ color: 0xffffff, alpha: 0.45 });
  c.addChild(petals, center);
  return c;
}

/** A Sprinkler (the bomb): a garden sprinkler head with a spray of drops. */
export function makeSprinkler(size: number): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  // Spray: drops all around, like the 3x3 it soaks.
  for (let i = 0; i < 8; i++) {
    const a = (Math.PI * 2 * i) / 8 + Math.PI / 8;
    const x = Math.cos(a) * r * 0.95;
    const y = Math.sin(a) * r * 0.95;
    g.circle(x, y, r * 0.13).fill(0x5bc0f8).stroke({ width: 1.5, color: 0x1b6f9e });
  }
  // Base and head.
  g.circle(0, 0, r * 0.62).fill(0x2f6b3a).stroke({ width: 3, color: 0xdff3e3 });
  g.roundRect(-r * 0.18, -r * 0.5, r * 0.36, r * 0.62, r * 0.08).fill(0xc7ccd1).stroke({ width: 2, color: 0x5b6168 });
  g.circle(0, -r * 0.5, r * 0.2).fill(0xe4e7ea).stroke({ width: 2, color: 0x5b6168 });
  g.ellipse(-r * 0.22, r * 0.2, r * 0.16, r * 0.09).fill({ color: 0xffffff, alpha: 0.3 });
  c.addChild(g);
  return c;
}

/** A Garden Hose (the line power-up): a hose and brass nozzle spraying
 * along the row (left to right) or down the column (top to bottom) it
 * clears. */
export function makeHose(size: number, vertical: boolean): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  g.roundRect(-r * 1.02, -r * 0.62, r * 2.04, r * 1.24, r * 0.4).fill(0x7a5230).stroke({ width: 3, color: 0xf3e3c8 });
  // The hose, curling in from the back.
  const hose = () =>
    g.moveTo(-r * 0.9, r * 0.5).bezierCurveTo(-r * 0.9, -r * 0.1, -r * 0.6, 0, -r * 0.3, 0);
  hose().stroke({ width: r * 0.34, color: 0x1f5a22, cap: "round" });
  hose().stroke({ width: r * 0.22, color: 0x3fae49, cap: "round" });
  // Brass nozzle.
  g.roundRect(-r * 0.36, -r * 0.17, r * 0.6, r * 0.34, r * 0.08).fill(0xe0b030).stroke({ width: 2, color: 0x6b4e00 });
  g.rect(r * 0.2, -r * 0.11, r * 0.1, r * 0.22).fill(0xb8860b);
  // The spray, fanning out ahead of the nozzle.
  for (const [x, y, s] of [
    [0.5, 0, 0.1],
    [0.66, -0.2, 0.08],
    [0.66, 0.2, 0.08],
    [0.84, 0, 0.1],
    [0.86, -0.36, 0.07],
    [0.86, 0.36, 0.07],
  ]) {
    g.circle(r * x, r * y, r * s).fill(0x8fd8ff).stroke({ width: 1.5, color: 0x1b6f9e });
  }
  c.addChild(g);
  if (vertical) c.rotation = Math.PI / 2;
  return c;
}

/** The same shapes as small inline SVG, for the goal panel. */
export function shapeSvg(color: number, px = 18): string {
  const st = COLORS[color] ?? COLORS[0];
  const fill = st.css;
  const edge = "#" + st.edge.toString(16).padStart(6, "0");
  const body = {
    circle: `<circle cx="10" cy="10" r="7.5"/>`,
    star: `<polygon points="10,1.5 12.4,7.3 18.6,7.6 13.8,11.6 15.3,17.8 10,14.4 4.7,17.8 6.2,11.6 1.4,7.6 7.6,7.3"/>`,
    square: `<rect x="3" y="3" width="14" height="14" rx="3"/>`,
    diamond: `<polygon points="10,1.5 18.5,10 10,18.5 1.5,10"/>`,
    triangle: `<polygon points="10,2 18.5,17 1.5,17"/>`,
    hexagon: `<polygon points="10,1.5 17.4,5.8 17.4,14.2 10,18.5 2.6,14.2 2.6,5.8"/>`,
  }[st.shape];
  return `<svg width="${px}" height="${px}" viewBox="0 0 20 20" aria-label="${st.name} ${st.shape}"><g fill="${fill}" stroke="${edge}" stroke-width="1.6">${body}</g></svg>`;
}
