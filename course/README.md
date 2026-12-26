# Using the Book and the Repository in a Course

First draft, December 16, 2026; updated December 22, 2026, when chapters
1 to 27 were drafted. The book is written for a game analytics
course to lean on heavily, for its topics and for hands-on assignments. It
isn't a textbook: it keeps its practitioner's voice and its stories from
real studios, and it has no end-of-chapter questions or problem sets.
Alongside the chapters, it gives a course a framework: a real game, a
population of simulated players whose hidden traits are known, and a
pipeline that turns their play into data, all running on a laptop. An
instructor can generate as much data as a class needs, change how the game
and its players behave, and build assignments on top, with real data to
analyze and models to fit. This page describes what is there to work with.

## What the repository provides

- **A game.** Gem Garden, an open-source match-3 game with 50 levels, in
  the browser at <https://bgweber.github.io/GameDataBook/play/> or locally
  with `docker compose up --build`. Students can play it, download replays
  of their games, and playtest each other.
- **An engine that runs anywhere.** The same Rust engine runs in the
  browser and in Python (`import match3`), deterministically, so a replay
  played back in Python ends in exactly the same state as in the browser,
  and a bot can play thousands of games a minute.
- **Simulated players with known truth.** The simulator creates players
  with hidden traits (skill, learning, patience, boredom tolerance,
  willingness to spend, and how often and how long they play), has them
  play, and writes the events a real game would send. It also writes the
  truth: each player's traits, when and why they quit, and what they spent
  (`lake/truth/`). Every model a student fits can be graded against what
  actually happened, which no real studio can do.
- **Realistic event data.** Event contracts (`events/contracts/`) and a
  validator; an event lake in Parquet (`lake/bronze/<event>/date=...`)
  that DuckDB, pandas, or Spark can read; installs, sessions, level starts
  and ends, purchases, attribution, and, with identity on, reinstalls,
  second devices, sign-ins, and consent choices.
- **A game server and a pipeline.** A small game server (Chapter 7) that
  owns coins, lives, and hammers and collects events; a lake built from
  bronze to silver to gold with DuckDB (Chapter 8), metrics defined once
  (Chapter 9), lineage, quality checks, and deletion (Chapter 10), and the
  same pipeline as dbt models (Chapter 11).
- **Bots and a calibrated simulator.** Bots in the engine, callable from
  Python: `match3.bot_play` with a skill setting, combo planning, and a
  power-up planner that sets up a power-up a move ahead, and
  `match3.bot_search`, a Monte Carlo search bot (Chapter 21). Chapter 19
  fits the simulator's player settings to telemetry, so students can
  calibrate a model against a population whose true settings are known.
- **A level generator.** `match3.generate_level` builds a level in passes
  from settings a student can change, and `match3.generate_hard` is the web
  game's "Generate level" button (Chapter 23). The design loop in
  `code/ch23/design_loop.py` searches the settings, tests candidates with
  bots, and grades new levels on the hidden players, so students can try
  their own generators against the same test.
- **An economy to change.** The simulator's `economy` option (Chapter 24)
  puts lives on the server's clock, pays coins for grinding, ties lives to
  coins, and adds an out-of-moves offer and a rewarded ad, so students can
  change prices and see revenue and retention move on players whose
  willingness to pay is known.
- **One command per chapter.** `docker compose run --rm try <chapter>`,
  for chapters 1 to 27, runs a chapter's example in 1 to 5 minutes and prints a short summary;
  `WALKTHROUGH.md` has the scripts behind each one and what they print.
- **No accounts or licenses.** Everything runs in Docker on a laptop with
  8 GB of memory. Package versions are pinned, so every student with the
  same command and seed gets the same data.

## What an instructor can change

The data comes from code in the repository, so each part of it can be
changed for a class.

**The amount and shape of the data** (simulator flags,
`docker compose run --rm sim ...`):

| Flag | What it changes |
|---|---|
| `--installs` | How many installs (or people, with identity on). 5,000 takes a few minutes; 100,000 takes 30 to 60 minutes. |
| `--seed` | A different population with the same rules. Giving each student or team its own seed gives each one its own dataset. |
| `--days`, `--install-days` | How long the simulation runs, and over how many days players install. |
| `--shift` | Makes every level harder or easier, for a difficulty change to find or an experiment to analyze. |
| `--identity`, `--identity-scale` | Turns on reinstalls, browsers, storage resets, sign-ins, and consent choices, and scales how often they happen. |
| `--sample` | The share of attempts played move by move on the engine, which become replays. |

