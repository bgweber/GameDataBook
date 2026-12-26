# Walkthrough: Every Example's Commands

Every example in the book runs with Docker, from the top folder of the
repository, and the commands are the same in a Linux or macOS shell and in
Windows PowerShell. You need Docker Desktop (or Docker with Compose v2, the
`docker compose` command); nothing else to install, no Python, and no Rust.
If you get `unknown flag: --build` or `'compose' is not a docker command`,
your Docker is too old: update Docker Desktop.

Two kinds of service run the examples, both defined in
[`docker-compose.yml`](docker-compose.yml):

- **The game,** which `docker compose up --build` starts and keeps running,
  at <http://localhost:8080>.
- **The tools,** one image with Python and Rust that runs one command and
  stops: `try` runs a chapter's Try it exercise, `sim` runs the player
  simulator, `python` runs any script in the
  repository (or opens a Python prompt), and `cargo` runs the engine's Rust
  tests and examples. The repository is mounted inside, so what they write
  lands in your folder. The first tools command builds the image, which
  takes a few minutes; later ones start in seconds.

The tools image pins the versions in [`tools/requirements.txt`](tools/requirements.txt)
(Python 3.11, numpy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1, and the rest),
which are the versions the book's numbers come from. The expected results
below are what those versions produce.

To start over, delete the `lake`, `lake_messy`, `lake_identity`,
`lake_identity_deleted`, and `out` folders. To
rebuild the tools image after changing the engine or the requirements, run `docker compose build try` (the same image serves every tools service). The `try` command checks the image against `engine/` and says when it needs this.

## The simulator's version

