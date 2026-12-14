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
/** Gravity: speeds up as it falls, then a small bounce on landing. */
export const easeFall = (t: number) => {
  if (t < 0.82) {
    const u = t / 0.82;
    return u * u;
  }
  return 1 - 0.07 * Math.sin((Math.PI * (t - 0.82)) / 0.18);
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
      try {
        for (const p of Object.keys(tw.to) as Prop[]) {
          set(tw.obj, p, tw.from[p]! + (tw.to[p]! - tw.from[p]!) * k);
        }
      } catch {
        // Never let one broken animation stall the board.
        active.splice(i, 1);
        tw.resolve();
        continue;
      }
      if (tw.elapsed >= tw.duration) {
        active.splice(i, 1);
        tw.resolve();
      }
    }
  });
}

export function tween(obj: Container | undefined | null, to: Props, ms: number, ease = easeOutCubic): Promise<void> {
  if (!obj || obj.destroyed) return Promise.resolve();
  const duration = ms * speed;
  if (duration <= 0) {
    for (const p of Object.keys(to) as Prop[]) set(obj, p, to[p]!);
    return Promise.resolve();
  }
  // A new tween takes over only the properties it animates: a move doesn't
  // cancel a running scale-back, and the reverse (that left gems stuck
  // half-lifted or half-moved, Dec 14).
  stopTweens(obj, Object.keys(to) as Prop[]);
  const from: Props = {};
  for (const p of Object.keys(to) as Prop[]) from[p] = get(obj, p);
  return new Promise((resolve) => active.push({ obj, from, to, elapsed: 0, duration, ease, resolve }));
}

/** Stops tweens running on `obj` where they are, for the given properties
 * (all when none are given). A tween left with nothing to animate ends and
 * its promise resolves. */
export function stopTweens(obj: Container, props?: Prop[]): void {
  for (let i = active.length - 1; i >= 0; i--) {
    const tw = active[i];
    if (tw.obj !== obj) continue;
    if (props) {
      for (const p of props) {
        delete tw.to[p];
        delete tw.from[p];
      }
      if (Object.keys(tw.to).length > 0) continue;
    }
    active.splice(i, 1);
    tw.resolve();
  }
}

/** Whether `obj` has a tween running. */
export function isTweening(obj: Container): boolean {
  return active.some((tw) => tw.obj === obj);
}

export function wait(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms * speed));
}

/** Calls `step` with progress from 0 to 1 on every frame for `ms`
 * (scaled by the speed setting), for motion a simple tween can't do. */
export function animate(ms: number, step: (t: number) => void): Promise<void> {
  const duration = Math.max(1, ms * speed);
  return new Promise((resolve) => {
    const start = performance.now();
    const frame = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      try {
        step(t);
      } catch {
        resolve();
        return;
      }
      if (t < 1) requestAnimationFrame(frame);
      else resolve();
    };
    requestAnimationFrame(frame);
  });
}
