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

**Play the game:** [Gem Garden in your browser](https://bgweber.github.io/GameDataBook/play/),
with nothing to install.

**Status:** work in progress. Part I (chapters 1 to 4) and chapters 5, 13
and 27 are drafted; the other chapters are outlines with the sources each
one will draw on. Read the draft at
<https://bgweber.github.io/GameDataBook/>, or see [OUTLINE.md](OUTLINE.md)
for the plan.

## Play the game

The book's example game, **Gem Garden**, is online at
<https://bgweber.github.io/GameDataBook/play/>. It runs entirely in your browser: your lives, coins and
progress are saved there, and nothing is sent anywhere. Add `?dev` to the
URL for the developer tools, which show the events each move produces.

To change levels or rules, run it locally. All you need is
[Docker](https://docs.docker.com/get-docker/):

```bash
docker compose up --build
```

Then open <http://localhost:8080>. The first build compiles the game engine
and takes a few minutes; later builds are quick. Add `?level=2&seed=123` to
the URL to replay the same board.

![Gem Garden in the browser: level 42, a shaped board with logs, seed pods, flowers, a planter box, acorns, a storm cloud and a garden hose, and goal cards for each obstacle kind](assets/gameplay.png)

Swap neighboring gems to line up three or more. Bigger matches make
power-ups: 4 in a row makes a **Garden Hose** that sprays a row or column,
a 2x2 square a **Butterfly** that flies to the cell where it helps most, a T
or L shape a **Sprinkler** that soaks a 5x5 square, and 5 in a row a
**Rainbow** that clears a whole color. Swap two power-ups together for a
combo.

There are 50 levels, each 9 columns wide and 8 to 11 rows tall. Their goals
are to clear the board's obstacles (logs, stones, seed pods, flowers,
planter boxes, weeds and thorny vines), clear the moss, bring acorns down
to the bottom row, catch hummingbirds or collect gems of a color, within a
move limit of 20 to 30. A storm cloud ends the level if its countdown runs
out. Losing or quitting a level costs a life, and coins buy lives and
hammers in the store.

Signing in is optional and uses made-up local accounts. The developer
tools under the side panel show the events each move produces and what the
game knows about who's playing (online, add `?dev` to the URL). Nothing
leaves your machine.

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

## From play to analytics

The game is half of the companion code. The other half, being built next,
is a simulator of players and the analytics that run on what they do.

![Simulated players send moves to the game engine, which writes an event log; the log feeds analytics (a lake of bronze, silver and gold tables, then dashboards and models) and difficulty tuning (pass rate by level, retuning levels outside the target band), and ground truth known only to the simulator checks both](assets/simulated-data-flow.svg)

Simulated players, each with their own skill, persistence and budget, play
the same engine as the browser game. Their moves become the event log a
real game would collect: installs, sessions, level attempts, boosters,
purchases and churn. From there the data takes two paths. Analytics cleans
and joins it into tables, then into dashboards and models such as daily
active players and retention. Difficulty tuning measures pass rates by
level, with bots and simulated players, and retunes the levels outside the
target band before they go back into the game. Because the simulator knows
each player's true skill, churn risk and lifetime value, and each level's
true difficulty, every metric and model can be checked against the truth.

See [`engine/README.md`](engine/README.md) and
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
