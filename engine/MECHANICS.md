# Gem Garden: board mechanics

The ten board mechanics the book's levels explore. All ten are built
(rules v7, December 12, 2026). `RULES.md` is the spec of exactly what the
engine does; this file records what each mechanic is for and why the set
was chosen.

Chosen December 2026: a garden theme throughout, with a mix of mechanic
types that gives the analysis chapters different kinds of difficulty, and
shared systems that keep the engine work manageable.

## Board shapes (level setup, not a mechanic)

Every level is 9x9, but most use only a subset of the cells: the rest are
holes (`#` in the layout). Holes never hold gems, and gems fall straight
through them to the next playable cell below.

## The base layer

- **Moss** (the engine's **jelly**): sits under a gem in 1 or 2 layers and
  loses a layer when the gem above it is cleared. The game and docs say
  Moss; the engine and level format keep `jelly`, `J` and `K`.

## The ten mechanics

| # | Mechanic | Layout | Type | How it clears |
|---|---|---|---|---|
| 1 | **Log** | `1`-`3` | Obstacle, 1 to 3 hits | An adjacent match or a blast |
| 2 | **Stone** | `4`-`6` | Obstacle, 1 to 3 hits | Blasts only (power-ups and the hammer) |
| 3 | **Thorny Vines** | `V` | Lock over a gem; the gem can't be swapped or fall | Match the gem in place, or a blast |
| 4 | **Seed Pod** | `7`-`9` | Obstacle, 1 to 3 hits | Like a Log; its last hit bursts the 3x3 around it |
| 5 | **Flower** | `F` | Bud with four petals, one per color | An adjacent match of each color opens its petal (a blast opens one); four petals and it clears |
| 6 | **Acorns** | `A` | Unmatchable, falls with gravity | Collected at the bottom playable cell of its column |
| 7 | **Planter Box** | `P` block | 2x2 or 2x3 obstacle, one hit per cell | Adjacent matches and blasts, one hit at a time; clears as a whole |
| 8 | **Weeds** | `W` | Spreader, 1 hit | Grow onto one adjacent gem at the end of any move that hits no weed |
| 9 | **Storm Cloud** | `S` | Countdown on a gem | Clear the gem before the counter (`storm_moves`) reaches zero, or the level is lost |
| 10 | **Hummingbird** | `H` | Moving target | Hops to a random gem cell after every move (the game's RNG) until an adjacent match or a blast catches it |

The roadmap's Crate became the **Log** and its Geode became the **Stone**
(Ben, Dec 12): the Stone gives a power-up-only obstacle, which the
original plan had set aside as "Pebbles."

Obstacles block gravity: gems stop above them, and cells nothing can reach
from above fill by diagonal slides. Clearing obstacles is how a player
makes room for more gems and more matches.

## Why this mix

- **Different kinds of difficulty** for Part IV: steady work (Logs),
  power-up reliance (Stones, Planter Boxes), snowballing (Weeds), a second
  way to lose (Storm Cloud), column control (Acorns), planning (Flowers),
  and luck the player can't control (Hummingbird).
- **Better bot material** for Chapters 21 and 22: a greedy matcher handles
  Logs; Weeds, Storm Clouds and Flowers reward look-ahead.
- **Goals:** clear moss, collect a color, break obstacles, collect acorns,
  catch hummingbirds. Each goal raises its targets in the Butterfly's
  target priority. (The engine also supports a score goal; no level uses
  it.)

Set aside: generators (Beehive, Flower Planter), two-stage items,
path-to-exit pieces, and buried items.

## Levels

Today (Dec 12): 50 generated levels that mix the mechanics, all hard to
really hard (`engine/levels/make_levels.py`, table in
`engine/levels/difficulty.csv`). Each mixes 2 to 5 mechanics, more on later
levels, rotated so every mechanic appears in 16 or 17 of them; whatever is
on a board to clear is one of its goals. The 10 showcase levels, one or two
mechanics each, are in `engine/levels/showcase/`, and the earlier
200-level difficulty curve is archived in `engine/levels/curve/`. Next
curve: a new mechanic roughly every 10 levels, each introduced with 2 or 3
easy levels and then mixed with earlier ones. Levels are tuned with bots
(Chapters 18 to 23) so the difficulty curve and its walls are deliberate.

## Graphics and events

Each mechanic is drawn in code (`web/src/obstacles.ts`) for every state
the engine reports, legible in black and white: health as dots, petals by
color, a counter on storm gems. The web client animates only engine
events: `blocker_hit`, `seed_pod_burst`, `vines_broken`,
`acorn_collected`, `weed_spread`, `storm_tick`, `bird_hopped`,
`bird_caught`.
