// A tiny tween helper on the Pixi ticker. Animations return promises so the
// board can play an event list step by step.

import type { Container, Ticker } from "pixi.js";

type Prop = "x" | "y" | "alpha" | "scale" | "rotation";
type Props = Partial<Record<Prop, number>>;

interface Tween {
  obj: Container;
  from: Props;
  to: Props;
  elapsed: number;
  duration: number;
  ease: (t: number) => number;
  resolve: () => void;
}

const active: Tween[] = [];

/** Multiplies every duration; 0.5 plays twice as fast. */
export let speed = 1;
export function setSpeed(s: number): void {
  speed = s;
}

export const easeOutCubic = (t: number) => 1 - Math.pow(1 - t, 3);
export const easeInQuad = (t: number) => t * t;
export const easeOutBack = (t: number) => {
  const c = 1.70158;
  return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2);
};
export const easeOutBounce = (t: number) => {
  const n = 7.5625;
  const d = 2.75;
  if (t < 1 / d) return n * t * t;
  if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75;
  if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375;
  return n * (t -= 2.625 / d) * t + 0.984375;
};

function get(obj: Container, p: Prop): number {
  return p === "scale" ? obj.scale.x : obj[p];
}

function set(obj: Container, p: Prop, v: number): void {
  if (p === "scale") obj.scale.set(v);
  else obj[p] = v;
}

export function startTweens(ticker: Ticker): void {
  ticker.add((t) => {
    for (let i = active.length - 1; i >= 0; i--) {
      const tw = active[i];
      if (tw.obj.destroyed) {
        active.splice(i, 1);
        tw.resolve();
        continue;
      }
      tw.elapsed = Math.min(tw.duration, tw.elapsed + t.deltaMS);
      const k = tw.ease(tw.elapsed / tw.duration);
      for (const p of Object.keys(tw.to) as Prop[]) {
        set(tw.obj, p, tw.from[p]! + (tw.to[p]! - tw.from[p]!) * k);
      }
      if (tw.elapsed >= tw.duration) {
        active.splice(i, 1);
        tw.resolve();
      }
    }
  });
}

export function tween(obj: Container, to: Props, ms: number, ease = easeOutCubic): Promise<void> {
  const duration = ms * speed;
  if (duration <= 0) {
    for (const p of Object.keys(to) as Prop[]) set(obj, p, to[p]!);
    return Promise.resolve();
  }
  const from: Props = {};
  for (const p of Object.keys(to) as Prop[]) from[p] = get(obj, p);
  return new Promise((resolve) => active.push({ obj, from, to, elapsed: 0, duration, ease, resolve }));
}

export function wait(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms * speed));
}
