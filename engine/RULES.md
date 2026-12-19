# Game rules (rules version 10)

This is the specification of **Gem Garden**, the book's match-3 game. The Rust engine in
`engine/core` implements it, the web game and the simulator both call that
engine, and the golden replays in `engine/core/tests/golden/` check it. If the
engine and this document disagree, it's a bug in one of them: fix whichever is
wrong and bump `RULES_VERSION` if the behavior changes.

## The board

- A level has `rows` x `cols` cells. The book's levels are 9 columns wide and
  8 to 11 rows tall; the engine accepts up to 12 x 12. Row 0 is the top row.
- Each cell is either **playable** or a **hole**. Holes never hold tiles.
- A playable cell holds at most one **tile** and may have **jelly** under it.
- A tile has a **color** (an index from 0 to `colors - 1`) and an optional
  **special**. The book's levels use 4 colors, 5 on super-hard ones. Each
  color also has its own
  shape, so the game reads in the black-and-white print edition and for
  color-blind players:

  | Index | Color  | Shape          |
  |-------|--------|----------------|
  | 0     | Red    | Circle         |
  | 1     | Blue   | Star           |
  | 2     | Green  | Square         |
  | 3     | Yellow | Diamond (rotated square) |
  | 4     | Purple | Triangle       |
  | 5     | Orange | Hexagon        |

  The engine accepts 3 to 6 colors, for experiments; color 5 (orange) is
  for experiments only.
- **Power-ups** (called specials in the engine and its events) have **no
  color**. They never match, and they break runs of gems. There are four:
  - **Garden Hose** (`line_row`, `line_col`): sprays its whole row (left to
    right) or column (top to bottom), clearing it.
  - **Sprinkler** (`bomb`): clears the 5 x 5 square around it (3 x 3 through rules v7).
  - **Butterfly** (`propeller`): clears itself and its four neighbors (a plus
    shape), then flies to a target cell and clears it.
  - **Rainbow** (`rainbow`): clears every gem of one color.
- **Moss** (`jelly` in the engine and level files) has strength 0, 1 or 2.
  Clearing the tile above a moss cell reduces its strength by 1. Moss
  doesn't move.

## Obstacles

Obstacles fill cells and block the board until they're cleared. A cell
with an obstacle holds no gem, and gems can't fall through it.

| Obstacle | Layout | Hits | Takes a hit from |
|---|---|---|---|
| **Log** | `1` `2` `3` | 1 to 3 | a match next to it, or a blast |
| **Stone** | `4` `5` `6` | 1 to 3 | a blast only (power-ups, hammer) |
| **Seed Pod** | `7` `8` `9` | 1 to 3 | a match next to it, or a blast; its last hit bursts the 3 x 3 around it, which clears in the same cascade (the next cascade through v9) |
| **Flower** | `F` | 4 petals | a match next to it opens the petal of the match's color (colors 0 to 3); a blast opens the first closed petal; it clears when all four are open |
| **Planter Box** | `P` (a 2 x 2 or 2 x 3 block of them) | one per cell of the box | a match next to any of its cells, or a blast on any of them; the box takes one hit at a time and clears as a whole |
| **Weed** | `W` | 1 | a match next to it, or a blast. At the end of a move that hit no weed, one weed grows onto a neighboring plain gem |

An obstacle takes at most one hit per cascade, however many matches and
blasts reach it. A **blast** is any power-up's effect and the hammer.

Pieces that sit on gems:

- **Thorny Vines** (`V`) pin the gem under them: it can't be swapped and
  doesn't fall. Matching the gem or blasting it clears both.
- **Acorns** (`A`) are pieces that fall like gems but never match and can't
  be cleared. An acorn that reaches the bottom playable cell of its column
  is collected. Swapping an acorn is legal only if the gem it trades with
  makes a match; swapped with a power-up, the power-up fires from the
  acorn's cell.
- **Storm Cloud** (`S`) sits on a gem and moves with it. It counts down
  once at the end of every move, starting from the level's `storm_moves`
  (default 10). Clearing the gem clears the cloud. If a cloud reaches 0,
  the level is lost.
- **Hummingbird** (`H`) sits on a cell. It is caught by a blast on its cell
  or a match next to it (or including its gem). At the end of every move
  each bird hops to a random cell with a gem.

## Moves

A move is one of:

- **Swap** two orthogonally adjacent tiles. A swap of two gems is legal if,
  after swapping, at least one of them is part of a match. A swap involving
  a power-up is always legal: the power-up fires from the cell it moved
  into.
- **Tap** a power-up: it fires where it sits. Legal on any power-up.
- **Hammer** (a premium booster) on one tile: clears that tile and activates
  it if it's a power-up. Legal on a cell that holds a tile while the player
  has a hammer left. Hammers are a player inventory that carries from
  level to level; a level starts with the hammers the player owns, which
  the game passes in as the level's `hammers` (default 3, for tests and
  bots).

A swap or a tap uses one move from the level's move limit. A hammer uses a
hammer, not a move.

## Resolving a move

Each move resolves in this order. Each pass through steps 3 to 8 is one
**cascade**; the first pass is cascade 1.

