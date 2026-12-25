# Making Games with Data

*Simulation, Analytics, Experimentation, and Personalization*

A free, open-source book on making games with data, and the reference
implementation it's built on. The two are one project: the chapters explain
the methods, and this repository runs every one of them. It holds a game
data team's whole stack for one game: a match-3 game you can play in a
browser, a game server that collects its telemetry, a simulator of devices
that install, play, pay, and churn, a lake with its pipeline and dashboard,
and the bots, models, experiments, and alerts from every chapter. The
simulator knows the truth behind every player and every level, so every
result in the book can be checked against it, and every assumption behind
it is a setting you can change.

> **What this is.** Not just a book about game data science, but a small,
> inspectable game data science ecosystem: one you can learn from, run,
> challenge, and extend.

**Read it:** [free online edition](https://bgweber.github.io/GameDataBook/) ·
[free EPUB](https://github.com/bgweber/GameDataBook/releases/latest)

**Play the game:** [Gem Garden in your browser](https://bgweber.github.io/GameDataBook/play/),
with nothing to install.

**Status:** a first draft of the whole book: Chapters 1 to 31 and the
epilogue, which builds 15 new levels for the game (905 to 919). Read the draft at
<https://bgweber.github.io/GameDataBook/>, or see [OUTLINE.md](OUTLINE.md)
for the plan.

**Companion book:** [*Machine Learning in Mobile AdTech*](https://github.com/bgweber/AdtechBook)
is a sibling book by the same author, built the same way, with a simulated
world of its own. It covers the other side of the installs that this book's
acquisition chapters buy, which is how ad networks and DSPs bid on and price
them. Where the two books meet (identity, lifetime value, and attribution),
this one points to it.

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

The game is half of the companion code. The other half is a simulator of
the players who play it, and the analytics that run on what they do.

![The systems the book builds: the shared engine runs the browser game, the player simulator, and the bots; events from the game server, the simulator, and the MMP land in a data lake beside truth tables only the simulator writes; metrics, analysis, model training, and live ops read the lake, and what they learn goes back to the game server](assets/book-systems.svg)

Simulated players, each with their own skill, patience, and budget, play
the same engine as the browser game, and their sessions become the events a
real game would collect. Because the simulator knows each player's true
skill, churn risk, and lifetime value, and each level's true difficulty,
every metric and model in the book can be checked against the truth.

![Gem Garden's dashboard from Chapter 9, built from the metric definitions and the lake's gold tables for the simulated players: DAU, new installs, D1 retention, and ARPDAU, with DAU by platform, the user walk, net ARPDAU, and the golden metric over the first month](assets/dashboard.png)

## Running the examples

Every example in the book runs with Docker, the same way in a Linux or
macOS shell and in Windows PowerShell, with nothing else to install. The
game runs with `docker compose up --build`. Everything else runs one command
at a time in a tools image with Python and Rust. Each chapter's exercise
is one command:

```bash
docker compose run --rm try 4                              # Chapter 4's exercise
docker compose run --rm sim --installs 5000 --out lake     # the player simulator
docker compose run --rm python code/ch04/churn.py lake     # any script
docker compose run --rm cargo test                         # the engine's tests
```

The first tools command builds the image, which takes a few minutes. The
image pins the package versions the book's numbers come from
([`tools/requirements.txt`](tools/requirements.txt)).
**[WALKTHROUGH.md](WALKTHROUGH.md)** has every chapter's commands and the
results to expect.

See [`engine/README.md`](engine/README.md) and
[`web/README.md`](web/README.md) for working on the code. Working with a
coding agent? Point it at [`AGENTS.md`](AGENTS.md) first.

## Teaching with the book

The game, the simulator, and its known truth give a course a way to
generate real data and fit models in class, with exercises the instructor
designs. [`course/README.md`](course/README.md) describes what is there and
what an instructor can change.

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
