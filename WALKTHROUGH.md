# Walkthrough

This page has the commands for every example in the book, how long each one
takes, and the results to expect. Work through it beside the chapters, or
jump to the one you're reading.

- [Before you start](#before-you-start)
- [Every chapter in one command](#every-chapter-in-one-command)
- **Part I:** [1](#chapter-1-data-science-for-games), [2](#chapter-2-a-match-3-game-from-scratch), [3](#chapter-3-determinism-headless-play-and-replays), [4](#chapter-4-simulating-players)
- **Part II:** [5](#chapter-5-telemetry-design), [6](#chapter-6-identity), [7](#chapter-7-the-game-server), [8](#chapter-8-the-lake), [9](#chapter-9-core-metrics-and-the-dashboard), [10](#chapter-10-governance), [11](#chapter-11-the-same-pipeline-at-scale)
- **Part III:** [12](#chapter-12-funnels-and-the-first-time-user-experience), [13](#chapter-13-mixed-methods), [14](#chapter-14-retention-and-churn), [15](#chapter-15-segmentation-and-anomaly-detection), [16](#chapter-16-player-features-at-portfolio-scale), [17](#chapter-17-experiments)
- **Part IV:** [18](#chapter-18-measuring-difficulty), [19](#chapter-19-calibrating-the-simulator), [20](#chapter-20-tuning-difficulty), [21](#chapter-21-playtesting-with-bots), [22](#chapter-22-bots-that-play-like-people), [23](#chapter-23-generating-levels), [24](#chapter-24-economy-design)
- **Part V:** [25](#chapter-25-propensity-and-uplift), [26](#chapter-26-recommendations-and-personalized-offers), [27](#chapter-27-predicting-ltv), [28](#chapter-28-user-acquisition-and-attribution)
- **Part VI:** [29](#chapter-29-measuring-live-ops), [30](#chapter-30-red-alerts), [31](#chapter-31-building-a-great-data-team), [Epilogue](#epilogue-fifteen-new-levels)
- [Larger runs](#larger-runs), [figures](#redrawing-the-figures), [the simulator's version](#the-simulators-version), and [changing the game](#changing-the-levels-or-the-rules)

Teaching with the book? Start with the [course guide](course/README.md).
Working with an AI agent? [`AGENTS.md`](AGENTS.md) tells it how to guide you
through each exercise and check your results.

## Before you start

You need [Docker Desktop](https://docs.docker.com/get-docker/), or Docker
with Compose v2. You don't need to install Python or Rust. Run every command
from the top folder of the repository. Unless a section says otherwise, the
commands are the same in a Linux or macOS shell and in Windows PowerShell.

Two kinds of service run the examples, both defined in
[`docker-compose.yml`](docker-compose.yml):

- **The game.** `docker compose up --build` starts it and keeps it running
  at <http://localhost:8080>.
- **The tools.** One image with Python and Rust runs a command and stops.
  `try` runs a chapter's exercise, `sim` runs the player simulator, `python`
  runs any script, and `cargo` runs the engine's tests. The first tools
  command builds the image, which takes a few minutes.

**Where results go.** The repository is mounted inside the image, so results
land in your folder. `try` writes to `out/try/`, and the scripts write to
`out/chNN/`. Simulated players' events go to a data lake, in a folder such as
`lake/`.

**Matching the book.** Package versions are pinned in
[`tools/requirements.txt`](tools/requirements.txt), and every simulation has a
seed, so your results should match the ones here. Times are for a recent
laptop.

**Running an exercise again.** Three exercises save their simulated players
and reuse them. After you change an assumption in the code, delete the saved
folder first, or you'll see the first run's numbers again. The folders are
`out/try/ch23`, `out/try/ch25`, and `out/try/ch29`, for Chapters 23, 25, and
29.

**Starting over.** Delete the `lake`, `lake_*`, and `out` folders.

**If something fails:**

| What you see | What to do |
|---|---|
| `unknown flag: --build`, or `'compose' is not a docker command` | Update Docker Desktop. Your version is too old. |
| `The tools image was built from an older version of engine/` | Run `docker compose build try` |
| `skill_rates.csv was measured for ...` | A level or a rule has changed since the simulator's win rates were measured. Put it back, or see [changing the levels or the rules](#changing-the-levels-or-the-rules). |
| `Stopped: ... exited with -9` | Docker ran out of memory. Raise its limit in Docker Desktop's settings, or lower `--installs`. |
| `Note: the simulator differs from version 1.0` | You've changed the game or the simulator, so your results may not match. See [the simulator's version](#the-simulators-version). |

## Every chapter in one command

Each chapter ends with an exercise that runs with one command, such as
`docker compose run --rm try 4` for Chapter 4. Each one prints a short
summary. The first time, some also simulate the data they need from an
earlier chapter, which adds a few minutes.

| Command | What it does | Time |
|---|---|---|
| `try 1` | The engine's bot plays level 1, and you see every event it reports | Seconds |
| `try 2` | Runs the engine's tests, and measures how hard level 2 is | 1 to 2 min |
| `try 3` | Breaks a rule, and the golden replays catch it | 1 min |
| `try 4` | Simulates 5,000 installs, and trains a churn model | 2 to 3 min |
| `try 5` | Checks the events against their contracts | 1 min |
| `try 6` | Simulates people with several devices, and compares retention | 3 to 4 min |
| `try 7` | Replays simulated players through the game server | 2 min |
| `try 8` | Builds the lake, then builds it again from messy events | 1 min |
| `try 9` | Computes the core metrics, and draws the dashboard | Seconds |
| `try 10` | Traces lineage, checks quality, and handles deletion requests | 1 to 2 min |
| `try 11` | Measures the lake at scale, and runs the pipeline as dbt models | 1 to 2 min |
| `try 12` | Finds a crash in the first-time funnel, and studies a playtest | 6 min |
| `try 13` | Corrects a survey for the players who didn't answer | 1 min |
| `try 14` | Models churn and retention, and picks who gets an offer | 7 min |
| `try 15` | Segments the players, and catches bad actors four ways | 3 min |
| `try 16` | Generates features from the contracts, and finds a leak | 3 min |
| `try 17` | Runs experiments, and grades each against the truth | 9 min |
| `try 18` | Measures each level's difficulty three ways | 5 min |
| `try 19` | Fits the simulator to a hidden population | 5 min |
| `try 20` | Finds the sweet spot, and tunes levels 1 to 10 to a target | 5 min |
| `try 21` | Compares playtesting bots with a typical player | 5 min |
| `try 22` | Measures how human the bots' moves are | 10 to 15 min |
| `try 23` | Generates levels 51 to 53, and tests them on hidden players | 10 min |
| `try 24` | Changes the game's economy, and measures revenue and retention | 10 to 15 min |
| `try 25` | Targets an offer three ways, and grades each against the truth | 5 to 8 min |
| `try 26` | Compares recommenders in the decoration store | 2 to 3 min |
| `try 27` | Predicts LTV for a year of simulated installs | 4 to 5 min |
| `try 28` | Values campaigns from postbacks, geo tests, and yield curves | 4 to 5 min |
| `try 29` | Measures what a weekend sale and a discount club added | 2 min |
| `try 30` | Scores four detectors on a quarter with four incidents | 1 min |
| `try 31` | Traces two events from contract to metrics | 3 min |
| `try epilogue` | Checks and tunes the 15 new levels again | 15 to 20 min |

Each chapter below starts with this quick run, then has the scripts behind it
and the larger run that the chapter's own numbers come from.

---

## Chapter 1: Data Science for Games

**Quick run.** `docker compose run --rm try 1`

- The bot wins level 1 with 4,630 points in 9 moves.
- The engine reports 326 `fell` and 193 `spawned` events, the two most
  common kinds.
- You'll see every event from move 1, the first move to make a power-up.

**Play the game.** Open it with the developer tools at
<https://bgweber.github.io/GameDataBook/play/?dev>, or run it on your machine
and open <http://localhost:8080/?dev>:

```bash
docker compose up --build
```

## Chapter 2: A Match-3 Game from Scratch

**Quick run.** `docker compose run --rm try 2`, with `--level 7` to look at
another level

- All of the engine's tests pass.
- The bot wins level 2 in 47.3%, 76.0%, and 92.0% of 300 games, at skills
  0.1, 0.3, and 0.5.

**Change a level.** Edit a file in `engine/levels/`, then run
`docker compose up --build` again. To play a level on a fixed board, add
`?level=2&seed=7` to the URL. Put the level back before Chapter 4, because the
simulator won't run on a level that it has no win rates for.

**Break a rule.** Set `BOMB_RADIUS` to 1 in `engine/core/src/game.rs`, then
run the engine's tests:

```bash
docker compose run --rm cargo test
```

Two tests fail. They are the rule test for the 5 x 5 blast and the golden
replays, which first differ at move 20 of the first recorded game. Set it back
to 2 when you're done.

## Chapter 3: Determinism, Headless Play, and Replays

**Quick run.** `docker compose run --rm try 3`

- The golden replays pass on the engine.
- They fail on a copy with one rule broken, where the replay of level 1 stops
  matching at move 2.

**Check your own replay.** Download a replay from the game's side panel, and
save it in the repository's top folder. Save the chapter's Python snippet
beside it as `replay_check.py`, with your replay's file name in it, and run:

```bash
docker compose run --rm python replay_check.py
```

It prints nothing when both checks pass.

**Break the engine yourself.** Reverse the refill loop in
`engine/core/src/game.rs`, so `for r in (0..=low).rev()` becomes
`for r in 0..=low`, and run:

```bash
docker compose run --rm cargo test golden
```

The golden replays fail. Undo the change when you're done.

**Run the drift experiment** behind the chapter's figure:

```bash
docker compose run --rm python scripts/figures/ch03_drift.py
```

## Chapter 4: Simulating Players

**Quick run.** `docker compose run --rm try 4`, with `--installs 20000` for a
larger sample (about 15 minutes)

- 5,000 installs send 1,642,959 events, and the bot plays 3,147 attempts move
  by move.
- 3,484 installs have seven days of data, and 1,045 of them are in the test
  set.
- 81.7% look gone by day 7, but only 65.1% have truly quit.
- The simple model wins at this size:

  | Model | AUC, observed label | AUC, true quits |
  |---|:---:|:---:|
  | Logistic regression | 0.673 | 0.674 |
  | Boosted trees | 0.625 | 0.638 |
  | Oracle, which sees the hidden traits | | 0.700 |

- At 20,000 installs, the boosted trees close most of the gap, at 0.686 to
  0.692 against true quits. They pull ahead at the chapter's 100,000.

**Step by step.** These make the lake that Chapters 5, 7, 8, 9, and 11 read:

```bash
docker compose run --rm sim --installs 5000 --out lake
docker compose run --rm python code/ch04/churn.py lake
```

Expect 5,000 installs and attributions, 601,231 heartbeats, 324,396 level
starts and ends, 160,627 lives changes, 221,943 coin changes, 366 purchases,
and 3,147 replays, with a calibration `gap_points` of -0.63.

**More from the same lake.** Each takes seconds, except the last two, which
take two to three minutes:

```bash
docker compose run --rm python code/ch04/population.py lake
docker compose run --rm python code/ch04/grid_check.py lake
docker compose run --rm python code/ch04/one_player.py lake
docker compose run --rm python code/ch04/trace_player.py lake
docker compose run --rm python code/ch04/bot_speed.py lake
docker compose run --rm python code/ch04/sweep.py
```

**Replay a saved game.** Save the chapter's Python snippet as
`replay_lake.py`, and run `docker compose run --rm python replay_lake.py`. It
prints the game's result, its status, and `True`.

---

## Chapter 5: Telemetry Design

**Quick run.** `docker compose run --rm try 5`

- 110,366 events are checked, with no problems.
- Winning attempts make 29.6 power-ups on average, and losing ones make 17.5.
- 68.0% of wins set off a combo, against 33.9% of losses.
- One `level_end` event matches its replay, with a score of 11,530.

**Break the events** with `try 5 --break`. The validator finds 37 results that
aren't in the contract, 30 events with no `seq`, and 25 fields that aren't in
the contract, among 1,473 events.

**Step by step,** with the lake from Chapter 4:

```bash
docker compose run --rm python events/validate.py lake
docker compose run --rm python code/ch05/attempt_summary.py lake
docker compose run --rm python code/ch05/example_event.py lake
```

The example event is a different attempt from the one in the chapter, which
comes from the 100,000-install run.

## Chapter 6: Identity

**Quick run.** `docker compose run --rm try 6`

- 5,000 people make 6,458 install IDs, and 17.9% of them sign in.
- The identity map finds 5,376 players, with no false merges.
- Signed-in players bring in 52.2% of revenue.
- Counting by install ID makes long-term retention look much worse than it is:

  | Counted by | Day 1 | Day 7 | Day 30 |
  |---|:---:|:---:|:---:|
  | Install ID | 37.3% | 16.2% | 3.3% |
  | Identity map | 36.3% | 18.4% | 5.6% |
  | True person | 35.4% | 18.9% | 6.6% |

**Try more reinstalls** with `try 6 --identity-scale 2`, which doubles the
reinstall, browser, and storage-reset rates. There are 7,863 install IDs, and
day 30 retention is 1.5% by install ID, 5.1% by the map, and 6.8% by true
person.

**Step by step:**

```bash
docker compose run --rm sim --identity --installs 5000 --out lake_identity
docker compose run --rm python code/ch06/identity_metrics.py lake_identity
```

## Chapter 7: The Game Server

**Quick run.** `docker compose run --rm try 7`

- 1,000 players, with all of the payers among them, make 37,941 calls and send
  371,867 client events.
- The server drops 3,296 events that were sent twice, and refuses 1,899 after
  3 deletion requests.
- 366 purchases bring in $2,170.34 gross and $2,004.59 net, after 20 refunds
  and chargebacks by the last day and 5 more in the 60 days after.
- Coins and lives match the simulator's on all 938 graded installs. The 3
  deleted and 59 tangled installs aren't graded.
- 82 installs are in the level 12 test, with 52 in control and 30 in
  treatment.

**Add a runaway client** with `try 7 --flood`. It sends 18,003 events in five
minutes. The server accepts 50, turns away 17,950 over budget, raises one
alert, and rejects the 3 bad events with their reasons.

**Run the server** in one terminal, and stop it with Ctrl+C:

```bash
docker compose run --rm --service-ports server
```

Then ask it something from another. In PowerShell, use `curl.exe` and write
each inner quote as `\"`.

```bash
curl -s -X POST localhost:8081/v1/hello -d '{"install_id": "00000000-0000-4000-8000-000000000001", "platform": "web", "country": "US"}'
```

**Step by step,** with the lake from Chapter 4. The second command checks the
routes that the replay doesn't use:

```bash
docker compose run --rm python code/ch07/replay_clients.py lake --players 1000 --flood
docker compose run --rm python server/check.py
```

**Test it over HTTP,** with 54 checks. This starts a fresh server of its own:

```bash
docker compose run --rm python server/smoke_http.py
```

To test the Docker service, start it with its own lake in one terminal, then
point the test at it from another:

```bash
docker compose run --rm --service-ports server --lake lake_smoke
docker compose run --rm python server/smoke_http.py --url http://host.docker.internal:8081
```

On Windows, one script runs all of these tests and checks the results, in
about 10 minutes:

```powershell
powershell -ExecutionPolicy Bypass -File server\test_ch07.ps1
```

The server's settings are versioned files in `server/config/`. Its events go
to `lake_server/bronze/`, in the same layout as the simulator's, so the
scripts in Chapters 8 and 9 run on `lake_server` too.

## Chapter 8: The Lake

**Quick run.** `docker compose run --rm try 8`

- The gold tables find all 5,000 installs, 324,396 attempts, and $2,170.34 of
  revenue, which match the truth.
- In the messy copy, 2,511 sessions arrive late, by a median of 5.8 hours and
  a 99th percentile of 4.2 days.
- 12,418 events are sent twice, which would make attempts 1.0% too high if you
  counted them from bronze.
- Gold from the messy copy is identical to gold from the clean one.
- Waiting for late events fixes the DAU undercount:

  | Close the day | Share of sessions sent late: 4% | 20%, with `--offline 0.2` |
  |---|:---:|:---:|
  | At midnight | -0.8% (1.6% at worst) | -3.9% (6.1% at worst) |
  | One day later | -0.1% | -0.6% |
  | Three days later | 0.0% | -0.1% |

**Step by step,** with the lake from Chapter 4:

```bash
docker compose run --rm python code/ch08/pipeline.py lake
docker compose run --rm python code/ch08/mess.py lake lake_messy
docker compose run --rm python code/ch08/pipeline.py lake_messy
```

The clean lake has 63,583 sessions in silver. In the messy one, bronze has
607,140 heartbeats and silver has 601,231. The share of sessions played
offline, the delays, and the retry rate are constants at the top of
`code/ch08/mess.py`.

**Explore the layers.** Open a Python prompt with
`docker compose run --rm python`, and query them with DuckDB:

```python
import duckdb
con = duckdb.connect()
con.execute("SET TimeZone = 'UTC'")
con.sql("""
  SELECT level_id, attempts, win_rate
  FROM 'lake/gold/levels.parquet'
  ORDER BY win_rate LIMIT 5""")
con.sql("""
  SELECT result, count(*)
  FROM 'lake/silver/attempts/*/*.parquet'
  GROUP BY result""")
```

## Chapter 9: Core Metrics and the Dashboard

**Quick run.** `docker compose run --rm try 9`

- On day 30, DAU is 834, DAU/MAU is 0.17, net ARPDAU is $0.069, conversion is
  1.1%, and there are 11.0 level attempts per DAU.
- The user walk adds up, from 857, minus 359 lapsed, plus 148 new, plus 188
  reactivated, to 834.
- Revenue is $2,170.34, which matches the truth.
- Retention is close on both platforms:

  | Platform | Day 1 | Day 7 | Day 30 |
  |---|:---:|:---:|:---:|
  | Android | 34.5% | 19.2% | 6.1% |
  | iOS | 36.4% | 19.1% | 7.1% |

- Session days is the best golden metric candidate, with an AUC of 0.727. Then
  come sessions (0.711), minutes (0.697), level attempts (0.695), levels
  cleared (0.687), and revenue (0.506).

Open the dashboard at `out/try/ch09/dashboard.html`. Add `--as-of 2026-01-20`
to see it earlier in the game's first month.

**Step by step,** after Chapter 8's pipeline:

```bash
docker compose run --rm python code/ch09/metrics.py lake
docker compose run --rm python code/ch09/dashboard.py lake
```

The definitions are the `METRICS` dictionary at the top of
`code/ch09/metrics.py`. Change one, and run both scripts again.

## Chapter 10: Governance

**Quick run.** `docker compose run --rm try 10`

- The pipeline's SQL describes 15 jobs and 25 tables, and 23 of the tables
  have player IDs.
- 19 of 20 checks pass. The other finds 2,508 gameplay events sent after a
  player withdrew consent.
- 35 payers, worth $427.44 of $2,170.34, never sent a client install event.
  All of them declined analytics.
- 50 deletion requests resolve to 61 installs, and 18,618 bronze rows are
  deleted.
- After the rebuild, a scan still finds 43 rows in the replay store. The final
  scan is clean, and all 20 checks pass.
- Against the truth, the requests found 61 of 65 installs. Three requests left
  4 installs behind.

**Use an old level list** with `try 10 --stale-levels 40`. The dictionary
check also fails, on 713 levels and 46.0% of attempts.

**Step by step,** with the identity lake from Chapter 6:

```bash
docker compose run --rm python code/ch10/build.py lake_identity
docker compose run --rm python code/ch10/lineage.py lake_identity
docker compose run --rm python code/ch10/deletion.py lake_identity --queue
docker compose run --rm python code/ch10/quality.py lake_identity
docker compose run --rm python code/ch10/quality.py lake_identity --stale-levels 40
```

Then carry the deletion requests through every layer, into a new lake, and
check it:

```bash
docker compose run --rm python code/ch10/deletion.py lake_identity
docker compose run --rm python code/ch10/quality.py lake_identity_deleted
```

The requests are in `lake_identity/requests/`. Delete that folder to draw new
ones. The cleaned lake logs each request with counts and no player IDs, in
`requests/deletion_log.parquet`.

## Chapter 11: The Same Pipeline at Scale

**Quick run.** `docker compose run --rm try 11`

- One player's active day is 55.3 events, which is 30.5 KB as JSON and 4.9 KB
  as Parquet. The busiest minute is 2.67 times the day's average.
- At 10 million DAU, that's 553,296,626 events a day, 17,098 a second at peak,
  and 17.87 TB of Parquet a year.
- Over 61 days, rebuilding everything reads 8.5 times as much bronze as a
  3-day window. On the last day, it reads 41 times as much.
- The dbt project has 14 models and 76 tests. Every test passes, and the
  tables match the scripts' row for row.
- One day's arrivals reach back up to 7 event dates, and 11 days at most.
  Running the last day again changes 0 of 14 tables.
- After a field is renamed, the win rate is 34.3% if you ignore the schema
  version, and 66.6% if you read it. The true rate is 66.6%.
- 1 of 14 contract tests on `level_end` fails, on 13,926 rows.

If you ran `try 8 --offline 0.2` last, this exercise reads that lake, and
arrivals reach back 9 dates and 14 days instead. Run `try 8` again first to get
the numbers above.

**Change the window** with `try 11 --replay-days 5 --window-days 1`, which
adds five days and reads back one day for each.

**Break a contract.** Delete `storm` from the results in
`events/contracts/level_end.yaml`. Every run then reports that the
`accepted_values` test failed, and skips the 14 models after it.

**Step by step,** with the lakes from Chapters 4 and 8:

```bash
docker compose run --rm python code/ch11/scale.py lake
docker compose run --rm python code/ch11/dbt_run.py lake_messy --replay-days 3
docker compose run --rm python code/ch11/schema_change.py lake_messy
```

`dbt_run.py` writes the models in `code/ch11/dbt/models/` from Chapter 8 and
9's SQL and the event contracts, so don't edit them by hand. To run dbt on
them yourself:

```bash
docker compose run --rm --entrypoint dbt python build --project-dir code/ch11/dbt --profiles-dir code/ch11/dbt --vars "{lake: lake_messy}"
```

---

## Chapter 12: Funnels and the First-Time User Experience

From here on, most scripts simulate their own players in memory, so they
don't need a lake.

**Quick run.** `docker compose run --rm try 12`, on 20,000 installs and 100
playtesters

- 96.4% of players win level 1, 77.3% win level 3, 46.9% win level 10, and
  19.1% play on day 7.
- Of the players who start level 3, 94.6% to 96.4% win it on every build and
  phone except one. On build 1.1.0 and phone C, 55.5% do, and 69.7% of level 3
  starts have no end.
- The crash reached 1,321 players. 46.6% of them won level 3, against 79.7%
  without the crash. Its effect on revenue is noise at this size.
- In the playtest, 93.0% had combined two power-ups by attempt 3, but only
  3.0% had learned to plan it.
- Players made 0.858 combos an attempt before learning and 1.564 after. A
  player's own rate finds the learners with an AUC of 0.821.

**Full run,** with 100,000 installs and 400 playtesters (11 minutes):

```bash
docker compose run --rm python code/ch12/ftue.py
```

- The funnel is 96.5%, 89.3%, 84.1%, 78.2%, 62.9%, 47.9%, 36.3%, and 19.6%.
- On build 1.1.0 and phone C, 55.3% of the players who start level 3 win it,
  against about 95% elsewhere, and 69.8% of starts have no end.
- The crash reached 6,462 players. 46.7% won level 3 against 80.4% without it,
  and they spent $996 against $1,549.
- 27.7% of players learn to combine power-ups, which adds 5.1 levels for them
  (74.8 against 69.7).
- In the playtest, combos went from 0.854 an attempt to 1.592, with an AUC of
  0.846.

## Chapter 13: Mixed Methods

**Quick run.** `docker compose run --rm try 13`, on 20,000 installs

- 3,931 players see the day 7 survey, and 627 answer it (16.0%). The rate goes
  from 1.8% of players who played one day of their first week to 28.8% of
  those who played all seven.
- Weighting fixes the difficulty question, but not enjoyment:

  | | Truth | Survey | Weighted | Doubly robust |
  |---|:---:|:---:|:---:|:---:|
  | Enjoyment, out of 5 | 3.39 | 3.59 | 3.62 | 3.62 |
  | Said "too hard" | 38.3% | 29.8% | 37.3% | 36.1% |

- Players who said "too hard" won 63.0% of attempts in week one, and 18.2%
  quit from frustration within 14 days.
- On levels 1 to 4, 89% to 97% of the players who quit left for reasons
  outside the game. On level 49, 68.2% were frustrated.

**Full run,** with 100,000 installs (a minute and a half):

```bash
docker compose run --rm python code/ch13/research.py
```

## Chapter 14: Retention and Churn

**Quick run.** `docker compose run --rm try 14`, on 20,000 installs

- A churn label is right for 68.7%, 90.4%, 97.2%, and 99.3% of the players it
  marks, after 3, 7, 14, and 28 idle days.
- The churn model's AUC is 0.718 against the label, but 0.568 against who
  truly quits by day 21.
- The driver model gets the direction right for easier levels, but not for
  harder ones. It predicts -0.10 days played for easier levels, where the truth
  is -0.07, and +0.05 for harder levels, where the truth is -0.07.
- Two weeks of start boosters cost 0.64 days a player in the pilot. They add
  0.80 for players who would quit from frustration, and take away 1.83 for
  those who would quit from boredom.
- Every targeting rule loses days at this size, because the pilot is too small.
  The uplift rule loses the least of the rules that use a model (-0.14).

At 100,000 installs, the uplift rule gains 0.26 days a player. With free
refills as the offer, it gains 0.19 even at 20,000.

**Full run,** with 100,000 installs (13 minutes and about 4.5 GB of memory):

```bash
docker compose run --rm python code/ch14/retention.py
```

To try another offer, change `OFFER` at the top of the script.
`start_powerups` is the chapter's start booster, `refills` gives free refills
a day, and `ease` makes the game easier.

## Chapter 15: Segmentation and Anomaly Detection

**Quick run.** `docker compose run --rm try 15`, on 20,000 installs with 40 of
each kind of bad actor

- There are four segments, with about 42% regulars, 33% quick leavers who were
  winning, 21% quick leavers who were stuck, and 5% spenders with 98% of
  revenue.
- The segments explain 19% of the variance in skill, and 1% in patience.
- The checks that know the game beat the general one, and flag no fair players:

  | Check | What it catches |
  |---|---|
  | Autoencoder, worst 1% | All 40 bots, 39 of 40 double grants, and 4 of 40 tampered clients |
  | Coin ledger | 39 double grants |
  | Speed check | All 40 bots |
  | Replaying wins on the engine | All 299 tampered wins |

**Full run,** with 100,000 installs (3 to 4 minutes):

```bash
docker compose run --rm python code/ch15/players.py
```

The bad actors are in `sim/gemsim/cheats.py`.

## Chapter 16: Player Features at Portfolio Scale

**Quick run.** `docker compose run --rm try 16`. The first run simulates
`lake_ch16`, and later ones take under a minute.

- Six events give 58 features before the daily reward ships, and 64 after.
- The churn model's AUC is 0.757 without the six new features, and 0.820 with
  them. Seven features built by hand reach 0.743.
- The leak has an AUC of 0.983 offline, and 0.819 live.
- 4,233 first-purchase scores are published to the game server.

**Step by step.** The chapter's numbers come from this run, where the game
ships a daily reward on day 20:

```bash
docker compose run --rm sim --installs 20000 --sample 0 --daily-reward-day 20 --out lake_ch16
docker compose run --rm python code/ch16/features.py
```

## Chapter 17: Experiments

**Quick run.** `docker compose run --rm try 17`, on 20,000 installs

- Three more moves change attempts on level 12 by -0.08, against a true effect
  of -0.09.
- 26.4% of A/A tests look significant on at least one day if you check daily.
- The staged rollout's true effect is 10.8%. Comparing groups says 17.9%, and
  difference in differences says 6.5%.
- CUPED finds the start booster's true effect on revenue, -$0.097.

**Full run,** with 100,000 installs (16 minutes, then 4):

```bash
docker compose run --rm python code/ch17/experiments.py
docker compose run --rm python code/ch17/planning.py
```

- Attempts on level 12 fall 7%, with no detectable effect on the golden
  metric.
- 30% of A/A tests look significant at some daily check.
- The rollout's true effect is 11%. Comparing groups says 28%, and difference
  in differences says 20%.

`planning.py` works out sample sizes, and how often each interval contains the
truth.

---

## Chapter 18: Measuring Difficulty

**Quick run.** `docker compose run --rm try 18`, on 20,000 installs

- A typical new player has a skill of 0.207.
- Raw win rates make levels look easier than they are for a new player, by 7.2
  points on levels 1 to 10 and 17.5 on levels 31 to 50.
- The rank correlation with the truth is 0.921 for raw win rates, 0.940 for
  the Rasch model, and 0.948 for the Rasch model with practice.
- Level 12 is the 6th easiest.
- On 171 levels rated from their starting boards, the evaluation function
  reaches 0.83 once it counts power-ups. Islands take 1.49 times the moves it
  predicts.

**Full run** (about 10 minutes, and it uses every core):

```bash
docker compose run --rm python code/ch18/difficulty.py
docker compose run --rm python code/ch18/evaluation.py
docker compose run --rm python code/ch18/hand_eval.py
```

- `difficulty.py` simulates 100,000 installs. The rank correlations are 0.924
  raw, 0.942 Rasch, and 0.948 Rasch with practice.
- `evaluation.py` plays 285 levels 100 times each with no move limit, and fits
  the evaluation function step by step. The levels are the 50 shipped ones, 200
  variants, and 35 islands. The rank correlations with moves needed are 0.01,
  0.82, 0.82, 0.85, and 0.85, and islands need 1.42 times the predicted moves.
- `hand_eval.py` scores the same levels with weights set by hand. Its rank
  correlation is 0.61, and islands need 1.7 times the moves of other levels
  with the same score.

## Chapter 19: Calibrating the Simulator

**Quick run.** `docker compose run --rm try 19`

- The typical gap between the simulator and the hidden population falls from
  12.0 standard errors to 1.1.
- The fit finds an average skill of 0.192, against a real 0.190. Boredom
  tolerance is harder to find, at 7.1 against 8.0.
- The model predicts that 3.7% of a new creative's installs will pay, and 1.4%
  do.
- The start booster's effect on days played is -0.18 in the default simulator,
  +0.03 in the calibrated one, and -0.02 in reality.

**Full run,** with 100,000 installs (9 minutes, and it uses every core):

```bash
docker compose run --rm python code/ch19/calibrate.py
```

- The gap falls from 23.8 standard errors to 0.9.
- Five of the six settings are recovered. Boredom tolerance fits at 10.3,
  against a real 8.0.
- The new creative's installs are predicted to pay at 3.8%, and 1.7% do.
- The booster's effect is -0.24 by default, +0.07 calibrated, and 0.00 in
  reality.

The hidden population is `REAL`, in `sim/gemsim/populations.py`.

## Chapter 20: Tuning Difficulty

**Quick run.** `docker compose run --rm try 20`, with `--target 0.7` to tune to
a 70% win rate instead of 80%. It runs `try 19` first if you haven't.

- Week 5 retention peaks at 27.6%, for players who won 70% to 79% of their
  attempts in the first week.
- In the experiment, week 5 retention goes from 4.5% with 6 fewer moves to
  12.4% with 3 more, while revenue falls from $1.31 a player with the fewest
  moves to $0.10 with the most.
- Tuning adds +6, +5, +5, +6, +6, +3, +4, +4, -1, and +6 moves to levels 1 to
  10.
- Days played rise 0.08 in the prediction, 0.10 with the real boredom
  tolerance, and 0.12 in reality.
- Three more moves after three losses in a row touches 6.6% of attempts, and
  adds 0.16 days.

**Full run,** with 100,000 installs (13 minutes, after Chapter 19's full run):

```bash
docker compose run --rm python code/ch20/tuning.py
```

- Week 5 retention is 12% for players who won under half of their attempts in
  the first week, 26% in the 70s, and 11% in the 90s.
- The experiment trades revenue for retention, up to a point. Revenue falls
  from $1.21 a player with the fewest moves to $0.14 with the most.

  | Moves | 6 fewer | 3 fewer | As shipped | 3 more | 6 more |
  |---|:---:|:---:|:---:|:---:|:---:|
  | Week 5 retention | 4.3% | 8.5% | 11.5% | 12.0% | 10.8% |

- Days played rise 0.17 in the prediction, 0.14 with the real boredom
  tolerance, and 0.13 in reality.
- The rule for stuck players adds 0.20 days, and costs $0.058 a player.

## Chapter 21: Playtesting with Bots

**Quick run.** `docker compose run --rm try 21`, with 4 games a level and no
search bot. Rank correlations are noisy at this size.

**Full run,** with 20 games a level (over an hour, most of it the search bot).
If it's interrupted, run it again to pick up where it stopped:

```bash
docker compose run --rm python code/ch21/bots.py
```

Levels won within the move limit:

| Bot | Shipped levels, quick | Shipped levels, full | Islands, quick | Islands, full |
|---|:---:|:---:|:---:|:---:|
| Random | 24.5% | 18.6% | 0% | 0.9% |
| Greedy | 100% | 99.8% | 46% | 49.0% |
| Greedy, with combos and the planner | | | 62.5% | 57.2% |
| Search | | 100% | | 56.5% |
| Typical player | 53% | 54.8% | 7.5% | 8.1% |
| Typical player, with the planner | 62% | 64.5% | 13.8% | 14.5% |

In the full run, greedy wins 54.4% of islands with combos alone, and 52.2%
with the planner alone. The bots' rank agreement with the typical player on
shipped levels is 0.64 for random, 0.58 for greedy, 0.36 for search, and 0.62
for the typical player with the planner. The sample island is built on level
50, where the typical player wins 5% and wins 40% with the planner.

## Chapter 22: Bots That Play Like People

**Quick run.** `docker compose run --rm try 22`. It uses the 27 playtest games
that the author recorded, in `playtest/ch22/`. With no replays there, it plays
stand-ins.

How often each bot's choice matches the person's, over 515 positions:

| Bot | Its first choice | Its top three |
|---|:---:|:---:|
| Random | 7.0% | 20.6% |
| Greedy | 30.1% | 63.3% |
| Greedy, with the planner | 29.4% | |
| Typical player | 11.6% | |
| Search | 15.0% | 42.5% |
| Imitation model | 30.7% | 57.7% |

On the islands, the person makes 0.9 setup moves a game, greedy makes 0.7, and
greedy with the planner makes 0.9.

**Full run,** with five bot seeds a game (8 minutes):

```bash
docker compose run --rm python code/ch22/humanlike.py
```

- Greedy with combos matches 29.3%, and greedy with both combos and the planner
  matches 27.4%.
- Setup moves a game on the islands are 0.94 for the person, 0.54 for greedy,
  0.99 with the planner, and 1.71 for the typical player with the planner.
- On the sample island, the person makes 1.25 setup moves a game in the first
  four games, and 0.50 in the last four.
- At 319 of the 515 positions, the person's move wasn't one of greedy's best.

**Use your own games.** Play levels 51 to 54, download the replays, and put
them in `playtest/ch22/` in place of the ones there. `playtest_levels.py`, in
`code/ch22/`, makes those four levels.

## Chapter 23: Generating Levels

**Quick run.** `docker compose run --rm try 23`, with `--levels 51-55` to make
more. Run `try 18` first if you haven't, because it uses that chapter's function
for rating a level. It runs `try 19` for you.

- The design loop makes 560 candidates. Of these, 344 pass the rules, 42 reach
  the simulator, and all 3 levels pass the quality check.
- The loop misses the target by 5.1 points on average, and the Generate level
  button by 47.9. Your exact numbers depend on the calibration that `try 19`
  made.

  | Level | Target | Design loop | Button |
  |:---:|:---:|:---:|:---:|
  | 51 | 69.2% | 74.0% | 25.0% |
  | 52 | 69.3% | 76.1% | 26.0% |
  | 53 | 69.4% | 65.7% | 13.2% |

**Full run,** for levels 51 to 70 on 100,000 hidden players (28 minutes, after
the full runs for Chapters 18 and 19):

```bash
docker compose run --rm python code/ch23/design_loop.py
docker compose run --rm python code/ch23/llm_levels.py
```

- Of 8,160 candidates, 5,642 pass the rules, 204 reach the simulator, and 29
  pass the quality check. 17 of the 20 levels ship a passing candidate, and
  59, 66, and 67 don't.
- The loop misses by 3.5 points on average, and the button by 44.2.
- 19,857 players reach level 51. With the loop's levels, they play 7.6 more
  days, against a predicted 8.0, and spend $0.81 less, against $0.78.
- `llm_levels.py` checks eight levels that a language model wrote once, saved
  in `code/ch23/llm/replies/`. It takes 2 minutes. All 8 load, 7 follow the
  rules, and none passes the quality check. The six regular ones are too easy,
  at 98% to 100% against a target of about 71%, and the super-hard one is too
  hard, at 4% against 51%.

The search is saved in `out/ch23/design_loop_stages.pkl`, so running it again
is quicker.

## Chapter 24: Economy Design

**Quick run.** `docker compose run --rm try 24`, on 20,000 installs

**Full run,** with 100,000 installs (24 minutes). If it's interrupted, run it
again to pick up where it stopped:

```bash
docker compose run --rm python code/ch24/economy.py
```

Revenue per player over 30 days, and the share still playing in week 5:

| Economy | Revenue, quick | Week 5, quick | Revenue, full | Week 5, full |
|---|:---:|:---:|:---:|:---:|
| As built | $0.53 | 11.4% | $0.487 | 11.3% |
| One currency, refills at 250 coins | $2.02 | 9.7% | $1.95 | 9.4% |
| One currency, refills at 500 | $2.33 | 9.0% | $2.25 | 8.7% |
| One currency, refills at 1,000 | $2.71 | 7.4% | $2.69 | 7.1% |
| Two currencies, refills at 250 | $0.45 | About 11.3% | $0.42 | About 11.3% |
| Two currencies, refills at 500 | $0.53 | About 11.3% | $0.48 | About 11.3% |
| Two currencies, refills at 1,000 | $0.57 | About 11.3% | $0.54 | About 11.3% |
| Out-of-moves offer | $1.07 | | $1.07 | |

- **Lives on the server's clock** leave revenue the same, at $0.53 in the quick
  run and $0.482 in the full one.
- **Coin balances** build up. In the quick run, the median for week 4 players
  is 680, 1,880, 3,280, and 6,320 coins on days 1, 7, 14, and 28.
- **Grinding** for 10, 25, or 50 coins earns $0.47, $0.49, and $0.48 in the
  quick run, with week 5 at 9.1%, 10.3%, and 10.8%. In the full run, revenue
  stays within the noise, and week 5 falls 2.4, 1.4, and 0.8 points.
- **The out-of-moves offer** is taken 49.6% of the time in the quick run, and
  wins the level 46.2% of the time. At the two other settings, it earns $1.53
  and $0.83, or $1.48 and $0.80 in the full run, where 12.4% of players pay.
- **With 6 fewer moves,** revenue is $1.23 without the offer and $2.72 with it.
  In the full run, it's $1.19 and $2.52.
- **The rewarded ad** gets 0.40 views a player and takes $0.20 from purchases.
  In the full run, it's 0.41 views and $0.163.

Prices and offers are constants at the top of the script.

---

## Chapter 25: Propensity and Uplift

**Quick run.** `docker compose run --rm try 25`, on 100,000 installs

- The model built in house predicts first purchases better than the vendor's,
  with an AUC of 0.840 against 0.824.
- There are only 2,349 payers, so the tests can't tell much. Quarter one
  estimates -$0.41 a payer (standard error $0.41) against a truth of -$0.04.
  Quarter two estimates +$0.36 (standard error $0.60) against +$0.03.
- In quarter three, no targeting rule clearly beats doing nothing, and the
  uplift model does worst, at -$0.44 a targeted payer (standard error $0.38).
  Refit on ten random halves of the data, it ranges from -$0.37 to +$0.15.

**Full run,** with 600,000 installs (about 25 minutes):

```bash
docker compose run --rm python code/ch25/propensity.py --installs 600000
```

It takes about 14 minutes if you first run the same command in two terminals,
with `--part 0` in one and `--part 1` in the other, and then run it as above
to join them.

- The first-purchase AUC is 0.858 in house, against 0.839 for the vendor.
- 14,355 players pay, and 80% of them lapse.
- Quarter one estimates -$0.45 (standard error $0.27) against a truth of
  -$0.03. Quarter two estimates +$0.31 (standard error $0.30) against -$0.04.
- With six times the players, the models that learn from a random sample come
  out ahead:

  | Rule in quarter three | Gain per targeted payer |
  |---|:---:|
  | Everyone | +$0.01 |
  | Purchase model | -$0.02 |
  | Two stages | -$0.01 |
  | Uplift model | +$0.19 |
  | Response model | +$0.31 |

- Refit on ten random halves, the uplift model averages $0.00, from -$0.24 to
  +$0.20, and the response model averages +$0.25.

## Chapter 26: Recommendations and Personalized Offers

**Quick run.** `docker compose run --rm try 26`, on 20,000 installs

**Full run,** with 200,000 installs (15 minutes):

```bash
docker compose run --rm python code/ch26/recs.py
```

- In the full run, players make 17,155 purchases in the eight logged weeks,
  and the top 1% of decorations get 82% of them. In the quick run, it's 1,874
  purchases and 85.4%.
- The offline test and the live one disagree. The two-tower model looks worst
  offline, and still beats the top sellers and collaborative filtering live:

  | Recommender | Offline top 4, quick | Offline top 4, full | Live revenue a visitor, quick | Live revenue a visitor, full |
  |---|:---:|:---:|:---:|:---:|
  | Top sellers | 46.9% | 53% | +$0.114 | +$0.083 |
  | Collaborative filtering | 49.8% | 54% | +$0.166 | +$0.159 |
  | Two-tower | 22.2% | 47% | +$0.174 | +$0.221 |
  | Two-tower, ranked | | | +$0.195 | +$0.229 |

- Its picks fit players' hidden tastes best. In the full run, the fit of the
  top 4 is 0.26 for the two-tower model, 0.22 for collaborative filtering, and
  0.17 for top sellers, where random picks get 0.13 and the best possible get
  0.53.
- The ranking model's AUC is 0.76, against 0.65 for the two-tower score alone.

## Chapter 27: Predicting LTV

**Quick run.** `docker compose run --rm try 27`, on 20,000 installs played for
a year

- True LTV at day 365 is 1.30 times what it is at day 30.
- At day 30, the single-stage model is 30% too low, and the two-stage model is
  16% too low.
- At day 365, the two-stage model is 24% too low with a plateau curve for each
  campaign, and 1% too low with the power curve. The power curve only looks
  good because its errors cancel out at this size.
- 8 of 12 calls on whether a campaign is profitable are right.

**Full run,** with 200,000 installs (about 15 minutes to simulate, then
seconds):

```bash
docker compose run --rm python code/ch27/simdata.py
docker compose run --rm python code/ch27/ltv.py
```

The simulation takes about 8 minutes if you first run it in two terminals,
with `--part 0` in one and `--part 1` in the other, and then run it as above
to join them.

- True LTV is $0.328 by day 30 and $0.421 by day 365, a ratio of 1.29. 10.8%
  of installs ever spend.
- At day 30, the single-stage model is 9.5% too low, and the two-stage model
  is 2.7% too low. The AUC for who spends is 0.968.
- At day 365, the shape of the curve matters more than the model:

  | Model | Error at day 365 |
  |---|:---:|
  | BG/NBD | +200% |
  | Single stage | -10% |
  | Two stage, power curve | +36% |
  | Two stage, one plateau curve | -4% |
  | Two stage, a plateau curve for each campaign | -4% |

- Fit on more days, the curves' estimates of the day 7 to day 365 ratio
  settle at different speeds:

  | Curve | 30 days | 60 days | 90 days | 150 days |
  |---|:---:|:---:|:---:|:---:|
  | Power | 2.25 | 1.96 | 1.80 | 1.67 |
  | Log | 1.67 | 1.64 | 1.60 | 1.55 |
  | Plateau | 1.22 | 1.26 | 1.27 | 1.28 |

- 11 of 12 campaign calls are right with a plateau curve for each campaign, 10
  with one plateau curve, and 8 with the power curve. The miss is
  `net_b_android`, predicted at 0.90 against a true 1.08.
- The model predicts the lowest nine tenths of players 48% too low.
- The median error falls from 32% with 100 installs to 4% with 10,000.

## Chapter 28: User Acquisition and Attribution

**Quick run.** `docker compose run --rm try 28`, on 20,000 installs

This is too few players for good campaign decisions, which is a lesson in
itself.

- Of 2,654 iOS installs, 30% opt in to tracking, and only 28% of the players
  who ever spend do so in the 2-day window.
- 53% of postbacks have no value, and 47% have a coarse one.
- Predicted LTV gets the most campaigns right, with 5 of 6 calls. Two-day
  revenue gets 3 of 6.
- The geo tests' intervals are wide. For `net_e`, attribution says 0.85, the
  truth is 0.47, and the long test says 0.79 (0.12 to 1.41).
- None of the 6 networks gets a usable yield curve.

**Full run,** after Chapter 27's full run (seconds):

```bash
docker compose run --rm python code/ch28/ua.py
```

- Calibrating with the players who opt in roughly halves the error in a
  campaign's value:

  | How a campaign is valued | Mean error |
  |---|:---:|
  | Players who opted in, only | 14.0% |
  | Two-day revenue, in $1 steps | 21.2% |
  | Two-day revenue, exponential scale | 21.4% |
  | Two-day revenue, exponential scale, calibrated | 9.8% |
  | Predicted LTV, exponential scale | 19.3% |
  | Predicted LTV, exponential scale, calibrated | 8.9% |

- 99.8% of postbacks have a fine value. A studio with a tenth of the installs
  gets 51% with no value and 49% with a coarse one.
- In the long geo test, every interval covers the truth. The short one misses
  `net_e`, at 0.234 against 0.55. Attribution gives `net_e` a ROAS of 1.167,
  and its incremental ROAS is 0.642.
- 3 of the 6 networks get a usable yield curve, and the fitted curves find
  most of the best possible profit:

  | Weekly plan | Spend | Profit |
  |---|:---:|:---:|
  | Today's spend | $2,752 | -$709 |
  | Fitted curves | $319 | $246 |
  | Fitted curves, on attributed ROAS | $713 | $153 |
  | True best | $369 | $285 |

---

## Chapter 29: Measuring Live Ops

**Quick run.** `docker compose run --rm try 29`, on 20,000 installs

**Full run,** with 200,000 installs (9 minutes):

```bash
docker compose run --rm python code/ch29/liveops.py
```

- **The weekend sale** adds much less than the dashboard says, because some
  players wait for it:

  | Sale every weekend | Quick | Full |
  |---|:---:|:---:|
  | What the dashboard credits | $1,009 | $11,088 |
  | What it really added | $377 (+5.4%) | $5,106 (+6.7%) |
  | What it would add if nobody waited | $1,152 | $10,638 |

- In the full run, sale days gain $8,450 and other days lose $3,344. A sale on
  one weekend in four adds $1,875.
- **The discount club** helps, but no simple comparison shows by how much:

  | Change in members' revenue | Quick, 341 members | Full, 3,292 members |
  |---|:---:|:---:|
  | Truth | +14% | +11% |
  | Members against non-members | +6% | +77% |
  | Before and after joining | -89% | -78% |
  | Against an LTV baseline | -27% | +13% |

- In the full run, the club loses 20% if the discount doesn't make members buy
  more often.
- **Daylight saving time** hides 4.5% of a day's revenue on March 8. Level
  attempts look 5.5% lower on the Pacific day, and 1.2% lower on the UTC day.

## Chapter 30: Red Alerts

**Quick run.** `docker compose run --rm try 30`, on 30,000 installs

**Full run,** with 150,000 installs (2 minutes):

```bash
docker compose run --rm python code/ch30/redalerts.py
```

Both play the same quarter twice, once quiet and once with four incidents. The
hours are from the start of an incident to the end of the first page's last
hour. The quick run has a fifth of the players, so its detectors are slower
and raise more false alarms.

The full run:

| Detector | Crash | Outage | Misconfigured sale | Tracking bug | False alarms |
|---|:---:|:---:|:---:|:---:|:---:|
| Daily alarms on totals | 120 h | Missed | 1 h | 24 h | 12 |
| Hourly bands on totals | Missed | 2 h | Missed | Missed | 0 |
| Hourly bands by platform | Missed | 2 h | Missed | Missed | 0 |
| Calendar bands, with checks | 48 h | 2 h | 1 h | 24 h | 1 |

The quick run:

| Detector | Crash | Outage | Misconfigured sale | Tracking bug | False alarms |
|---|:---:|:---:|:---:|:---:|:---:|
| Daily alarms on totals | 191 h | 8 h | 192 h | 23 h | 12 |
| Hourly bands on totals | Missed | 1 h | Missed | Missed | 0 |
| Hourly bands by platform | Missed | 1 h | 104 h | Missed | 17 |
| Calendar bands, with checks | 47 h | 1 h | 4 h | 23 h | 0 |

What the incidents cost in the full run:

- **The crash** hits 6,865 installs. 23% of them reach level 4 on day one,
  against 59% without it.
- **The outage** loses 1,405 iOS sessions, and DAU falls 3%.
- **The misconfigured sale** grants 28.4 million coins instead of 3.2 million,
  and revenue falls 3.4% over two weeks.
- **The tracking bug** hides 37% of Android revenue from the lake, which is 21%
  of the total.
- **The LTV model** that retrains on the broken data predicts 30% too low at
  worst. It stays low until day 75, or day 64 with the broken days quarantined.
  In the quick run it's 43% too low at worst, and quarantine doesn't help (day
  79 against day 70), because each day's LTV is too noisy.

## Chapter 31: Building a Great Data Team

**Quick run.** `docker compose run --rm try 31`. The first run simulates
`lake_ch31`.

| | `level_end` | `daily_reward_claimed` |
|---|---|---|
| Rows in bronze and silver | 324,396 | 19,528 |
| Gold tables that use it | `daily`, `levels`, `installs`, and `player_days` | None |
| Metrics that use it | All 10 | None |
| Where it stops | End to end | After silver |

**Trace your own events** by naming them after `--events`, such as
`try 31 --events purchase`.

**Step by step:**

```bash
docker compose run --rm sim --installs 5000 --out lake_ch31 --daily-reward-day 20
docker compose run --rm python code/ch08/pipeline.py lake_ch31
docker compose run --rm python code/ch31/trace.py lake_ch31
```

## Epilogue: Fifteen New Levels

**Quick run.** `docker compose run --rm try epilogue`. It checks and tunes the
levels again, and leaves the shipped ones as they are.

- All 15 levels pass.
- The playtesting bot wins 38% to 42% of games on the Medium levels, 55 to 64,
  and 17% to 22% on the Hard ones, 65 to 69.

**Ship your own.** The language model's drafts are in
`code/epilogue/llm/drafts/`, with the briefs and the reason for each of the 38
revisions beside them. Change a draft, then run this to write the levels that
pass to `engine/levels/epilogue/`:

```bash
docker compose run --rm python code/epilogue/levels.py
```

The playtesting bot is Chapter 21's planner at a skill of 0.7, which wins 88.5%
of the author's 27 playtest games. He won 88.9%.

---

## Larger runs

Chapters 4 to 11 use a lake of 5,000 installs above, so that everything runs in
minutes. The chapters' own numbers come from larger lakes. To make them, change
`--installs`, then run the same scripts:

| Chapters | Command | Time | Disk |
|---|---|---|---|
| 4, 5 | `docker compose run --rm sim --installs 100000 --out lake` | 30 to 60 min | 2.8 GB |
| 6 | `docker compose run --rm sim --identity --installs 30000 --out lake_identity` | 10 to 20 min | 0.8 GB |
| 8 | Chapter 8's three commands | A few minutes | 5 GB more |
| 9 | Chapter 9's two commands | Under a minute | Small |
| 10 | Chapter 10's commands | A few minutes | 2.5 GB more |
| 11 | Chapter 11's three commands | 12 min | 3.5 GB more |

**With 100,000 installs,** expect:

- **Chapter 4:** 11,685,594 heartbeats, 6,303,977 level starts and ends, 7,359
  purchases, 63,235 replays, and a calibration `gap_points` of 0.75. 70,317
  installs have seven days of data, and the churn model's AUC is 0.682 for
  logistic regression and 0.692 for boosted trees.
- **Chapter 5:** 63,235 attempts, with 29.5 power-ups in a win and 17.2 in a
  loss.
- **Chapter 11:** 54.0 events, 29.8 KB of JSON, and 4.7 KB of Parquet per
  active player-day, and a busiest minute 1.63 times the average. Over 61 days,
  full rebuilds read 95 GB of bronze, against 11.1 GB with a 3-day window. All
  14 models and 76 tests pass, and arrivals reach back up to 12 event dates.
  After the rename, the win rate is 32.6% ignoring the version and 65.1%
  reading it, with 258,268 rows outside the contract.

**With 30,000 people,** expect:

- **Chapter 6:** 38,991 install IDs, and day 30 retention of 2.8% by install
  ID, 5.1% by the map, and 6.0% by true person.
- **Chapter 10:** 19 of 20 checks pass, with 18,297 gameplay events sent after
  a withdrawal. 149 payers have no client install event ($1,095.95 of
  $11,705.36). 300 deletion requests resolve to 372 installs, miss 35 of 407,
  and leave 194 replay rows after the rebuild. With a 40-level list, 1,201
  levels and 44.1% of attempts fail the check.

The simulator runs on one core, so the time grows with the number of installs.
Sizes in between work too. The results keep their shape, and the noise shrinks
as the runs grow.

## Redrawing the figures

After a chapter's full run, its figure script redraws the charts in `assets/`.
For Chapter 12:

```bash
docker compose run --rm python scripts/figures/ch12_figures.py
```

Most chapters have a script named the same way in `scripts/figures/`, and the
epilogue's is `epilogue_figures.py`. Chapter 13 also has
`ch13_research_figures.py`. Two scripts take screenshots of a browser, so they
need Python, Chrome, and the `playwright` package on your machine. They are
`ch09_figures.py`, for the dashboard, and `ch23_generated_board.py`, which also
needs the web client's packages (`npm ci` in `web/`).

## The simulator's version

Every Gem Garden number in the book comes from version 1.0 of the simulator,
which is locked. To see whether yours matches:

```bash
docker compose run --rm python -m sim.gemsim.lock
```

The lock in `sim/LOCK.json` covers the simulator and its win-rate tables, the
engine, every level, the chapters' code, the event contracts, and the Python
packages. Changing any of them is fine, and several exercises ask you to. Your
results won't match the book's afterward, and `try` will remind you.

If you maintain a fork and want to keep a change, give it a version of its own
with `docker compose run --rm python -m sim.gemsim.lock --bump 1.1`.

## Changing the levels or the rules

The simulator plays most attempts from a table of win rates that the engine's
bot measured, so it needs new tables after you change a level or a rule.
First, rebuild the tools image:

```bash
docker compose build try
```

Then measure the win rates, and record that they match. The first command plays
about 45,000 games, so it takes a while. The redirect runs inside the
container, so it works in PowerShell too.

```bash
docker compose run --rm --entrypoint sh cargo -c "cargo run --release --example skill_rates levels 100 0,0.1,0.2,0.3,0.4,0.5,0.6,0.8,1 > ../sim/data/skill_rates.csv"
docker compose run --rm sim --stamp
```

Three chapters use tables of their own. Measure the ones you need, then run
`sim --stamp` again:

| Chapter | Table in `sim/data/` | How to measure it | Time |
|---|---|---|---|
| 14, 17 | `skill_rates_boost.csv` | The command above, with `hose,rainbow` after the list of skills, and the new file name | 8 min |
| 17 | `level12_plus3.csv` | `docker compose run --rm python code/ch17/level12_moves.py` | 5 min |
| 20 | `skill_rates_moves.csv` | The command above, with `- 0 <moves>` after the list of skills, once for each of -6, -3, 3, and 6. Join the results, with a `delta` column for the moves. | 9 min each |