1. **Swap.** Exchange the two tiles.
2. **Power-ups in the move.** Each power-up the move touched fires: a tapped
   power-up where it sits, a swapped one from the cell it moved into. A
   rainbow swapped with a gem targets that gem's color. Two power-ups
   swapped together make a **combo** instead (below). Gems matched by the
   swap clear in the same cascade.
3. **Find matches.** A match is a horizontal or vertical run of 3 or more
   tiles of the same color (bombs and rainbows have no color and never
   match). Runs are found on the whole board, scanning rows top to bottom,
   then columns left to right. A **square** of 2 x 2 tiles of the same
   color is also a match; squares are found after runs, by top-left cell,
   rows top to bottom. Runs and squares that share a cell form one
   **shape**: a horizontal and a vertical run crossing make a T, an L or a
   plus.
4. **Create power-ups.** Each shape creates at most one power-up, by this
   priority:
   - a run of 5 or more anywhere in the shape makes a **rainbow** (one per
     shape, however long the run);
   - otherwise, a horizontal and a vertical run that cross (a T, L or plus)
     make a **Sprinkler**;
   - otherwise, a shape with a 2 x 2 square makes a **Butterfly** (so a run of 4
     with a square on it makes a Butterfly);
   - otherwise, a run of exactly 4 makes a **Garden Hose** that sprays across the
     run: a horizontal 4 makes a column hose, a vertical 4 a row hose.
   A run of 3 on its own makes nothing. The power-up replaces one gem of the
   shape, which is then not cleared:
   - on the player's swap, the swapped gem that is part of the shape;
   - otherwise (a cascade, or after a tap or hammer), a gem that just fell or
     spawned into the shape; if several did, the one nearest the middle of
     the shape (its average cell position), and if none did, the shape's
     gem nearest the middle. Ties go to the first cell in row order.
   New power-ups aren't cleared or activated in the cascade that creates
   them.
5. **Clear.** Every matched tile not turned into a special is cleared.
   Clearing a special activates it, which adds more tiles to clear:
   - a line clears every tile in its row or column;
   - a bomb clears the 5 x 5 square around it (3 x 3 through v7);
   - a propeller clears itself and its four neighbors, then flies to a
     target and clears that tile (rules v9). It picks, among cells not
     already being cleared this move, the one where its hit helps most. A
     cell's value: a storm gem with 3 moves or fewer left, 41; a later
     storm, 13; a hummingbird still to catch, +20; an obstacle on its last
     hit, 14 (a seed pod +5 for its burst), an obstacle with hits to spare,
     6, with +3 for a stone (only blasts break it), +4 for a weed (before
     it spreads) and +2 for a planter box (all a third as much when no goal
     needs obstacles); vines, +12 (+4 without that goal); moss while moss
     is a goal, +8; a gem of a color still to collect, +5; the gem under an
     acorn still to bring down, +6; any gem, 1. Carrying a hose or a
     Sprinkler, it adds up the values over the cells that blast would
     reach (a planter box once) and lands where the total is highest.
     Ties are broken by drawing from the game's random number generator;
   - a rainbow clears every gem of the most common color on the board
     (ties: the lowest color index), unless step 2 set its target color.
   Activation repeats until no new specials are hit.
6. **Jelly.** Each cleared cell with jelly loses 1 strength.
6b. **Obstacles.** Obstacles take their hits, vines and birds in the
   clear are freed (see Obstacles). A seed pod that broke bursts: its 3 x 3
   clears now, in the same cascade, before gravity (rules v10; through v9 it
   cleared in the next cascade, after the refill, so a power-up that fell
   into those cells fired with nothing touching it). The burst activates
   power-ups in it, except ones created this cascade, and hits obstacles in
   it that haven't been hit this cascade; a pod it breaks bursts too.
7. **Gravity and refill.** Repeat until nothing moves: gems fall straight
   down to the lowest empty cell they can reach (they pass holes, but not
   obstacles or pinned gems); new gems enter at the top of each column, down
   to the first gem or obstacle (colors from the level's spawn weights,
   column by column from left to right, from the bottom empty cell upward);
   then, if nothing moved, one empty cell that nothing can reach from above
   (lowest row first, left to right) takes a gem sliding in diagonally from
   the row above, from the left if it can, else from the right. Acorns on
   the bottom row are then collected, and gravity runs again.
   Then go back to step 3. When step 3 finds no matches, the move is
   resolved.
9. **Shuffle.** If the board has no legal swap, its tiles are shuffled
   (specials and jelly stay in place, normal tiles move) until it has a legal
   swap and no matches. If even that leaves nothing to play (no swap, no
   power-up to tap, no hammer), say because weeds have grown over the board,
   the level is lost (`stuck` in the view).
10. **End of move.** Unless the move met every goal: one weed grows if no
    weed was hit, storm clouds count down, and hummingbirds hop. Moves left
    goes down by 1 (not for a hammer). The game is **won** when all goals
    are met, and **lost** when a storm cloud has run out or no moves are
    left with a goal unmet. A game that is won or lost accepts no more
    moves.

## Combos