Every Gem Garden number in the book comes from one locked version of the
simulator, 1.0, recorded in `sim/LOCK.json`: hashes of the simulator's
code, its win-rate tables, the engine, the shipped levels, every other level in `engine/levels/` (the playtest islands and the epilogue's levels included), the chapters' code and the event contracts (`code/` and `events/`), and the pinned Python packages. `docker compose run --rm python -m sim.gemsim.lock` says
whether yours matches, and `try` prints a note when it doesn't. Changing
the simulator is fine, and several exercises ask you to; your results then
won't match the book's. A change meant to stay gets a new version
(`python -m sim.gemsim.lock --bump 1.1`) and the book's numbers are
regenerated from it. The build checks the lock on every push.

## Each chapter in one command

Each chapter's Try it box has one command, which shows the chapter's idea
at a high level and prints a short summary. The sections after this one
have the detailed version: the scripts behind each command, one by one.
The `try` service writes its full outputs to `out/try/` (and any figures
to `out/try/assets/`), so the reference results in `out/` and the book's
figures stay as they are.

```
docker compose run --rm try 1     # the engine's bot plays level 1; every event it reports
docker compose run --rm try 2     # the engine's tests, and how hard level 2 plays
docker compose run --rm try 3     # break a rule and watch the golden replays catch it
docker compose run --rm try 4     # simulate 5,000 installs and train the churn model
docker compose run --rm try 5     # check the events against the contracts
docker compose run --rm try 6     # simulate with identity on and compare retention
docker compose run --rm try 7     # replay simulated players through the game server
docker compose run --rm try 8     # build the lake's silver and gold, then again on messy events
docker compose run --rm try 9     # the core metrics, the user walk, and the dashboard
docker compose run --rm try 10    # lineage, checks between layers, and deletion requests
docker compose run --rm try 11    # what the lake weighs at scale, and the pipeline as dbt models
docker compose run --rm try 12    # the first-time funnel, a crash in one build, and a week-long playtest
docker compose run --rm try 13    # a survey's nonresponse bias, corrected
docker compose run --rm try 14    # churn labels, a churn model, retention drivers, and who to target
docker compose run --rm try 15    # segments for the studio, and bad actors found four ways
docker compose run --rm try 16    # features from the contracts, a new feature's events, and the leak
docker compose run --rm try 17    # experiments graded against the truth: level 12, peeking, a staged rollout, revenue
docker compose run --rm try 18    # each level's difficulty three ways (Rasch, raw, and an evaluation function), about five minutes
docker compose run --rm try 19    # fit the simulator to a hidden population, then the payer, creative, and booster tests, about five minutes
docker compose run --rm try 20    # the sweet spot from telemetry and from an experiment, levels 1 to 10 tuned to a target, and a rule for stuck players, about five minutes
docker compose run --rm try 21    # the bot ladder on the shipped levels and the islands: win rates and rank agreement with the typical player, about five minutes
docker compose run --rm try 22    # how human do the bots play: move matching and setup moves against the playtest replays (Ben's 27 replays, or stand-in replays if `playtest/ch22/` is empty), 10 to 15 minutes
docker compose run --rm try 23    # make levels 51 to 53 with the design loop and with the Generate level button, and play both with hidden players, about ten minutes
docker compose run --rm try 24    # Gem Garden's economy on 20,000 hidden installs: coin balances, grinding, one currency or two, the out-of-moves offer, and a rewarded ad, 10 to 15 minutes
docker compose run --rm try 25    # buy or build a purchase model, and three quarters of offers graded against the truth, about eight minutes
docker compose run --rm try 26    # the decoration store: logged weeks, an offline test, and four live weeks for each recommender
docker compose run --rm try 27    # the LTV walkthrough on 20,000 simulated installs, four or five minutes
docker compose run --rm try 28    # postbacks, geo holdout tests, and yield curves on the same installs, a few minutes
docker compose run --rm try 29    # a weekend sale and a discount club, graded against the truth, about two minutes
docker compose run --rm try 30    # a quarter with four incidents, four detectors, and the LTV model on a broken lake, about a minute
docker compose run --rm try 31    # trace two events from contract to metrics, about four minutes
docker compose run --rm try epilogue  # check and tune the 15 new levels again from their drafts, 15 to 20 minutes
```

Options: `try 2 --level 7` looks at another level, `try 4 --installs 20000`
runs a larger sample (about 15 minutes; AUC against true quits of 0.692
for logistic regression and 0.686 for boosted trees, which close most of
the gap but don't pull ahead until the chapter's 100,000 installs), `try 5 --break` breaks a few events for the
validator to find, and `try 6 --identity-scale 2` doubles the reinstall,
browser, and storage-reset rates. `try 7 --flood` adds a runaway client
to the server's day. `try 8 --offline 0.2` sends a fifth of
sessions late instead of 4%, and `try 9 --as-of 2026-01-20` shows the
dashboard earlier in the game's first month. `try 10 --stale-levels 40`
also checks the lake against a level dictionary from an older build.
`try 11 --replay-days 5 --window-days 1` adds five incremental days, each
reading one day back. `try 20 --target 0.7` tunes levels 1 to 10 to a 70%
win rate instead of 80%.

What to expect, and how long each takes on a laptop:

- **`try 1`** (seconds): the bot wins level 1 with 4,630 points in 9 moves,
  then a count of every event type, led by 326 `fell` and 193 `spawned`,
  and the events of move 1, the first to make a power-up.
- **`try 2`** (about a minute; about two minutes the first time, while the engine's tests compile): all the engine's tests pass; level 2's layout with a key; and
  the bot's win rate over 300 games at skills 0.1, 0.3, and 0.5: 47.3%,
  76.0%, and 92.0%.
- **`try 3`** (under a minute): the golden replays pass on the engine, then
  fail on the broken copy, where the replay of level 1 stops matching at
  move 2.
- **`try 4`** (two to three minutes): 1,642,959 events and 3,147 attempts
  played move by move; 3,484 installs with seven days of data, 1,045 of
  them in the test set; 81.7% look gone by day 7 and 65.1% truly quit; AUC
  0.673 (0.674 against true quits) for logistic regression, 0.625 (0.638)
  for boosted trees, and 0.700 for the oracle; and one saved game replayed
  to the same final state and score.
- **`try 5`** (under a minute with the lake from `try 4`): no problems in
  110,366 events; 3,147 attempts, with wins making 29.6 power-ups and losses
  17.5, and 68.0% of wins setting off a combo against 33.9% of losses; and
  one `level_end` event whose replayed score is 11,530, as the event says,
  with `seq` 317. With `--break`, the validator finds 37 results not in the
  contract, 30 events without a `seq`, and 25 fields not in the contract,
  in 1,473 events.
- **`try 6`** (three to four minutes): 5,000 people made 6,458 install IDs
  and 17.9% signed in; the map finds 5,376 players with no false merges; D1,
  D7, and D30 are 37.3%, 16.2%, and 3.3% counted by install ID, 36.3%,
  18.4%, and 5.6% by the map, and 35.4%, 18.9%, and 6.6% by true person;
  signed-in players bring in 52.2% of revenue. With `--identity-scale 2`,
  7,863 install IDs, and D30 falls to 1.5% by install ID, against 5.1% by
  the map and 6.8% by true person.
- **`try 7`** (about two minutes on a laptop with the lake from `try 4`):
  1,000 players, all the payers among them, replayed through the server:
  37,941 calls and 371,867 client events, with 3,296 resent events dropped
  as duplicates and 1,899 refused after 3 deletion requests; $2,170.34 gross
  from 366 purchases, with 20 refunds and chargebacks by the last day and 5
  more in the 60 days after, leaving $2,004.59 net; the server's coins and
  lives agree with the simulator's on 938 of 938 graded installs (3 deleted
  and 59 tangled installs aren't graded); 82 installs exposed to the level
  12 test, 52 control and 30 treatment. With `--flood`, 18,003 events in
  five minutes from one client: 50 accepted, 17,950 over budget, one alert,
  and the three bad events rejected with their reasons.
- **`try 8`** (under a minute with the lake from `try 4`): gold finds all
  5,000 installs, 324,396 attempts, and $2,170.34 of revenue, matching the
  truth, with no install's levels cleared different; on the messy copy,
  2,511 sessions sent late (a median of 5.8 hours, a 99th percentile of 4.2
  days) and 12,418 repeated events, which would make attempts 1.0% too high
  if counted from bronze; 1.6% of client events land after their day, so
  closing each day at midnight undercounts DAU by 0.8% on average (1.6% at
  worst), waiting one day by 0.1%, and three days by 0.0%; and gold from the
  messy copy identical to the clean lake's. With `--offline 0.2`, 8.1% of
  client events land late, and the midnight close undercounts DAU by 3.9% on
  average (6.1% at worst), one day of waiting by 0.6%, and three days by
  0.1%.
- **`try 9`** (seconds with the lake from `try 8`): day 30 has DAU 834,
  DAU/MAU 0.17, ARPDAU $0.069 net, conversion 1.1%, and 11.0 level attempts
  per DAU; D1, D7, and D30 retention of 34.5%, 19.2%, and 6.1% on Android
  and 36.4%, 19.1%, and 7.1% on iOS; the user walk into Feb 3, 857 - 359
  lapsed + 148 new + 188 reactivated = 834; revenue $2,170.34, matching the
  truth; golden-metric AUCs led by session days (0.727), then sessions
  (0.711), minutes (0.697), level attempts (0.695), levels cleared (0.687),
  and revenue (0.506); and the dashboard in `out/try/ch09/dashboard.html`.
- **`try 10`** (about a minute and a half, or seconds with the identity lake
  from `try 6`): the SQL describes 15 jobs and 25 tables, 23 of them with
  player IDs; 19 of 20 checks pass, and the one that fails finds 2,508
  gameplay events sent after a consent withdrawal; 35 payers never sent a
  client install event ($427.44 of $2,170.34), all of them players who
  declined analytics; 50 deletion requests (6 named an account, 44 an
  install) resolve to 61 installs, 10 requests to more than one; 18,618
  bronze rows deleted; after the rebuild, the scan still finds 43 rows in
  the replay store, and the final scan is clean; the 2,508 events after the
  50 withdrawals removed; graded against the truth, 61 of 65 installs found,
  with 3 requests leaving 4 installs behind; and all 20 checks pass on the
  cleaned lake. With `--stale-levels 40`, the dictionary check also fails,
  on 713 levels and 46.0% of attempts.
- **`try 11`** (one to two minutes): one active player-day is 55.3 events,
  30.5 KB as JSON and 4.9 KB as Parquet, and the busiest minute is 2.67
  times the day's average; at 10 million DAU that's 553,296,626 events a
  day, 17,098 a second at peak, and 17.87 TB of Parquet a year; rebuilding
  everything reads 8.5 times the bronze of a 3-day window over 61 days (41
  times on the last day); the dbt project has 14 models and 76 tests, and a
  full build through March 7 plus incremental runs through March 10 pass
  every test; gold and silver match the scripts row for row; one day's
  arrivals reach back up to 9 event dates, 14 days at most; running the last
  day again changes 0 of 14 tables; dbt's lineage and Chapter 10's both have
  26 edges; and the simulated release keeps `hints_shown` when bronze is
  read by name and drops it with the first file's schema, the win rate after
  the rename is 34.3% ignoring the version and 66.6% reading by version
  (66.6% true), and 1 of 14 contract tests on `level_end` fails, on 14,077
  rows. With `storm` deleted from the contract, every run reports the
  `accepted_values` test on `level_end.result` failed and the 14 models
  downstream skipped.
- **`try 12`** (about six minutes): on 20,000 installs, 96.4% win level 1,
  77.3% win level 3, 46.9% win level 10, and 19.1% play on day 7; won level
  3 of those who started it is 94.6% to 96.4% in every build and phone
  except build 1.1.0 on phone C, at 55.5%, where 69.7% of level 3 starts
  have no end; the bug's 1,321 players won level 3 46.6% of the time against
  79.7% without it (their revenue, $341 against $257, is noise at this
  size); in the 100-player playtest, 93.0% had combined two power-ups by
  attempt 3 but 3.0% had learned to plan combos, combos per attempt were
  0.858 before learning and 1.564 after, and a player's own rate finds
  learners with AUC 0.821.
- **`try 13`** (under a minute): on 20,000 installs, 3,931 players are
  shown the day-7 survey and 627 answer (16.0%), from 1.8% of players who
  played one day of their first week to 28.8% of those who played all
  seven; enjoyment is 3.39 true, 3.59 in the survey, and 3.62 weighted and
  doubly robust; "too hard" is 38.3% true, 29.8% in the survey, 37.3%
  weighted, and 36.1% doubly robust; players who said too hard won 63.0%
  in week one and 18.2% quit from frustration within 14 days; and on
  levels 1 to 4, 89% to 97% of quitters left for no game reason, against
  68.2% frustrated on level 49.
- **`try 14`** (about seven minutes): on 20,000 installs, the churn label is
  right for 68.7%, 90.4%, 97.2%, and 99.3% of labeled players with 3, 7, 14,
  and 28 idle days (589 on a break at 3 days); the churn model's AUC is
  0.718 against the label and 0.568 against who truly quits by day 21; for
  easier levels the driver model predicts -0.10 days played and the truth is
  -0.07, for harder levels +0.05 and -0.07; two weeks of start boosters cost
  0.64 days a player in the pilot, +0.80 for players who would quit from
  frustration and -1.83 for boredom; and offered to 250 players by each
  rule, every rule loses days, the uplift rule least of the model-based ones
  (-0.14), because the pilot is too small. With 100,000 installs the uplift
  rule gains (+0.26). With free refills as the offer, the uplift rule gains
  +0.19 days a player even at 20,000.
- **`try 15`** (about three minutes): on 20,000 installs with 40 of each
  kind of bad actor, four segments (about 42% regulars, 33% quick leavers
  who were winning, 21% quick leavers who were stuck, and 5% spenders with
  98% of revenue) that explain 19% of the variance in skill and 1% in
  patience; the autoencoder's worst 1% catches all 40 bots, 39 of 40 double
  grants, and 4 of 40 tampered clients; the ledger catches 39 double grants,
  the speed check 40 bots, and replay 299 of 299 tampered wins, all with no
  fair players flagged.
- **`try 16`** (about three minutes the first time, which simulates
  `lake_ch16/`; under a minute after): 58 features from six events before
  the daily reward ships, 64 after; churn AUC 0.757 without the six new
  features and 0.820 with them; seven hand-built features reach 0.743; the
  leak's offline AUC 0.983 against 0.819 live; 4,233 first-purchase scores
  published to the game server.
- **`try 17`** (about nine minutes): 20,000 installs simulated twelve ways
  in memory; the level 12 experiment (three more moves) against its true
  effect, A/A tests with and without daily peeking, a staged rollout's three
  estimates against the truth, the start booster's revenue test with and
  without CUPED, the players a group needs to detect a 5% change in each
  metric, and how often t-test and bootstrap intervals contain the truth. At
  20,000 installs: level 12 attempts -0.08 against a true -0.09, 26.4% of
  A/A tests significant at some daily look, a rollout effect of 17.9% by
  comparing groups and 6.5% by difference in differences against a true
  10.8%, and CUPED landing on the true -$0.097. The reference run (100,000
  installs, about 16 minutes) finds attempts on level 12 down 7%, no
  detectable effect on the golden metric, 30% of A/A tests significant at
  some daily look, and a rollout effect of 28% by comparing groups and 20%
  by difference in differences against a true 11%.
- **`try 18`** (about five minutes): on 20,000 installs, 661,284 attempts
  and a typical new player at skill 0.207; raw win rates overstate a new
  player's chance by 7.2 points on levels 1 to 10 and 17.5 on 31 to 50; rank
  correlation with the truth 0.921 raw, 0.940 Rasch, 0.948 Rasch with
  practice; level 12 the 6th easiest; then 171 levels rated from their
  starting boards, the evaluation function reaching 0.83 with the
  power-up-only feature and islands taking 1.49x the moves it predicts after
  the last step.
- **`try 19`** (about five minutes): typical gap 12.0 standard errors with
  the default simulator and 1.1 after the fit; skill fit 0.192 against a
  real 0.190, boredom 7.1 against 8.0; the new creative predicted at 3.7%
  paying against 1.4% actual; the start booster's effect on days played
  -0.18 (default), +0.03 (calibrated), and -0.02 (real).
- **`try 20`** (about five minutes): week-5 retention by first-week win rate
  peaks at 27.6% in the 70s; the experiment's week 5 from 4.5% (6 fewer
  moves) to 12.4% (3 more) and revenue from $1.31 to $0.10; moves added to
  levels 1 to 10 of +6, +5, +5, +6, +6, +3, +4, +4, -1, and +6; days played
  +0.08 predicted, +0.10 with real boredom, +0.12 real; the rule touches
  6.6% of attempts and adds 0.16 days.
- **`try 21`** (about five minutes): every bot but search, 4 games a level
  on the 50 shipped levels and 40 islands. Shipped levels won at the limit:
  random about 25%, greedy and greedy + combos 100%, typical player 53%,
  with the planner 62%; islands: greedy 46%, greedy + combos + planner
  62.5%, typical 7.5%, with the planner 13.8%. Rank correlations this small
  a sample are noisy.
- **`try 22`** (10 to 15 minutes; Ben's 27 playtest replays in
  `playtest/ch22/`): 515 positions; the person's moves matched top 1 by
  random 7.0%, greedy 30.1% (top 3 63.3%), the typical player 11.6%, greedy
  + planner 30.6%, search 15.1%, and the imitation model 30.3% (top 3
  57.7%); setup moves a game on the islands, the person 0.9, greedy 0.5,
  greedy + planner 1.1 (one bot seed a game).
- **`try 23`** (about ten minutes, plus `try 19` first if it hasn't run):
  levels 51 to 53, a smaller search (20 settings, 4 generations, 20 games a
  skill), 20,000 hidden installs, played with Chapter 19's calibrated
  players. On the run behind this entry the loop generated 560 candidates,
  344 passed the rules, 42 reached the simulator, and all 3 levels passed
  the quality check. Hidden players' win rates (target, loop, button): level
  51 69.2%, 74.0%, 25.0%; level 52 69.3%, 76.1%, 26.0%; level 53 69.4%,
  65.7%, 13.2%. Average miss: loop 5.1 points, button 47.9. The exact
  numbers depend on the calibration `try 19` produced. `--levels 51-55`
  makes more.
- **`try 24`** (10 to 15 minutes; 20,000 hidden installs): revenue per
  player over 30 days $0.53 as built and with lives on the server's clock;
  median coins of week-4 players 680, 1,880, 3,280, and 6,320 on days 1, 7,
  14, and 28; grinding at 10, 25, and 50 coins, revenue $0.47, $0.49, and
  $0.48, week 5 9.1%, 10.3%, and 10.8% (11.3% without); two currencies at
  refills of 250, 500, and 1,000, $0.45, $0.53, and $0.57 (week 5 about
  11.3%), one currency $2.02, $2.33, and $2.71 (week 5 9.7%, 9.0%, and
  7.4%); the out-of-moves offer $1.07 (taken 49.6%, won 46.2%), $1.53 and
  $0.83 at the pack settings either side; Chapter 20's experiment at 6 fewer
  moves $1.23 without the offer and $2.72 with it; the rewarded ad 0.40
  views a player and purchases -$0.20.
- **`try 27`** (four or five minutes): 20,000 simulated
  installs played for a year, then the walkthrough. True day-365 to day-30
  ratio 1.30; day-30 bias -30% single stage, -16% two stage; at day 365
  the two-stage model is -24% with per-campaign plateau curves and -1%
  with the power curve (errors cancelling at this size); 8 of 12 campaign
  calls right.

## Chapter 1: Data Science for Games

Play in the browser, with the developer tools:
<https://bgweber.github.io/GameDataBook/play/?dev>. Or run it locally:

```
docker compose up --build
```

Then open <http://localhost:8080/?dev>.

## Chapter 2: A Match-3 Game from Scratch

Run the game locally, as above. After editing a level in `engine/levels/`,
rebuild and restart it with the same command. To play a level with a fixed
seed, add `?level=2&seed=7` to the URL.

The engine's tests, including the golden replays:

```
docker compose run --rm cargo test
```

Expected: all tests pass. With `BOMB_RADIUS` set to 1 in
`engine/core/src/game.rs`, two fail: the rule test for the 5 x 5 blast and
the golden replays, which first differ at move 20 of the first recorded
game. Set it back to 2 afterward.

## Chapter 3: Determinism, Headless Play, and Replays

Download a replay from the game's side panel and save it in the repository
folder. Save the chapter's Python snippet as `replay_check.py` there too,
with the replay's file name, and run it:

```
docker compose run --rm python replay_check.py
```

Expected: no output, because both checks pass. To break a rule on purpose,
reverse the refill loop in `engine/core/src/game.rs` (`for r in
(0..=low).rev()` becomes `for r in 0..=low`), then run:

```
docker compose run --rm cargo test golden
```

Expected: the golden replays fail. Revert the change afterward. The whole
drift experiment behind the chapter's figure:

```
docker compose run --rm python scripts/figures/ch03_drift.py
```

## Chapter 4: Simulating Players

Simulate 5,000 installs (about two to three minutes), then train the churn
model (under a minute):

```
docker compose run --rm sim --installs 5000 --out lake
docker compose run --rm python code/ch04/churn.py lake
```

Expected event counts (seed 4, so they match exactly): 5,000 installs and
attributions, 601,231 heartbeats, 324,396 level starts and ends, 160,627 lives changes, 221,943 coin changes, 366 purchases, and 3,147 replays, with a calibration `gap_points` of -0.63.

Expected from `churn.py` (also in `out/ch04/results.json`): 3,484 installs
with seven days of data; 81.7% gone by day 7 against 65.1% truly quit; an AUC of 0.673 for logistic regression and 0.625 for boosted trees. With this
few installs, the boosted trees overfit and fall behind; at 100,000 they
pull ahead (see Scaling up). The output also lists an oracle model, which
sees the hidden player traits instead of events. Here its AUC is 0.700 against true quits, ahead of the events models' 0.674 and 0.638, though with only 1,045 installs in the test set the gap is noisy. At 100,000 installs the oracle leads clearly, at 0.747.

The chapter's other scripts read the same lake, each in seconds except the
bot speed test and the sweet-spot sweep, which runs its own simulations
(two to three minutes each):

```
docker compose run --rm python code/ch04/population.py lake
docker compose run --rm python code/ch04/grid_check.py lake
docker compose run --rm python code/ch04/one_player.py lake
docker compose run --rm python code/ch04/trace_player.py lake
docker compose run --rm python code/ch04/bot_speed.py lake
docker compose run --rm python code/ch04/sweep.py
```

To replay one of the simulator's saved games on the engine, save the
chapter's Python snippet as `replay_lake.py` and run
`docker compose run --rm python replay_lake.py`. Expected: it prints the
game's result, its status, and `True`.

To re-measure the win-rate table after changing the rules or the levels
(about 45,000 games, longer than the other exercises; the redirect runs
inside the container, so the file is written correctly in PowerShell too),
then record that it matches:

```
docker compose run --rm --entrypoint sh cargo -c "cargo run --release --example skill_rates levels 100 0,0.1,0.2,0.3,0.4,0.5,0.6,0.8,1 > ../sim/data/skill_rates.csv"
docker compose run --rm sim --stamp
```

## Chapter 5: Telemetry Design

Check the events against the contracts (after the Chapter 4 run):

```
docker compose run --rm python events/validate.py lake
```

Expected: a count for each of the eight events, and `No problems found.`

Count power-ups and combos by replaying the played attempts, and rebuild
the chapter's example event (well under a minute together):

```
docker compose run --rm python code/ch05/attempt_summary.py lake
docker compose run --rm python code/ch05/example_event.py lake
```

Expected: 3,147 attempts replayed; wins make 29.6 power-ups on average and losses 17.5, and 68% of wins set off a combo against 34% of losses. The
example event is a different attempt from the chapter's, which comes from
the 100,000-install run.

## Chapter 6: Identity

Run the simulator with its identity layer on, for 5,000 people (about two
to three minutes), then measure it (seconds):

```
docker compose run --rm sim --identity --installs 5000 --out lake_identity
docker compose run --rm python code/ch06/identity_metrics.py lake_identity
```

Expected: 5,000 people with 6,458 install IDs; day-30 retention of 3.3% counted by install, 5.6% by resolved player, and 6.6% by true person; no false merges; 18% of people signed in, with 52% of revenue. Results are in
`out/ch06/identity.json`.

Turn up the reinstall, browser, and storage-reset rates and measure again:

```
docker compose run --rm sim --identity --identity-scale 2 --installs 5000 --out lake_identity
docker compose run --rm python code/ch06/identity_metrics.py lake_identity
```

## Chapter 7: The Game Server

Start the server on its own (Ctrl+C stops it and writes its events), and
ask it something from another terminal:

```
docker compose run --rm --service-ports server
curl -s -X POST localhost:8081/v1/hello -d '{"install_id": "00000000-0000-4000-8000-000000000001", "platform": "web", "country": "US"}'
```

Replay the Chapter 4 lake's players through it, and check the routes the
replay doesn't use (hammers, receipts, linking, scores, deletion):

```
docker compose run --rm python code/ch07/replay_clients.py lake --players 1000 --flood
docker compose run --rm python server/check.py
```

Test the server end to end over HTTP (54 checks; it exits 1 if any fail).
On its own, the test starts a fresh server of its own; to test the Docker
service instead, start it with a lake of its own in one terminal and point
the test at it from another, then stop the server with Ctrl+C:

```
docker compose run --rm python server/smoke_http.py
docker compose run --rm --service-ports server --lake lake_smoke
docker compose run --rm python server/smoke_http.py --url http://host.docker.internal:8081
```

On Windows, `server\test_ch07.ps1` runs all of this, starting and ending
with `try 7 --flood`, and checks each result (about 10 minutes):

```
powershell -ExecutionPolicy Bypass -File server\test_ch07.ps1
```

The server is Python's standard library (`http.server` and SQLite) in
`server/gemserver/`; its settings are versioned files in `server/config/`.
Results are in `out/ch07/server.json`, and the server's events in
`lake_server/bronze/`, in the same layout as the simulator's, so
`code/ch08/pipeline.py lake_server` and `code/ch09/metrics.py lake_server`
run on it.

## Chapter 8: The Lake

Build silver and gold from the Chapter 4 lake's bronze, and check gold
against the truth (seconds):

```
docker compose run --rm python code/ch08/pipeline.py lake
```

Expected: every event's bronze and silver counts equal (the simulator
sends no duplicates); 63,583 sessions and 324,396 attempts in silver; no client events landing after their day; and 5,000 of 5,000 installs, 324,396 of 324,396 attempts, 0 installs with a different count of levels cleared, and $2,170.34 of $2,170.34 revenue. Results are in
`out/ch08/pipeline_lake.json`, and the tables in `lake/silver/` and
`lake/gold/`.

Copy bronze with offline sessions and retries added, and build that copy
(seconds each):

```
docker compose run --rm python code/ch08/mess.py lake lake_messy
docker compose run --rm python code/ch08/pipeline.py lake_messy
```

Expected: 2,511 of 63,860 client sessions sent late, a median of 5.8 hours; bronze has more rows than silver for the four client events (heartbeat 607,140 against 601,231); 1.58% of client events land after their day, and DAU closed at midnight is short by 0.75% on average and 1.57% at most. The offline share, delays, and retry rate are constants at
the top of `mess.py`.

To explore the layers by hand, open a Python prompt
(`docker compose run --rm python`) and query them with DuckDB:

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

After Chapter 8's pipeline has built `lake/gold/`, compute the metrics
from their definitions, then write the dashboard (seconds each):

```
docker compose run --rm python code/ch09/metrics.py lake
docker compose run --rm python code/ch09/dashboard.py lake
```

Expected: the numbers in the `try 9` summary above. `metrics.py` writes
`lake/gold/player_days.parquet` and, in `out/ch09/`, `daily.parquet`,
`retention.parquet`, `walk.parquet`, and `metrics.json` (headline numbers,
the checks, the golden-metric candidates, and the definitions).
`dashboard.py lake --as-of 2026-01-20` draws the dashboard for an earlier
day. The definitions are the `METRICS` dictionary at the top of
`code/ch09/metrics.py`; change one and rerun both scripts.

To reproduce the chapter's figures (the dashboard screenshot needs
Playwright and Chrome, outside the tools image):

