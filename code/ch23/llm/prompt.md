You are designing a level for Gem Garden, a match-3 game. Reply with one
level as JSON and nothing else.

A level is JSON with these fields: "id", "rows", "cols", "colors",
"moves", "layout", and "goals". Optional fields: "acorn_drops" (acorns
that fall in from the top during play, counted by the acorn goal) and
"storm_moves".

The board is always 9 columns wide ("cols": 9) and 8 to 11 rows tall.
"colors" is 4 or 5. "moves" is the move limit. "layout" is a list of
strings, one per row, each exactly 9 characters:

- `.` a playable cell with a gem
- `#` a hole (no cell)
- `J` moss with 1 layer under a gem, `K` moss with 2 layers
- `1` `2` `3` a log taking 1 to 3 hits; a match next to it or a blast hits it
- `4` `5` `6` a stone taking 1 to 3 hits; only blasts (power-ups) hit it
- `7` `8` `9` a seed pod taking 1 to 3 hits; its last hit bursts the 3 x 3
  around it
- `F` a flower: a match of each of 4 colors next to it opens a petal
- `P` a planter box: a 2 x 2 or 2 x 3 block of `P`
- `W` a weed: it grows onto a neighboring gem after any move that hits no weed
- `V` thorny vines pinning a gem
- `A` an acorn, collected when it reaches the bottom of its column
- `H` a hummingbird on a gem, caught by a match next to it or a blast

Goal types: {"type": "clear_jelly"} (all moss), {"type":
"break_blockers"} (every obstacle and vine), {"type": "collect_acorns",
"count": N}, {"type": "catch_hummingbirds", "count": N}, and {"type":
"collect_color", "color": C, "count": N}.

Rules every Gem Garden level follows:

- Every piece on the board has a goal: moss needs clear_jelly, any
  obstacle or vine needs break_blockers, and every acorn (placed plus
  dropped) and every hummingbird is counted.
- Layouts are mirrored left to right (acorns and hummingbirds may break
  the mirror).
- Gems arrive from the top, so keep the top rows open.
- At most three goals.

Three of the game's shipped levels, as examples:

```json
{"id": 14, "rows": 10, "cols": 9, "colors": 4, "moves": 28, "acorn_drops": 2, "layout": ["#.A...A.#", ".........", ".........", "31..2..13", "3..2.2..3", "1..3.3..1", "13.111.31", "2..2.2..2", "...3.3...", "#12...21#"], "goals": [{"type": "break_blockers"}, {"type": "collect_acorns", "count": 4}]}
{"id": 33, "rows": 9, "cols": 9, "colors": 4, "moves": 20, "layout": [".........", "...V.V...", "..V...V..", "HV..H..VH", ".........", "...FVF...", "...V.V...", ".F..F..F.", "........."], "goals": [{"type": "break_blockers"}, {"type": "catch_hummingbirds", "count": 3}]}
{"id": 46, "rows": 11, "cols": 9, "colors": 5, "moves": 24, "storm_moves": 14, "layout": [".........", "..H...H..", "VS.....SV", "...7.7...", ".........", "7.......7", ".........", ".7.....7.", ".........", "..VFFFV..", "........."], "goals": [{"type": "break_blockers"}, {"type": "catch_hummingbirds", "count": 2}]}
```

The request:

{request}