Only a swap of two power-ups makes a combo; a tap, a hammer or a blast fires
a power-up on its own. Every combo starts at the **swap cell**, where the
moved piece landed. Blasts are clipped at the board's edges and holes.
Power-ups caught in a combo's blast fire on their own.

| Swap | Result |
|---|---|
| Butterfly + Butterfly | Clears itself and its 4 neighbors, then 3 Butterflies fly to 3 different targets |
| Butterfly + Hose or Sprinkler | Clears around, flies to a target carrying the other, which fires there (a hose in its own direction) |
| Hose + Hose | The whole row and column through the swap cell, whichever way the hoses face |
| Hose + Sprinkler | 3 rows and 3 columns centered on the swap cell |
| Sprinkler + Sprinkler | 7x7 centered on the swap cell (5x5 through v7) |
| Rainbow + Hose or Sprinkler | Every gem of the most common color (ties at random) becomes that power-up (converted hoses point at random), then they all fire, and so does the one swapped in. Converted gems keep their color, so they count toward collect goals, but as power-ups they never match |
| Rainbow + Butterfly | A swarm: every gem of the most common color becomes a Butterfly, and every Butterfly (the converted ones and the one swapped in) flies straight to its own target without clearing around itself first |
| Rainbow + Rainbow | Clears every tile on the board; jelly takes one hit |

## Goals

A level has one or more goals, all of which must be met:

- **Clear jelly:** every jelly cell reaches strength 0.
- **Collect color:** clear at least `count` gems of `color`. Gems cleared by
  any means count. Power-ups have no color and don't count.
- **Clear obstacles** (`break_blockers`): no logs, stones, seed pods,
  flowers, planter boxes, weeds or vines are left.
- **Collect acorns:** bring `count` acorns to the bottom row. They needn't
  all be on the board at the start: a level's `acorn_drops` acorns arrive
  from the top during play. While some are still to come and fewer than two
  are on the board, each new tile at the top has a 1 in 8 chance (from the
  game's RNG) of being an acorn; `spawned` reports it with `special: acorn`.
- **Catch hummingbirds:** catch `count` birds.
- **Score:** reach at least `score` points. (The engine supports it; no
  level uses it.)

## Score

Each cleared tile scores `10 x cascade`, so a tile cleared in cascade 3 is worth
30 points. Each power-up created scores 50.

## Random numbers

All randomness comes from one PCG32 generator (PCG-XSH-RR, 64-bit state)
seeded from the game seed, on stream 54. The engine never uses the platform's random number
generator, floating-point math or hash maps whose order can vary, so the same
level, seed and moves give the same result on every platform.

- **Spawning:** a color is drawn by choosing an integer in
  `[0, sum of weights)` with unbiased rejection sampling, then walking the
  weights in color order.
- **Initial board:** cells are filled row by row, left to right. A color that
  would complete a match is redrawn. If the filled board has no legal swap, it
  is shuffled.
- **Shuffling:** a Fisher-Yates shuffle of the normal tiles, repeated until the
  board has a legal swap and no matches (up to 100 tries; then the normal
  tiles are redrawn).

## Events

`step` returns the events of a move in the order they happened, so the web
game can animate them and the telemetry can log them. The event types are
`swapped`, `tapped`, `combined`, `hammered`, `matched`, `special_created`, `special_activated`,
`propeller_launched`, `cleared`, `jelly_hit`, `blocker_hit`,
`seed_pod_burst`, `vines_broken`, `acorn_collected`, `bird_caught`, `fell`
(possibly diagonal), `spawned`, `cascade_end`, `weed_spread`, `storm_tick`,
`bird_hopped`, `shuffled` and `move_end`. The renderer only animates events; it never computes rules.

## Level files

Levels are JSON:

```json
{
  "id": 1,
  "rows": 9,
  "cols": 9,
  "colors": 4,
  "spawn_weights": [1, 1, 1, 1],
  "moves": 20,
  "layout": [
    ".........",
    "..JJJJJ..",
    ".JKKKKKJ.",
    ".JK...KJ.",
    ".JK.#.KJ.",
    ".JK...KJ.",
    ".JKKKKKJ.",
    "..JJJJJ..",
    "........."
  ],
  "goals": [{"type": "clear_jelly"}]
}
```

Layout characters: `.` playable, `#` hole, `J` jelly strength 1,
`K` jelly strength 2. `spawn_weights` is optional (equal weights by default).
Goal types: `{"type": "clear_jelly"}`,
`{"type": "collect_color", "color": 2, "count": 30}`,
`{"type": "score", "score": 5000}`.

`start_powerups` is optional: a list of up to 6 power-ups placed on the
board when the level starts, a start booster (Chapter 14's offer):
`"hose"`, `"sprinkler"`, `"rainbow"`, or `"butterfly"`. After the opening
board is dealt (and shuffled, if it had no move), each one replaces a
plain gem chosen with the game's RNG, keeping the gem's color; gems on
moss or vines are never chosen. A hose's direction is drawn from the
RNG too. Levels without the field draw nothing extra, so they deal and
play exactly as before (no rules-version change).