```
python scripts/figures/ch09_figures.py
```

## Chapter 10: Governance: Lineage, Quality, and Privacy

Chapter 10 works on the identity lake from Chapter 6. Build its silver,
gold, and `player_days` tables, read the lineage from the pipeline's SQL,
queue the simulated deletion requests and consent withdrawals, and run
the checks (seconds each):

```
docker compose run --rm python code/ch10/build.py lake_identity
docker compose run --rm python code/ch10/lineage.py lake_identity
docker compose run --rm python code/ch10/deletion.py lake_identity --queue
docker compose run --rm python code/ch10/quality.py lake_identity
docker compose run --rm python code/ch10/quality.py lake_identity --stale-levels 40
```

Then carry the requests through every layer into `lake_identity_deleted/`
and check the result:

```
docker compose run --rm python code/ch10/deletion.py lake_identity
docker compose run --rm python code/ch10/quality.py lake_identity_deleted
```

Expected: the numbers in the `try 10` summary above. Results are in
`out/ch10/`: `lineage.json` and one OpenLineage run event per job in
`openlineage/`, `quality_<lake>.json`, and `deletion_lake_identity.json`.
The request queue is in `lake_identity/requests/`; delete that folder to
draw new requests. The cleaned lake keeps a log of each request with
counts and no player IDs, in `requests/deletion_log.parquet`.

