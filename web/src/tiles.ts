// How each tile looks. Every color has its own shape, so the board reads in
// black and white (the print edition) and for color-blind players.

import { Container, Graphics } from "pixi.js";
import type { Tile } from "./engine";
import { drawAcorn, makeStormBadge } from "./obstacles";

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

/** Blends two colors: t = 0 gives a, 1 gives b. */
export function mix(a: number, b: number, t: number): number {
  const ch = (c: number, s: number) => (c >> s) & 0xff;
  const m = (s: number) => Math.round(ch(a, s) + (ch(b, s) - ch(a, s)) * t) << s;
  return m(16) | m(8) | m(0);
}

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
 * no color: a Sprinkler (bomb), a Butterfly (propeller), a Garden Hose (line) and a
 * rainbow. Each has its own outline, so they read in black and white too. */
export function makeTile(tile: Tile, size: number): Container {
  const c = makeTileBody(tile, size);
  if (tile.storm && tile.storm > 0) {
    const badge = makeStormBadge(tile.storm, size);
    badge.y = -size * 0.24;
    c.addChild(badge);
  }
  return c;
}

function makeTileBody(tile: Tile, size: number): Container {
  const c = new Container();
  const r = size * 0.4;
  if (tile.special === "acorn") {
    const g = new Graphics();
    drawAcorn(g, r);
    c.addChild(g);
    return c;
  }
  if (tile.special === "bomb") {
    c.addChild(makeSprinkler(size));
    return c;
  }
  if (tile.special === "propeller") {
    c.addChild(makeButterfly(size));
    return c;
  }
  if (tile.special === "line_row" || tile.special === "line_col") {
    c.addChild(makeHose(size, tile.special === "line_col"));
    return c;
  }
  const g = new Graphics();
  if (tile.special === "rainbow") {
    // A prism gem: six colored facets meeting in the middle.
    const pts = [
      [0, -1.05],
      [0.8, -0.36],
      [0.8, 0.42],
      [0, 1.05],
      [-0.8, 0.42],
      [-0.8, -0.36],
    ].map(([x, y]) => [x * r, y * r]);
    const facets = [0xe5484d, 0xf7853b, 0xf5c518, 0x30a46c, 0x3e7bfa, 0x9b5de5];
    for (let i = 0; i < 6; i++) {
      const [a, b2] = [pts[i], pts[(i + 1) % 6]];
      g.poly([0, 0, a[0], a[1], b2[0], b2[1]]).fill(facets[i]).stroke({ width: 2, color: 0xffffff });
    }
    g.poly(pts.flat()).stroke({ width: 3, color: 0x4b3a6b });
    g.circle(-r * 0.26, -r * 0.42, r * 0.16).fill({ color: 0xffffff, alpha: 0.8 });
    c.addChild(g);
    return c;
  }
  const style = COLORS[tile.color] ?? COLORS[0];
  // A cut, polished gem: a soft shadow below, the body with a dark rim, a
  // lighter top facet, and a gloss highlight.
  const shadow = shapePath(new Graphics(), style.shape, r * 0.96).fill({ color: 0x1d3a10, alpha: 0.22 });
  shadow.y = r * 0.14;
  c.addChild(shadow);
  shapePath(g, style.shape, r).fill(style.fill).stroke({ width: 3, color: style.edge });
  c.addChild(g);
  const facet = shapePath(new Graphics(), style.shape, r * 0.64).fill({ color: mix(style.fill, 0xffffff, 0.3), alpha: 0.9 });
  facet.y = -r * 0.1;
  c.addChild(facet);
  const gloss = new Graphics();
  gloss.ellipse(0, 0, r * 0.3, r * 0.14).fill({ color: 0xffffff, alpha: 0.7 });
  gloss.x = -r * 0.24;
  gloss.y = -r * 0.42;
  gloss.rotation = -0.45;
  c.addChild(gloss);
  c.addChild(new Graphics().circle(r * 0.3, r * 0.28, r * 0.07).fill({ color: 0xffffff, alpha: 0.55 }));
  return c;
}

/** A Butterfly (the propeller): orange wings with cream spots and a dark
 * body, drawn facing up. Also used for its flight to the target tile. */
export function makeButterfly(size: number): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  for (const side of [-1, 1]) {
    // Upper wing, then the smaller lower wing.
    g.ellipse(side * r * 0.48, -r * 0.28, r * 0.5, r * 0.4).fill(0xf7a541).stroke({ width: 2.5, color: 0x7a3d0a });
    g.ellipse(side * r * 0.38, r * 0.38, r * 0.34, r * 0.3).fill(0xf28c28).stroke({ width: 2.5, color: 0x7a3d0a });
    g.circle(side * r * 0.62, -r * 0.36, r * 0.13).fill(0xfff4d6);
    g.circle(side * r * 0.42, r * 0.42, r * 0.09).fill(0xfff4d6);
  }
  g.roundRect(-r * 0.09, -r * 0.55, r * 0.18, r * 1.15, r * 0.09).fill(0x3a2a1a);
  g.moveTo(-r * 0.04, -r * 0.55).lineTo(-r * 0.22, -r * 0.9).stroke({ width: 2, color: 0x3a2a1a });
  g.moveTo(r * 0.04, -r * 0.55).lineTo(r * 0.22, -r * 0.9).stroke({ width: 2, color: 0x3a2a1a });
  c.addChild(g);
  return c;
}

/** A Sprinkler (the bomb): a simple metal sprinkler head with four nozzle
 * arms set at 45 degrees. No water drawn; the shape says what it is. */
export function makeSprinkler(size: number): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  for (let i = 0; i < 4; i++) {
    const a = Math.PI / 4 + (Math.PI / 2) * i;
    const arm = new Graphics()
      .roundRect(0, -r * 0.13, r * 0.95, r * 0.26, r * 0.1)
      .fill(0xb9c0c7)
      .stroke({ width: 2.5, color: 0x3f454c });
    arm.circle(r * 0.88, 0, r * 0.15).fill(0x3f454c);
    arm.rotation = a;
    c.addChild(arm);
  }
  g.circle(0, 0, r * 0.46).fill(0xd9dee3).stroke({ width: 3, color: 0x3f454c });
  g.circle(0, 0, r * 0.2).fill(0x7d858d);
  g.circle(-r * 0.15, -r * 0.17, r * 0.1).fill({ color: 0xffffff, alpha: 0.7 });
  c.addChild(g);
  return c;
}

/** A Garden Hose (the line power-up): a green hose with gold nozzle caps at
 * both ends, lying along the row it clears (horizontal) or the column
 * (vertical). The direction is the whole point, so nothing else is drawn. */
export function makeHose(size: number, vertical: boolean): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  // The hose.
  g.roundRect(-r * 0.86, -r * 0.24, r * 1.72, r * 0.48, r * 0.24).fill(0x3fae49).stroke({ width: 3, color: 0x1f5a22 });
  g.roundRect(-r * 0.7, -r * 0.13, r * 1.4, r * 0.09, r * 0.045).fill({ color: 0xffffff, alpha: 0.35 });
  // Gold nozzle caps with a silver band, one at each end.
  for (const s of [-1, 1]) {
    g.roundRect(s > 0 ? r * 0.72 : -r * 1.08, -r * 0.34, r * 0.36, r * 0.68, r * 0.1).fill(0xe0b030).stroke({ width: 2.5, color: 0x6b4e00 });
    g.rect(s > 0 ? r * 0.76 : -r * 0.84, -r * 0.34, r * 0.08, r * 0.68).fill(0xc7ccd1);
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
