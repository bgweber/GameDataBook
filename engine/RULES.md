# Game rules (rules version 3)

This is the specification of **Gem Garden**, the book's match-3 game. The Rust engine in
`engine/core` implements it, the web game and the simulator both call that
engine, and the golden replays in `engine/core/tests/golden/` check it. If the
engine and this document disagree, it's a bug in one of them: fix whichever is
wrong and bump `RULES_VERSION` if the behavior changes.

## The board

- A level has `rows` x `cols` cells. The book's levels use 9 x 9; the engine
  accepts up to 12 x 12. Row 0 is the top row.
- Each cell is either **playable** or a **hole**. Holes never hold tiles.
- A playable cell holds at most one **tile** and may have **jelly** under it.
- A tile has a **color** (an index from 0 to `colors - 1`) and an optional
  **special**. The book's levels use 4 colors. Each color also has its own
  shape, so the game reads in the black-and-white print edition and for
  color-blind players:

  | Index | Color  | Shape          |
  |-------|--------|----------------|
  | 0     | Red    | Circle         |
  | 1     | Blue   | Star           |
  | 2     | Green  | Square         |
  | 3     | Yellow | Diamond (rotated square) |

  The engine accepts 3 to 6 colors, for experiments; colors 4 and 5 are
  reserved for later. Specials are:
  - **Line (row)**: when activated, clears its whole row.
  - **Line (column)**: when activated, clears its whole column.
  - **Bomb**: has no color. When activated, clears the 3 x 3 square around
    it.
  - **Rainbow**: has no color. When activated, clears every tile of one color.
  - **Propeller**: has no color. When activated, clears itself and its four
    neighbors (a plus shape), then flies to a target cell and clears it.
- **Jelly** has strength 0, 1 or 2. Clearing the tile above a jelly cell
  reduces its strength by 1. Jelly doesn't move.

## Moves

A move is one of:

- **Swap** two orthogonally adjacent tiles. A swap is legal if, after
  swapping, at least one of the two tiles is part of a match, or at least one
  of the two tiles is a bomb, rainbow or propeller (they have no color, so
  they go off when swapped), or both tiles are specials.
- **Hammer** (a booster) on one tile: clears that tile and activates it if it's
  special. Always legal on a cell that holds a tile.

Every legal move uses one move from the level's move limit.

## Resolving a move

Each move resolves in this order. Each pass through steps 3 to 8 is one
**cascade**; the first pass is cascade 1.

1. **Swap.** Exchange the two tiles.
2. **Combinations.** If the swap involved a colorless special or two specials,
   resolve it instead of looking for matches in cascade 1. "The center" is
   the cell the first tile moved into.
   - **Rainbow + rainbow:** every tile on the board is cleared.
   - **Rainbow + anything else:** the rainbow is activated targeting the
     other tile's color (or the most common color, if the other tile is a
     bomb). Both swapped tiles are cleared; another special is used up and
     doesn't activate.
   - **Propeller + another special:** the propeller carries the other
     special: it clears its plus shape, flies, and the carried line or bomb
     goes off at the target. A carried propeller means two flights to two
     targets.
   - **Propeller + normal tile:** the propeller goes off where it lands.
   - **Bomb + bomb:** the 5 x 5 square around the center is cleared.
   - **Bomb + line:** the three rows and three columns through the center
     are cleared.
   - **Line + line:** the row and the column through the center are cleared.
   - **Bomb + normal tile:** the bomb goes off where it lands.
   In the bomb and line combinations, both specials are used up and don't
   activate again. Then continue at step 5.
3. **Find matches.** A match is a horizontal or vertical run of 3 or more
   tiles of the same color (bombs and rainbows have no color and never
   match). Runs are found on the whole board, scanning rows top to bottom,
   then columns left to right. A **square** of 2 x 2 tiles of the same
   color is also a match; squares are found after runs, by top-left cell,
   rows top to bottom. Runs and squares that share a cell form one
   **shape**: a horizontal and a vertical run crossing make a T, an L or a
   plus.
4. **Create specials.** Each shape creates at most one special:
   - a run of 5 or more anywhere in the shape makes a **rainbow**;
   - otherwise, a T, L or plus shape makes a **bomb**;
   - otherwise, a run of exactly 4 makes a **line** that clears in the
     direction of the run (a horizontal run makes a row line);
   - otherwise, a shape with a 2 x 2 square makes a **propeller**.
   A run of 3 on its own makes nothing. The special replaces one tile of the
   shape, which is then not cleared:
   - in cascade 1, the swapped tile that is part of the shape, if any;
   - otherwise, for a bomb, the cell where the runs cross (the first
     crossing found); for a propeller, the top-left cell of the first
     square; for a rainbow or line, the tile at index
     `(length - 1) / 2` of the longest run (ties: the first run found),
     counted from the top or left.
   New specials aren't cleared or activated in the cascade that creates
   them.
5. **Clear.** Every matched tile not turned into a special is cleared.
   Clearing a special activates it, which adds more tiles to clear:
   - a line clears every tile in its row or column;
   - a bomb clears the 3 x 3 square around it;
   - a propeller clears itself and its four neighbors, then flies to a
     target and clears that tile. The target is chosen from tiles not
     already being cleared: while the level has a jelly goal, jelly cells
     score highest (strength 2 above strength 1); then tiles of a color a
     collect goal still needs; then any tile. Ties are broken by drawing from
     the game's random number generator;
   - a rainbow clears every tile of the most common color on the board
     (ties: the lowest color index), unless step 2 set its target color.
   Activation repeats until no new specials are hit.
6. **Jelly.** Each cleared cell with jelly loses 1 strength.
7. **Gravity.** In each column, the remaining tiles fall down to the lowest
   empty playable cells, keeping their order. Tiles fall past holes.
8. **Refill.** Empty playable cells are filled with new normal tiles, column
   by column from left to right, and from the bottom empty cell upward within
   a column. Colors are drawn from the level's spawn weights.
   Then go back to step 3. When step 3 finds no matches, the move is
   resolved.
9. **Shuffle.** If the board has no legal swap, its tiles are shuffled
   (specials and jelly stay in place, normal tiles move) until it has a legal
   swap and no matches.
10. **End of move.** Moves left goes down by 1. The game is **won** when all
    goals are met, and **lost** when no moves are left and a goal is still
    unmet. A game that is won or lost accepts no more moves.

## Goals

A level has one or more goals, all of which must be met:

- **Clear jelly:** every jelly cell reaches strength 0.
- **Collect color:** clear at least `count` tiles of `color`. Tiles cleared by
  any means count, including specials, which count as their color.
- **Score:** reach at least `score` points.

## Score

Each cleared tile scores `10 x cascade`, so a tile cleared in cascade 3 is worth
30 points. Each special created scores 50.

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
`swapped`, `hammered`, `matched`, `special_created`, `special_activated`,
`propeller_launched`, `cleared`, `jelly_hit`, `fell`, `spawned`,
`cascade_end`, `shuffled` and `move_end`. The renderer only animates events; it never computes rules.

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
