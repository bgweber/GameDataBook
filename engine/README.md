# Gem Garden engine

The rules of Gem Garden, the book's match-3 game, in one Rust engine that
both the web game and the simulator use, so a move plays out the same way
in both.

- [`RULES.md`](RULES.md): the rules, in plain language. This is all a reader
  needs; you don't need to read or write Rust.
- `core/`: the engine (`match3-core`). Board, moves, cascades, specials,
  goals, a seeded PCG32 generator, and an event list for each move.
- `python/`: the `match3` Python package used by the simulator and bots.
- `wasm/`: the browser build used by the web game.
- `levels/`: level files (JSON, format in `RULES.md`).
- `core/tests/golden/`: recorded games whose state hashes pin the rules.

## Python

```python
import match3

game = match3.Game(match3.load_level("levels/level_001.json"), seed=42)
while not game.over:
    move = game.legal_swaps()[0]
    events = game.step(move)  # list of dicts: matched, cleared, fell, ...
print(game.status, game.score)
```

`game.clone()` copies a game for lookahead bots, and `game.to_json()` /
`Game.from_json()` save and restore one.

## Developing the engine

```bash
cargo test                                   # rules tests and golden replays
cargo run --release --example random_play    # random-bot win rates per level
cd python && maturin develop --release       # build the Python package into a venv
```

A rule change that changes any replay must bump `RULES_VERSION` in
`core/src/game.rs`; regenerate the replays with
`GOLDEN_UPDATE=1 cargo test golden`.