To reproduce the chapter's figures:

```
python scripts/figures/ch10_figures.py
```

## Chapter 11: The Same Pipeline at Scale

Chapter 11 works on the 5,000-install lake from Chapter 4 and its messy
copy from Chapter 8. Measure what a player-day weighs and what a daily run
reads, then run the pipeline as dbt models:

```
docker compose run --rm python code/ch11/scale.py lake
docker compose run --rm python code/ch11/dbt_run.py lake_messy --replay-days 3
docker compose run --rm python code/ch11/schema_change.py lake_messy
```

`dbt_run.py` writes the dbt project's models into `code/ch11/dbt/models/`
from Chapter 8 and 9's SQL and the event contracts; don't edit them by
hand. Expected: the numbers in the `try 11` summary above. Results are in
`out/ch11/`: `scale_<lake>.json`, `dbt_<lake>.json`, `schema_<lake>.json`, and the DuckDB file
dbt built, in `dbt/`. To run dbt yourself on the generated project:

```
docker compose run --rm --entrypoint dbt python build --project-dir code/ch11/dbt --profiles-dir code/ch11/dbt --vars "{lake: lake_messy}"
```

To reproduce the chapter's figures:

```
python scripts/figures/ch11_figures.py
```

## Chapter 12: Funnels and the First-Time User Experience

