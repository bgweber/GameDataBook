# Gem Garden: board mechanics roadmap

The plan for growing Gem Garden from rules v3 (gems, specials, jelly) to the
ten board mechanics that the book's 120 or so levels explore. `RULES.md`
describes only what the engine does today. Each mechanic moves into
`RULES.md` when it's implemented, with rule tests, golden replays that
exercise it, and a `RULES_VERSION` bump.

Chosen December 2026: a garden theme throughout, with a mix of mechanic
types that gives the analysis chapters different kinds of difficulty, and
shared systems that keep the engine work manageable.

## Board shapes (level setup, not a mechanic)

Every level is 9x9, but most use only a subset of the cells: the rest are
holes (`#` in the layout). Holes never hold gems, and gems fall straight
through them to the next playable cell below. The engine already supports
this (rules v3); varying the shape is part of level design, not a new rule.

## The base layer

- **Moss** (today's **jelly**, renamed): sits under a gem in 1 or 2 layers
  and loses a layer when the gem above it is cleared. The rename touches
  display names, `RULES.md`, the level format (keep `J` and `K`), and the
  chapter text; the engine's internal names can stay.

## The ten mechanics

| # | Mechanic | Type | How it clears |
|---|---|---|---|
| 1 | **Crate** | Blocker, 1 hit | An adjacent match or a blast |
| 2 | **Geode** | Blocker, 2 to 4 layers | Each adjacent hit or blast removes a layer |
| 3 | **Thorny Vines** | Lock over a gem; the gem can't be swapped | Match the gem in place, or a blast |
| 4 | **Seed Pod** | Blocker, 1 to 3 layers | Like a Geode; its last hit bursts and clears 3x3 |
| 5 | **Flower** | Bud with four petals, one per color | An adjacent match of each color opens its petal (a blast opens one); four petals and it blooms and clears |
| 6 | **Acorns** | Unmatchable, falls with gravity | Collected at exit cells on the bottom row |
| 7 | **Planter Box** | 2x2 or 2x3 blocker, 4 to 8 hits | Adjacent hits and blasts |
| 8 | **Weeds** | Spreader | Grow onto one adjacent gem at the end of any move that clears no weed |
| 9 | **Storm Cloud** | Countdown on a gem | Clear it before its counter reaches zero, or the level is lost |
| 10 | **Hummingbird** | Moving target | Hops to a new tile after every move (drawn from the game's RNG) until an adjacent match or blast collects it |

## Why this mix

- **Different kinds of difficulty** for Part IV: steady work (Crates,
  Geodes), snowballing (Weeds), a second way to lose (Storm Cloud), column
  control (Acorns), power-up reliance (Geodes, Planter Boxes), planning
  (Flowers), and luck the player can't control (Hummingbird).
- **Better bot material** for Chapters 19 and 20: a greedy matcher handles
  Crates; Weeds, Storm Clouds and Flowers reward look-ahead.
- **New goals:** bloom N flowers, collect N acorns, catch N hummingbirds,
  crack N geodes, clear N crates, clear all weeds, plus clear moss, collect a
  color, and reach a score. Each goal type joins the propeller's target
  priority.

Set aside: generators (Beehive, Flower Planter), Pebbles (power-up-only
blockers), two-stage items, path-to-exit pieces, and buried items.

## Phases

1. **Adjacent hits:** Crate, Geode, Seed Pod, Flower. One shared system:
   which cells a match or blast hits next to it.
2. **Locks and large blockers:** Thorny Vines, Planter Box (multi-cell
   occupancy).
3. **Gravity items:** Acorns (exit cells, a collect goal).
4. **End-of-move rules:** Weeds, Storm Cloud, Hummingbird.

Before Phase 1, revisit the matching tie rules in `RULES.md`:

- Line direction follows the run (some games use the swipe direction).
- Rainbow ties go to the lowest color index, a small bias toward red.
  Chapter 3's drift experiment uses this rule.
- Outside cascade 1, lines and rainbows land at index `(length - 1) / 2`
  of the run, a bias toward the top and left.
- Any shape with a 2x2 square makes a propeller, even large ones.

## Levels

About 120 levels. A new mechanic roughly every 10 levels, in phase order,
each introduced with 2 or 3 easy levels and then mixed with earlier ones.
The last 20 to 30 levels combine everything. Levels are tuned with bots
(Chapters 17 to 21) so the difficulty curve and its walls are deliberate.

## Graphics

Each mechanic needs sprites for every state the engine reports (layers,
petals, counters, hops), legible in black and white and for color-blind
players, like the gem shapes. The web client only animates engine events,
so each mechanic also needs its events (`hit`, `layer_removed`,
`petal_opened`, `spread`, `hopped`, `countdown`, `collected`).
