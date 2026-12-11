# Data Science in Games

*Analytics, Experimentation, Simulation, and Personalization*

Source for a free, open-source book on data science for games, and its
companion code: a match-3 game you can play in a browser, a game server that
collects its telemetry, and a simulator of devices that install, play, pay
and churn. The simulator knows the truth behind every player and every
level, so every dashboard, model and experiment in the book can be checked
against it.

**Read it:** [free online edition](https://bgweber.github.io/GameDataBook/) ·
[free EPUB](https://github.com/bgweber/GameDataBook/releases/latest)

**Status:** early draft. The chapters are outlines with the sources each one
will draw on. Read the draft at
<https://bgweber.github.io/GameDataBook/>, or see [OUTLINE.md](OUTLINE.md)
for the plan.

## Play the game

The book's example game, **Gem Garden**, runs locally. All you need is
[Docker](https://docs.docker.com/get-docker/):

```bash
docker compose up --build
```

Then open <http://localhost:8080>. The first build compiles the game engine
and takes a few minutes; later builds are quick. Add `?level=2&seed=123` to
the URL to replay the same board.

![Gem Garden in the browser: a 9x9 board with a jelly goal, a propeller, a bomb and two line clearers](assets/gameplay.png)

Swap neighboring gems to line up three or more. Bigger matches make
specials: 4 in a row makes a line clearer, a 2x2 square a propeller that
flies to a target, a T or L shape a bomb, and 5 in a row a rainbow that
clears a whole color. Levels have a move limit and goals such as clearing
jelly or collecting gems. Signing in is optional and uses made-up local
accounts, and the sidebar shows the events each move produces and what the
game knows about who's playing. Nothing leaves your machine.

## One engine, two paths

The rules of the game live in one place: a small engine written in Rust,
specified in plain language in [`engine/RULES.md`](engine/RULES.md). Two
very different programs run it, and because they share the code, a move
plays out exactly the same way in both.

![One Rust engine, compiled to WebAssembly for the web game and to a Python package for the simulator](assets/engine-architecture.svg)

**The gameplay path: Rust and WebAssembly.** The engine is compiled to a
WebAssembly module (about 250 KB) that runs in the browser. The web client
(`web/`, TypeScript and PixiJS) only handles input and drawing: it sends each
move to the engine and animates the list of events the engine returns
(swaps, matches, specials going off, tiles falling and refilling). It never
decides anything about the rules. Docker compiles the engine, so you don't
need Rust installed.

**The simulation path: Python and Rust.** The same engine is compiled to a
native Python package, `match3`, with PyO3 and maturin. Bots and the
simulator are written in Python, the language the book's data work uses, and
call the engine for every move:

```python
import match3

game = match3.Game(match3.load_level("engine/levels/level_001.json"), seed=42)
while not game.over:
    events = game.step(game.legal_swaps()[0])   # the rules run in Rust
print(game.status, game.score)
```

It plays thousands of moves a second, fast enough to simulate large player
populations and to measure level difficulty with bots.

The engine is deterministic: a seeded random number generator and no
floating-point math mean the same level, seed and moves always give the same
game. Recorded games (golden replays) in `engine/core/tests/golden/` check
that, move by move, in both paths. Keeping a game and its simulator in
agreement is a real problem studios face, and the book returns to it in the
chapter on determinism.

The game server, the simulator and the analytics pipeline are being built
next. See [`engine/README.md`](engine/README.md) and
[`web/README.md`](web/README.md) for working on the code.

## Building the book

The book is written in [Quarto](https://quarto.org) and builds three
editions from the same source:

- the free web edition (`quarto render --to html`), published to GitHub Pages
  on every push to `main`
- a 7" x 10" print PDF (`quarto render --to pdf`)
- a free EPUB (`quarto render --to epub`)

The PDF needs XeLaTeX and two system fonts, TeX Gyre Heros and DejaVu Sans
Mono. The body font, Crimson Text, ships in `fonts/`. The PDF and EPUB are
built by GitHub Actions on version tags and manual runs, and attached to the
release.

## License

The text and figures are licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The
code is licensed under the [MIT License](LICENSE-CODE).
