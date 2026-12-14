// First-time tips: the first time a level shows a board mechanic the player
// hasn't seen, a card explains it in one line, with a small drawing that
// matches the board art. Which tips a player has seen is kept per player.

import type { View } from "./engine";

export type Mechanic =
  | "moss"
  | "log"
  | "stone"
  | "seed_pod"
  | "flower"
  | "planter"
  | "weed"
  | "vines"
  | "acorn"
  | "storm"
  | "bird";

const svg = (body: string) => `<svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">${body}</svg>`;

const PLATE = (fill: string, edge: string) => `<rect x="2" y="2" width="40" height="40" rx="9" fill="${fill}" stroke="${edge}" stroke-width="2.5"/>`;

export const TIPS: Record<Mechanic, { name: string; text: string; icon: string }> = {
  moss: {
    name: "Moss",
    text: "Clear the gem sitting on it to break a layer. Rust-colored moss takes two hits.",
    icon: svg(
      `${PLATE("#e8b84a", "#9a6a10")}<circle cx="13" cy="14" r="2.6" fill="#fff0b8"/><circle cx="29" cy="12" r="2.2" fill="#fff0b8"/><circle cx="21" cy="24" r="3" fill="#fff0b8"/><circle cx="31" cy="31" r="2.4" fill="#fff0b8"/><circle cx="11" cy="32" r="2.1" fill="#fff0b8"/>`,
    ),
  },
  log: {
    name: "Logs",
    text: "Break them with matches right next to them, or with power-ups. Some take 2 or 3 hits.",
    icon: svg(
      `${PLATE("#d9b88a", "#8a5a2b")}<rect x="6" y="15" width="28" height="14" rx="7" fill="#a66a35" stroke="#5a3416" stroke-width="2"/><ellipse cx="33" cy="22" rx="5" ry="7" fill="#e2b77a" stroke="#5a3416" stroke-width="2"/><ellipse cx="33" cy="22" rx="2.2" ry="3.2" fill="none" stroke="#a66a35" stroke-width="1.4"/>`,
    ),
  },
  stone: {
    name: "Stones",
    text: "Only power-ups and the hammer can break them. Matches beside them do nothing.",
    icon: svg(
      `${PLATE("#c3cad1", "#5d646b")}<path d="M10 28l3-13 11-5 10 7-2 12-12 5z" fill="#9aa3ab" stroke="#3f454b" stroke-width="2" stroke-linejoin="round"/><path d="M18 16l4 8-3 7M24 24l7-2" fill="none" stroke="#3f454b" stroke-width="1.6" stroke-linecap="round"/>`,
    ),
  },
  seed_pod: {
    name: "Seed pods",
    text: "Break them like logs. When one breaks it bursts, clearing the 3x3 around it.",
    icon: svg(
      `${PLATE("#c2e0a8", "#4f7f2a")}<ellipse cx="22" cy="24" rx="9" ry="13" fill="#6aa84f" stroke="#2f5a17" stroke-width="2"/><path d="M22 11v26" stroke="#2f5a17" stroke-width="1.4"/><circle cx="18" cy="19" r="1.4" fill="#d9f0c4"/><circle cx="18" cy="27" r="1.4" fill="#d9f0c4"/><circle cx="26" cy="23" r="1.4" fill="#d9f0c4"/><circle cx="19" cy="7" r="2" fill="none" stroke="#2f5a17" stroke-width="1.5"/><circle cx="25" cy="7" r="2" fill="none" stroke="#2f5a17" stroke-width="1.5"/>`,
    ),
  },
  flower: {
    name: "Flowers",
    text: "A match beside one opens the petal of that match's color. Open all four to clear it.",
    icon: svg(
      `${PLATE("#f6e7a8", "#b08a2a")}<ellipse cx="22" cy="12" rx="5" ry="7" fill="#e5484d"/><ellipse cx="32" cy="22" rx="7" ry="5" fill="#3e7bfa"/><ellipse cx="22" cy="32" rx="5" ry="7" fill="#30a46c"/><ellipse cx="12" cy="22" rx="7" ry="5" fill="#f5c518"/><circle cx="22" cy="22" r="4.5" fill="#f7853b" stroke="#8a4a0a" stroke-width="1.5"/>`,
    ),
  },
  planter: {
    name: "Planter boxes",
    text: "A big box that takes hits as one piece, from matches beside it or power-ups. The dots show what's left.",
    icon: svg(
      `<rect x="3" y="6" width="38" height="32" rx="6" fill="#6e4420" stroke="#3b230f" stroke-width="2.5"/><rect x="7" y="10" width="30" height="16" rx="3" fill="#4a2a10"/><path d="M12 17q2-3 4 0M22 15q2-3 4 0M30 18q2-3 4 0" stroke="#7fbf5a" stroke-width="2" fill="none" stroke-linecap="round"/><rect x="13" y="29" width="18" height="6" rx="2" fill="#fff8e8"/><circle cx="17" cy="32" r="1.3" fill="#6e4420"/><circle cx="22" cy="32" r="1.3" fill="#6e4420"/><circle cx="27" cy="32" r="1.3" fill="#6e4420"/>`,
    ),
  },
  weed: {
    name: "Weeds",
    text: "If a move doesn't hit any weed, one grows onto a neighboring gem. Clear them early.",
    icon: svg(
      `${PLATE("#9cbf78", "#2f5a17")}<path d="M10 38L13 12 17 38M17 38L21 8 25 38M25 38L29 14 33 38" fill="#3f7f2a" stroke="#1f4a10" stroke-width="2" stroke-linejoin="round"/>`,
    ),
  },
  vines: {
    name: "Thorny vines",
    text: "They pin a gem in place: it can't be swapped or fall. Match it where it is, or blast it, to free it.",
    icon: svg(
      `<rect x="2" y="2" width="40" height="40" rx="9" fill="#b4e09a"/><circle cx="22" cy="22" r="11" fill="#3e7bfa" stroke="#173a8a" stroke-width="2.5"/><path d="M5 9q17 9 34 26M39 9Q22 18 5 35" fill="none" stroke="#2f6b1a" stroke-width="3" stroke-linecap="round"/><path d="M12 12l-2-4M30 30l3 2M31 13l3-3M13 31l-3 2" stroke="#b03a2e" stroke-width="2" stroke-linecap="round"/>`,
    ),
  },
  acorn: {
    name: "Acorns",
    text: "They don't match. Clear the gems under them to bring them down; one reaching the bottom row is collected. More may drop in from the top.",
    icon: svg(
      `<rect x="2" y="2" width="40" height="40" rx="9" fill="#b4e09a"/><path d="M12 19h20v5a10 11 0 0 1-20 0z" fill="#d9a45c" stroke="#6e4420" stroke-width="2"/><path d="M9 19a13 8 0 0 1 26 0z" fill="#7a4a20" stroke="#4a2a10" stroke-width="2"/><line x1="22" y1="11" x2="23" y2="6" stroke="#4a2a10" stroke-width="2.4" stroke-linecap="round"/>`,
    ),
  },
  storm: {
    name: "Storm clouds",
    text: "The number counts down every move. Clear that gem before it reaches 0, or the level is lost.",
    icon: svg(
      `<rect x="2" y="2" width="40" height="40" rx="9" fill="#b4e09a"/><path d="M20 26h6l-4 8h5l-9 9 2-7h-4z" fill="#ffd23f" stroke="#8a6d00" stroke-width="1.3"/><circle cx="14" cy="19" r="7" fill="#3d4654"/><circle cx="23" cy="14" r="9" fill="#3d4654"/><circle cx="31" cy="19" r="7" fill="#3d4654"/><rect x="8" y="18" width="29" height="8" rx="4" fill="#3d4654"/><text x="22" y="23" text-anchor="middle" font-size="10" font-weight="900" fill="#fff" font-family="sans-serif">9</text>`,
    ),
  },
  bird: {
    name: "Hummingbirds",
    text: "They hop to a new gem after every move. Catch one with a match right beside it, or a blast.",
    icon: svg(
      `<rect x="2" y="2" width="40" height="40" rx="9" fill="#b4e09a"/><ellipse cx="20" cy="25" rx="10" ry="7" fill="#2fa36b" stroke="#14532f" stroke-width="2"/><circle cx="28" cy="18" r="5.5" fill="#2fa36b" stroke="#14532f" stroke-width="2"/><line x1="32.5" y1="17" x2="41" y2="14" stroke="#3a2a1a" stroke-width="2" stroke-linecap="round"/><path d="M15 22l-9-10 13 6z" fill="#7fd1a8" stroke="#14532f" stroke-width="1.6"/><circle cx="29" cy="17" r="1.3" fill="#111"/>`,
    ),
  },
};

/** The mechanics on a board, in the order a player would want them explained. */
export function mechanicsOn(view: View): Mechanic[] {
  const found = new Set<Mechanic>();
  for (const row of view.board) {
    for (const cell of row) {
      if (cell.jelly > 0) found.add("moss");
      if (cell.blocker) found.add(cell.blocker.kind as Mechanic);
      if (cell.vines) found.add("vines");
      if (cell.bird) found.add("bird");
      if (cell.tile?.special === "acorn") found.add("acorn");
      if (cell.tile?.storm) found.add("storm");
    }
  }
  return (Object.keys(TIPS) as Mechanic[]).filter((m) => found.has(m));
}