Chapter 12 runs the simulator in memory: the released game (100,000
installs, with a crash on level 3 in build 1.1.0 on phone C, and players
learning to combine power-ups), the same players without the bug, the
same players with no one learning, and a playtest of 400 players with
every attempt played on the engine:

```
docker compose run --rm python code/ch12/ftue.py
python scripts/figures/ch12_figures.py
```

It takes about 11 minutes and writes `out/ch12/ftue.json` and the
playtest's attempts (`ftue_playtest.parquet`). Expected: the funnel at
96.5%, 89.3%, 84.1%, 78.2%, 62.9%, 47.9%, 36.3%, and 19.6%; won level 3
of started at 55.3% for build 1.1.0 on phone C and about 95% elsewhere,
with 69.8% of that group's level 3 starts unended; the bug's 6,462
players at 46.7% against 80.4% won level 3 and $996 against $1,549; 27.7%
learn to combine, adding 5.1 levels for them (74.8 against 69.7); in the
playtest, 0.854 combos per attempt before learning and 1.592 after, AUC
0.846. `try 12` runs the quick version (20,000 installs, 100 playtesters).

## Chapter 13: Mixed Methods

Chapter 13 runs the simulator in memory, like Chapter 14, because the
survey needs each player's hidden frustration and boredom:

```
docker compose run --rm python code/ch13/research.py --installs 20000 --out research_try.json
```

Expected: the numbers in the `try 13` summary above, in
`out/ch13/research_try.json`. The reference run, 100,000 installs, takes
about a minute and a half:

```
docker compose run --rm python code/ch13/research.py
python scripts/figures/ch13_research_figures.py
python scripts/figures/ch13_figures.py
```

The first figure script draws the survey figure from
`out/ch13/research.json`; the second draws the methods map, the
illustrative heatmap, and the segment profile (still stand-in data).

## Chapter 14: Retention and Churn

Chapter 14 runs the simulator in memory instead of reading a lake, because
it needs the same players played again with one thing changed:

```
docker compose run --rm python code/ch14/retention.py --installs 20000 --out retention_try.json
```

Expected: the numbers in the `try 14` summary above, in
`out/ch14/retention_try.json`. The reference run, 100,000 installs, takes
about 13 minutes and about 4.5 GB of memory:

```
docker compose run --rm python code/ch14/retention.py
python scripts/figures/ch14_figures.py
```

It writes `out/ch14/retention.json`, which every number in the chapter
comes from. To try another offer, change `OFFER` at the top of the script
(`start_powerups` is the chapter's start booster; `refills` gives free
refills of lives a day; `ease` adds to the player's effective skill). The
start booster's win rates come from the engine, from the `engine/` folder:

```
docker compose run --rm --entrypoint sh cargo -c "cargo run --release --example skill_rates levels 100 0,0.1,0.2,0.3,0.4,0.5,0.6,0.8,1 hose,rainbow > ../sim/data/skill_rates_boost.csv"
```

(about 8 minutes on two cores), then `docker compose run --rm sim --stamp`.


## Chapter 15: Segmentation and Anomaly Detection

Chapter 15 runs the simulator in memory, then rewrites 0.2% of players as
each of three kinds of bad actor (`sim/gemsim/cheats.py`: bots, double
grants, and tampered clients), with labels:

```
docker compose run --rm python code/ch15/players.py --installs 20000
```

The reference run, 100,000 installs, takes about three and a half minutes
in the cloud and writes `out/ch15/players.json`, which every number in the
chapter comes from:

```
docker compose run --rm python code/ch15/players.py
python scripts/figures/ch15_figures.py
```

The replay check plays reported wins on the engine through the `match3`
Python module, which must be built at the current rules version.

## Chapter 16: Player Features at Portfolio Scale

Chapter 16 needs a lake in which the game ships a daily reward partway
through. The script simulates it the first time (20,000 installs, the
reward on day 20), or you can make it yourself:

```
docker compose run --rm --workdir /book/sim python -m gemsim --installs 20000 --sample 0 --daily-reward-day 20 --out /book/lake_ch16
docker compose run --rm python code/ch16/features.py
python scripts/figures/ch16_figures.py
```

It writes `out/ch16/features.json` and the feature store's definitions,
`out/ch16/feature_store.parquet`. The daily reward is off by default, so
every other chapter's lake is unchanged; its contract is
`events/contracts/daily_reward_claimed.yaml` (`feature: simulated`).

## Chapter 17: Experiments

The experiments run on the simulator in memory, so no lake is needed:

```
docker compose run --rm python code/ch17/experiments.py
python scripts/figures/ch17_figures.py
```

It writes `out/ch17/experiments.json` (100,000 installs by default; add
`--installs 20000 --out experiments_try.json` for the quick version). `code/ch17/planning.py` adds sample sizes and interval coverage
(`out/ch17/planning.json`, about four minutes at 100,000 installs). The
level 12 treatment's win rates come from the engine's bot, measured once
by `code/ch17/level12_moves.py` (about five minutes on two cores) into
`sim/data/level12_plus3.csv`, stamped like the other rate tables. The
simulator options it uses, `level_change` and `client`, are off by
default, so every other chapter's runs are unchanged.

## Chapter 18: Measuring Difficulty

```
docker compose run --rm python code/ch18/difficulty.py
docker compose run --rm python code/ch18/evaluation.py
docker compose run --rm python code/ch18/hand_eval.py
python scripts/figures/ch18_figures.py
```

`difficulty.py` simulates the reference players in memory (100,000
installs, about two minutes) and writes `out/ch18/difficulty.json` and the
per-level table `out/ch18/levels.csv`. Expected: raw win rates rank the
levels with a correlation of 0.924 against a new player's true chance, the
Rasch model 0.942, and the Rasch model with practice 0.948.

`evaluation.py` builds 285 levels (the 50 levels, 200 variants, and 35
islands, after 5 islands the bot rarely finishes are dropped), plays each
100 times with no move limit at the median starting skill, and fits the
evaluation function step by step (about six minutes on two cores; it uses
every core). It writes `out/ch18/evaluation.json`,
`evaluation_levels.csv`, and `evaluation_moves.json`. Expected: rank
correlations with moves needed of 0.01, 0.82, 0.82, 0.85, and 0.85 by
step, with islands needing 1.42 times the predicted moves after the last
step.

`hand_eval.py` then scores the same levels with fixed, hand-set weights
(nothing fit to moves) and adds the score to `evaluation_levels.csv`.
Expected: a rank correlation of 0.61 with moves needed, and islands needing
1.7 times the moves of other levels with the same score.

## Chapter 19: Calibrating the Simulator

```
docker compose run --rm python code/ch19/calibrate.py
python scripts/figures/ch19_figures.py
```

`calibrate.py` draws a hidden "real" population of 100,000 installs with
six trait settings changed (`REAL` in `sim/gemsim/populations.py`; `make_players` in
`sim/gemsim/players.py` now takes `traits=` and `campaigns=`, and its
defaults draw exactly as before), fits the six settings to twelve telemetry
statistics with 72 design runs of 5,000 players and a quadratic emulator,
checks the fit with runs of 100,000, and runs three tests: a first-day
payer model's calibration curves, a new campaign with a mismatched
creative, and Chapter 17's start booster predicted by each simulator
(about nine minutes on two cores; it uses every core). Expected: a typical
gap of 23.8 standard errors for the default simulator and 0.9 after the
fit; five of six settings recovered, with boredom tolerance fit at 10.3
against a real 8.0; the new creative's installs predicted to pay at 3.8%
against an actual 1.7%; and the booster's effect on days played at -0.24
(default), +0.07 (calibrated), and 0.00 (real).

## Chapter 20: Tuning Difficulty

```
docker compose run --rm python code/ch19/calibrate.py   # if out/ch19/calibrate.json is missing
docker compose run --rm python code/ch20/tuning.py
python scripts/figures/ch20_figures.py
python scripts/chapter_text/build.py 20
```

`tuning.py` plays Chapter 19's hidden "real" population (100,000 installs,
seed 20, 70 days) as the live game and reads the calibrated settings from
`out/ch19/calibrate.json`. Difficulty changes are move limits, at win rates
the skill bot measured in `sim/data/skill_rates_moves.csv` (6 and 3 fewer
moves, 3 and 6 more; stamped; remeasure with
`cargo run --release --example skill_rates levels 100 0,0.1,0.2,0.3,0.4,0.5,0.6,0.8,1 - 0 <offset>`
from `engine/`, about 9 minutes each on two cores, and add a `delta`
column). The simulator takes them through its `difficulty` option, off by
default. The script computes week-5 retention by first-week win rate,
runs a five-group experiment on every level's limit, tunes levels 1 to 10
to an 80% win rate with the calibrated simulator (measuring the tuned
limits with the bot, 100 games a skill), predicts the effect with the
calibrated settings and again with boredom tolerance at its real value,
measures it on the real players, and tries 3 more moves after 3 losses in
a row. About 13 minutes on one core. Expected: retention 12% for first-week
win rates under 50%, 26% in the 70s, 11% in the 90s; the experiment's
week-5 retention 4.3%, 8.5%, 11.5%, 12.0%, and 10.8% from 6 fewer to 6
more moves, with revenue from $1.21 to $0.14; moves added to levels 1 to
10 of +6, +5, +5, +6, +6, +3, +4, +4, -1, and +6; days played +0.17
predicted, +0.14 with real boredom, +0.13 real; the rule +0.20 days and
-$0.058 revenue a player.

