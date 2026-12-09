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

/** A tile drawn around (0, 0), about `size` pixels across. */
export function makeTile(tile: Tile, size: number): Container {
  const c = new Container();
  const r = size * 0.4;
  const g = new Graphics();
  if (tile.special === "bomb") {
    // A round bomb with a lit fuse.
    g.moveTo(r * 0.35, -r * 0.75)
      .quadraticCurveTo(r * 0.75, -r * 1.25, r * 1.05, -r * 0.95)
      .stroke({ width: 3, color: 0xc8a46a });
    g.circle(0, r * 0.1, r * 0.95).fill(0x3b3b46).stroke({ width: 3, color: 0xe8e8f0, alpha: 0.9 });
    g.roundRect(r * 0.05, -r * 0.95, r * 0.5, r * 0.32, 3).fill(0x6b6b78);
    g.ellipse(-r * 0.32, -r * 0.18, r * 0.26, r * 0.15).fill({ color: 0xffffff, alpha: 0.35 });
    g.star(r * 1.08, -r * 0.98, 6, r * 0.3, r * 0.12).fill(0xffd447);
    c.addChild(g);
    return c;
  }
  if (tile.special === "propeller") {
    c.addChild(makePropeller(size));
    return c;
  }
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
  if (tile.special === "line_row" || tile.special === "line_col") {
    const s = new Graphics();
    const w = r * 1.5;
    for (const off of [-r * 0.32, r * 0.32]) {
      s.roundRect(-w / 2, off - 3, w, 6, 3).fill(0xffffff).stroke({ width: 1.5, color: 0x000000, alpha: 0.5 });
    }
    if (tile.special === "line_col") s.rotation = Math.PI / 2;
    c.addChild(s);
  }
  return c;
}

/** A three-bladed propeller, also used for the flying animation. */
export function makePropeller(size: number): Container {
  const r = size * 0.4;
  const c = new Container();
  const g = new Graphics();
  g.circle(0, 0, r * 1.02).fill(0x26394a).stroke({ width: 3, color: 0xe8f4ff, alpha: 0.9 });
  const blades = new Graphics();
  for (let i = 0; i < 3; i++) {
    const a = (Math.PI * 2 * i) / 3 - Math.PI / 2;
    const x = Math.cos(a) * r * 0.48;
    const y = Math.sin(a) * r * 0.48;
    const b = new Graphics().ellipse(0, 0, r * 0.5, r * 0.2).fill(0x7fd1ff).stroke({ width: 2, color: 0x1d5f86 });
    b.x = x;
    b.y = y;
    b.rotation = a;
    blades.addChild(b);
  }
  blades.addChild(new Graphics().circle(0, 0, r * 0.18).fill(0xffd447).stroke({ width: 2, color: 0x8a6a00 }));
  c.addChild(g, blades);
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
