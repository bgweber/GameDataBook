# Working in This Repository with a Coding Agent

This file is for readers who point a coding agent (Claude Code, Codex, or
similar) at the book's code. It says where things are, how to run them,
and the few rules that keep the book's numbers honest. `CLAUDE.md` is the
author's working notes for writing the book. A reader doesn't need it to
run or change the code.

## What's here

| Path | What it is |
|---|---|
| `engine/` | The game's rules, a Rust engine (`engine/core/`), specified in `engine/RULES.md`. It compiles to WebAssembly for the browser game (`web/`) and to a Python package, `match3`, for the simulator and bots (`engine/python/`). |
| `sim/gemsim/` | The player simulator. Simulated players install, play the engine, pay, and churn. |
| `server/` | The game server from Chapter 7: collector, ledger, remote config, and store. |
| `events/` | The telemetry contracts every event follows, and their validator. |
| `code/chNN/` | Each chapter's scripts, Chapter 4 to Chapter 31. `code/try_it.py` runs each chapter's Try it. |
| `scripts/figures/chNN_figures.py` | Each chapter's figures, read from the chapter's results, written to `assets/`. |
| `out/chNN/` | Each chapter's results (JSON and tables), seeded. Gitignored; regenerate with the commands in `WALKTHROUGH.md`. |
| `lake/` | A simulated run's data: `lake/bronze/` holds the raw events the game would collect, and `lake/truth/` holds what only the simulator knows. |
| `chapters/`, `scripts/chapter_text/` | The book's text. Chapters 17 to 31 are generated from templates (`chNN_body.md`), so every number comes from `out/chNN/`. |

## Running things

Everything runs in Docker, with nothing else to install:

```bash
docker compose run --rm try 4                              # Chapter 4's Try it
docker compose run --rm sim --installs 5000 --out lake     # the player simulator
docker compose run --rm python code/ch04/churn.py lake     # any script
docker compose run --rm cargo test                         # the engine's tests, including the golden replays
docker compose up --build                                  # the browser game, on http://localhost:8080
```

A Try it writes to `out/try/` and `out/try/assets/`, so the chapters'
reference results and figures stay as they are. `WALKTHROUGH.md` lists
every chapter's commands, run times, and the numbers to expect.

Without Docker, use Python 3.11 with `pip install -r sim/requirements.txt`,
and build the engine's Python package with Rust installed:

```bash
cd engine/python && pip install maturin && maturin develop --release
```

`tools/requirements.txt` pins the exact versions the book's numbers come
from.

## Rules that keep the numbers honest

- **Analysis code reads `lake/bronze/` and the tables built from it, never
  `lake/truth/`.** The truth tables are only for grading an answer at the
  end, a check no real studio gets. A model or metric that reads the
  truth has cheated.
- **Keep the seeds.** Every script takes a seed or fixes one, so a rerun
  reproduces the chapter. Change a seed only on purpose, and say so.
- **Change the game in the engine, not around it.** The browser game, the
  simulator, and the bots all run the same engine. A rule change goes in
  `engine/core/`, and the golden replays (`cargo test`) show every replay
  it changes.
- **The chapter's main script writes the numbers, and the figure script
  only reads them.** Assumptions sit as named constants at the top of each
  chapter's main script.

## Asking an agent to change a chapter's code

Point the agent at the chapter's folder (for example `code/ch20/`), its
figure script, and its section in `WALKTHROUGH.md`. Ask it to run the
chapter's Try it before and after the change, and to compare the results
with the truth where the chapter does.