## Chapter 21: Playtesting with Bots

```
docker compose run --rm python code/ch21/bots.py
python scripts/figures/ch21_figures.py
python scripts/chapter_text/build.py 21
```

`bots.py` rebuilds Chapter 18's 40 islands with its generator and seed and
plays eight bots on them and the 50 shipped levels with no move limit, 20
games a level (5 for the Monte Carlo search bot, whose games stop at 5
times the limit), on seeds 21,000,000 + 1,000 x level + game. The bots
call the engine's `bot_play` (skill, `combo`, and the new `setup`, the
power-up planner) and `bot_search` (3 rollouts of 3 moves). A checkpoint
beside the output lets an interrupted run resume. It writes win rates at
the limit, moves needed, the planner's setup moves, rank correlations with
the typical player (skill 0.2) by moves needed within each kind of level,
and a sample island game for the figures. Over an hour on two cores,
mostly the search bot. Expected: shipped levels won at the limit 18.6%
(random), 99.8% (greedy), 100% (search), 54.8% (typical), 64.5% (typical
+ planner); islands 0.9%, 49.0%, 54.4% (combos), 52.2% (planner), 57.2%
(both), 56.5% (search), 8.1%, and 14.5%; rank agreement on shipped levels
0.64 (random), 0.58 (greedy), 0.36 (search), 0.62 (typical + planner);
the sample island is built on level 50 (typical 5%, with the planner 40%).
`try 21` leaves out search and plays 4 games a level (`--no-search
--sample-tries 40`).

## Chapter 22: Bots That Play Like People

```
docker compose run --rm python code/ch22/playtest_levels.py
docker compose run --rm python code/ch22/humanlike.py
python scripts/figures/ch22_figures.py
python scripts/chapter_text/build.py 22
```

`playtest_levels.py` writes the four playtest islands (levels 51 to 54)
from Chapter 21's island generator; the game lists them after level 50,
online and locally. `humanlike.py` reads the playtest's replays from `playtest/ch22/` (the
web game's "download replay" files, in the order saved), or with none
there, or with `--standin`, plays stand-in replays with a stand-in player
on the same 27 games. At every position it asks the engine for every legal
move and each bot's choice (`Game.move_options`), scores move matching,
counts setup moves with one detector for the person and the bots (5 bot
seeds a game), and fits a conditional logit with leave-one-game-out
validation. About seven and a half minutes in the cloud. Expected on
Ben's 27 replays (Dec 22): 515 positions; top 1 random 7.0%, greedy
30.1%, typical 11.6%, combos 29.1%, planner 30.6%, both 28.3%, search
15.1%, imitation 30.3%; setup moves a game on the islands, the person
0.94, greedy 0.52, planner 1.13, typical + planner 2.09; sample island
1.25 in the first four games and 0.50 in the last four. At 319 of the 515
positions the person's move wasn't among greedy's best (greedy's best
fired or combined power-ups at 195). `ch22_figures.py` also draws
`humanlike-disagree`, four boards of one setup move, replaying the game
from `playtest/ch22/` with the shared `scripts/figures/boards.py`.

## Chapter 23: Generating Levels

```
docker compose run --rm python code/ch18/evaluation.py
docker compose run --rm python code/ch23/design_loop.py
docker compose run --rm python code/ch23/llm_levels.py
python scripts/figures/ch23_figures.py
python scripts/figures/ch23_generated_board.py
python scripts/chapter_text/build.py 23
```

