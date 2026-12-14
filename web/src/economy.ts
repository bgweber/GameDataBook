// Gem Garden's economy: lives and coins, kept in the browser per guest or
// account until the game server (Ch 7) holds them. The server will be the
// authority for both, as it is for anything bought or spent.
//
// Lives: 5 at most. Playing a level is free; losing it, or quitting it after
// the first move (restart, new board, another level, the menu, closing the
// game), costs one. Leaving before the first move is free. You need at least
// one life to start a level. A life comes back every 30 minutes until there
// are 5 again.
// Coins: earned by winning a level for the first time; spent in the store on
// a full refill of lives and on hammers; bought with real money in coin packs.
// This web build's store is a demo: no payment is taken.
//
// Every number here is a placeholder until the economy chapter (Ch 23) tunes
// it with the simulator.

import * as identity from "./identity";

export const MAX_LIVES = 5;
export const LIFE_MINUTES = 30;
export const STARTING_COINS = 200;
export const REFILL_COINS = 500;
export const HAMMER_PACK = { hammers: 3, coins: 600 };
export const FIRST_WIN_COINS: Record<string, number> = { normal: 50, hard: 80, super_hard: 120 };
export const COIN_PACKS = [
  { id: "coins_1000", coins: 1000, price: "$1.99" },
  { id: "coins_5500", coins: 5500, price: "$9.99" },
  { id: "coins_12000", coins: 12000, price: "$19.99" },
];

interface Wallet {
  lives: number;
  /** When the next life started counting (ms), or null when lives are full. */
  lifeClock: number | null;
  coins: number;
  /** A level is under way (a move has been made) and not yet won or lost.
   * Still set when the game loads means it was closed mid-level: a quit. */
  attempt?: boolean;
}

const LIFE_MS = LIFE_MINUTES * 60_000;

function load(): Wallet {
  const w = identity.loadOwned<Wallet>("wallet", { lives: MAX_LIVES, lifeClock: null, coins: STARTING_COINS });
  // Lives that came back while the game was closed.
  if (w.lives < MAX_LIVES && w.lifeClock !== null) {
    const back = Math.floor((Date.now() - w.lifeClock) / LIFE_MS);
    if (back > 0) {
      w.lives = Math.min(MAX_LIVES, w.lives + back);
      w.lifeClock = w.lives >= MAX_LIVES ? null : w.lifeClock + back * LIFE_MS;
    }
  }
  if (w.lives >= MAX_LIVES) w.lifeClock = null;
  return w;
}

function save(w: Wallet): void {
  identity.saveOwned("wallet", w);
}

export function wallet(): Readonly<Wallet> {
  const w = load();
  save(w);
  return w;
}

/** Milliseconds until the next life, or null when lives are full. */
export function msToNextLife(): number | null {
  const w = wallet();
  return w.lifeClock === null ? null : Math.max(0, w.lifeClock + LIFE_MS - Date.now());
}

export function canStartLevel(): boolean {
  return wallet().lives > 0;
}

function takeLife(w: Wallet): void {
  if (w.lives <= 0) return;
  if (w.lives === MAX_LIVES) w.lifeClock = Date.now();
  w.lives -= 1;
}

/** The first move of a level: from here, losing or quitting costs a life. */
export function attemptStarted(): void {
  const w = load();
  if (w.attempt) return;
  w.attempt = true;
  save(w);
}

export function inAttempt(): boolean {
  return !!load().attempt;
}

/** Losing a level, or quitting it after a move, costs a life. Returns true
 * if a life was taken. */
export function endAttempt(): boolean {
  const w = load();
  if (!w.attempt) return false;
  w.attempt = false;
  takeLife(w);
  save(w);
  return true;
}

/** A level left under way when the game last closed counts as a quit. */
export function settleAbandoned(): void {
  endAttempt();
}

/** A win costs no life, and a first win pays coins. Returns the coins paid. */
export function wonLevel(tier: string, firstWin: boolean): number {
  const w = load();
  w.attempt = false;
  const paid = firstWin ? (FIRST_WIN_COINS[tier] ?? FIRST_WIN_COINS.normal) : 0;
  w.coins += paid;
  save(w);
  return paid;
}

export function refillLives(): boolean {
  const w = load();
  if (w.lives >= MAX_LIVES || w.coins < REFILL_COINS) return false;
  w.coins -= REFILL_COINS;
  w.lives = MAX_LIVES;
  w.lifeClock = null;
  save(w);
  return true;
}

export function buyHammers(): boolean {
  const w = load();
  if (w.coins < HAMMER_PACK.coins) return false;
  w.coins -= HAMMER_PACK.coins;
  save(w);
  identity.saveHammers(identity.loadHammers() + HAMMER_PACK.hammers);
  return true;
}

/** Demo only: grants the pack's coins without taking any payment. In the real
 * game the app store takes the payment and the game server grants the coins
 * after checking the receipt. */
export function buyCoinsDemo(packId: string): boolean {
  const pack = COIN_PACKS.find((p) => p.id === packId);
  if (!pack) return false;
  const w = load();
  w.coins += pack.coins;
  save(w);
  return true;
}