**The players** (`sim/gemsim/players.py`): the distributions of the hidden
traits, the acquisition campaigns and their mix, and how committed each
campaign's installs are. Every number there is a stated assumption, so an
instructor can plant an effect (a campaign whose players churn faster, a
segment that spends more) and see whether students find it.

**Identity** (`PARAMS` in `sim/gemsim/identity.py`): how often players
reinstall, take up a browser, lose storage, and sign in.

**The bots** (`engine/core/src/bot.rs`, or the options of
`match3.bot_play`): the skill, how often the bot plans combos (`combo`),
how often it sets up power-ups (`setup`), and the value the planner puts on
each goal piece a power-up reaches (`HIT`). Changing them changes the
bots' verdicts on levels, which is Chapter 21's subject.

**The hidden population** (`REAL` in `sim/gemsim/populations.py`): the
settings a class tries to recover by calibration, and that Chapter 20
tunes the game for. Changing them gives a class a new population to fit.

**The game:** the levels (`engine/levels/*.json`, editable by hand), the
rules (`engine/core/src/game.rs`, guarded by golden replays), and the
events the game sends (`events/contracts/`).

## Topics and chapters

The book can sit beside a course's main text as recommended reading. Each
chapter opens with a problem from a real studio, and most end with a Try
it command that runs on the shared framework.

| Topic | Chapters | Status (Dec 21, 2026) |
|---|---|---|
| What game data science is, and the game used throughout | 1 to 2 | Drafted |
| Determinism, replays, and simulation | 3 to 4 | Drafted |
| Telemetry design and player identity | 5 to 6 | Drafted |
| Data infrastructure: game server, lake, pipeline | 7 to 8, 11 | Drafted |
| Metrics and dashboards | 9 | Drafted |
| Governance, data quality, and privacy | 10 | Drafted |
| Funnels and onboarding | 12 | Drafted |
| Surveys, playtests, and mixed methods | 13 | Drafted |
| Retention, churn, and segmentation | 14 to 16 | Drafted |
| Experiments | 17 | Drafted |
| Difficulty, playtesting bots, and level generation | 18 to 23 | Drafted |
| Game economies and monetization | 24 to 26 | Drafted |
| Lifetime value and user acquisition | 27 to 28 | Drafted |
| Live operations | 29 | Drafted |
| Red alerts | 30 | Drafted |
| Data teams | 31 | Drafted |

## Where it could fit

**UC Santa Cruz.** CMPM 230, Data Science in Computational Experiences
(formerly Game Data Science), is a 5-credit graduate quarter course for
Computational Media students. Its catalog description covers collecting,
processing, cleaning, visualizing, analyzing, and reporting on data, and
using the results for decisions about churn and user segmentation, across
games, apps, and social media. The repository gives it a game-specific
dataset whose truth is known. Upper-division computer game design courses,
including the capstone sequence (CMPM 170 to 172), could use the pipeline
to instrument and measure their own games.

**University of Utah.** The Division of Games (formerly EAE) teaches game
user research (EAE 3040) and covers the analytics funnel and KPIs in Game
Production III (GAMES 6420), and is hiring a tenure-track professor in
game analytics for Fall 2026. The framework could support a new analytics
course there, or the analytics units of existing ones.

**Elsewhere.** Similar courses include USC's Data Analytics for the Games
Industry (DSO 599 and DSO 567), Northeastern's Game Science and Design
program, Clark's GAME 270 (Game Analytics), and Indiana's MSCH-G 350
(Game Analytics).

## Sources

- UC Santa Cruz General Catalog, CMPM 230.
  <https://catalog.ucsc.edu/en/current/general-catalog/courses/cmpm-computational-media/graduate/cmpm-230>
- UC Santa Cruz General Catalog, Computational Media upper-division
  courses.
  <https://catalog.ucsc.edu/en/2024-2025/general-catalog/courses/cmpm-computational-media/upper-division>
- University of Utah, Assistant Professor in Game Analytics (posting, May
  2026). <https://utah.peopleadmin.com/postings/199226>
- University of Utah, GAMES 6420 Game Production III syllabus, Fall 2025.
  <https://class-tools.app.utah.edu/syllabus/1258/6670/Fall+2025+Game+Production+III+Syllabus.pdf>
- University of Utah, EAE course list (EAE 3040, Intro Game User Research).
  <https://www.coursicle.com/utah/courses/EAE/>
- USC Marshall, DSO 599 Data Analytics for the Game Industry, Fall 2023.
  <https://web-app.usc.edu/soc/syllabus/20233/16237.pdf>