`design_loop.py` needs Chapter 18's reference levels
(`out/ch18/evaluation_levels.csv`, falling back to the try run's) and
Chapter 19's fit (`out/ch19/calibrate.json`). It fits the target curve on
the calibrated players' win rates on levels 1 to 50, runs the design loop
for levels 51 to 70 (an evolutionary search over the generator's settings
scored by Chapter 18's evaluation function, the rules, the greedy bot,
and the calibrated prediction with a 3-point quality check), makes the
same levels with the Generate level button's method, measures both sets
at 100 games a skill, and plays each with 100,000 hidden players (seed
23, 70 days). The search and tables are saved to
`out/ch23/design_loop_stages.pkl`; a rerun with the same `--out` reuses
them. About 28 minutes on two cores. Expected: 8,160 candidates, 5,642
pass the rules, 204 reach the simulator, 29 pass the quality check; 17 of
20 levels ship a passing candidate (59, 66, and 67 don't); the hidden
players miss the target by 3.5 points on the loop's levels and 45.8 on
the button's; 19,857 players reach level 51 and play 7.9 more days after
it with the loop's levels (predicted 8.4), with $0.76 less revenue
(predicted $0.70). `llm_levels.py` grades the eight levels in `code/ch23/llm/replies/`,
written once by Claude from `code/ch23/llm/prompt.md` and
`requests.json` (Dec 22, 2026; illustrative, not regenerated by the
script), through the same checks, in about 2 minutes. Expected: all 8
load, 7 follow the rules (level 54 differs from shipped level 48 in 23%
of its cells), the bot finishes all 7, and none passes the quality
check: the six regular levels are predicted at 98% to 100% (94% or more
even at 20 moves) against a target of about 71%, and the super-hard one
at 4% (6% at 30 moves) against 51%. `ch23_figures.py` draws the funnel,
the win-rate chart, and three full-page grids of eight levels (the
button's 51 to 58, eight of the loop's, and the language model's).
`ch23_generated_board.py` draws Figure 23.1 with the
web client in headless Chrome; it needs `web/node_modules`, Chrome, and
the `playwright` Python package, so run it outside Docker.

## Chapter 24: Economy Design

```
docker compose run --rm python code/ch24/economy.py
python scripts/figures/ch24_figures.py
python scripts/chapter_text/build.py 24
```

`economy.py` plays Chapter 19's hidden players (100,000 installs over 30
days, seed 24, followed for 70 days) through the simulator's `economy`
option about 16 times, each on the same players, and reports a player's
first 30 days. It checks the server's life clock against the simulator's
session shortcut, follows coin balances, pays coins for replays (10, 25,
and 50), ties lives to coins at three refill prices, adds the
out-of-moves offer (5 moves for 300 coins, with two other pack settings),
reruns Chapter 20's move-limit experiment with and without it, and adds a
rewarded ad. It saves `out/ch24/economy.json.partial` after each run and
picks up from it when rerun. About 24 minutes on two cores. Expected:
revenue $0.487 as built and $0.482 on the server's clock (week 5 11.3%);
median coins 6,320 on day 28; grinding leaves revenue within the noise
and cuts week 5 by 2.4, 1.4, and 0.8 points; one currency earns $1.95,
$2.25, and $2.69 at refills of 250, 500, and 1,000 against $0.42, $0.48,
and $0.54, with week 5 of 9.4%, 8.7%, and 7.1% against about 11.3%; the
offer earns $1.07 (12.4% pay), $1.48 and $0.80 at the other settings; at
6 fewer moves $2.52 with the offer against $1.19 without; the ad 0.41
views and -$0.163 in purchases.

## Chapter 25: Propensity and Uplift

```
docker compose run --rm python code/ch25/propensity.py --installs 600000 --part 0 &
docker compose run --rm python code/ch25/propensity.py --installs 600000 --part 1
docker compose run --rm python code/ch25/propensity.py --installs 600000
python scripts/figures/ch25_figures.py
python scripts/chapter_text/build.py 25
```

`propensity.py` plays Chapter 19's hidden players (600,000 installs over 30
days, seed 25, followed for 70 days) in chunks of 50,000 through the
simulator's `economy` option with the `discount` setting (30% off coin
packs bought after running out of lives, for two weeks from day 14, with
a log-odds shift in the chance to buy). It backtests a vendor-style and an
in-house first-purchase model, then plays every payer twice from day 14,
with and without the offer, on the same random numbers (five pairs at the
main shift of 1.0, one at 0.5 and 1.5). The two `--part` runs simulate
half the chunks each, in parallel, and save them under
`out/ch25/cache_600000_25/`; the third run joins them and fits the models
(about 80 seconds, and reruns of the models reuse the cache). Payers are
split into three quarters by install day: quarter one targets the 30%
least likely to buy with a 20% holdout, quarter two offers to a random
half, and quarter three grades seven rules, with the uplift and response
models refit on ten random halves at three sizes. About 14 minutes on two
cores. Expected: first-purchase AUC 0.839 vendor and 0.858 in
house; 14,355 payers, 80% lapse; quarter one holdout -$0.45
(se 0.27) against a truth of -$0.03; quarter two random sample
+$0.31 (se 0.30) against -$0.04; quarter three per targeted
payer: everyone +$0.01, purchase model -$0.02, two stages
-$0.01, uplift model +$0.19, response model +$0.31; refits: uplift
model +$0.00 (-$0.24 to +$0.20), response model +$0.25. `try 25` runs 100,000 installs in about eight minutes, with much noisier results.

## Chapter 26: Recommendations and Personalized Offers

```
docker compose run --rm python code/ch26/recs.py
python scripts/figures/ch26_figures.py
python scripts/chapter_text/build.py 26
```

`recs.py` plays Chapter 19's hidden players (200,000 installs over eight
weeks, seed 26, to day 84) for their sessions only, cached in
`out/ch26/sessions_200000_26.parquet`, then runs the decoration store in
`sim/gemsim/ugc_store.py` on them: 6,360 player-made decorations
from 400 creators (3,000 on day 0, 40 a day), hidden tastes and
styles, four "For you" slots, and theme pages. Weeks 1 to 8 log under a
top-sellers list. It trains user-based collaborative filtering, a two-tower
model (PyTorch, `code/ch26/two_tower.py`, days 0 to 41), and a ranking
model (boosted trees, days 42 to 55), tests retrieval offline at days 42
and 49, and runs weeks 9 to 12 once per recommender and once with no slots.
About 15 minutes on two cores (collaborative filtering's weekly refits are
the slow part). Expected: 17,155 logged purchases, top 1% of
decorations 82% of them; offline top 4: top sellers
53%, collaborative filtering 54%, two-tower
47%; taste fit of top 4: 0.17, 0.22, 0.26 (random
0.13, best 0.53); ranking AUC 0.76 against
0.65 for the cosine; live revenue added a visitor: top
sellers +$0.083, collaborative filtering
+$0.159, two-tower +$0.221,
ranked +$0.229. `try 26` runs 20,000 installs in two or three minutes; at that size the two-tower model's offline recall falls below the top sellers' (22% against 47% top 4) and the live gaps between recommenders narrow ($0.114 to $0.195 a visitor).

## Chapter 27: Predicting LTV

```
docker compose run --rm python code/ch27/simdata.py --part 0 &
docker compose run --rm python code/ch27/simdata.py --part 1
docker compose run --rm python code/ch27/simdata.py
docker compose run --rm python code/ch27/ltv.py
docker compose run --rm python scripts/figures/ch27_figures.py
python scripts/chapter_text/build.py 27
```

The simulation plays 200,000 installs (seed 27) for a year each, plus four
reruns from day 7 for the truth: about 8 minutes on two cores (492 s in
the cloud, Dec 23), cached in `out/ch27/sim_200000_27/`. `ltv.py` takes
about 15 seconds (Dec 23, two cores). Expected (in `out/ch27/ltv.json`, with the tables the figures and Chapter 28 read in `out/ch27/ltv/`): true LTV $0.421 by
day 365 and $0.328 by day 30 (ratio 1.29); 10.8% of installs spend in some
run; day-30 bias -9.5% single stage, -2.7% two stage, spend AUC 0.968;
ratio fits (days 7 to 30/60/90/150) power 2.25/1.96/1.80/1.67, log
1.67/1.64/1.60/1.55, plateau 1.22/1.26/1.27/1.28; day-365 bias BG/NBD
+200%, single -10%, two stage with the power curve +36%, with one plateau
curve -4%, with plateau curves by campaign -4%; campaign calls right 11
of 12 (8 with the power curve, 10 with one plateau curve), the miss
net_b_android at 0.90 against a true 1.08, one of 6 close calls; bottom
nine deciles predicted 48% low; bootstrap median error 32%, 19%, 13%, 6%,
4% at 100 to 10,000 installs.

## Chapter 28: User Acquisition and Attribution

```
docker compose run --rm python code/ch28/ua.py
docker compose run --rm python scripts/figures/ch28_figures.py
python scripts/chapter_text/build.py 28
```

Needs Chapter 27's cached simulation and its results (`out/ch27/ltv.json` and `out/ch27/ltv/`); then it runs
in seconds. Expected (in `out/ch28/ua.json`, seed 28): mean error in iOS
value per install 14.0% from opted-in players only, 21.2% two-day revenue
in $1 steps, 21.4% on the exponential scale, 19.3% predicted LTV on the
exponential scale, 9.8% and 8.9% once calibrated with opted-in players;
99.8% of postbacks fine, a small studio (a tenth the installs) 51% none
and 49% coarse; scale step 16.3%, rounding at most 7.8%. Geo holdout, long
design: every interval covers the truth; short design misses net_e (0.234
against 0.55). net_e attributed ROAS 1.167, incremental 0.642. Yield
curves: 3 of 6 viable; weekly spend current $2,752 (profit -$709), ROAS
rule $0, fitted $319 (profit $246), true best $369 ($285), fitted on
attributed ROAS $713 ($153).

## Chapter 29: Measuring Live Ops

```
docker compose run --rm python code/ch29/liveops.py
docker compose run --rm python scripts/figures/ch29_figures.py
python scripts/chapter_text/build.py 29
```

