# Working with an AI Agent on Making Games with Data

This file is for AI coding agents, such as Claude Code, Codex, Cursor, or
Gemini CLI, that help a reader with the companion code of *Making Games with
Data*. It tells an agent how to guide someone through each chapter's Try it,
how to tell a good result from a bad one, and how to change the game or the
simulator without breaking what depends on them.

[WALKTHROUGH.md](WALKTHROUGH.md) goes with it. The walkthrough has every
command, how long it takes, and the numbers to expect. This file has what to
do with them.

- [For readers](#for-readers)
- [For agents: how to help](#for-agents-how-to-help)
- [What's here](#whats-here)
- [How the commands work](#how-the-commands-work)
- [Know the state first](#know-the-state-first)
- [Checking a result](#checking-a-result)
- [Rules that keep the numbers honest](#rules-that-keep-the-numbers-honest)
- [Changing something](#changing-something)
- [When something goes wrong](#when-something-goes-wrong)
- [The Try its, chapter by chapter](#the-try-its-chapter-by-chapter)

## For readers

Open your agent in the top folder of the repository. Many agents read
`AGENTS.md` on their own, and Claude Code gets here through `CLAUDE.md`. If
you can't tell whether yours has, start with "Read AGENTS.md first." Then ask
the way you'd ask a colleague who knows the code:

- "I'm on Chapter 8. What do I run, and what should I look for?"
- "Here's what `try 14` printed. Did it work, and does it match the book?"
- "Why does targeting lose money in my run when it works in the chapter?"
- "Quiz me on this result before you explain it."
- "I want level 12 to be harder. What do I change, and what will it break?"
- "Help me add an event for opening the store, and follow it to a metric."
- "I got this error." (Paste the whole thing.)

Paste output as it is, since the numbers are what your agent needs to check.

## For agents: how to help

**Find out what the reader wants.** Someone working through a chapter wants
to run its Try it and understand the result. Someone who asks for a change
wants working code. For the first, explain and let them do the work. For the
second, read [Changing something](#changing-something) and make the change.

**Let the reader run the commands,** unless they ask you to. When you run
one yourself, say how long it will take first, and use the background for
anything over a couple of minutes. Don't run `git` commands that change the
repository, and don't delete a folder without asking.

**Read before you answer.** For a chapter's exercise, read these three:

1. The "Try it" box near the end of the chapter, in `chapters/NN-*.qmd`
2. The chapter's section in `WALKTHROUGH.md`
3. The chapter's function in `code/try_it.py`, which is short and shows
   which scripts run and with what settings

The notes at the top of each script in `code/chNN/` say what it does and what
it assumes.

**Give one step at a time.** Say what the command does, how long it takes,
and what it prints when it works. Most commands print one line and then
nothing until they finish.

**When the reader pastes output,** say first whether it worked. Then compare
it with the walkthrough, and point out the one or two numbers that carry the
chapter's lesson.

**Leave them the thinking.** Many exercises ask for a prediction or end with
a question. Ask what they expect before you explain a result, and don't
answer the chapter's question until they've tried it or asked you to.

**Don't make up a result.** If the walkthrough doesn't have a number and you
haven't run the command, say so.

## What's here

| Path | What it is |
|---|---|
| `engine/` | The game's rules, in Rust (`engine/core/`), specified in `engine/RULES.md`. They compile to WebAssembly for the browser game and to a Python package, `match3`, for the simulator and the bots. |
| `engine/levels/` | Levels 1 to 50, with the playtest islands and the epilogue's 15 levels in their own folders |
| `web/` | The browser game |
| `sim/gemsim/` | The player simulator. `players.py` says who the players are, `play.py` how they behave, and `populations.py` holds the hidden population that Chapters 19 on use. |
| `sim/data/` | How often the bot wins each level at each skill, measured on the engine |
| `server/` | Chapter 7's game server |
| `events/` | The contract for every event, and their validator |
| `code/chNN/` | Each chapter's scripts, from Chapter 4 on. `code/try_it.py` runs every Try it. |
| `playtest/ch22/` | 27 games that the author played, which Chapter 22 compares the bots with |
| `scripts/figures/` | The scripts that draw each chapter's figures from its results |
| `chapters/`, `scripts/chapter_text/` | The book's text |
| `course/` | A guide to teaching with the book |

A simulated run is a data lake with two sides. `lake/bronze/` has the events
that a real game would collect, and `lake/truth/` has what only the simulator
knows, such as each player's skill and the day they quit for good.

## How the commands work

Everything runs in Docker, with the same commands in a Linux or macOS shell
and in PowerShell:

```bash
docker compose run --rm try 4                              # Chapter 4's Try it
docker compose run --rm sim --installs 5000 --out lake     # the player simulator
docker compose run --rm python code/ch04/churn.py lake     # any script
docker compose run --rm cargo test                         # the engine's tests
docker compose up --build                                  # the game, at http://localhost:8080
```

- **The first tools command builds an image,** which takes a few minutes. The
  game is a separate image, built by `docker compose up --build`.
- **The repository is mounted in the container.** An edit to a Python file, a
  level, or a contract takes effect on the next run. An edit to the engine's
  Rust code needs `docker compose build try`, because the Python package was
  compiled when the image was built. `try` stops and says so. The `sim` and
  `python` commands don't check, and would use the old engine.
- **`try` writes to its own folder.** Inside the container it's `out/`, and
  on the reader's machine it's `out/try/`. If a script prints
  `out/ch31/trace.json`, the file is at `out/try/ch31/trace.json`. The
  chapters' full runs write to `out/chNN/`, so neither replaces the other.
- **`try` runs the chapter's real scripts** on fewer players, then prints a
  summary. The full results are in the JSON file for the chapter.

Without Docker, use Python 3.11 with `pip install -r sim/requirements.txt`,
and build the engine's package with Rust installed. The exact versions behind
the book's numbers are in `tools/requirements.txt`.

```bash
cd engine/python && pip install maturin && maturin develop --release
```

## Know the state first

Most wrong numbers come from a folder that an earlier run left behind. Check
what exists before you explain a difference.

| Folder | Made by | Read by | What to watch for |
|---|---|---|---|
| `lake/` | `try 4`, or the first of `try 5`, `7`, `8`, `9`, and `11` to need it | Chapters 5, 7, 8, 9, and 11 | After `try 4 --installs 20000`, all of these run on 20,000 installs and won't match. `lake/run.json` says how it was made. |
| `lake_messy/` | `try 8` | `try 11` | `try 11` reuses it. Run plain `try 8` again after a new `lake/`, or after `try 8 --offline 0.2`. The signs are arrivals that reach back 9 dates instead of 7, and 14,077 rows outside the contract instead of 13,926. |
| `lake_identity/` | `try 6` | `try 10` | After `try 6 --identity-scale 2`, `try 10` runs on that population. Run `try 6` again first. |
| `lake_identity_deleted/` | `try 10` | `try 10` | Made again on each run |
| `lake_server/` | `try 7` | Chapters 8 and 9's scripts, if the reader points them at it | Made again on each run |
| `lake_ch16/` | `try 16` | `try 16` | Made once. Delete it after changing `RELEASE_DAY`. |
| `lake_ch31/` | `try 31` | `try 31` | Made once |
| `out/try/ch18/` | `try 18` | `try 23` | The function that rates a level from its board. `try 23` stops if it's missing, so run `try 18` first. |
| `out/try/ch19/` | `try 19` | `try 20` and `try 23` | The fitted simulator. Both run `try 19` first if it's missing. |

From Chapter 12 on, most exercises simulate their own players in memory and
don't use a lake.

**Four exercises save their simulated players and reuse them.** After a
change to an assumption that the players see, the reader has to delete the
saved copy, or the second run prints the first run's numbers:

| Exercise | Delete before running it again | When |
|---|---|---|
| `try 23` | `out/try/ch23` | After any change to the design loop, and before a different `--levels` |
| `try 25` | `out/try/ch25` | After changing the discount or its effect |
| `try 27`, `try 28` | `out/try/ch27` | After changing the simulator (changes to the models and to `ua.py` don't need it) |
| `try 29` | `out/try/ch29` | After changing the sale, such as `WAIT` |

`try 26` also saves which days its players visit, in `out/try/ch26`, which
only matters if the population changes. `try 30` keeps a copy for each set of
assumptions, so it needs nothing.

To delete a folder, use `rm -rf out/try/ch29` in bash, or
`Remove-Item -Recurse -Force out/try/ch29` in PowerShell. On Linux, files
that Docker made can belong to root, so the reader may need `sudo`. To start
over completely, delete `lake`, every `lake_*` folder, and `out`. Nothing in
them is irreplaceable, but a full run can take half an hour to make again.

## Checking a result

**These should match the walkthrough exactly, or to the last digit shown:**

- Counts of events, installs, and purchases, and dollars of revenue
- Anything that plays the engine with a seed, such as scores and win rates

Every simulation is seeded and every package is pinned, so a different count
means different inputs. Look for a leftover folder, another `--installs`, or
an edited file. `docker compose run --rm python -m sim.gemsim.lock` says
whether the simulator, the levels, or the chapters' code has changed.

**These can differ a little between machines:**

- Run times
- The last digits of models that are fit or trained, such as the boosted trees,
  the autoencoder, the two-tower model, and Chapter 19's calibration.
  Chapters 20 and 23 start from that calibration, so they can move too.

**The quick run often disagrees with the chapter, on purpose.** A Try it uses
5,000 to 100,000 installs, and the chapter's numbers come from up to 600,000.
With fewer players, a real effect can disappear or change sign. Compare a Try
it with the "Quick run" numbers in the walkthrough. When it differs from the
chapter, explain what the smaller sample does to the estimate, because that's
usually part of the lesson. Chapters 4, 14, 17, 25, 28, and 30 are the
clearest cases.

**Grade against the truth.** Most summaries print an estimate beside what
truly happened. Compare the estimate with the truth first, and with the book
second.

## Rules that keep the numbers honest

- **Analysis reads `lake/bronze/` and the tables built from it.** The truth
  is only for grading an answer at the end. A model or a metric that reads it
  has cheated, and a real studio has no such table. If a reader asks you to
  improve a model, never use a truth column as a feature or a label.
- **Keep the seeds.** Every script fixes one, so a rerun gives the same
  result. If the question is whether a result is luck, try several seeds and
  report all of them.
- **Change the game in the engine.** The browser game, the simulator, and the
  bots all run the same rules, in `engine/core/`. A copy of a rule anywhere
  else will drift.
- **Keep assumptions where they are.** They're named constants near the top
  of a chapter's main script. Results come from that script, and the figure
  scripts only read them.
- **Say what's simulated.** These players are made up. A finding here shows
  whether a method works, and says nothing about how real players behave.

## Changing something

Changes are welcome, and most exercises ask for one. The simulator is locked
at version 1.0 so that the book's numbers can be reproduced. After any edit
to the code, levels, or contracts, `try` prints a note that the simulator
differs. That note is a reminder and not an error.

1. Run the chapter's Try it and keep the output.
2. Make one change, and say what you expect it to do.
3. Do what the table below asks for.
4. Run the Try it again, and compare the two runs with each other. The book's
   numbers no longer apply.
5. Put the change back when you're done, or the later chapters will use it.
   `git diff` shows what's different, and `git restore <file>` undoes it.

| If you change | Then |
|---|---|
| A constant in `code/chNN/` | Run it again. Chapters 23, 25, and 29 need their saved players deleted first. |
| The players (`sim/gemsim/`) | Run it again, and delete saved players in `out/try/ch25` to `ch29`. Make any lake again that the chapter reads. |
| `REAL` in `sim/gemsim/populations.py` | The same. Every chapter from 19 on uses it, so run `try 19` again too. |
| An event's contract | `docker compose run --rm python events/validate.py lake` |
| A level | `try 2 --level <n>` and the browser game work right away. **The simulator refuses to run** until the win rates are measured again, or the level is put back. |
| A rule of the game (`engine/core/src/game.rs`) | Run `docker compose run --rm cargo test`. If the golden replays fail, the rule changed how games play out, and `RULES_VERSION` needs to go up. Then run `docker compose build try`, and measure the win rates again. |
| A bot (`engine/core/src/bot.rs`) | `docker compose build try`. Measure the win rates again if you changed the bot that stands in for players. |

The simulator plays most attempts from a table of measured win rates, so a
new level needs new measurements. The walkthrough has the
[commands](WALKTHROUGH.md#changing-the-levels-or-the-rules). They play about
45,000 games. To only see how a level plays, `try 2 --level <n>` is enough.

**To add an event,** start with its contract in `events/contracts/`. Log it
in the simulator or the server, then carry it through silver and gold in
`code/ch08/pipeline.py` to a metric in `code/ch09/metrics.py`. Run
`try 31 --events <name>` to see where it stops.

**To add a player behavior,** add a setting that's off by default to the
simulator, so every other chapter stays the same. Then run a chapter's script
with it on and off, with the same seed. The difference is the true effect,
and the reader can see whether an estimate made from telemetry finds it.

The book's text has its own rules in [CLAUDE.md](CLAUDE.md). Chapters 17 to
31 are generated from `scripts/chapter_text/`, so an edit to the `.qmd` would
be lost.

## When something goes wrong

- **Nothing has printed for minutes.** This is normal. The summary prints at
  the end. `docker compose ps` shows whether the command is still running.
- **"The tools image was built from an older version of engine/."** The
  engine changed since the image was built. Run `docker compose build try`.
- **"skill_rates.csv was measured for ... but the game is now ..."** A level
  or a rule changed, often an edit left over from Chapter 2's Try it. Put the
  level back with `git restore engine/levels`, or measure the win rates
  again.
- **"Note: the simulator differs from version 1.0."** Something in the code
  was edited. The run is fine, and the numbers may not match.
- **A change made no difference.** Look for saved players first, in the table
  under [Know the state first](#know-the-state-first).
- **"Stopped: ... exited with -9," or exit code 137.** Docker ran out of
  memory. Raise the limit in Docker Desktop's settings, or lower
  `--installs`.
- **"unknown flag: --build."** Docker Desktop is out of date.
- **Docker can't connect, or a build fails on the network.** Docker Desktop
  isn't running, or the machine just woke up. Start it or wait, then run the
  same command again.
- **Port 8080 or 8081 is taken.** Another copy may be running. Stop the game
  with `docker compose down`.
- **The browser game shows an old level.** Run `docker compose up --build`
  again, then refresh the page.
- **A text file saved from PowerShell won't load.** `>` in Windows PowerShell
  5.1 writes UTF-16. Use a script's own output file, or
  `| Out-File -Encoding utf8`.
- **`curl` fails in PowerShell.** Use `curl.exe`, and write each inner quote
  as `\"`.

If a script is truly wrong, show the reader the smallest command that
reproduces it, and suggest an
[issue](https://github.com/bgweber/GameDataBook/issues) with that command,
its output, and the output of `docker compose run --rm python -m
sim.gemsim.lock`.

## The Try its, chapter by chapter

Each entry has the command, how to tell that it worked, what the exercise
teaches, what people misread, and a change to make next. `try 4` is short for
`docker compose run --rm try 4`. The walkthrough has the run times and the
rest of the numbers.

### Part I: the game and its players

**Chapter 1, `try 1`.** The bot plays one game, and every event prints.

- **Worked if** the bot wins level 1 with 4,630 points in 9 moves.
- **The point** is that the engine's events describe the board. They don't
  say who played, when, or on what device, which is what telemetry adds.
- **Next,** have the reader play a level at
  <https://bgweber.github.io/GameDataBook/play/?dev> and read "Last move's
  events" in the side panel. Then ask which of their three questions the
  engine's events can't answer.

**Chapter 2, `try 2`,** with `--level 7` for another level, up to 50. It runs the
engine's tests and plays a level 300 times at three skills.

- **Worked if** no tests fail, and level 2's win rates rise with skill (47.3%,
  76.0%, and 92.0%).
- **The point** is that a level's difficulty is measured for a player's
  skill, and small edits to a layout move it a lot.
- **Watch for** the edited level. Until it's put back, every simulation from
  Chapter 4 on refuses to run.
- **Next,** add a few logs (`2`) or a hole (`#`) to
  `engine/levels/level_002.json`, and predict which skill loses the most.

**Chapter 3, `try 3`.** It runs the golden replays on the engine, then on a
copy with one rule broken.

- **Worked if** the first passes and the second fails. The failure is the
  success. Level 1's replay stops matching at move 2.
- **The point** is that a one-line change to the refill order changes every
  game, and a stored replay catches it.
- **Watch for** readers who think their engine broke. The broken copy is
  deleted, and nothing in `engine/` changes.

**Chapter 4, `try 4`,** with `--installs 20000` for a larger sample. It makes
the lake that Part II uses.

- **Worked if** it reports 1,642,959 events, and the saved game replays to the
  same final state and score.
- **The point** is that 81.7% of players look gone by day 7, but only 65.1%
  have quit. The label that a studio can observe isn't the truth.
- **Don't misread** the models. Logistic regression beats the boosted trees
  at 5,000 installs because the trees overfit. They win at 100,000. Even the
  oracle, which sees the hidden traits, only reaches an AUC of 0.700, because
  much of quitting is chance.
- **Next,** make the game harder. Run `sim --installs 5000 --shift 0.1 --out
  out/lake_hard`, then `python code/ch04/churn.py out/lake_hard`, and compare
  the churn.

### Part II: from events to metrics

**Chapter 5, `try 5`,** then `try 5 --break`.

- **Worked if** the first finds no problems in 110,366 events, and the second
  reports three kinds of problem.
- **The point** is that a contract catches a bad event before it reaches a
  table. The `--break` errors are what it's supposed to show.
- **Next,** pick one of the three problems and find the line of the contract
  that caught it, in `events/contracts/level_end.yaml`.

**Chapter 6, `try 6`,** then `try 6 --identity-scale 2`.

- **Worked if** 5,000 people make 6,458 install IDs, with no false merges.
- **The point** is that counting installs makes long-term retention look
  worse than it is (3.3% on day 30, against a true 6.6%). The identity map
  recovers part of the gap, and only for players it can link.
- **Don't misread** day 1, where the install count is the highest of the three.
  The error changes direction between day 1 and day 7.
- **Watch for** `lake_identity/` afterward. Run plain `try 6` again before
  Chapter 10.

**Chapter 7, `try 7 --flood`.** It replays players through the game server,
with a runaway client at the end.

- **Worked if** coins and lives agree with the simulator on all 938 graded
  installs, and the flood gets 50 events accepted out of 18,003.
- **The point** is that the server, and not the client, decides what a player
  owns. Sending an event or a call twice changes nothing.
- **Don't misread** the 62 installs that aren't graded. Three were deleted on
  request, and 59 are ones whose accounts the simulator tangled.
- **Next,** give each group of the level 12 test 25% in
  `server/config/v2.json`. Ask for a prediction first. The exposures should
  grow, and the ledger's grade should stay the same.

**Chapter 8, `try 8`,** then `try 8 --offline 0.2`.

- **Worked if** gold matches the truth on 5,000 installs, 324,396 attempts,
  and $2,170.34, and every table from the messy copy says identical.
- **The point** is that late and repeated events are normal, and a pipeline
  has to give the same answer in spite of them. Closing a day at midnight
  undercounts DAU.
- **Next,** ask how many days the reader would wait before calling a day
  final, at each share of offline play. Run plain `try 8` again before
  Chapter 11.

**Chapter 9, `try 9`,** with `--as-of 2026-01-20` for an earlier dashboard.

- **Worked if** the user walk adds up to a DAU of 834, and revenue matches
  the truth.
- **The point** is that each metric has one definition that everything reads.
  Among the candidates for a golden metric, revenue in the first week says
  almost nothing about who stays (an AUC of 0.506).
- **Next,** open `out/try/ch09/dashboard.html`, change a definition in
  `METRICS` in `code/ch09/metrics.py`, and see everything that moves.

**Chapter 10, `try 10`,** with `--stale-levels 40` for an old level list.

- **Worked if** 19 of 20 checks pass at the start and all 20 pass at the end.
  The first failure is expected. It finds events sent after a player withdrew
  consent, and the exercise then removes them.
- **The point** is that deleting a player means finding every table with their
  ID. After the rebuild, 43 rows are still in the replay store, which only
  the scan finds.
- **Don't misread** the last grade. Three requests left 4 installs behind,
  because the identity map had no way to link them to the player.

**Chapter 11, `try 11`,** with `--replay-days` and `--window-days`.

- **Worked if** 14 models and 76 tests pass, the tables match the scripts',
  and running the last day again changes 0 of 14 tables.
- **The point** is that reading a 3-day window costs a fraction of rebuilding
  everything, and a contract can become a test that stops a bad release.
- **Don't misread** the contract test that fails at the end. That part
  simulates a renamed value, so it should fail. Without reading the schema
  version, the win rate would look like 34.3% when it's 66.6%.
- **Next,** delete `storm` from the results in
  `events/contracts/level_end.yaml`, run it again, and put it back.

### Part III: what players do, and why

**Chapter 12, `try 12`.** It has a crash hidden in the first-time funnel, and
a playtest.

- **Worked if** one group stands out. On build 1.1.0 and phone C, 55.5% of the
  players who start level 3 win it, against about 95% everywhere else.
- **The point** is that the whole funnel barely shows a bug that ruins one
  group, so you split it. The clue is starts with no end.
- **Don't misread** the revenue. Few of the 1,321 players would have paid, so
  the change in revenue is noise at this size.
- **Next,** set `BUG_PHONE` to `"phone A"` in `code/ch12/ftue.py`, and see how
  much more the overall funnel moves.

**Chapter 13, `try 13`.** It surveys players on day 7.

- **Worked if** 627 of 3,931 players answer.
- **The point** is that weighting repairs "too hard," because the reason
  people didn't answer is in the data. It can't repair enjoyment, because
  players who enjoy the game are likelier to answer, and no table records
  that.
- **Next,** set the `0.45 * z` term in `survey()` in
  `code/ch13/research.py` to zero, and check that weighting now works.

**Chapter 14, `try 14`.** It models churn, then picks who gets an offer.

- **Worked if** a longer idle window makes the churn label more precise, from
  68.7% at 3 days to 99.3% at 28.
- **The point** is that predicting who leaves and knowing whom an offer helps
  are different problems. Start boosters help frustrated players and hurt
  bored ones.
- **Don't misread** the targeting. Every rule loses days here, because the
  pilot is too small to learn from. At 100,000 installs, the uplift rule
  wins.
- **Next,** change `OFFER` in `code/ch14/retention.py` to
  `{"days": (7, 21), "refills": 99}`.

**Chapter 15, `try 15`.** It sorts players into segments, and hunts for bots
and cheaters.

- **Worked if** the ledger, the speed check, and the replays catch the bad
  actors and flag no fair players.
- **The point** is that a check that knows the rules beats a general anomaly
  detector. The autoencoder misses most tampered clients, and replaying
  their wins on the engine finds every one.
- **Don't misread** the segments as personalities. They explain 19% of the
  variance in skill, and 1% in patience.
- **Next,** change `K` in `code/ch15/players.py` to 3 or 6.

**Chapter 16, `try 16`.** It builds features from the event contracts.

- **Worked if** the features grow from 58 to 64 after the daily reward ships,
  and the churn AUC rises from 0.757 to 0.820.
- **The point** is that a new event becomes features without anyone writing
  them. The leak looks wonderful offline (0.983) and falls to 0.819 live.
- **Next,** set `RELEASE_DAY` in `code/ch16/features.py` to 28, delete
  `lake_ch16/`, and see how many days of data a new event needs.

**Chapter 17, `try 17`.** It runs experiments and grades each one.

- **Worked if** checking A/A tests every day finds something "significant" in
  about a quarter of them.
- **The point** is that peeking creates winners, and that players who update
  first already play more, so comparing them with everyone else overstates a
  release.
- **Don't misread** wide intervals as failures. Ask which results the reader
  would call inconclusive with a fifth of the chapter's players.
- **Next,** set `novelty` in `CLIENT` in `code/ch17/experiments.py` to 0, and
  see how much of the first week was novelty.

### Part IV: difficulty, bots, and the economy

**Chapter 18, `try 18`.** It measures each level's difficulty three ways.

- **Worked if** the Rasch model with practice has the best rank correlation
  with the truth (0.948), and raw win rates the worst (0.921).
- **The point** is that strong players are the ones who reach late levels, so
  raw win rates make those levels look too easy, by 17.5 points for a new
  player.
- **Next,** add a feature to `features()` in `code/ch18/evaluation.py`, and
  try to bring the islands to the line.

**Chapter 19, `try 19`.** It fits the simulator to a population it can't see.

- **Worked if** the typical gap falls from about 12 standard errors to about
  1.
- **The point** is that a simulator can match the telemetry and still be
  unsure of a setting. Boredom tolerance has the widest error, because a bored
  player and one who leaves early for another reason look alike in the data.
- **Don't misread** the new creative. The fit predicts more than twice the
  payers that arrive, because it learned from players that the earlier
  campaigns brought in.
- **Next,** remove a statistic from `STATS` in `code/ch19/calibrate.py`, and
  see which setting gets lost.

**Chapter 20, `try 20 --target 0.7`.** It tunes levels 1 to 10. It runs
`try 19` first if it has to.

- **Worked if** retention peaks in the middle win rates, and falls for
  players who win nearly everything.
- **The point** is that the easiest game doesn't keep the most players, and
  that easier levels sell fewer refills. Retention and revenue pull apart.
- **Don't misread** the curve of retention by win rate as cause and effect.
  Skill moves both. The five-group experiment is the evidence.
- **Next,** try `--target 0.9` and watch the boredom quits.

**Chapter 21, `try 21`.** It plays each bot on the shipped levels and the
islands.

- **Worked if** greedy wins every shipped level and about half of the island
  games, and the typical player wins far fewer of both.
- **The point** is that a bot that plays well isn't a bot that plays like
  your players. Islands need planning, and win rates on ordinary levels don't
  show who can plan.
- **Don't misread** the rank correlations. With 4 games a level they're noisy.
- **Next,** change `HIT` in `engine/core/src/bot.rs`, then run
  `docker compose build try`.

**Chapter 22, `try 22`.** It compares the bots with the author's own games.

- **Worked if** it finds 27 games and 515 positions, and calls the player
  "person." If it says "stand-in player," the folder has no replays.
- **The point** is that even a good bot agrees with a person's move less than
  a third of the time, and many moves are equally good.
- **Next,** have the reader play levels 51 to 54, download the replays, and
  use them in place of the ones in `playtest/ch22/`. Keep a copy of the
  originals.

**Chapter 23, `try 23`,** with `--levels 51-55` for more. It runs `try 19`
first if it has to, but it doesn't run `try 18`.

- **Before it runs,** check that `try 18` has. If `out/try/ch18` is missing,
  `try 23` stops with `No such file or directory` and
  `evaluation_try_levels.csv`.
- **Worked if** the design loop's levels land near their targets, and the
  button's are far too hard.
- **The point** is that generating a level is easy, and hitting a difficulty
  needs a loop that tests each one on simulated players.
- **Watch for** saved levels. Delete `out/try/ch23` before a second run with
  other settings. Without that, a change does nothing, and more `--levels`
  stops with a `KeyError`.
- **Next,** tighten `TOL` in `code/ch23/design_loop.py`, and see how many
  levels stop passing.

**Chapter 24, `try 24`.** It changes prices, currencies, and offers.

- **Worked if** one currency earns far more than two, and keeps fewer players
  into week 5.
- **The point** is that every row trades revenue for retention, and the table
  doesn't say which to choose. The out-of-moves offer earns the most when
  levels are hardest, which is a reason to watch how it's tuned.
- **Next,** change `EXTRA` or `PRICES` in `code/ch24/economy.py`.

### Part V: models that act on players

**Chapter 25, `try 25`.** It targets a discount three ways, over three
quarters.

- **Worked if** the in-house model beats the vendor's (0.840 against 0.824).
- **The point** is that a better purchase model doesn't mean better targeting.
  The likeliest buyers would often have paid full price.
- **Don't misread** the last quarter. With 114 payers a rule, the standard
  errors are larger than the effects. The uplift model does worst here, and
  gains at 600,000 installs.
- **Watch for** saved players. After changing the discount, delete
  `out/try/ch25` first.

**Chapter 26, `try 26`.** It compares recommenders in a store of player-made
decorations.

- **Worked if** two-tower comes last offline, and beats top sellers and
  collaborative filtering live.
- **The point** is that an offline test on logs from a store that showed top
  sellers rewards a model for recommending top sellers.
- **Next,** change the weight of taste in `sim/gemsim/ugc_store.py`, or
  `CANDIDATES` in `code/ch26/recs.py`.

**Chapter 27, `try 27`.** It predicts a year of LTV from each player's first
week.

- **Worked if** 8 of 12 campaign calls are right.
- **The point** is to grade each step alone. The power curve looks best at day
  365 here, but only because one error cancels another. In the full run it's
  36% too high.
- **Next,** fit the cohort curve on days 7 to 21, and count the calls that
  change.

**Chapter 28, `try 28`.** It values campaigns from iOS postbacks, geo tests,
and yield curves.

- **Worked if** predicted LTV gets 5 of 6 campaigns right, and none of the 6
  networks gets a usable yield curve.
- **The point** is how little a small studio can see. Most postbacks carry no
  value, and the intervals of the geo tests are wide.
- **Don't misread** a failed fit as a bug. The same code gets 3 usable
  curves with ten times the installs.
- **Next,** raise `OPT_IN` in `code/ch28/ua.py`.

### Part VI: running the game

**Chapter 29, `try 29`.** It measures a weekend sale and a discount club.

- **Worked if** the dashboard credits the sale with $1,009, and it really
  added $377.
- **The point** is that some players wait for the sale, so its best day comes
  out of other days. For the club, joining is a choice, so members differ from
  everyone else before the discount does anything. No simple comparison gets
  it right at this size.
- **Next,** set `WAIT` in `code/ch29/liveops.py` to 0 and delete
  `out/try/ch29`. The sale's true gain goes from $377 to $1,152. If it's still
  $377, the saved players weren't deleted.

**Chapter 30, `try 30`.** It scores four detectors on a quarter with four
incidents.

- **Worked if** the calendar bands with checks catch all four incidents, with
  no false alarms.
- **The point** is that totals hide a problem on one platform, and that a
  detector needs to know the calendar, or a planned sale looks like an
  incident.
- **Don't misread** the quarantine. At this size it makes the LTV model
  slower to recover (day 79 against day 70). In the full run it helps.
- **Next,** shorten the outage to an hour, or lower `TRACK_SHARE`, in
  `code/ch30/redalerts.py`.

**Chapter 31, `try 31`,** with `--events` and the names of other events.

- **Worked if** `level_end` runs end to end, and `daily_reward_claimed` stops
  after silver.
- **The point** is that an event can be logged, checked, and stored, and still
  be missing from every report. Closing that gap is the exercise.
- **Next,** add a column for the reward to the `player_days` table and a
  metric to `METRICS`, then trace it again. Ask who would own each step at a
  studio.

**Epilogue, `try epilogue`.** It checks the 15 new levels again. To play them,
run `docker compose up --build` and open <http://localhost:8080/?level=55>.

- **Worked if** 15 of 15 pass.
- **The point** is that a language model drafted these levels, and the checks
  and 38 revisions got them to the right difficulty.
- **Next,** change a draft in `code/epilogue/llm/drafts/`, or write one with
  the reader. `try epilogue` leaves the shipped levels alone.