200,000 installs (seed 29, Chapter 19's real traits, installs every day
to day 120) played four ways for the sales (no sales, double coins every
weekend from day 40 with and without waiting, and one weekend in four),
then a discount club (20% off from day 14, joining likelier for engaged
players, installs from day 30), each member played with and without it at
five settings of how far members lean in. About 9 minutes on two cores
(562 s in the cloud, Dec 24); the sales runs are cached in
`out/ch29/cache_200000_29.npz`. Expected (in `out/ch29/liveops.json`):
the lost daylight saving hour holds 4.5% of a day's revenue; level
attempts on Pacific March 8 -5.5% against a week before and after, on the
UTC day -1.2%. Every weekend: sale days +52% against other days, the
dashboard's credit $11,088, true +$5,106 (+6.7%; sale days +$8,450, other
days -$3,344); with no waiting +$10,638; one weekend in four +$1,875.
Club: 3,292 members of 10,229 eligible (32%); true lift +11% at 0.75 in
log-odds (-20% with no leaning in, break-even between 0.5 and 0.75);
members against non-members +77%, before and after -78%, against
non-members' change +16%, LTV baseline +13%. `try 29` (20,000 installs) runs in about two minutes.

## Chapter 30: Red Alerts

```
docker compose run --rm python code/ch30/redalerts.py
docker compose run --rm python scripts/figures/ch30_figures.py
python scripts/chapter_text/build.py 30
```

150,000 installs (seed 30, Chapter 19's real traits, installs every day
to day 91, a calendar from Monday, April 6, 2026) played twice on the same
random numbers: a quiet quarter, and one with four incidents (Android
build 1.4.0 crashing on level 3 for installs on days 36 to 42; the iOS app
down on day 44 from 15:00 to 19:00 UTC; the double-coins weekend on days
47 and 48 granting 20 times the coins; Android build 1.5.0 dropping the
player ID from 40% of Android players' purchases on days 56 to 62, in the
lake only). Double coins every other weekend from day 19 in both. About 2
minutes on two cores (120 s in the cloud, Dec 24); the played quarters are
cached in `out/ch30/cache_150000_30_<key>/`, keyed by the assumptions the
players see. Expected (in `out/ch30/redalerts.json`): the crash hit
6,865 installs, 23% reached level 4 on day one against
59%; the outage lost 1,405 iOS sessions (DAU -3%); the sale granted
28.4 million coins against 3.2 million (-3.4% revenue over two
weeks); the lake missed 37% of Android revenue (21% of the total).
Detectors (hours from the start to the end of the first page's last hour): daily alarms on totals, crash 120 h, outage missed, misconfigured sale 1 h, tracking bug 24 h; 12 false alarms;
hourly bands on totals, crash missed, outage 2 h, misconfigured sale missed, tracking bug missed; 0 false alarms; by platform, crash missed, outage 2 h, misconfigured sale missed, tracking bug missed; 0 false alarms;
calendar bands with drilldowns and checks, crash 48 h, outage 2 h, misconfigured sale 1 h, tracking bug 24 h; 1 false alarm. The change timeline
joins the crash, sale, and tracking pages to one change each (builds 1.4.0, the sale config, 1.5.0),
and the outage to none. The LTV model
retrained on the lake: -30% at worst (day 61), -19% on the day of the fix,
low until day 75 without quarantine and day 64 with it; a 42% overbid to
hold bids. `try 30` (30,000 installs) runs in about a minute; at that size the LTV comparison is noisy (on one run, low until day 70 without quarantine and day 79 with it).

## Chapter 31: Building a Great Data Team

```
docker compose run --rm sim --installs 5000 --out lake_ch31 --daily-reward-day 20
docker compose run --rm python code/ch08/pipeline.py lake_ch31
docker compose run --rm python code/ch31/trace.py lake_ch31
python scripts/chapter_text/build.py 31
```

A 5,000-install lake (seed 4, the default) with Chapter 16's daily reward
from day 20, built by Chapter 8's pipeline, then two events traced from
their contracts to the metrics that read them. About two minutes, most of
it the simulator. Expected (in `out/ch31/trace.json`): `level_end`, logged
in `sim/gemsim/lake.py` and `server/gemserver/collector.py`,
324,396 rows in bronze and silver, four gold tables downstream
(daily, levels, installs, player_days), so all 10 metrics; end to end.
`daily_reward_claimed`, logged in `sim/gemsim/lake.py`, 19,528 rows in
bronze and silver, first on day 20, no gold table and no metric; stops
after silver. `try 31` runs the same steps in about four minutes, most of it simulating the lake (`--events` traces your own).

## Epilogue: Fifteen New Levels

```
docker compose run --rm python code/epilogue/levels.py
docker compose run --rm python scripts/figures/epilogue_figures.py
python scripts/chapter_text/build.py epilogue
```

Checks and tunes the 15 levels from their latest drafts in
`code/epilogue/llm/drafts/` (briefs in `briefs.json`, revision reasons in
`revisions.json`) and writes the passing ones to `engine/levels/epilogue/`.
The playtesting bot is Ch 21's planner at skill 0.7 (setup on), which wins
88.5% of the author's 27 playtest games against his 88.9%;
200 games a level with no limit. About eight minutes. Expected (in
`out/epilogue/levels.json`): all 15 pass; Medium (55 to 64) at 38% to
42% for the bot, Hard (65 to 69) at 17% to 22%; 38 revisions in all.
`try epilogue` runs the same checks with `--no-ship` (the shipped levels stay as they are), 15 to 20 minutes on a laptop.

## Scaling up

The exercises above are sized to run in one to fifteen minutes on a laptop,
so you can change something and see the result right away. The chapters'
own numbers come from larger runs, which give steadier results and take
longer. To reproduce them, raise the sizes:

| Chapter | Command | Time | Disk |
|---|---|---|---|
| 4 and 5 | `docker compose run --rm sim --installs 100000 --out lake` | 30 to 60 minutes | 2.8 GB |
| 6 | `docker compose run --rm sim --identity --installs 30000 --out lake_identity` | 10 to 20 minutes | 0.8 GB |
| 8 | the Chapter 4 command, then `pipeline.py lake`, `mess.py lake lake_messy`, and `pipeline.py lake_messy` | a few minutes after the simulation | 5 GB more |
| 9 | after Chapter 8, `metrics.py lake` and `dashboard.py lake` | under a minute | small |
| 10 | the Chapter 6 command, then the Chapter 10 scripts on `lake_identity` | a few minutes after the simulation | 2.5 GB more |
| 11 | after Chapter 8, `scale.py lake`, `dbt_run.py lake_messy --replay-days 3`, and `schema_change.py lake_messy` | about 12 minutes | 3.5 GB more |

Then run the same scripts as above. With 100,000 installs, expect 11,685,594 heartbeats, 6,303,977 level starts and ends, 7,359 purchases, 63,235 replays, and a calibration `gap_points` of 0.75; from `churn.py`, 70,317 installs with seven days of data and AUCs of 0.682 for logistic regression and 0.692 for boosted trees; and from `attempt_summary.py`, 63,235 attempts, with wins making 29.5 power-ups and losses 17.2. With 30,000 people, expect 38,991 install IDs and day-30 retention of 2.8% by install, 5.1% by resolved player, and 6.0% by true person. From Chapter 10's scripts on the same
run, expect 19 of 20 checks to pass, with 18,297 gameplay events after a withdrawal; 149 payers with no client install event ($1,095.95 of $11,705.36); 300 deletion requests resolving to 372 installs; 194 replay rows found after the rebuild; 35 of 407 installs missed; and 1,201 levels and 44.1% of attempts failing the check against a 40-level dictionary.
From Chapter 11's scripts on the 100,000-install lake and its messy copy,
expect 54.0 events, 29.8 KB of JSON, and 4.7 KB of Parquet per active player-day, a busiest minute 1.63 times the average, and 95 GB of bronze read over 61 days by full rebuilds against 11.1 GB with a 3-day window;
then 14 models and 76 tests passing on every run, every table matching
the scripts, arrivals reaching back up to 12 event dates, 14 days, no
table changed by a rerun, and 26 lineage edges in both graphs. From
`schema_change.py lake_ref_messy`, expect `hints_shown` on 855,104 attempts in silver, a win rate after February 19 of 32.6% ignoring the version and 65.1% reading by version, and 258,268 rows outside the contract.

The simulator runs on one core, so time grows with the number of installs.
Anything in between works too, and the shape of every result holds well
before the full size, while the noise shrinks as the runs grow.

## A Python prompt

For trying things by hand, with the `match3` package and the lake:

```
docker compose run --rm python
```
