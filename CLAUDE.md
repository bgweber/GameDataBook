# CLAUDE.md: notes for writing this book

Context for an AI agent picking up work on this book. It's for the author
and agents writing the book, not for readers. Read it all before editing,
starting with "Start here" under the status table.
(A reader-facing AGENTS.md, like the AdtechBook's, comes later, once there is
code for readers to run.)

## The project

*Making Games with Data: Simulation, Analytics, Experimentation, and
Personalization*, by Ben G Weber. A free, open-source book built with the
same Quarto toolchain as Ben's *Machine Learning in Mobile AdTech*
(github.com/bgweber/AdtechBook, cloned next to this repo is useful as the
reference for every style and build question).

- **The pitch:** readers build a small match-3 game (Gem Garden) they can
  play in a browser, simulate the devices that play it, and do the work of
  a game data team on the data it produces. The simulator knows the ground
  truth (each level's difficulty, each player's skill, true LTV, true
  uplift), so every metric, model, and experiment can be checked against it.
- **Audience:** analysts, data scientists, data engineers, ML engineers,
  designers, PMs, and user researchers in games, plus students. It should
  work as a course text.
- **Subtitle (Ben, Dec 21, 2026):** *Simulation, Analytics,
  Experimentation, and Personalization*. Personalization added (Parts V
  and VI cover LTV, offers, and targeting); ordered by importance, with
  simulation first since it sets the book apart; Design dropped because
  "Making Games" already says it. Before Dec 21 the subtitle was "Design,
  Analytics, Experimentation, and Simulation."
- **Title (Ben, Dec 20, 2026):** *Making Games with Data*.
  It replaced *Data Science in Games: Analytics, Experimentation,
  Simulation, and Personalization*, because "data science" in the title
  narrowed the audience. The book covers the whole game stack, and it is
  for game designers, PMs, engineers, analysts, and data scientists, not
  only data scientists. Each part has a primary reader (engineers for the
  game, server, and pipeline; analysts and data scientists for metrics,
  experiments, and models; designers for difficulty, levels, and economy;
  PMs for experiments, live ops, and decisions). No book with this title
  was found (Dec 20); the nearest are Goh's *Data-Driven Game Development*
  (2026) and the unrelated *Making with Data* (AK Peters).
- **Earlier title:** chosen Dec 2026 to pair with *Data Science in Production*. The
  subtitle separates it from Seif El-Nasr et al., *Game Data Science*
  (Oxford, 2021), which has no subtitle. Previous working title: *Playable
  Data* (don't use it). To rename, edit `_quarto.yml`, `styles/preamble.tex`,
  `scripts/polish_epub.py`, `CITATION.cff`, `index.qmd`, and `README.md`.
- **Publishing model:** open source and self-published, like the AdtechBook.
  Text and figures CC BY-NC-SA 4.0, code MIT. The online edition and the
  EPUB are free; the print edition (KDP, 7x10, full color, standard color
  ink) is the paid version. In reader-facing text name only the online
  edition, the EPUB, and the print edition. Never mention or link the PDF;
  it's the KDP print file. Traditional publishers were set aside, mainly
  because their AI policies conflict with how the book is drafted (see "A
  Note on AI" in the preface; keep it accurate).

## Status (December 2026)

| Part | Drafted | Notes |
|---|---|---|
| Preface | First full draft | Items for Ben to confirm are in comments |
| Ch 1, Data Science for Games | First draft | Several placeholder figures (below) |
| Ch 2, A Match-3 Game from Scratch | First draft (Dec 14) | Rules v9; one real move's events (level 1, seed 1); notes for Ben in comments |
| Ch 3, Determinism, Headless Play, and Replays | First draft | Real engine drift experiment |
| Ch 4, Simulating Players | First draft (Dec 14) | Real simulator run (100,000 installs, seed 4); numbers from `code/ch04/*.py` in `out/ch04/` |
| Ch 5, Telemetry Design | First draft | Contracts in `events/`; figures from `ch05_figures.py` |
| Ch 6, Identity | First draft (Dec 16) | Ben's Zynga ZID, SOE, and Twitch stories; numbers from `code/ch06/identity_metrics.py` on a separate 30,000-person run with `--identity` (`lake_identity/`, `out/ch06/identity.json`); figures from `ch06_figures.py` |
| Ch 7, The Game Server | First draft, server built and tested (Dec 16 to 18) | Ben's EverQuest Landmark story (user-to-user neighborhood CF; Game AI Pro 3 ch. 39 and GDC 2015 slides; C++ rewrite is Ben's account), Zynga EOS and FarmVille 2: Country Escape guilds, Battlefield 1 matchmaking weights (Ben observed; EOMM paper), Aarki's bidder; four paths for models; the achievement flood is in an unnamed Xbox Live Arcade title at Microsoft Studios (Ben, Dec 21); refunds general; numbers and both charts from the server replay (`out/ch07/server.json`); `try 7` passes on Ben's laptop; see "Session handoff" and "Ch 7, The Game Server" below |
| Ch 8, The Lake | First draft (Dec 17) | Ben's Battlefield 1 beta story (EA, 2016); pipeline in `code/ch08/` (DuckDB), numbers from the 100,000-install lake and its messy copy (`out/ch08/`); figures from `ch08_figures.py`; `try 8` |
| Ch 9, Core Metrics and the Dashboard | First draft (Dec 17) | Ben's golden-metric story (Zynga/EOS, Twitch, EA session days) and dashboard history; metrics as code in `code/ch09/metrics.py`, dashboard page from `code/ch09/dashboard.py`; numbers from the 100,000-install lake (`out/ch09/metrics.json`); figures from `ch09_figures.py`; `try 9` |
| Ch 10, Governance: Lineage, Quality, and Privacy | First draft (Dec 17) | Ben's privacy arc (Windfall/CCPA, Zynga/GDPR, OpenRTB flags, Chartboost/ATT, Aarki), Madden dictionary story, Minecraft platform-vs-telemetry story; lineage from SQL (`code/ch10/lineage.py`, sqlglot, OpenLineage events), 20 checks (`quality.py`), deletion end to end (`deletion.py`); numbers from a 30,000-person identity run (`lake_identity`, `out/ch10/`); figures from `ch10_figures.py`; `try 10` |
| Ch 11, The Same Pipeline at Scale | First draft (Dec 18) | Ben's Windfall Data story (2017 to 2018, Dataflow, two-person team with the CTO), his GameAnalytics pipeline (2018, before Zynga), and Windfall today (Vertex AI Pipelines, two-tower model with conversion and amount heads, BigQuery ML scoring ONNX); scale estimate in `code/ch11/scale.py`; the pipeline as dbt models generated from Ch 8 and 9's SQL and tested from the contracts (`code/ch11/dbt_run.py`, `code/ch11/dbt/`); numbers from `lake_ref` and `lake_ref_messy` (`out/ch11/`); figures from `ch11_figures.py` and `ch11_flow.py` (the phone-to-destination flow, Ben's request Dec 18, no chapter numbers on it); `try 11` |
| Ch 12, Funnels and the First-Time User Experience | First draft (Dec 18) | Ben's Sunset Overdrive story (telemetry from the vertical slice, Xbox One pipeline, arena encounter, playtests and telemetry confirmed players weren't using traversal as intended, constrained early areas, x/y/z of jumps and heartbeats in playtest builds only, paths vs Ryse's heatmap, interactions used vs areas reached), Jet Grind Radio via Drew Murray, Fable II's trail and Hopson's quoted line; numbers from `code/ch12/ftue.py` (`out/ch12/ftue.json`); figures from `ch12_figures.py`; `try 12` |
| Ch 13, Mixed Methods | First draft, revised Dec 18 | Ben's *Ryse* story told in full (Crytek's launch deadline, research alone not enough, Microsoft test engineers getting the telemetry hooks in, the heatmap that got the spike fixed; Sunset Overdrive dropped); survey and drop-off on simulated players from `code/ch13/research.py` (`out/ch13/research.json`, survey figure from `ch13_research_figures.py`); segment profile still stand-in; `try 13` |
| Ch 14, Retention and Churn | First draft (Dec 18) | Ben's SOE story (Sonamine replaced by an in-house churn model in DC Universe Online, paired with a membership conversion model, discount offers by email and in-game message, a simplified uplift model), AutoModel limited to churn, first purchase, and repeat purchase, Madden from the paper only; every number from `code/ch14/retention.py` (simulator in memory, `out/ch14/retention.json`); figures from `ch14_figures.py`; `try 14` |
| Ch 15, Segmentation and Anomaly Detection | Drafted (Dec 19; Ben approved; groups called personas) | Ben's EA personas and Madden archetypes (2017 TDS post), Madden and FIFA groups, Zynga segments in the experimentation stack and the slots team's autoencoder (Game Developer, 2020; exploits and black markets are Ben's account); segments are for the studio, not the player; every number from `code/ch15/players.py` (`out/ch15/players.json`, 100,000 installs, 200 each of bots, double grants, tampered clients from `sim/gemsim/cheats.py`); figures from `ch15_figures.py`; `try 15`; pending questions in the chapter's top comment |
| Ch 16, Player Features at Portfolio Scale | Drafted (Dec 19; Ben approved) | AutoModel from Ben's 2019 posts, scores into EOS and ads for low first-purchase scores (Ben), Rovio and King as public parallels; features generated as SQL from the contracts, a small feature store, the point-in-time leak, champion and challenger, scores published to Ch 7's server; the daily reward as a feature launch (`gemsim --daily-reward-day`, new contract `daily_reward_claimed`, feature: simulated); Aarki's two-tower model and player2vec in Frontier Methods, pointing to the AdtechBook; numbers from `code/ch16/features.py` on `lake_ch16` (20,000 installs); `try 16`; pending questions in the chapter's top comment |
| Ch 17, Experiments | Drafted (Dec 19; Ben's questions answered) | Pincus at Stanford (2009) opening; GSN, Greer, the CUPED paper, Darley, Knopf for standard practice; Ben's stories: Twitch mobile web chat test (read-only chat, logged-out users, bucketing mismatch, logged groups, no shift), Twitch staged rollouts (Jan 2017 post, July 2017 overhaul), Zynga Poker 2014 overhaul and late-2021 Unity move, Chartboost champion and challenger (matched cohorts, standardized bootstrap, overwhelming support across apps); every number from `code/ch17/experiments.py` (simulator in memory, `out/ch17/experiments.json`); level 12 rates from `code/ch17/level12_moves.py`; figures from `ch17_figures.py`; `try 17` |
| Ch 18, Measuring Difficulty | Drafted (Dec 20) | Crazy Cake Swap opening (Ben's account; no further CCS details), Ben's Tetris and Dataflow story, King's level 65; evaluation function built for Gem Garden (`code/ch18/evaluation.py`: 285 levels and variants incl. islands, five feature steps, ridge on log moves, grouped CV), plus `difficulty.py` (raw, Rasch, practice, hard vs bad). Body generated from `scripts/chapter_text/ch18_body.md` (`build.py 18`); `try 18` about 2 minutes |
| Ch 19, Calibrating the Simulator | Drafted (Dec 20) | Ben's DSP p_spend calibration story (20-bucket curves, bots, creatives, champion and challenger); fits six trait settings to twelve telemetry statistics by simulated moments with a quadratic emulator (`code/ch19/calibrate.py`), grades recovery against a hidden population, p_spend calibration and a mismatched-creative shift, and predicts Ch 17's start booster. `make_players` takes `traits=` and `campaigns=` (defaults unchanged, checked by hash). Body generated from `scripts/chapter_text/ch19_body.md` (`build.py 19`); `try 19` about 2 minutes |
| Ch 20, Tuning Difficulty | Drafted (Dec 21) | Ben's Sunset Overdrive mob-wave story (research team measured arena failure rates; Ben observed and helped compile the data; Insomniac's designers decided); Madden 40-60%; observed sweet spot vs a five-group move-limit experiment; levels 1 to 10 tuned to 80% with the calibrated simulator and graded on Ch 19's hidden players (boredom explains the miss); a +3-moves-after-3-losses rule; L4D's director (pacing, not difficulty), Hamlet, EA's seeds, Polymorph, Game Balance (Train removed, Ben, Dec 24). Numbers from `code/ch20/tuning.py` (`out/ch20/tuning.json`); move tables `sim/data/skill_rates_moves.csv`; simulator option `difficulty`; body from `scripts/chapter_text/ch20_body.md` (`build.py 20`); `try 20` about 2 minutes |
| Ch 21, Playtesting with Bots | Drafted (Dec 21) | ChatGPT's move-limit session (read bot win rates as players'); Crazy Cake Swap's parity point (Ben's correction); a ladder of eight bots on 50 shipped levels and Ch 18's 40 islands; scoring a bot by rank agreement, not wins; the island deep dive and the new power-up planner (`setup`, blind lookahead) with board figures; which bot is right (setup share to measure in Ch 22); Monte Carlo search as the perfect-player ceiling. Numbers from `code/ch21/bots.py` (`out/ch21/bots.json`); body from `scripts/chapter_text/ch21_body.md` (`build.py 21`); `try 21` about 2 minutes |
| Ch 22, Bots That Play Like People | Drafted (Dec 22), on Ben's 27-game playtest (replays in `playtest/ch22/`) | Ben's EISBot story (three papers: strategy prediction, particle model, learning from demonstration for GDA; expert A-tier-and-up training data; AIIDE 2010 73% and 48%); five ways others measure human-like play; a 27-game playtest on four islands (levels 901 to 904) and levels 1 to 10; move matching per bot, setup moves by one detector, an imitation model (conditional logit, leave one game out); what a simulator needs. Engine `move_options`; numbers from `code/ch22/humanlike.py` (`out/ch22/humanlike.json`); body from `scripts/chapter_text/ch22_body.md` (`build.py 22`); `try 22` about 5 minutes |
| Ch 23, Generating Levels | Drafted (Dec 22) | Ben's ProMP (2010 Mario AI level generation track, won by one vote; six passes; didn't adapt) and Infinite Adaptive Mario (Sept 2010, adapted); the Applied AI team's neuroevolution funnel at Zynga (crossbred levels, hundreds of candidates, symmetry rules to under 100, simulated); Gem Garden's generator in six passes (engine `generate.rs`, Python `match3.generate_level`, `generate_hard`, `tune_moves`, the web game's Generate level button); the design loop (search with Ch 18's evaluation function, rules, bots, calibrated prediction with Ch 20's quality check); levels 51 to 70 made by the loop and by the button, graded on Ch 19's hidden players. Fig 23.1 is Ben's generated level, transcribed. Numbers from `code/ch23/design_loop.py` (`out/ch23/design_loop.json`); body from `scripts/chapter_text/ch23_body.md` (`build.py 23`); `try 23` about 4 minutes |
| Ch 24, Economy Design | Drafted (Dec 22) | Ben's *Ascend: Hand of Kul* story (analyst who pulled the data showing items falling apart; Souls the one currency; perpetual beta; Destiny loot cave); sources and sinks (Unity, Lehdonvirta, *Game Balance*, Machinations); the simulator's `economy` option (server life clock, grinding, one currency, out-of-moves offer, rewarded ad); Ch 20's experiment with the offer; Empires & Puzzles passes (discussion); dated EU virtual-currency rules. Numbers from `code/ch24/economy.py` (`out/ch24/economy.json`); body from `scripts/chapter_text/ch24_body.md` (`build.py 24`); `try 24` about 5 minutes |
| Ch 25, Propensity and Uplift | Drafted (Dec 23) | Ben's SOE buy-or-build story (Sonamine baseline, in-house first-purchase model won on backtest and AUC, Nick Lim's point; renewal offers by churn risk with a random holdout, then a response model, thresholds on each); AutoModel as the bridge; four groups (Radcliffe and Surry); the simulator's `discount` economy setting; three quarters (purchase model, random sample, uplift model) with two stage diagrams; paired runs graded seven targeting rules; uplift model refit on ten random halves; Wooga, Pixelberry, and Sifa cases. Numbers from `code/ch25/propensity.py` (`out/ch25/propensity.json`); body from `scripts/chapter_text/ch25_body.md` (`build.py 25`); `try 25` about 4 minutes |
| Ch 26, Recommendations and Personalized Offers | Drafted (Dec 23) | Ben's Landmark story (UGC storefront, thousands of items, EQ Next; Mahout testbed, user-based CF, built into the server with the game team) and rebuild-today two-tower design (his intent-signals post), Chartboost's two-tower bid price predictor (hundreds of campaigns to dozens), Riot's Your Shop; the simulator's decoration store (`sim/gemsim/ugc_store.py`); top sellers, user-based CF, two-tower (PyTorch) with a ranking model; offline recall vs live test; dated pricing-law section (FTC Aug 2026, NY, CT, EU DFA). Numbers from `code/ch26/recs.py` (`out/ch26/recs.json`); body from `scripts/chapter_text/ch26_body.md` (`build.py 26`); `try 26` about two minutes |
| Ch 27, Predicting LTV | Drafted on the simulator (Dec 23) | Ben's Zynga in-housing story (2019, instead of AlgoLift; owned end to end; won on backtests, closer to actuals; studio heads convinced); 200,000 simulated installs a year each (`code/ch27/simdata.py`); plateau curves by campaign; numbers from `code/ch27/ltv.py` (`out/ch27/ltv.json`, tables in `out/ch27/ltv/`); figures from `ch27_figures.py`; body from `scripts/chapter_text/ch27_body.md` (`build.py 27`); `try 27` about two minutes; see "Ch 27, Predicting LTV" below |
| Ch 28, User Acquisition and Attribution | Drafted on the simulator (Dec 23) | Ben's unshipped Zynga proposal (predicted LTV in a 6-bit exponential conversion value); yield curves as common practice; postbacks, geo holdout, and yield curves on Ch 27's installs (`code/ch28/ua.py`); numbers from `out/ch28/ua.json`; body from `scripts/chapter_text/ch28_body.md` (`build.py 28`); `try 28` about two minutes; see "Ch 28" below |
| Ch 29, Measuring Live Ops | Drafted (Dec 24) | Ben's SOE Double Station Cash story (2013 to 2015: the layover after promotions, a regular cadence that trained players to wait) and his EA subscription analysis (2015 to 2016: 10% discount, the cannibalization concern, pre and post against an LTV model, about +15% LTV; the game isn't named); Steam's 2015 change, cooldowns, Haro, Nair; daylight saving time's 23-hour day; a double-coins weekend sale with players who wait (simulator `sale` with `horizon`); a 20% discount club graded three ways against paired runs; Empires & Puzzles, Brawl Stars, the EU DFA proposal. Numbers from `code/ch29/liveops.py` (`out/ch29/liveops.json`); body from `scripts/chapter_text/ch29_body.md` (`build.py 29`); `try 29` under a minute; see "Ch 29, Measuring Live Ops" below |
| Ch 30, Red Alerts | Drafted on the simulator (Dec 24) | Ben's S2S click tracking story on an ad tech DSP (unnamed; 30% conversion drop, daily retrains learned it, overbids rose, an analyst's approval request caught it, revert a day later, lake quarantine about a week in); Cox's GDC Online 2011 levels; Zynga Poker's soccer false alarm; Riot, Roblox, and Bungie postmortems; Twitch five W's; 150,000 simulated installs, a quiet and an incident quarter (`code/ch30/redalerts.py`); see the Ch 30 log entry |
| Ch 31, Building a Great Data Team | Drafted (Dec 24) | Theme: teams that can follow an event from the hook to the query. Ben's Daybreak embedded and central roles and four meetings (2015 talk), EA's two central teams (Marketing Intelligence under the CMO, EADP under the CTO; different identities; Battlefield 1 with JIRA as the interface; Databricks in hindsight), the Twitch mobile pod (about ten people, 2017) and the gap to production, Second Dinner (vendor numbers, attributed); a trace of `level_end` (end to end) and `daily_reward_claimed` (stops at silver) on a 5,000-install lake (`code/ch31/trace.py`, `out/ch31/trace.json`); see the Ch 31 log entry |
| Epilogue | Drafted (Dec 24) | Ben's idea: the book's last output is 15 new levels (905 to 914 Medium at 40%, 915 to 919 Hard at 20%), written by Claude from briefs, checked by Ch 23's rules, tuned by Ch 21's planner at skill 0.7 (matched to Ben's 24 of 27 playtest wins), in the game after the islands; template-filled (`epilogue_body.md`, `fillepilogue.py`, `build.py epilogue`); figure `epilogue-levels` (six boards); see the Epilogue log entry |

The game (Rust engine, web client, Docker) is built at rules v10. The player
simulator (`sim/gemsim`) is built (Dec 14; see "Player simulator" below),
with an identity layer for Chapter 6 (Dec 16; see "Identity layer" below).
The game server (`server/gemserver`, Ch 7) is built (Dec 17), and the
lake's pipeline (bronze to silver to gold, `code/ch08/pipeline.py`) runs on
the simulator's events and on the server's lake (Dec 17). The web edition publishes from
`main` so readers can give feedback as chapters land.

### Start here: handoff for Part VI (Dec 23, 2026, evening)

Ben is moving to another machine for Part VI. Read this section first, then
the chapter logs below it (Ch 25 to 28 are the newest), then the rest of
the file. The Dec 20 handoff after this one is older but still describes
the template workflow and the checks.

- **Where things stand.** Chapters 1 to 31 are drafted, so Parts I to V
  and Chs 29 to 31 (Dec 24) are done as first drafts. Ch 31 Building a
  Great Data Team was merged from the old 31 and 32 (see "Part VI
  trimmed"). The unnumbered epilogue is drafted too (Dec 24), so the
  whole book is a first draft. The PDF renders to 356 pages with 0 leaked
  notes and no overflow; the runts left are in tables, URLs, or Sources
  lists.
- **Git.** Ben commits everything himself, so the Dec 23 work may still be
  uncommitted when you start. Check with `git status` (read-only git is
  fine) and never run git commands that change the repo.
- **Waiting on Ben.** Ch 28: confirm "Zynga leaned on simpler approaches
  at the time." and the conclusion's "That's the idea I proposed at Zynga
  before ad networks could use it." Older items are under "Open items for
  Ben" and in each chapter's log.
- **How Ben works a chapter (Ch 20 to 28).** He asks for a blurb and story
  ideas first. Give him a short pitch, two or three story options drawn
  from his background (CLAUDE.md, OUTLINE.md, the planning notes), and
  numbered questions. He answers in short numbered replies and often
  corrects framing (what to name, what to leave out), so record his
  decisions in the chapter's log as you go. Then he says "draft it". Don't
  invent his experience, and never fill a gap with a plausible anecdote.
- **How a chapter gets built.**
  1. Code in `code/chNN/` that writes `out/chNN/*.json` (seeded), with the
     assumptions as named constants at the top.
  2. Figures in `scripts/figures/chNN_figures.py`, writing `assets/`.
  3. Text in `scripts/chapter_text/chNN_body.md` with ⟪key⟫ placeholders,
     filled by `fillNN.py` (with `check()` assertions so a rerun that
     breaks a claim fails loudly); add the chapter to `build.py`'s table;
     run `python scripts/chapter_text/build.py NN`. The title, sourcing
     comment, and planning notes above the BODY marker are edited in the
     .qmd. Ch 29 to 31 may need little or no simulation; a chapter
     without numbers can be written directly in the .qmd.
  4. A `try NN` entry in `code/try_it.py` (a small, fast version), tested.
  5. Render and check (below), then update WALKTHROUGH.md (commands and
     expected numbers), README.md and `index.qmd` ("Chapters 1 to NN are
     drafted"), OUTLINE.md's status column, `course/README.md`, this
     file's status table, and a dated log section for the chapter.
  When a chapter is drafted, remove its "Coming soon" callout, turn used
  sources into footnotes, and move the rest to Appendix B.
- **Checks after every render** (`quarto render --to pdf`, about 3
  minutes), all from the repo root:
  - `python scripts/checks/pdf_checks.py`: runts, leaked notes (must be
    0), and chapter first pages.
  - `python scripts/checks/overflow.py _book/game-data-book.pdf A B`: the
    fourth column must be 677 or less except on a chapter's first page.
  - `python scripts/checks/commas.py chapters/NN-*.qmd`: sentences with
    four or more commas to split (tables and alt text are exempt).
  - `python scripts/checks/prose.py chapters/NN-*.qmd`: the prose alone,
    for a reading pass.
  - Ben usually wants a preview: extract the chapter's pages from the PDF
    with PyMuPDF and send it.
- **A new machine has no `out/`.** It's gitignored, so `build.py NN` can't
  rebuild an earlier chapter until its reference run is regenerated (see
  WALKTHROUGH.md for each chapter's commands and run times; Ch 27's
  simulation is about 8 minutes on two cores and Ch 28 reads its cache).
  You don't need these to draft Part VI unless you rebuild Part V.
- **Python.** `pip install -r requirements.txt` in a 3.11 venv, plus
  PyMuPDF for the checks. The reference runs used LightGBM 4.7.0,
  scikit-learn 1.9.1, SHAP 0.51.0, and PyTorch CPU (Ch 26). The engine's
  Python package builds with `cd engine/python && maturin develop
  --release`.
- **Ben's dates (Dec 24):** SOE 2013 to 2015; EA 2015 to 2016. Ch 29's
  other decisions are at the top of its planning notes.
- **Ch 29 naming (Ben, Dec 24):** the anchor is told as a subscription
  service at EA with a 10% discount; don't name the game anywhere in the
  book or in the repo's notes, which are public.
- **Ch 29's story (Ben, Dec 23 and 24).** The theme is cannibalization:
  does a 10% discount make players spend less? Similar to SOE's (Ch 25),
  but a standing opt-in discount, not a targeted offer; players who use it
  have higher LTV (+15%). An incrementality analysis at EA: would a
  subscription's discount on in-game purchases make subscribers spend
  less? Ben found that
  subscribers who used the discount spent more than they would have
  without it, over years of data, against an LTV model's expected spend,
  because engaged players opt in and would outspend non-subscribers
      anyway. Method: a pre and post analysis; the self-selected players
  spent more over their lifetime after opting in, leaning into the
  discount the way people chase credit card rewards (Ben, Dec 23).
  Details and the open questions are in Ch 29's planning notes.
  Ch 30 gets an ad tech story (details to come).
- **Part VI simulator scope (Ben, Dec 23: "do b for both chapters").**
  Ch 29: flash sales only (`economy["sale"]`, with players who learn to
  wait); no content-cadence release schedule. Ch 30: real behavioral
  incidents (Ch 12's `crash`, a misconfigured sale, and the new `outage`
  option); no injected tracking bugs. Both options are in
  `sim/gemsim/play.py` (Dec 23), off by default; 1,500 players at seed 4
  hash identically to the old code (`a396aa7bb027c6fb`), so Ch 1 to 28
  keep their numbers. A first smoke run (1,500 players, 60 days): a
  half-price sale every 7 days for 2 days with `shift` 1.0 lifts revenue
  sharply; `wait` 1.5 barely moved it at that size, so tune the settings
  at chapter scale. An outage skips draws for the players it hits, so
  compare outage runs on large samples or by paired players.
- **Threads to carry into Part VI.** Part V's intro names two: when to
  build your own model instead of a vendor's, and keeping a randomized
  test beside every model (a random sample, a live test, a geo holdout).
  Ch 28's conclusion hands off to Part VI as "the events and updates that
  change those numbers week by week, and the alerts that say when
  something has broken." Ch 29 can reuse Ch 28's geo test for changes
  that can't be randomized; Ch 30 builds on Ch 9's dashboard and Ch 15's
  anomaly detection; Ch 31 has no simulation and leans on Ben's account of
  his teams (Twitch's science team, Zynga, Windfall), so ask him first.
  Per the Dec 20 decision, the game stack thread and other cross-cutting
  passes wait until the whole book is drafted.
- **Epilogue timeline (to consider).** A draft career timeline with the
  book's stories by year is in `assets/epilogue-timeline.png`
  (`scripts/figures/epilogue_timeline.py`). Ideas and open items are in
  the epilogue's planning notes; the role years still need Ben.

### Start here: handoff to a new session (Dec 20, 2026, evening)

Ben is continuing the book in a new session. Read this section first, then
the rest of the file.

- **Where things stand.** Chapters 1 to 19 and 27 are drafted; 20 to 26
  and 28 to 33 are outlines (placeholder callout plus planning notes in a
  hidden comment). The PDF renders to 284 pages with no warnings and no
  leaked notes. All of this work is uncommitted on branch `ch15` (HEAD
  `edadd32`, "Version 0.1.2"); Ben commits it himself.
- **Update Dec 22:** Ch 20 to 24 are drafted (Ch 24: see "Ch 24, Economy Design"; Ch 23: see "Ch 23, Generating Levels" below). Ch 22 runs on stand-in
  replays until Ben's 27-game playtest is in `playtest/ch22/`; then rerun
  `code/ch22/humanlike.py`, the figures, and `build.py 22`, and reread the
  interpretive sentences (see "Ch 22, Bots That Play Like People" below).
  The original note follows.
- **Next:** Ch 20, Tuning Difficulty, but only when Ben asks. Its planning
  notes already hold his worked target (80% on the first 10 levels) and
  the caution to tune only after calibrating (Ch 19). Talk through his
  stories and the plan before building.
- **What Ben decided on Dec 20.** Fill out the whole book before the
  cross-cutting passes. In particular, the **game stack thread** (show
  where each chapter sits in the stack, who uses it, and what it hands to
  the next layer; see the title note under "The project") waits for the
  full draft and is done in one pass with the reader feedback
  under "Final cleanup". Don't add it to drafted chapters now. Ben's
  order: text first, then the simulator and engine pass, then every Try
  it once the book is code complete; Try it runs on his laptop wait for a
  book draft.
- **Dec 20's editorial pass over Ch 1 to 19 and 27** (done): openings
  rewritten so the first paragraph says what the chapter covers (Ch 17
  excepted), conclusions that open with the main point, about 55 leaning
  sentences rewritten, comma-heavy sentences split, runts fixed, and
  thread links between chapters (Ch 1, 9, and 11 to Ch 17; Ch 4 and 15;
  Ch 16 to 9 and 15; Ch 15 to 3; Ch 12 to 9). The rules behind it are in
  "Writing rules" below.
- **Template-filled chapters.** Ch 17, 18, and 19 have bodies generated
  from templates in `scripts/chapter_text/` so every number comes from a
  run. Edit `chNN_body.md`, then `python scripts/chapter_text/build.py NN`
  from the repo root (`--check` reports drift without writing). The text
  above the BODY note in each chapter (title, sourcing, planning notes) is
  edited in the .qmd directly. Inputs are the reference runs in `out/ch17`,
  `out/ch18`, and `out/ch19` (gitignored; regenerate with the chapter's
  `code/chNN` scripts as WALKTHROUGH.md says: about 16, 6, and 8.5
  minutes). Earlier chapters were filled by hand or by scripts that no
  longer exist; refresh those numbers by hand from their JSON.
- **Checks after every render** (`quarto render --to pdf`):
  `python scripts/checks/pdf_checks.py` reports runts, leaked hidden notes
  (must be 0), and each chapter's first page. About 39 runts remain, all
  in tables, a URL, or Sources lists, which are exempt.
  `python scripts/checks/prose.py chapters/NN-*.qmd` prints a chapter's
  prose without notes or code, for a reading pass.
- **Open questions for Ben from Dec 20:** Ch 18, whether to add the Ryse
  spike or a hard level players loved, whether to keep the island and
  variant pair in the spread example (an ordinary pair gives 52% against
  39%), and storms staying out of the evaluation function. Ch 19, the
  Zynga side of LTV modeling, and whether EISBot's pro-trained models
  misread ladder play (for Ch 22). Ch 22's "Case-Based Goal Formulation"
  (AAAI 2010) citation is unverified. Ch 3's Try it says the copy "fails
  early in the first golden replay"; confirm the move number when `try 3`
  next runs.
- **Ch 19 names no company** for the DSP story ("a DSP I worked on"; Ben,
  Dec 20).
- **Delivery in earlier sessions.** Earlier sessions ran in a cloud
  workspace and copied files onto Ben's machine; a session working in the
  repo directly edits files in place. Either way, never run git commands
  that change the repo (no commit, push, branch, pull, fetch, or stash).
  Read-only git (status, log, diff) is fine.


### Session handoff: Ch 7's server (Dec 17 to 18, 2026)

What the last session did, for the next one. Everything below is in Ben's
working tree on branch `ch7` (HEAD `1322105`, PR #8 merged), uncommitted:
24 changed or new paths. Ben commits.

- **Built Ch 7's game server** (`server/gemserver/`, stdlib + SQLite),
  config files (`server/config/`), the replay (`code/ch07/replay_clients.py`),
  `try 7`, a `server` Docker service, and three tests:
  `server/check.py` (in-process), `server/smoke_http.py` (54 checks over
  HTTP), and `server/test_ch07.ps1` (Windows, everything, about 15 to 20
  minutes). Details in "Ch 7, The Game Server" below.
- **Verified on Ben's laptop (Dec 18):** `test_ch07.ps1` passed 38 of 39;
  the one failure (connections through Docker Desktop's port forwarding)
  was fixed and the 54 checks then passed against the Docker service.
  `try 7 --flood` took 255 s before the keep-alive fix and 128 s after it
  (68 s in the cloud), with identical numbers; the text says "about two
  minutes".
- **Rewrote Ch 7's text** with Ben's answers: Landmark is user-to-user
  neighborhood CF; server authority on coins, lives, and hammers; refunds
  kept general; the achievement incident in an unnamed XBLA title (Ben, Dec 21; it was unnamed with no studio before); "Gem Garden's Server"
  describes the built server, mentions FastAPI, and tells how the replay
  caught a simulator bug; real Try it and Status; real flood and revenue
  charts.
- **Kept the rest of the book in step:** Ch 5 (events table adds
  `purchase_reversed`, experiments are in the game, collector adds
  config_version), Ch 6 (server sends account_linked, keeps account
  links), Ch 8 (server writes reversals; gold still gross), Ch 9's
  "operational metrics" reference now backed in Ch 7, Ch 10 (server queues
  requests in its format), Ch 15 planning note (Ch 7's server trusts
  reported results; anti-cheat is Ch 15's).
- **Contracts:** `config_version` in the envelope, `coins_changed` gets
  chargeback and `paid_balance_after`, `experiment_exposure` is in_game,
  new `purchase_reversed` (16 contracts). `events/assign.py` is the one
  assignment function.
- **The simulator bug** (225 of 5,000 installs play two stretches at
  once): Ben said leave it; it's under "Final cleanup" with the fix.
- **Next, by Ben's plan:** the Try it pass for Chapters 8 to 10 ("we'll do
  the try for 8-10 later"). Known items: `try 10` needs
  `docker compose build sim` for sqlglot and should check `run.json`
  before reusing `lake_identity`; Ch 10's deletion job should read the
  server's request queue (same format); Ch 8's gold should net out
  `purchase_reversed`; Ch 9 prints "$0.00 against $0.00" on a lake with no
  truth table; one-word last lines on pages 43, 58, 95, 101, 103, 105, 113,
  116, 119, 120, 121, and 127 of the Dec 17 render (some are table cells).
  Then finish Part 2.
- **Delivery method that works:** build in a cloud copy, zip the changed
  files, commit the zip to the repo through the device bridge, extract
  with Python converting to CRLF (the repo stores LF; Ben's Windows git
  converts), then delete the zip. Compare with `git diff
  --ignore-cr-at-eol`; plain `git diff` in the VM shows whole files.

### Repo cleanup (Dec 21, 2026, after Ch 21)

Status brought up to date wherever the repo states it: README ("Chapters 1
to 21 and 27 are drafted"), the web edition's welcome page (`index.qmd`),
OUTLINE.md (the prior-work table renumbered to the current chapter order,
with a status column; `docker compose up` starts only the game; the public
game ships with the web edition; `data/gold/v1/` marked planned, since it
doesn't exist), WALKTHROUGH.md (`try 12` added to the command list,
`try 20 --target`, and expected output for `try 18` to `21` from cloud runs
that day), course/README.md (updated date, the server, pipeline, bots, and
calibration it provides, what an instructor can change in the bots and the
hidden population, and a status column in the topics table), and this file. Deleted the unused `assets/simulated-data-flow.png`
and `.svg`. When a chapter is drafted, update the README status line,
`index.qmd`, OUTLINE.md's status column, course/README.md's topics table,
and the table above.

### ChatGPT review of the 285-page draft (Dec 21, 2026): review after Ch 21

Ben shared a review (9.2/10; Ch 18 to 20 praised; recommendations: keep
the simulator from becoming false confidence, carrying Ch 19's
identifiability into every later prediction; make Ch 21 "can a bot predict
difficulty" and Ch 22 "can a bot reproduce human behavior"; make Ch 23 the
culmination of Part IV, the full design loop; give Ch 24 room for
progression, sinks, sources, boosters, segments, and monetization; keep
level 12, the first ten levels, and the players recurring). Ben: review it
together after Ch 21 is drafted. Already decided: Ch 23 is the
culmination, and the web game gets procedural generation, a "generate
level" button (planning note in Ch 23).

**Decisions from the review (Ben, Dec 21, after Ch 21):** done now: Ch 21's
"Which Bot Is Right?" says the planner moves the typical player on the first
ten levels from 57% to 68% at shipped limits (Ch 20 tuned with the bot that
doesn't plan; it replaced a wrong claim that the tuning didn't depend on
it); Fig 21.3's caption names the power-up letters; two writing rules
(predictions name what they rest on; recurring examples); Ch 22's focus
and the Ch 21 handoff; Ch 24's scope; Ch 23's continuity note. Later:
positioning (the review calls the book "game data science and AI
engineering"; decide with "Design" in the subtitle after Part IV); check
Parts V and VI predictions against the new rule in the final cleanup;
Ch 24's rewarded-ads conflict. Ignored: the review read an older PDF, so
it thought Ch 21 was an outline with behavior-tree bots.

### Ch 21 and 22 renamed (Ben, Dec 21, 2026)

"Playtesting Bots I" and "II" read like one chapter split in two. Ch 21 is
now **Playtesting with Bots** (`chapters/21-playtesting-with-bots.qmd`,
`@sec-playtesting-with-bots`: can a bot predict difficulty?) and Ch 22
**Bots That Play Like People** (`chapters/22-bots-that-play-like-people.qmd`,
`@sec-bots-that-play-like-people`: can a bot play the way players do?).
Older log entries keep the old names.

### Editorial pass on Parts I to IV: the analytics loop (Dec 23, 2026)

- **Ben's ask:** more themes between chapters, fewer named chapters in the
  text. He chose the analytics loop as the theme, "keep only the useful"
  references, and one pass over all four parts.
- **Structure:** Part I builds the game and players the loop runs on;
  Part II is the record step; Part III the analyze step, ending with
  experiments; Part IV the refine step. Ch 1's "How the Rest of the Book
  Is Organized" says so, the first chapter of Parts II to IV opens with
  it (Ch 5, 12, 18), and Ch 11 and 17 close their parts with it. Part
  pages (`parts/part-[1-4]*.qmd`) carry a short intro in the web edition
  and EPUB only (`content-visible unless-format="pdf"`), because in print
  a part's text lands on a separate page after a blank.
- **Loop lines:** one sentence in most chapters' conclusions or openings
  (not Ch 13, 15, 16, 22, which carry it through level 12 or don't need
  it). Level 12 is now "the level the analytics loop started with" (Ch 5,
  13, 17, 18). Ch 23's design loop is "the refine step made automatic."
- **References:** about 430 to about 170. Kept: Ch 1's roadmap and systems
  map, forward pointers to where a topic is covered, Try it boxes, and
  tables. Removed: narrative back-references ("as @sec-x showed"),
  replaced by naming the thing (the identity map, the calibration, the
  hidden players, the bot ladder, difficulty tuning). Ch 17 and 18's
  templates and .qmd were edited the same way (their reference JSON isn't
  in the cloud).
- **Checks:** 314 pages, no leaked notes, no body-text runts, no page past
  the bottom margin.

### Part VI trimmed (Ben, Dec 23, 2026, from Gemini's review)

Live Ops (29) and Red Alerts (30) stay: Parts I to IV defer to them
(calendar annotations, events in the simulator, causal impact without
randomization, balance and revenue alerts). Running the Analytics Function
(old 32) merged into Building a Great Data Team (31): its question, bullets,
planning notes, and sources now live there (structure, how the team works,
culture). The Conclusion (old 33) became an unnumbered epilogue,
`chapters/epilogue.qmd` (`#sec-epilogue`, a few pages). `_quarto.yml`
lists 29, 30, 31, and the epilogue. References to
`sec-running-the-analytics-function` (Ch 1, Ch 13, preface) point to
`sec-building-a-great-data-team`. The old Ch 32 and
Ch 33 files were deleted (Dec 23). Older
log entries still say 32 and 33.

Also Dec 23: Ch 25 and 26 gained code excerpts in their templates (paired
runs, the purchase-model rule, the holdout estimate, the T-learner, two
stages; UserCF, the two towers, a training step, recall at k), trimmed
from `code/ch25/propensity.py`, `code/ch26/recs.py`, and
`code/ch26/two_tower.py`. They're fixed text: update them by hand if the
code changes. Both chapters now run 10 pages.

### Ch 27, Predicting LTV (Dec 23, 2026)

- **Ch 27 brought to the Ch 20 to 28 conventions (Ben, Dec 23: "it was
  drafted out of order").** Code in `code/ch27/` (`ltv.py` writes every
  number to `out/ch27/ltv.json`, including the true curve, the fits, the
  bootstrap, and the wrong calls the old `figures.py` used to add; about
  15 seconds after the cached simulation); `ltv.py` and `try 27` print
  short summaries; figures restyled to the later chapters' style (10 pt,
  no in-figure titles since the captions carry them, 3.4 to 3.8 inch
  heights, the note naming `code/ch27/simdata.py`); one-sentence
  paragraphs and comma-heavy sentences fixed in the template. The
  reference rebuild matched the old text except those edits. Render:
  336 pages, no leaks, no runts or overflow in Ch 27.
- **Ch 27 stays the longest chapter (Ben, Dec 23: "its my magnum opus").**
  Don't trim it for length or flatten its subsections to match the others.


- **Ben (Dec 23):** never say a second version is still in use; say he
  led the initial effort to bring it in house and it has been iterated on
  and improved since. No mention of zLift anywhere in the book.
- **Ben's story (Dec 23):** in-housing LTV at Zynga is the story, told
  more as how the algorithm was built than what came of it. He owned
  development and deployment end to end; it won mostly on backtests
  against AlgoLift ("predictions were better, closer to actuals"); he
  doesn't know AlgoLift's method; the heads of studios had to be convinced.
  The lightweight version used in due diligence (Peak, Rollic) and his
  portfolio optimization work go in Ch 28 (planning note there). Open for
  Build details (Ben, Dec 23, in the text): a model per game, one and two
  year horizons, single stage at first, curve fitting from a nearer target
  (other horizons available), a daily batch on Databricks; nothing
  public-safe about later versions.
  Section renamed "In-Housing LTV" (Ben: no Zynga in the header).
  Adoption (Ben, Dec 23): part of a larger effort to make performance
  marketing data driven; "the data spoke for itself" and drove adoption.
  Don't mention Zynga's executives or a gut-to-data culture change.
- **Data (`code/ch27/simdata.py`):** Ch 19's REAL traits, 200,000 installs
  over 150 days, 25% organic and 12 paid campaigns (5 networks + social, x
  iOS/Android, intent shifts +0.10 to -0.45), economy regen "always", a
  year each; truth = mean of the studio's run and 4 reruns from day 7
  (`reseed`). CPIs ($0.15 to $0.76) set after the first run so ROAS
  straddles 1; read from CAMPAIGNS at load, so changing them needs no
  resimulation. Year is front-loaded (78% of revenue by day 30).
- **Pipeline changes:** features from the simulator (minutes, attempts,
  wins, win rate, max level, out of lives, coins on day 7; no flags);
  `campaign` as one feature (worst campaign D30 error 14% against 15% with
  network and platform apart); a `plateau` curve a*t/(t+k) beside power
  and log; plateau ratios fit per campaign. Findings in WALKTHROUGH.
- **Lessons in the text:** power and log curves overshoot a front-loaded
  game (+36% at D365) and their ratio drifts down as cohorts age (a
  warning without the truth); BG/NBD +200%; a cohort multiplier is right
  for campaigns and wrong for most devices (bottom nine deciles 48% low:
  true ratio 1.18 top decile, 1.91 the rest), which matters for boosted
  labels; SHAP: minutes, spend, win rate (high win rate pushes against
  spending, since players buy when out of lives).
- **Exploration not in the book:** separate curves for week-one payers
  and the rest (nonpayer plateau ratio 2.37 against a true 1.77; deciles
  closer, campaigns worse); left as a Try it exercise.
- `standin.py` was deleted (Dec 23); the simulator replaced it.

### Epilogue (Dec 24, 2026)

Ben's plan: build new levels as the book's output, using the PCG and
tuning chapters, with an LLM (not ProMP) and unique levels. He asked for
targets of 40% (named Medium, 905 to 914) and 20% (Hard, 915 to 919),
lots of revision and tuning, no timeline figure, and no Train. Ben first
said "trained on my gameplay", then asked for automated playtesting, not
move-by-move prediction, with reasonable sim time: the playtesting bot is
Ch 21's planner at skill 0.7, chosen only because its win rate on his 27
playtest games (88.5%) matches his (88.9%). `code/epilogue/levels.py`
runs Ch 23's checks (load, mirrored, half playable, three goals, a goal
for every piece, 25% novelty against levels 1 to 50, the islands, and the
other new levels), a unique mechanics-and-goals signature in each tier,
the greedy bot finishing 15 of 16, then 200 planner games with no limit
and the limit (15 to 40) closest to the target, within 3 points. Drafts
and revision reasons in `code/epilogue/llm/`; 38 revisions. Ben kept all
ten Medium levels after playing them, and said the Hard ones are good.
The web game loads `engine/levels/epilogue/` (names and tiers in the
level list), and `engine/core/tests/rules.rs` tests the folder. The
table and figure are unnumbered (an unnumbered epilogue would otherwise
number them 31.x); the levels table is split in two (Medium, Hard) so
neither splits across a page. Gemini pass (Dec 24): the note sits above
the tables, as captions do elsewhere; `try epilogue` added to try_it.py
(levels.py `--no-ship --out levels_try.json`).

### Ch 31, Building a Great Data Team (Dec 24, 2026)

Template-filled: `scripts/chapter_text/ch31_body.md` and `fill31.py`
(checks), `build.py 31` from `out/ch31/trace.json`. The one script,
`code/ch31/trace.py`, follows events from the contract, through the code
that logs them (a string search of `sim/gemsim`, `server/gemserver`,
`engine/core/src`, `web/src`), bronze and silver row counts, and Ch 10's
lineage graph, to whether `gold.player_days` (all of Ch 9's metrics) is
downstream. Reference lake `lake_ch31` (gitignored): 5,000 installs,
`--daily-reward-day 20`, Ch 8's pipeline. Finding: `daily_reward_claimed`
and `coins_changed` both stop at silver in the pipeline's lineage; Ch 16's
features read bronze directly, outside it. No figures (Ben, Dec 24:
two were tried, a team-structures diagram and a trace diagram, and
removed); one table (`tbl-team-trace`). Try it (Ben, Dec 24: option 1): an ownership map of each trace, a row per step with its owner and whether it crosses a team boundary; the daily reward's silver-to-gold step has no owner; closing it is one sentence (`try 31 --events`).
The cloud copy needed the engine's Python package rebuilt (`bot_play`
gained `combo` and `setup`) and sqlglot installed. Ben asked for about
eight pages without figures (Dec 24): added metrics certification (Ben's
topic: certify a metric once every step behind it has an owner, its
lineage runs to owned contracts, its checks pass, and changes are
reviewed; the central team owns certification), off-the-shelf analytics
and when a studio outgrows it, Drew Harry's checklist, and a studio-and-publishing paragraph
(LTV curves and the shared change timeline), research placement (Ryse
callback), decision records, staged hiring, careers (Ben's roles),
communicating findings, and three details from "7 Recommendations"
(EA's embedded hire, PRs, EA's R package and notebooks, sharing forums).
Ch 31 runs pages 333 to 340; the epilogue starts on 341. Pending for Ben: the items in the chapter's sourcing
comment.

### Ch 30, Red Alerts (Dec 24, 2026)

Drafted while Ben was away for an hour (he approved web reads ahead of
time). Template-filled like Ch 29: `scripts/chapter_text/ch30_body.md`
and `fill30.py` (checks for every claim), `build.py 30`, figures from
`scripts/figures/ch30_figures.py` (redalerts-outage, -tracking, -ltv),
two tables (incidents and their cost; the detector scorecard).
Simulator: one new option, `economy["sale"]["misconfig"]` (a dict from
calendar day to its own `usd` and `coins`), off by default; the 1,500
player hash is unchanged (a396aa7bb027c6fb). The tracking bug is option A
(Ben, Dec 24: yes), applied to the lake view in `redalerts.py`, not the
simulator. Detectors: daily alarms on totals (DAU or lake revenue below
85% of the same day last week), hourly bands on totals and by platform
(median of the same hour 1 to 3 weeks back, robust spread over the
trailing two weeks, flagged hours replaced in the history so incidents
don't echo, two hours in a row), and calendar bands (same hour 2 and 4
weeks back, the sale cycle) by platform with three checks (the new-install
funnel by platform, coins per dollar on sale purchases, lake against
receipts). A page belongs to the latest incident whose window it starts
in, and only to incidents on its platform. The LTV model is small: first-
week revenue from the first two days, retrained daily on the last 14
matured cohorts, PoissonRegressor on log1p features. Pending for Ben (in
the chapter's sourcing comment): the S2S paragraphs in his voice; Twitch's
five W's; whether taking coins back is a call for the game's leads.
Gemini pass (Dec 24, afternoon): daily reads are stamped with the day's
last hour (a page can't read a day before it's over), so the daily alarm
and the receipts check both page 24 hours into the tracking bug; the text
says the receipts are reconciled daily, as against the stores' daily
sales reports, and could run hourly. Added the change timeline table
(`TIMELINE` in redalerts.py, a decoy matchmaking deploy) and the query
that joins each first page to it; player reports as a detector; an
on-call paragraph; the bridge to Ch 31 names on-call load and burnout.
Ch 30 now fills pages 325 to 332.

### Ch 29, Measuring Live Ops (Dec 24, 2026)

- **Shape (Ben, Dec 23 and 24):** explaining a live game's numbers, three
  questions of rising difficulty (why revenue moved, did a sale add
  anything, who chose the discount), then events and passes, Frontier
  Methods, Try it, and the conclusion. No incidents (Ch 30) and no example
  that makes a real company look bad. Title "Measuring Live Ops"; label
  `sec-live-ops`.
- **Stories:** SOE's Double Station Cash days and the EA subscription
  analysis, in Ben's words; check with Ben that Double Station Cash days
  gave twice the Station Cash per purchase (the text says so). The game in
  the EA story is never named.
- **Simulator:** `economy["sale"]` (Dec 23) gained `horizon` (Dec 24):
  players who have bought on a sale wait only when the next sale starts
  within that many days. Off by default; 1,500 players at seed 4 still
  hash `a396aa7bb027c6fb`. Ch 29's sale is double coins at full price
  (`coins` 2.0, `usd` 1.0), like Double Station Cash, not half price: at
  half price the heaviest spenders bought as often for half the money, so
  sales lost revenue.
- **Code (`code/ch29/liveops.py`):** 200,000 installs of Ch 19's real
  traits arriving every day to day 120 (calendar day 0 is Monday, Jan 5,
  2026; spring forward is day 62, March 8). Sales: four runs on the same
  per-player seeds (no sales; every weekend from day 40 with `wait` 1.5
  and `horizon` 7; the same with no waiting; one weekend in four), cached
  in `out/ch29/cache_<n>_29.npz`. Club: a base run reseeded at each
  player's day 14, then members (installs from day 30, joining by
  log-odds -2.2 + 1.2 per s.d. of log minutes, still playing in week two)
  replayed with 20% off at five lean-in settings (main 0.75). The LTV
  baseline is a Poisson regression on log features trained on installs
  before day 30; a tree ensemble underpredicted the heaviest members by
  about half with so few training installs. Level attempts, not revenue,
  show the daylight saving dip, since one day's revenue is too noisy.
- **Results:** see WALKTHROUGH.md's Chapter 29 section. `fill29.py`
  checks each claim.

### Ch 28, User Acquisition and Attribution (Dec 23, 2026)

- **Ben's story:** he proposed setting the iOS conversion value from
  predicted LTV, updated by real-time MMP callbacks inside the window, on a
  6-bit exponential scale (min $0.05, max $500, 61 steps, CV0 $0, CV1 above
  0 to $0.05) built to scale from hypercasual to slots, IAA and IAP. It
  didn't ship, mainly because ad networks had to work with a custom
  encoding. Frame it as ahead of its time, now good practice; Zynga used
  more basic approaches. Don't describe Zynga's actual CV approach.
- **Due diligence:** no details. Only that cohort curve fitting, rolled up,
  shows how UA pays back over time.
- **Yield curves (Ben):** a linear fit to 1/ROAS, `1/ROAS = a + b x`,
  plotted as `1/(a + b x)`; x is a title's total weekly budget, y ROAS on
  LTV or matured revenue, points from historical weekly budgets; only some
  a, b are viable; an input to budgets, not automation. Present as common
  practice, never as Zynga's. Portfolio split by the closed form.
- **Assumptions (`code/ch28/ua.py`):** 30% opt-in at random; two-day
  window; fine at 50 installs per campaign-day, coarse at 10; incremental
  shares and spend elasticities set per network; 50 geos; 26 weeks of
  spend history.
- **Findings:** calibrating postback values with opted-in players halves
  the error; incrementality flips net_e from best to worst; the ROAS-below-1
  rule cuts everything while the profit point keeps small budgets; the
  fitted point for net_a extrapolates below the data; fitting on attributed
  ROAS overspends.
- **Bug fixed while drafting:** `simdata.py` parsed the network as the
  text before the first underscore, so every network was `net`. Fixed with
  `network_of`; Ch 27's network comparison moved from 17% to 15% (14%
  campaign). It's the chapter's First-Time Pitfall.


### Ch 26, Recommendations and Personalized Offers (Dec 23, 2026)

- **Ben's story (Dec 23):** Landmark's marketplace was basically a
  storefront for UGC, thousands of items, far more expected with EverQuest
  Next. A propensity model per item works for a few dozen items; with a
  large catalog we wanted item similarity for discovery. He built a Mahout
  testbed (user-based CF) and partnered with the game team to put it on
  the game server. Rebuilt today: a two-tower model (as in ad tech and
  fintech; his intent-signals post), player inputs of any shape including
  event sequences (attention pooling, light transformers), vectors in a
  NoSQL lookup for the server, more maintainable than translating queries
  and Java to C++. Ad tech parallel: Snap's ad ranking post; at Chartboost a
  two-tower bid price predictor took hundreds of candidate campaigns to
  dozens. Riot's Your Shop pairs with Landmark.
- **Ben's calls:** UGC decorations (sim only) as the catalog; PyTorch CPU
  in the Docker image (`tools/Dockerfile`, CPU index, torch 2.16.0; the
  image build wasn't tested in the cloud, where the PyTorch index is
  blocked).
- **Simulator:** `sim/gemsim/ugc_store.py`, off by default, run after
  `simulate_player` on its sessions. Items: style (Dirichlet over 8 themes
  from the creator's style), quality, price (0.99 to 4.99), tag right 80%.
  Players: taste Dirichlet(0.4). Utility 6 fit + 0.3 quality - 0.8
  log(price) + 0.8 spend; look then buy (intercepts -2.6, -6.0); one buy a
  visit (the best liked). Visit 35% of session days; theme page 70%: 2 best
  sellers + 4 random from the last 14 days. Random draws keyed by
  (seed, player, day, item) with splitmix64, so recommenders are paired.
- **Building the two-tower model:** three fixes before it learned (all
  noted in `two_tower.py`): unit-scale embeddings feeding ReLU networks
  collapsed every vector to one direction (small init, a linear path beside
  the MLP, lr 5e-3); the bought flag drowned the history; looks at the
  top-sellers slots taught exposure, so targets are theme-page looks and
  purchases ("chosen"). Half-strength logQ; batch 256, 10 epochs. Plain MF
  was the check that found it.
- **Findings (200k):** see WALKTHROUGH. Offline top 4 ranks top sellers and
  CF above the tower (exposure bias: half of logged purchases came from the
  top-sellers slots); theme-page recall and taste fit reverse it. Live,
  revenue added a visitor: top +$0.083, CF
  +$0.159, tower +$0.221, ranked
  +$0.229; ranking adds 25% more purchases (cheaper) and most of the new-decoration
  sales (1,773 against 1,203 with no slots; the tower alone 1,020).
- **First-Time Pitfalls (Ben, Dec 23: "add the pitfalls section if it is
  supported"):** two bullets, the two-tower collapse (caught by plain MF
  and the simulator's fit, not the loss) and the square cost of user-based
  CF (refits took 472 s of the live test, the other runs about 110 s). The
  exposure-biased offline test and half-strength logQ stay in the text,
  not the pitfalls, since the text covers them.
- **Open for Ben:** the Game Watch
  report of the GDC talk (10% more item sales, recommendations beat top
  sellers) is consistent with Ch 7 and not repeated.

### Ch 25, Propensity and Uplift (Dec 23, 2026)

- **Ben's story:** at SOE, subscription discounts served two goals, new
  subscribers and renewals. We built a first-purchase (new subscriber)
  model in house and tested it against Sonamine, mostly by backtesting
  and AUC: slightly better accuracy, no vendor cost. Nick Lim said that was
  expected, since a bespoke model beats a vendor's model built across many
  clients. Same story as Zynga's in-house LTV model (Ch 27). For renewals,
  uplift wasn't possible at first (no data on the intervention), so we
  offered discounts to subscribers most likely to churn, with a random
  holdout. Scaling was hard without knowing whether it cannibalized
  revenue. Once there was offer data, a response model was trained and
  the two were combined with thresholds on each.
- **Ben's calls:** coins, not a subscription, in Gem Garden; random
  holdout; thresholds on each score; mention AutoModel and public cases.
- **Simulator:** `economy["discount"] = dict(days, usd, shift)` in
  `sim/gemsim/play.py`. The buy draw reuses the same random number, so
  paired runs (`reseed` on day 14) differ only by the offer.
- **Findings (400k installs, seed 25):** in-house first-purchase AUC 0.847
  against 0.826. The discount for everyone loses money, mostly on the top
  spend quintile (-$0.52). The lapse rule finds lapsers but the offer can't
  reach them, since it only appears when a player runs out of lives; SOE's
  offers went by email and in game. The response score carries the signal
  (+$0.20 a targeted payer); SOE's order of two stages is about zero, and
  skipping sure things then taking responders is +$0.06. The T-learner
  loses with a 313-player holdout. The text says this plainly and does not
  claim two stages win in Gem Garden.
- **Possible follow-up for Ben:** an offer delivered as a message at
  session start (or by email to lapsed players) would reach the lapsers
  and may reproduce SOE's result. Ask before adding.
- **Restructured (Ben, Dec 23, 10:34 and 10:39):** 8 to 10 pages; build a
  purchase model, then a random sample, then an uplift model, with stage
  diagrams for the uplift approach; quarters instead of months ("it took
  some time to collect response data"). Now 600,000 installs, payers in
  three quarters by install day (days 0 to 9, 10 to 19, 20 to 28; the
  text says the simulator compresses a quarter into ten days of
  installs). Q1: purchase model (who buys again without an offer),
  cross-fit, 30% least likely offered, a fifth held out. Q2: a random half
  of all payers offered. Q3: purchase model trained on payers never
  offered, response model and T-learner (capped revenue, 99th percentile)
  trained on Q2's halves; seven rules graded; uplift and response models
  refit on ten random halves at a quarter, half, and all of Q2.
  `propensity.py --part 0/1` simulates halves in parallel into
  `out/ch25/cache_<n>_<seed>/`; the plain run joins them and fits (80 s).
  Figures: `propensity-stages`, `uplift-model-stages` (diagrams),
  `uplift-refits`, `propensity-deciles` (three scores), `propensity-rules`.
  fill25.py stops with an error if a rerun contradicts the text's claims.
- **Findings (600k):** first purchase 0.839 vendor, 0.858 in house; Q1
  holdout -$0.45 (se 0.27) vs true -$0.03; Q2 random sample +$0.31 (se
  0.30) vs true -$0.04 (top 1% of payers 30% of revenue); Q3: everyone
  +$0.01, purchase model -$0.02, two stages -$0.01, uplift model +$0.19,
  response +$0.31. Refits: uplift model averages $0.00 (-$0.24 to +$0.20),
  no better on smaller samples; response +$0.25 (+$0.18 to +$0.36). The
  text: the reference uplift result was mostly luck; the response model is
  the with-offer half with a cleaner label; keep a random sample running.
  Variants tried in exploration (not in the book): T-learner on purchase
  probability, two-part revenue (P(buy) x spend), transformed outcome,
  slower learners; none averaged above zero at this sample size.

### Ch 24, Economy Design (Dec 22, 2026)

- **Ben's calls (Dec 22):** *Ascend* is the only story (Zynga's Markov
  chains and DCUO excluded); Ben was the analyst who pulled the data
  showing players' items all falling apart so they couldn't progress; the
  game stayed in beta and the team "couldn't get the right feel for the
  economy balance." Rewarded ads simulated only; events and passes
  discussed only (Empires & Puzzles); extra moves in the simulator only;
  lives wired into the simulator's economy. Gemini's suggestions replaced
  by checked sources (footnotes in the chapter).
- **Simulator (`sim/gemsim/play.py`):** `economy` option, off by default
  (base output hash-checked unchanged on 1,500 players), its own stream
  `[seed, k, 24]`: `regen` (session, always, none), `refill_coins`,
  `replay_coins`/`grind_after` (`log.replays`), `extra_moves` (moves,
  coins, win tables, `pack_shift`; `log.extra_moves`), `ad` (watch, usd,
  cap; `log.ads`).
- **Code:** `code/ch24/economy.py` (16 runs of 100,000 hidden installs,
  seed 24; checkpoint `.partial`, resumes); `try 24` at 20,000.
- **Findings (reference):** the session shortcut is within the noise
  (-$0.005, se $0.004); coins pile up (median 6,320 on day 28; 0.4% of
  nonpayers short of a refill); grinding doesn't move revenue but cuts
  week 5 by 2.4 points at 10 coins, through frustration quits (+6.3
  points: replays are lost 45% of the time); one currency earns 4.7x and
  loses 2.6 points of week 5 at 500 coins, and its retention moves 2.3
  points across prices against 0.1 with the timer; the offer earns $1.07
  against $0.48 ($0.80 to $1.48 by pack setting), boredom quits +5.0;
  with it, 6 fewer moves earns $2.52 and keeps more players (6.0% against
  4.5%); the ad loses $0.163 of purchases for $0.004 of ads.
- **Ben's answers (Dec 22, night):** *Ascend* stayed in beta because the
  team never found a balance for a full release (don't call it a failure
  outright); research led to a slower wear rate; one encounter meant as a
  difficulty check and upsell was mostly a churn point; durability blocked
  the classic grind on weaker enemies (Dark Souls teaches this through
  mechanics), and *Ascend* wanted paying to be the way out. The
  out-of-moves purchase is a "desperate buy" (his term), highly effective.
  $10 a thousand for the ad is fine. Flash sales dropped (old school;
  passes are the newer form). Hammers: players use them when close to the
  goal, a precursor to spending; the sim doesn't buy them yet. Empires &
  Puzzles: public record only, plus his account of a $1 million day during
  an event (no public source found; comment in the chapter). Part V is
  about who pays and isn't planned yet, so the lead-in promises nothing
  more.

### Ch 23, Generating Levels (Dec 22, 2026)

- **Ben's calls (Dec 22):** the generator lives in the Rust engine, shared
  by the web game and Python; a "Generate level" button makes a random hard
  level the bot can finish; ProMP-style passes ("first places holes, then
  blockers, added more and more constraints"); the main experiment makes
  levels 51 to 70; compare the design loop with the button's method; the
  targets continue levels 1 to 50's pattern; say "neuroevolution", not
  NEAT; the Zynga funnel is Ben's account (crossbred levels with
  neuroevolution into hundreds of candidates, basic rules such as symmetry
  checks to fewer than 100, then simulated for difficulty). Don't claim
  the team's levels shipped.
- **Engine (`core/src/generate.rs`):** `GenParams` (serde default, so
  partial JSON works), six passes (shape and holes, obstacles below an open
  top band with a 42% gem floor and pods apart, moss, vines, acorns and
  birds, goals and limit), mirrored, candidates redrawn from the next
  stream until one loads and has a legal swap. `tune_moves` sets a limit
  from no-limit bot playouts; `generate_hard` draws `random_hard` settings
  and keeps the first level the skill-1 bot finishes in 15 of 16 games
  and wins 50% to 75% at a 15 to 40 limit (a bug that accepted 0% at the
  clamped 40 was fixed). Three tests; no RULES_VERSION change. Python:
  `generate_level`, `tune_moves`, `generate_hard`; WASM `generateHard`.
- **Web game:** "Generate level" buttons (top bar and title screen); the
  level is id 1000 in the menu ("Generated level"); share links use
  `?gen=<seed>&seed=<board seed>`; replays carry `gen_seed`; generated
  levels pay no first-win reward and keep no progress. Not yet run in a
  browser from the cloud (no wasm32 target); Ben's Docker build is the
  first real run.
- **Fig 23.1:** Ben's level from the button (Dec 22), its seed lost;
  `scripts/figures/ch23_generated_board.py` transcribes it from his
  screenshot and draws it with the real web client and a stand-in engine
  (headless Chrome, playwright). No generator numbers about it exist.
- **Design loop (`code/ch23/design_loop.py`):** targets fit on the
  calibrated players' win rates on levels 1 to 50 (line in level number +
  super-hard step), extended with super hard at 55, 60, 65, 70. Search: 40
  settings x 6 generations, fitness = Ch 18's evaluation function (refit
  on `out/ch18/evaluation_levels.csv`, the reference run) against the
  log moves a level with the target should need at a limit of 25 (a line
  fit on the shipped levels). Rules: mirrored, half playable, at most three
  goals, at least 25% of cells differ from every shipped level. Bots: top
  6, skill-1 bot no limit, 15 of 16. Simulator: 40 games a skill at the
  limit 30, win rate at limit L = share won within L (the bot ignores
  moves left), calibrated attempts' skills (Ch 20's method); quality check
  within 3 points at a limit of 20 to 30, up to three searches. Both sets
  measured at 100 games a skill and put after level 50 (`extend`); six
  runs of 100,000 players (hidden: shipped, loop, button; calibrated:
  loop, button, loop with real boredom), each reduced before the next
  (six together ran out of memory). Search and tables checkpoint to
  `out/ch23/design_loop_stages.pkl`, reused by a rerun with the same
  `--out`. About 35 to 40 minutes.
- **Expansion (Ben, Dec 22: "too short"):** three full-page 3x3 grids
  of eight levels each plus a key, in Ch 21's simple board style
  (`ch23_figures.py`, `fig-pos="p"` so they float to their own pages near
  their text): the button's levels 51 to 58 (bot vs players), eight of
  the loop's (51, 55, 58, 59, 60, 61, 63, 69), and a language model's.
  New sections "Levels from a Language Model" (Todd et al. FDG 2023,
  Word2World 2024, Nasir and Togelius 2023, MarioGPT; MarioGPT moved out of
  Frontier Methods) and "Generating and Testing Together" (Ben's idea:
  interleave generation and playtesting, co-train style; Kartal et al.
  AIIDE 2016, PCGRL, Tanagra AIIDE 2010, a sketch for Gem Garden, no
  numbers). The LLM levels (Ben chose Option A): Claude wrote one reply
  per request in-session, saved without testing or revising
  (`code/ch23/llm/`), graded by `code/ch23/llm_levels.py`; the text calls
  it an illustration, not a measurement. Result: format and rules right,
  difficulty wrong (regular levels far too easy, super hard far too hard).
- **More context (Ben, Dec 22: "a little under a page ... just under 12
  pages"):** "Where Procedural Generation Is Used" (Horizon Zero Dawn's
  placement, Spelunky, the Room 8 manual-craft counterpoint, King's bots
  and designers, modl.ai's Puzzle Maker), "Levels Made by Players" (Super
  Mario Maker's clear check, 26 million SMM2 courses, Team 0% and the
  tool-assisted upload, Mocci and Furia 2025), and Avalon's ~10-move
  difficulty error. No Man's Sky was dropped (the Kotaku source didn't
  support the seed claim). The chapter runs pages 245 to 256, the last
  about 70% full.
- **Bug fixed:** `design_loop.py --out design_loop_try.json` used to
  overwrite the reference levels in `out/ch23/levels_loop/`; the folders
  now take `--out`'s suffix (`levels_loop_try/`).
- **First finding (smoke test):** the button's levels, which the bot wins
  about 60%, are won by the hidden players only a small fraction of the
  time: the bot plays far better than players, so a limit set for the bot
  fits nobody. `generate.rs`'s comment no longer claims the button's
  levels are "hard but fair" for people.

### Ch 22, Bots That Play Like People (Dec 22, 2026)

- **Playtest done (Dec 22, evening):** Ben played the 27 games exactly as
  agreed (no hammer; levels 1 to 10 all won; islands 14 of 17 won). The
  replays are in `playtest/ch22/` (copied from his Downloads, file names
  as the game saves them). Every one replays through the engine to the
  same result. The state hash matches only when the level starts with the
  hammers Ben owned at the time: the web game puts the player's hammer
  count into the level JSON, and the replay doesn't record it. Harmless
  here (no hammer moves); add `hammers` to the replay record before a
  playtest that uses the hammer. Results (out/ch22/humanlike.json, 515
  positions): top 1 greedy 30.1%, greedy + planner 30.6%, imitation 30.3%,
  search 15.1%, typical 11.6%; setup moves a game on the islands, Ben 0.94,
  greedy 0.52, planner 1.13, typical + planner 2.09 (implied setting 0.45);
  sample island 1.25 setup moves a game in the first four plays, 0.50 in
  the last four. The stand-in callout and captions switched off; fill22.py
  now says eight games are too few to call the drop learning, and explains
  the regret weight. Ben (Dec 22, night): he's a casual but seasoned
  player, past level 1,500 in Royal Match, experienced not advanced; on
  the sample island (five colors) he often had one useful move, near the
  top (don't make a thing of it; one short paragraph, with goal-touching
  moves from `boards` in humanlike.json: median 6 against 14 on levels 1
  to 10); he held Rainbows for combos (86 of 104 positions with one on the
  board; greedy fired one alone at 12). The unverified AAAI 2010 paper is
  a workshop paper; not cited (Ben).
- **Download replay on the results card (Ben, Dec 22):** a finished game's
  results card covers the side panel, so "download replay" there couldn't
  be reached (Ben used the browser console during the playtest). The card
  now has a "Download replay" button in local builds (and the public
  build with `?dev`), which turns to "Replay saved ✓" when clicked. Ch 22's
  Try it box points to it.
- **Four additions (Ben, Dec 22: "do all 4"):** (1) the person's win rates
  beside the bots' (islands: Ben 14 of 17, greedy 94%, planner 92%,
  typical 13%, typical + planner 38%; levels 1 to 10 all won, typical 60%);
  (2) "Where the Person and the Bot Disagree": `disagreements()` in
  humanlike.py classifies every position where Ben's move wasn't among
  greedy's tied best (319 of 515) by what each move did
  (@tbl-humanlike-disagree): greedy's best fired or combined power-ups at
  195, Ben left them on the board at 96 and fired a different one at 99,
  and set up a power-up at 11; (3) @fig-humanlike-disagree, four boards of
  one such setup move (sample island, Ben's fourth game, move 10; next
  swap made a power-up reaching 4 goal cells), drawn with the new shared
  `scripts/figures/boards.py` (Ch 21's board drawing, plus a second solid
  orange mark); (4) decision time: the web game's replays now record
  `think_ms` per move (from the board settling to the move) and
  `hammers_start`; humanlike.py's `replay_level` uses `hammers_start`
  when present. The text says this playtest's replays predate it. Also a
  callout, "Move matching at scale" (Ben: dozens of playtesters, or
  sampled replays in a soft launch, to model player behavior directly),
  tied to Ch 5 (replays a separate store), Ch 3 (rules version), and
  Ch 10 (consent and retention).

- **Ben's call (Dec 22):** draft the chapter first, then edit once he has
  played. Until then every Gem Garden number comes from stand-in replays
  (a softmax over move features, `STANDIN` in `code/ch22/humanlike.py`),
  labeled in a callout and on both figures; the callout and captions
  switch off automatically when real replays are used.
- **Story (Ben, Dec 22):** EISBot over three papers (CIG 2009 strategy
  prediction; AIIDE 2011 particle model; AAAI 2012 learning from
  demonstration for GDA), trained on pro replays and top ladder players
  ("expert", A-tier and up), and AIIDE 2010's 73% against the built-in AI
  and 48% of ladder players outranked.
- **Playtest (agreed Dec 22):** 27 games. Playtest island 1 (Ch 21's sample
  island) 8 times; islands 2 to 4 (on levels 24, 9, 40) 3 times each;
    levels 1 to 10 once each. Islands in `engine/levels/playtest/`
  (`code/ch22/playtest_levels.py`), listed after level 50 in every build,
  the public one included since Dec 24 (Ben; `web/src/main.ts`). Replays now carry `saved_at` and a timestamped
  file name, for play order.
- **Engine:** `move_options(g, bot_seed, rollouts, depth)` in bot.rs (read
  only; every legal non-hammer move with score, goal hits, power-up made
  and its reach, setup reach on a blind copy, fires or combines, search
  value; plus the combo planner's, power-up planner's, and search bot's
  choices); Python `Game.move_options`. New test; 13 bot tests and 59 rule
  tests pass; no rules change.
- **Measures:** move matching (ties credited 1/k; top 3 where a bot ranks
  moves); setup detector (no power-up made or fired, and the next move
  makes one reaching more goal cells than any available before); bots on
  the same levels and game seeds, 5 bot seeds each; conditional logit with
  leave-one-game-out. Stand-in reference: see WALKTHROUGH.
- **After the playtest:** put the replays in `playtest/ch22/`, rerun, and
  reread every sentence fill22.py words from the results
  (`planner_effect`, `search_sentence`, `learning_sentence`,
  `imitation_sentence`), the "high estimate" claim about the setting, and
  the comment asking Ben how to describe himself as the playtester.

### Ch 21, Playtesting with Bots (Dec 21, 2026)

- **Ben's direction (Dec 21):** Crazy Cake Swap's lesson is engine parity
  (rules broke for bots where they wouldn't for people), not bot versus
  human behavior. Show the bot's history (goal-greedy, then Ch 12's combo
  planner, then a planner that moves gems so the next move builds a
  power-up), a deep dive on islands with a sample island, and board
  figures of the setup heuristic. Human playtests belong to Ch 22. Monte
  Carlo search went in as a short "perfect player" ceiling (Claude's call).
- **Engine (`core/src/bot.rs`, `game.rs`):** `bot_play_plan(level, seed,
  skill, bot_seed, combo, setup)` returns `PlanStats` (setup_at,
  setup_moves, power_up_moves); `bot_play_search(level, seed, bot_seed,
  rollouts, depth)`; `goal_work_left`. Game gains `goal_cells`, `reseed`,
  `swap_makes_power_up`, `run_lengths` (read-only helpers). The planner
  values a power-up by goal cells its blast reaches (`reach`; `HIT` 3.0),
  makes one now if HIT x reach beats the best ordinary move, else plays the
  setup move whose next power-up reaches most if that's at least two hits
  more (+2 HIT); setup moves are judged on a copy reseeded from the bot's
  own stream (blind to refills; test). `bot_play` and `bot_play_combo`
  unchanged (setup 0 test). Python: `match3.bot_play(..., setup=0.0)`
  returns setup_moves, setup_at, planned_power_ups; `match3.bot_search`.
  No RULES_VERSION change; golden replays unchanged. Not remeasured:
  skill_rates tables (the simulator doesn't use the planner).
- **History told in the text:** the first planner made power-ups whenever
  it could (lost easy levels); the second was gated by value but unaimed
  (islands didn't move); the third aims by reach. Ben: confirm how to
  describe the book's AI-assisted bot building (open item).
- **Code:** `code/ch21/bots.py` (levels from Ch 18's stream; 20 games, 5
  for search capped at 5x the limit; checkpoint `.partial`; `--no-search`,
  `--sample-tries` for `try 21`). Reference run over an hour on two cores.
  One island (index 37, base 26) is never finished by any bot.
- **Numbers (reference):** see WALKTHROUGH. Shipped win at limit: random
  18.6%, greedy 99.8%, search 100%, typical 54.8%, typical + planner
  64.5%. Islands: 0.9%, 49.0%, combos 54.4%, planner 52.2%, both 57.2%,
  search 56.5%, typical 8.1%, typical + planner 14.5%. Rank agreement by
  moves needed (shipped/islands): random 0.64/0.92, greedy 0.58/0.79,
  search 0.36/0.79, typical + planner 0.62/0.90. Sample island: base level
  50, typical 5% to 40% with the planner; sample game seed 281, move 16,
  a Sprinkler tapped into 5 island stones.
- **First ten levels (Dec 21, from the review):** the planner moves the
  typical player from 57% to 68% on levels 1 to 10 at shipped limits
  (level 3, 45% to 80%); the text says Ch 20's tuning may be too generous.
- **For Ch 22:** measure the share of setup moves in human replays of the
  sample island (Ben playtests) and fit the planner's setting to it.

### Ch 20, Tuning Difficulty (Dec 21, 2026)

- **Story (Ben, Dec 21):** Sunset Overdrive's mobs, kept generic: user
  research measured failure rates for small arena encounters in playtests;
  Insomniac's designers changed mob strength and size; Ben mostly observed
  and helped compile the data. The design voices plan put *Game Balance*
  and *Train* here ("Where Tuning Stops"). Dec 24: Train removed from the
  book (Ben: don't mention it anywhere); "Where Tuning Stops" now cites
  *Game Balance* only, edited in both ch20_body.md and the qmd by hand
  (no out/ch20 on either machine, so build.py 20 can't run). Ben, Dec 21: no Romeros-at-UCSC passage in the preface; reference Brenda's book (*Game Balance*) where it fits (Ch 20 done; Ch 24's economy). Level 10 missing 80% at +6 moves is a level that fails a quality check (modify or discard), a check Ch 23's PCG pipeline adds.
- **Engine:** `skill_rates.rs` takes a sixth argument, a move offset for
  every level (at least 5 moves), on the same seeds. Tables at -6, -3, +3,
  +6 in `sim/data/skill_rates_moves.csv` (column `delta`), stamped;
  `gemsim --stamp` now writes that stamp too. Mean win rate 47.8%, 60.1%,
  69.7%, 76.9%, 82.6%.
- **Simulator:** `simulate_player(..., difficulty=dict(extra, win,
  moves_won, dda=...))`, off by default; base output hashed identical
  (1,500 players). Tuned attempts use the given win-rate curve unless the
  attempt is boosted or planning combos (those tables weren't measured with
  offsets). `dda` applies its own tables once a player has lost `after`
  times in a row on a level.
- **Code:** `code/ch20/tuning.py`: live game = Ch 19's REAL traits (seed
  20, 70 days); observed curve (players with 10+ first-week attempts; cells
  under 100 players dropped); experiment by `k % 5`; tuning predicts each
  level's rate from the calibrated sim's own attempts through each table
  and interpolates; tuned limits remeasured with `match3.bot_play`
  (`--games`, 100); paired runs share seeds and traits. About 13 minutes.
- **Findings (reference):** observed week 5 12%, 20%, 24%, 26%, 23%, 11%
  across win-rate bins; experiment 4.3%, 8.5%, 11.5%, 12.0%, 10.8%;
  revenue $1.21 to $0.14 (harder pays more in this simulator: players buy
  refills when out of lives and frustrated; no content to unlock).
  Tuning: +6,+5,+5,+6,+6,+3,+4,+4,-1,+6; days +0.17 predicted, +0.14 with
  real boredom, +0.13 real; boredom quits +0.5 vs +1.0. DDA touches 6.6%
  of attempts, 46% of players: +0.20 days, +1.1 points week 5, -$0.058.
- **For later:** the move-offset tables, like the others, need remeasuring
  after level tuning; the +6 edge left level 10 at 65%.

### Part III wrap-up (Dec 19, 2026, evening)

- Ben approved Ch 15 and 16 as drafted. Ch 15's groups are **personas**
  (segmentation stays the method; Zynga's production story keeps
  "segments"); figure labels and `try 15` output follow. Ch 13's "Keeping
  Humans in the Loop" now tells the Halo 3 sniper rifle story in full
  (Ben: "go all in"), from the GDC Vault overview, David Sirlin's write-up
  (Game Developer, Mar 16, 2010), and Alexx Kay's session notes; it ties
  Griesemer's 10% rule to Ch 17's minimum detectable effect.
- Ch 17's level 12 experiment starts on day 14, as `server/config/v2.json`
  says; numbers refilled from the rerun.
- Ch 17 (Dec 20, Ben: "add it"): new sections "How Many Players a Test
  Needs" (formula; attempts 33,612, active days
  22,266, revenue 976,470 players a group for a 5% change) and "A
  t-Test or a Bootstrap?" (coverage of 95% intervals over 400 reruns at 250,
  1,000, 5,000 a group: revenue t 91.0/93.5/93.5%, bootstrap 85.5/91.0/92.8%;
  attempts about 95%). Lesson: the t-test is the default for differences in
  means; the bootstrap doesn't rescue small samples from long tails; use it
  for estimates without a simple standard error. From
  `code/ch17/planning.py` (`out/ch17/planning.json`); the old claim that
  the bootstrap is safer with a few thousand players was wrong and is gone.

### Ch 17, Experiments (Dec 19, 2026)

- **Ben's decisions and stories:** all in the chapter's top comments
  (opening with Pincus; the staged-rollout section combining the 2014
  Zynga Poker overhaul and the late-2021 Unity move; Twitch's overhaul and
  method; the mobile web chat test, read-only, Twitch's backend as the
  "server"; Chartboost). The ad-frequency test moved to Ch 24.
- **Simulator changes (sim/gemsim/play.py), off by default:**
  `level_change` (a level's extra moves and the win-rate change the bot
  measured, `sim/data/level12_plus3.csv` from `code/ch17/level12_moves.py`,
  1,000 paired games per skill, stamped) and `client` (a build reaching the
  store on a day; eligible players update at a session with chance
  `habit`, from their own stream; with `effect`, attempts per session
  times 1 + lift + novelty x exp(-days/novelty_days)); `Log.updates`.
  Base output hashed identical on 1,500 players.
- **Code:** `code/ch17/experiments.py`, 100,000 installs, seed 4, ten runs
  in memory (base; level12; three pairs reseeded at the release, base_r
  and client_r; base_7 and offer_7 reseeded at day 7, Ch 14's booster).
  Habits: auto-updaters 0.9 a session, others 0.15, auto share rising with
  play_days. Client lift 0.08, novelty 0.25, 3 days. About 16 minutes.
- **Numbers (reference):** level 12 (launch day 14): 3,174 and 3,231 exposed; attempts on
  level 12 true -7.4%, estimate -0.107 vs true -0.095; 14-day
  attempts true -0.26%, MDE 6.6%; peeking 5.2% at end vs
  30% ever; rollout test 1,319, control 16,873, naive 27.8%, DiD
  19.6% (14.2 to 25.2), true 10.8%, placebo +2.59 (0.46 to
  4.72), weeks true 13.4% then 7.1%; booster revenue true
  $-0.078, estimate $-0.075, CUPED width 0.952, attempts CUPED width
  0.871; top 1% = 83.9% of revenue.
- **Ben's answers (Dec 19, evening), applied; chapter marked drafted:**
  keep the rollout overshoot and call out the bias; the July 2017
  overhaul's test was inconclusive and the rollout was a product decision
  (data science recommended building toward the platform's long-term
  goals); Chartboost affinity = advertiser by publisher app matrix from
  the co-installs behind the AdtechBook's GloVe clusters, both over either
  (Jaccard); "overwhelming support" instead of 70%; "late 2021" with no
  "my recollection."
- **Editorial pass (threads):** Ch 5 (exposure event now sent for the
  level 12 experiment), Ch 6 (Twitch mobile web, logged-out users and
  experiment groups), Ch 7 (assigning in two places broke a Twitch test),
  Ch 12 (ship builds to a few players first); Ch 17 ties back to Ch 1 and
  13 (level 12 loop), Ch 9 (golden metric guardrails, Twitch's metric
  counting logged-out viewers), Ch 12 (crash in one build), Ch 14 (booster,
  sleeping dogs), Ch 15 (segments), Ch 16 (champion and challenger, scores
  into experiments).

### Ch 15 and 16 drafts (Dec 19, 2026, Ben away; his plan that morning)

- **Simulator:** `sim/gemsim/cheats.py` (Ch 15): `inject(log, players,
  seed, share)` rewrites players after a run as bots (machine-speed
  moves), double grants (every level_reward paid twice), and tampered
  clients (a first-try win reported at every level they retried; hidden
  attempts and their lost lives dropped); balances recomputed; returns
  labels. Nothing calls it by default. `daily_reward` option in
  `simulate_player` and `gemsim --daily-reward-day N` (Ch 16): coins for
  the first session of each day from day N, by streak
  (`DAILY_REWARD_COINS`), `log.rewards`, a new server event
  `daily_reward_claimed` and coins_changed reason `daily_reward`. Off by
  default; base output byte-identical (1,500 players hashed against the
  old code). `events/validate.py` accepts `feature: simulated`.
- **Engine module:** the cloud venv's `match3` was rules v9; rebuilt with
  maturin at v10 for Ch 15's replay check. The Docker image builds it from
  `engine/`, so no change there.
- **Ch 15 reference (100,000):** segments 43% regulars, 31% quick leavers
  winning, 21% quick leavers stuck, 5% spenders with 98% of revenue;
  silhouette favors k=3 (0.35) over 4 (0.31), ARI 0.99; skill 20%,
  patience 1% explained. Autoencoder (MLP 8-3-8) worst 1%: bots 47%,
  double grants 98%, tampered 8%, 695 of 1,000 flagged fair. Ledger 195 of
  200 double grants (5 never won), speed 200 bots, replay 0 of 298
    tampered wins pass and 300 of 300 honest. Typical players and the
  flag-share curve (0.25% flagged: 90% precision, 38% recall; 5%: 8%,
  65%) added in the expansion. About 3.5 minutes.
- **Ch 16 reference (lake_ch16, 20,000):** 58 features from 6 events,
  64 after the reward (enum values nobody has sent are skipped, so
  coins_changed's daily_reward reason is the sixth new feature); churn
  0.757 to 0.820 with the six, first purchase 0.781 to 0.784; hand-built
  7 features 0.743 churn, 0.708 FP; permutation importance led by the
  daily-reward coin count (0.298), since it counts days played; leak
  0.983 offline against 0.819 live (honest 0.862 and 0.820); 4,233 scores
  published, 73% below 1%. Frames are sorted by install_id so boosted
  trees give the same AUC on every run.
- **Ben's answers (Dec 19, afternoon):** Madden features were game-mode
  frequencies (modes and the PCA triangle's corners from the 2017 post's
  figure); the slots vector was numeric counters, sums, and averages (bet
  size, payouts, RTP); keep the segment names and four segments; Unity's
  Personalized Placements (deprecated, worked until March 31, 2020)
  replaces King in Ch 16; Ch 5's table lists `daily_reward_claimed` as
  "Sim only." The slots autoencoder never went into production but helped the
  game team find new types of problematic users; no need to name the game.
  Still open: "segments" versus "personas."

### Ch 7, The Game Server (Dec 17, 2026)

- **Scope (Ben):** data for Chapters 7 to 10 only, not the whole book.
  Don't add server features for later chapters until they're written.
- **Stack:** Python standard library only (`http.server`
  ThreadingHTTPServer, a route table, SQLite), so the Docker image doesn't
  grow. FastAPI is mentioned in the text, not used. `X-Clock` header =
  simulated time; without it, real time. `python -m server.gemserver`;
  `docker compose run --rm --service-ports server` on port 8081.
- **Authority (Ben):** the server owns coins (paid and earned apart,
  earned spent first; a reversal takes paid coins only, never below
  zero), lives (5, one back per 30 min, lazy regen), and hammers (3 to
  start, +1 per first win, 3 for 600 coins). Industry standard.
  `inventory_changed` stays `source: server`.
- **Refunds (Ben):** keep them general; no industry examples. The fake
  store's rates and delays are made up (`server/gemserver/store.py`:
  refund 4% in 0.5 to 10 days, chargeback 1.5% in 20 to 60 days), deterministic
  from the transaction ID. New contract `purchase_reversed` (tier 1).
- **Collector:** contract checks (events/validate.py), server-set fields
  rejected from clients, server events from clients rejected, dedupe by
  event_id, per-install per-event budgets per minute by the CLIENT's clock
  (heartbeat 10, default 60; by server minute it dropped honest offline
  batches), consent and blocked installs. Server events are checked
  against their contracts too (emit raises on a bad payload).
- **Config:** `server/config/v1.json`, `v2.json` (Jan 19: `level12_moves`,
  10% treatment, 10% control, exposure on first level 12 start).
  `config_version` in the envelope, set by the collector. One assignment
  function, `events/assign.py`.
- **Replay** (`code/ch07/replay_clients.py lake --players 1000 --flood`,
  about 68 s in the cloud, 128 s on Ben's laptop, Dec 18): all payers plus random
  others (seed 7); hello per session; refills and purchases placed just
  before the level start they paid for (the sim stamps actions with server
  lag); 1% of batches resent; 2 of 5 chosen players ask for deletion; MMP
  postbacks to `/mmp/postback`. Grade: coins and lives agree on 948 of 948
  graded installs. Results in `out/ch07/server.json`; figures
  server-flood and server-revenue read it and `lake_server/`.
- **Simulator bug found (decision for Ben):** `sim/gemsim/play.py`'s day
  loop resets `t` to the next day's preferred hour without `max(t, ...)`,
  so late sessions and the next day's interleave (225 of 5,000 installs:
  levels go backward, or an attempt starts before the last one ends). Fixing it changes every simulated number
  in Ch 4 to 10. The replay calls them "tangled", excludes and reports
  them; Ch 7's text tells the story.
- **Simulator vs server:** the sim regenerates lives only at session
  start; the server lazily. The grade compares lost lives and refills.
- **Lake:** `lake_server/` (gitignored, dockerignored), same layout as the
  sim's, so Ch 8's pipeline and Ch 9's metrics run on it unchanged.
  `validate.py lake_server` finds no problems. Ch 10's deletion job is tied
  to `lake_identity`; the server's request queue uses its format.
  `server/check.py` tests hammers, receipts, linking, scores, postbacks,
  and deletion by account, in-process.
- **Hardening (Dec 17, from the rigorous test):** `server/smoke_http.py`
  is a 54-check end-to-end test over real HTTP, against its own fresh
  server or `--url` (the Docker service, started with `--lake lake_smoke`)
  (plumbing errors, ledger rules, store, budget, consent, linking,
  deletion, scores, 200 players on 16 threads, settle). Bad input is a
  400, a bug a 500 that keeps serving; hello rejects non-UUID installs and
  unknown platforms and regenerates lives before answering; a win on a
  level past the next one pays nothing (anomaly `locked_level_win`);
  claimed hammers beyond the wallet are capped (anomaly
  `hammers_overused`); SIGTERM (docker compose stop) flushes like Ctrl+C.
  State survives a restart (dedupe and wallets are in SQLite).
- **SQLite off the Windows mount (Dec 17, Ben's first try 7 ran ~30 min):**
  SQLite on a Docker Desktop bind mount from Windows is ~15x slower. The
  server's database path is `--state` or `$GEMSERVER_STATE_DIR/<lake>.sqlite`
  (default beside the lake); the replay keeps it in the container's temp
  folder, the `server` service in the `server-state` volume. Events still
  go to the lake in the repo. Each request is one SQLite transaction
  (rolled back on a 400).
- **Connection queue (Dec 18, Ben's full test 38 of 39):** Python's HTTP
  server queues only 5 waiting connections, so 16 clients at once through
  Docker Desktop's port forwarding timed out. `request_queue_size = 128`.
  Then 1 of 200 still timed out: the server spoke HTTP/1.0, so every call
  opened a new connection. Now HTTP/1.1 keep-alive with
  `disable_nagle_algorithm` (without it, each kept-alive reply waits
  ~40 ms), and the smoke test keeps one connection per thread. The replay
  went from 85 s to 68 s in the cloud, same results.
  `server/test_ch07.ps1` passes everything else on Ben's laptop in 15
  minutes; try 7 --flood took 255 s there, 128 s after keep-alive.

### Ch 11, The Same Pipeline at Scale (Dec 18, 2026)

- **Opening (Ben, Dec 18):** Windfall Data 2017 to 2018 (Ben corrected
  2016): first hands-on work in production pipeline code; Cloud Dataflow
  on GCP; read raw sources on Cloud Storage instead of waiting for a data
  engineering team, because it was Ben and the CTO; before Spark, now his
  default. GameAnalytics (repo commit March 2018; Game Developer post
  April 1, 2018), built before Zynga (June 2018): a small studio from zero
  to production; Dataflow because fully managed and its parts fit
  (Pub/Sub, BigQuery, GCS sinks); never tested at scale. Windfall today:
  Vertex AI Pipelines; a two-tower model co-trained with conversion and
  amount heads; Spark prep, GPU training, model registry for champion and
  challenger; some pipelines use BigQuery for prep and BigQuery ML to
  score the ONNX model with no Spark and no GPU scoring. Keep Windfall
  general: no clients, data, or results.
- **Code:** `code/ch11/scale.py` (events and bytes per active player-day,
  JSON from a 20,000-row sample per event, busiest minute against the
  day's mean, scaled to 0.1M, 1M, 10M DAU; bronze read by daily runs,
  full against a 3-day window of arrival partitions). `code/ch11/dbt_run.py`
  generates `code/ch11/dbt/models/` from `pipeline.py` and `metrics.py`
  SQL (silver events incremental, `delete+insert` on event_id, window by
  arrival date, an anti-join keeps first copies from before the window),
  generates `models/silver/contracts.yml` from `events/contracts/`
  (unique and not-null event_id, required not-null, enum accepted_values),
  and keeps Ch 10's checks as SQL tests in `dbt/tests/`. It builds through
  the day before the last N arrival days, adds N incremental runs, and
  compares every gold and silver table with the scripts' (EXCEPT ALL).
  dbt-core 1.12.8 and dbt-duckdb 1.12.0 pinned in tools/requirements.txt
  (checked with pip check in Python 3.11): **rebuild the image**.
- **Numbers:** 31,281,435 events, 583,287 active player-days, 53.6 events,
  29.5 KB JSON, 4.7 KB Parquet per player-day, peak minute 1.78x; 93 GB
  against 10.9 GB over 61 days (8.5x; 43x on the last day). dbt on
  `lake_ref_messy`: 14 models, 76 tests, all pass, all 12 tables equal to
  the scripts'; arrivals reach back up to 12 event dates, 14 days.
- **Expansion (Ben, Dec 18: "Doing 1, 2, and 4, plus a short version of
  3"; he has no schema-break story, so none is told):** sections "When the
  Schema Changes" and "Backfills" (with a short orchestration passage),
  and a lineage paragraph in the dbt section.
  - `code/ch11/schema_change.py <lake>` hard-links bronze into
    `<lake>_schema/` (gitignored), rewrites `level_end` from arrival day 35
    (additive `hints_shown`) and day 45 (`win` renamed `won`,
    `schema_version` 2) for 50% of installs by `hash(install_id)`, and
    measures silver with the first file's schema against `union_by_name`,
    the win rate ignoring and reading the version, and dbt's contract test
    (`--select level_end --indirect-selection cautious`). Writes
    `out/ch11/schema_<lake>.json`; the backfill estimate reads
    `scale_lake_ref.json`. Reference numbers (`lake_ref_messy`): hints in
    silver on 826,849 attempts and absent with the first file's schema;
    win rate after Feb 19 66.7% true, 33.8% ignoring the version, 66.7%
    by version; 252,320 rows outside the contract; 23 arrival days since
    the rename, about 1,083 GB at 10M DAU against 17 TB a year.
  - Ch 8's pipeline reads bronze with `union_by_name = true` (gold
    unchanged on the 5,000 lake); Ch 8's listing and bullets say so.
  - `dbt_run.py` declares bronze as dbt sources (`models/silver/bronze.yml`,
    `external_location`), so dbt's lineage equals Ch 10's: 26 edges in
    both (18 before, missing bronze to silver). `rerun_check` hashes every
    table, reruns the last day, and compares: none of 14 changed.
  - Sources: Square Enix's mutating JSON schemas post (Feb 26, 2018),
    DuckDB's "Combining Schemas", Airflow's "Dag Runs".
- **Open for Ben:** whether the equivalents table should stay (product
  names age); the Netflix Games session page no longer resolves (moved to
  Appendix B as listed).

### Ch 14, Retention and Churn (Dec 18, 2026)

- **Opening (Ben, Dec 18):** at SOE, Sonamine was the churn vendor; Ben
  built the in-house replacement, deployed in DC Universe Online. The
  churn model chose who got subscription discount offers (email and
  in-game messages), with a membership conversion model to skip players
  likely to renew anyway ("a simplified uplift model"). Public sources:
  the 2017 Game Developer post (Ben owned the DCUO churn model; best
  productizing experience) and the UCSC CMPM 146 lecture slides (weekly
  target lists, persuadables, control and test, incremental revenue).
  Nothing public about emails or Sonamine; that's Ben's account.
  AutoModel: only churn, first purchase, repeat purchase (Ben); full story
  in Ch 16. Madden: only what's in the paper (Ben: no deployment).
- **Simulator changes (sim/gemsim/play.py), off by default:** `offer`, a
  dict (`days` from install day, `refills` free refills a day, `ease`
  added to effective skill), and `reseed` (day from install, seed): the
  player's RNG restarts from that seed that day, so paired runs with and
  without the offer share history and luck. Verified the base run is
  byte-identical without them (3,000 players hashed against the old file).
- **Code:** `code/ch14/retention.py` runs the reference players (100,000,
  seed 4, sample 0, rules v10) in memory 11 times: base, easier and harder
  (shift -/+0.05 from day 0), and 4 replicate pairs with and without the
  offer (easier levels, ease 0.10, days 7 to 20). About 13 minutes, peak
  about 4.5 GB. Population for labels, model, and targeting: installs with
  35 days of data that played on days 4 to 6 (30,994). Pilot = installs to
  day 14, half offered at random (replicate 1), T-learner with boosted
  trees; targeted = later installs (12,980), 10% per rule.
- **Numbers (reference):** label precision 70%, 91%, 98%, 99.5% for 3, 7,
  14, 28 idle days (2,905 on a break at 3 days); churn AUC 0.733 logistic,
  0.757 boosted trees, lift 2.7, against truth (quit by day 21) 0.603;
  drivers: in-sample correlation 0.63, sessions +0.31 and win rate -0.56
  days per SD; easier: model -0.07, true -0.05; harder: model 0.00, true
  -0.08; offer by reason: frustration +0.80, boredom -1.24; rules:
  everyone -0.31, random -0.37, top churn -0.32 (60% already gone), likely
  to come back -0.29, predicted uplift +0.39; pilot -0.32; revenue -$0.15
  a player for everyone, -$0.17 for the uplift rule.
- **The offer is a start booster (Ben, Dec 18: "do a hose and a
  rainbow"; Royal Match has pre-level boosters placed at random):** every
  level the player starts on days 7 to 20 begins with a Garden Hose and a
  Rainbow on the board. Engine: optional level field `start_powerups`
  (hose, sprinkler, rainbow, butterfly; up to 6), placed on plain gems
  (not moss, vines, or obstacles) with the game's RNG after the deal;
  levels without it are unchanged (no RULES_VERSION bump; golden replays
  pass; new test `start_powerups_replace_plain_gems`; 63 tests). Measured
  with `skill_rates.rs` (new 4th argument, `hose,rainbow`, same seeds) into
  `sim/data/skill_rates_boost.csv` (8 minutes on 2 cores; stamp file too,
  and `gemsim --stamp` now writes both): mean win rate 69.7% to 79.6%,
  about +18 points at skill 0.2 down to +2 at 0.8. The simulator uses the
  boosted table during the offer (`offer["start_powerups"]`). Earlier
  versions tried: free refills (+0.05 days, cut revenue) and a skill bump
  of 0.10 ("easier levels"), which Ben replaced since a real game can't
  raise a player's skill.

- **Ch 14 follow-ups (Ben, Dec 18):** opening says DCUO was the first time
  Ben put an ML model into production that changed what players
  experienced; `try 14` stays at 20,000 installs with the note that the
  uplift rule loses days there. Left for later chapters: events as
  re-engagement and the post-event hangover (Ch 29); logging who got an
  offer with `experiment_exposure` (Ch 17); start boosters in the web game
  and store (Ch 24).

### Ch 12, combos (Dec 18, 2026)

- **Why (Ben, Dec 18):** players in Gem Garden need to learn to combine
  power-ups, sometimes with moves that don't help the goal but bring two
  power-ups together; the Sunset Overdrive story (learning traversal
  moves, measured by the interactions players used, not areas reached).
- **Engine:** `bot_play_combo(level, seed, skill, bot_seed, combo)` in
  `core/src/bot.rs`; `bot_play` is it with combo 0 and plays exactly as
  before (test). On a share `combo` of moves (its own random stream) the
  planner combines two adjacent power-ups if any, else plays the gem swap
  that brings two power-ups closest (ties by goal score), never firing a
  lone power-up while waiting; otherwise the bot plays as usual. It judges
  setup moves by the board after the whole move (a small peek at refills,
  documented). `Game::power_up_cells()` added (reads only). Three new
  tests; 66 pass; golden replays unchanged. Python: `match3.bot_play(...,
  combo=0.0)`. `skill_rates.rs` takes combo as a fifth argument (`-` as
  start for none).
- **Table:** `sim/data/skill_rates_combo.csv` at combo 0.5
  (`COMBO_SETTING` in play.py), 100 games, same skills and seeds, about 5
  minutes on 2 cores; stamped (`gemsim --stamp` writes it too). Mean win
  rate 69.7% to 86.3%; at skill 0.2, 51.7% to 79.8%; at 0.8, 97.2% to
  98.0%. Pilot at combo 1: skill 0.2 from 56% to 90%.
- **Simulator:** `simulate_player(..., combos=dict(seed, never=0.3,
  median=40, spread=0.8))`, off by default: 30% never learn; the rest
  learn on an attempt with a per-player chance set so half have learned
  after `median` attempts times a lognormal factor; own random stream
  ([seed, player, 12]); learned players use the combo table and played
  attempts plan combos; truth gains `combo_learned_attempt` and
  `combo_never` only with the option. Base output byte-identical
  (1,500 players, sample 0.02, hashed against the old code).
- **First result (4,000 players, 60 days):** 28% learn (median attempt 15
  among them). Learners' frustration quits 17.3% to 2.5%, boredom quits
  19.5% to 45.4% (the simulator's boredom from easy first-try wins), so
  overall quits rise slightly and revenue falls ($0.41 to $0.23 a player).
  Ben chose 0.2 (Dec 18); table remeasured at 0.2: mean win rate 69.7%
  to 77.6%, skill 0.2 51.7% to 65.7%, 0.8 97.2% to 97.6%. 4,000 players:
  learners clear 87.0 levels against 79.6 without combos, frustration
  quits 17.3% to 9.3%, boredom 19.5% to 29.3%.
- `match3.bot_play` also returns `power_ups_made`, `power_ups_fired`, and
  `combos` (a replay of the bot's moves), the playtest build's detail.
- **Ch 12 draft (Dec 18, Ben away: "start draft when ready"):** simulator
  options added, off by default, base output unchanged (hash check):
  `crash=dict(seed, levels, p, frustration)` (a level start crashes, logged
  in `log.crashes`, session ends) and `keep_playing` (a playtest: the quit
  draw still happens, the player never quits). `code/ch12/ftue.py`:
  release run (100,000, seed 4, combos on, bug in build 1.1.0 from install
  day 14 on made-up "phone C", p 0.7 at level 3), the bug's players rerun
  without it, everyone rerun without learning, and a 400-player week-long
  playtest with sample 1.0 and keep_playing (bot_play's power-up counts
  captured by wrapping `Levels.play`). About 11 minutes. Reference: see
  WALKTHROUGH. Ch 13's drop-off table is referenced, not repeated. Not
  done (Ben's rule on ripples): the lake writer still has one app version
  and one device per platform.
- **For level tuning later (Ben, Dec 18):** tuning will add more
  obstacles so levels take more moves; in those more constrained boards
  combos are harder to set up. Remeasure skill_rates_combo.csv after
  tuning; the gain from learning combos will likely shrink.

### Threads from Ch 1 (Dec 17, 2026)

Ch 1 opens with Ben's dissertation: EISBot, mining Brood War replays of
players like Flash, AIIDE and IEEE CIG papers, meeting Michael John at FDG
2010 (Asilomar), the 2010 EA internship, and AlphaStar's *Nature* citation
(moved from the preface). Four threads run from it, woven lightly, about
six touchpoints, not every chapter:

1. Replays as data (Ch 3, 10, 19, 22).
2. The evolving metagame as a model for drift (Ch 14, 29).
3. Hand-authored behavior combined with learning (Ch 20, 21, 23, 26).
4. A bot that beat its author but was far from pro, the gap between bots
   and real players (Ch 4, 19, 21, 22).

The arc runs from AI that plays a game to AI that builds, tunes, and
personalizes one; the conclusion (Ch 33) closes it. Wired so far: Ch 3
(pointer back to Ch 1), Ch 4 (thread 4 paragraph), Ch 10 (replays clause),
and planning notes in Ch 14, 19 to 23, 26, 29, and 33. Chapters 5 to 9
have their own stories and don't need it.

### Ch 10, Governance: Lineage, Quality, and Privacy (Dec 17, 2026)

- **Opening (Ben):** a career of privacy rule changes, all toward more
  protection. Windfall Data (fintech, net worth of every US household):
  CCPA proposed late 2017 (initiative language approved Dec 18, 2017),
  signed June 28, 2018, in force Jan 1, 2020; the team started building
  for it while Ben was there, mostly data engineering; Ben left before it
  took effect, so claim nothing about final compliance. Zynga from mid-2018,
  tail end of GDPR. Ad tech from 2020: OpenRTB privacy fields (device lmt,
  dnt; regs coppa, gdpr, us_privacy; user consent). Chartboost when ATT
  arrived (Apr 2021, "mostly removed IDFA as an identifier"). Aarki leaned
  on contextual signals for iOS; cite Aarki's Oct 2025 post as Aarki's
  published approach. Analysts consume the privacy systems engineering
  builds. SKAN conversion values (Zynga) go to Ch 28.
- **Madden (Ben):** EA internship (the IAAI 2011 retention paper). Ben's
  balance deck used a play dictionary from an earlier build; the game team
  caught it on review; no effect on the game. Ian Cummings's Twitter list
  (Kotaku, Dec 22, 2010) came from data Ben pulled; "Cougar Cross" may have
  been renamed Titans Cross. Zynga: telemetry specs in Google Sheets
  drifted from the implementation.
- **Minecraft (Ben):** Ben was on Microsoft Studios' central analytics
  team supporting the XBLA portfolio, not the Minecraft team. He pulled
  the one billion hours milestone (PlayXBLA, Apr 12, 2013), from platform
  data. Platform logged sessions at launch (even on a crash); telemetry
  cached and sent every few minutes; funnel findings were limited. Fix:
  Xbox One event-based stats. A separate, non-public data issue from that
  period is not to be described (Ben).
- **Device graphs:** public sources only, nothing first person, no link to
  colleagues' past employers (Alphonso NYT Dec 28, 2017; AdExchanger 2019;
  Vizio FTC 2017; Texas suits Dec 15, 2025, Samsung Feb 2026 and LG May 11,
  2026 settlements; Apple fingerprinting; Adjust rejections).
- **Code:** `build.py` (silver, gold, player_days), `lineage.py` (parses
  Ch 8 and 9 SQL; 15 jobs, 25 tables, 23 with player IDs; replays are
  outside SQL), `quality.py` (20 checks; `--stale-levels N` builds the
  level dictionary from an older definition), `deletion.py` (simulates the
  server's queue: 1% delete, 1% withdraw, assumptions; `--queue` stops
  after queuing; resolves with Ch 6's map, rewrites bronze, rebuilds,
  scans, cleans replays, logs counts without IDs, grades against truth).
  sqlglot is pinned in tools/requirements.txt: **rebuild the image**
  (`docker compose build sim`).
- **Ch 8 change:** the first run of the checks on the identity lake found
  `gold.installs` missing $1,242.00 of $10,163.06 from 145 payers who
  declined analytics (no client install event). `GOLD_INSTALLS` now
  unions server-only payers (install_date NULL). Verified identical output
  on the 5,000-install lake; reference lakes have every player consenting.
- **Numbers (30,000 people):** 19 of 20 checks pass, failing on 16,679
  gameplay events after withdrawals; stale 40-level dictionary: 816
  levels, 43.9% of attempts (721,954 of 1,643,651); 300 deletions (26
  account, 274 install) to 367 installs, 51 with more than one; before:
  77,688 bronze, 95,456 silver, 1,802 gold, 165 replay rows; 165 replay
  rows after rebuild, then clean; 392 true installs, 25 missed (13
  reinstalls, 12 first installs), 16 requests incomplete; 34 s; 20 of 20
  pass after.

### Ch 9, Core Metrics and the Dashboard (Dec 17, 2026)

- **Opening (Ben):** Mark Pincus's "golden metric" at Zynga, one atomic
  action per title (hands played in Poker, moves in Words With Friends),
  the yardstick for A/B tests in EOS (Experimentation and Optimization
  Service; cite Dhawan's project page and US Patent 9,737,815, not the
  engineer's portfolio site). Twitch: five-minute plays (Twitch blog
  2015, Mixpanel). EA: session days (UK Parliament testimony, June 19,
  2019; FUT Lunar New Year rewards); Ben argues it was a golden metric.
  No public source says "golden metric" for Zynga. A proxy-statement
  claim about EA session days in executive bonuses did not check out
  (the 2024 proxy measures play time); don't use it.
- **Dashboards (Ben):** broad strokes only, no timeline. Tableau (MS,
  SOE standardized dashboards, Zynga EDA), R/R Markdown/Shiny at EA (not
  recommended), Mode at Twitch (query visible; Tableau hid it),
  Databricks dashboards at Zynga, Redash at Aarki, now Claude (the
  AdtechBook DSP console). SOE built the dashboards; the meetings talk
  came after the Daybreak rename. Ops metrics: short, engineering-owned;
  Grafana, Google Cloud Monitoring (formerly Stackdriver), Datadog.
- **Code:** `METRICS` dict (SQL over `gold/player_days`, one row per
  install per day with a heartbeat or purchase), `metric_query()`, MAU
  and cohort retention apart, user walk with an add-up check, golden
  candidates graded by AUC against truth (still playing at day 30).
  STORE_FEE = 0.30 is an assumption. The dashboard defaults to the last
  day of installs (Feb 3), because the simulator stops installs after
  30 days. DuckDB 2.0: DATE + BIGINT fails, so day_n is cast to INTEGER.
- **Findings:** session days in week 1 best predicts still playing at day
  30 (AUC 0.723), revenue near chance (0.506); Gem Garden's golden metric
  stays level attempts per DAU, with session days alongside.

### Ch 8, The Lake (Dec 17, 2026)

- **Opening story (Ben, Dec 17):** Battlefield 1's open beta (Aug 30 to
  Sep 8, 2016, 13.2 million players; launch Oct 21). The DS team needed
  beta data to tune the matchmaking model; the raw logs were in Pond
  (Hadoop, Hive); analytics wrote the HiveQL and a separate data
  engineering team reviewed and promoted it into the SQL data warehouse
  (don't name Teradata: EA was migrating warehouses). It took executive
  escalation. Ben "observed" the tuning and was involved in the
  escalation; he didn't write the HiveQL. Keep the model general (no
  EOMM). Treat the review team fairly: the review had good reasons.
- **Arc:** the gap at Microsoft (2013, Cosmos to SQL Server), EA (2016),
  and Zynga (2018, the count table inside Vertica with a few weeks of
  history); three shifts that closed it (interactive compute: Hive,
  Spark, Databricks, Riot and Zynga in 2017, Aarki on open-source Spark;
  storage separate from compute: Redshift RA3, Zynga's GAM301; catalogs
  and lineage: Hive Metastore to Unity Catalog, EA's Glue catalog);
  then the medallion layers and Gem Garden's lake.
- **Code:** `code/ch08/pipeline.py` (silver per event with `QUALIFY`
  dedup and payload flattening, event date from the client clock with a
  sanity check; silver sessions and attempts; gold `daily`, `levels`,
  `installs`; lateness and truth checks), `code/ch08/mess.py` (copies
  bronze with 4% of sessions sent late, lognormal delay median 6 h, and
  1% retries; assumptions, constants at the top). `try 8` runs both.
  DuckDB casts timestamps to dates in the machine's time zone: every
  connection sets `TimeZone = 'UTC'` (found on a Pacific-time machine;
  it's a pitfall in the chapter). Gold rounds money and averages so
  reruns match exactly.
- **Numbers** come from the 100,000-install lake (seed 4) and its messy
  copy; `out/ch08/pipeline_<lake>.json`. Fill script was ad hoc; to
  refresh, rerun both and update the chapter by hand.
- **Open for Ben:** the year of Databricks's lineage announcement
  ("The Platform Evolution of Game Analytics" is April 8, 2018, found
  Dec 18); whether the
  "four eras" summary of that post is fair.

### Public web build of the game (Dec 15, 2026)

Ben's call: the game is published with the book at
**https://bgweber.github.io/GameDataBook/play/**, so readers can play
without Docker; the developer tools are hidden unless the URL has `?dev`.

- **Workflow:** `.github/workflows/build-and-publish.yml`, `html` job (push
  to `main`). After `quarto render --to html` it installs Rust with the
  wasm32 target (cached by Swatinem/rust-cache), installs the wasm-bindgen
  CLI matching `engine/Cargo.lock` (skipped if the cached one matches),
  runs `npm ci`, `npm run wasm`, and `npm run build` in `web/` with
  `VITE_PUBLIC_BUILD=1`, and copies `web/dist` to `_book/play` before the
  Pages upload. One Pages site per repo, so the game must stay in this
  workflow; a separate deploy would replace the book.
- **Client:** `web/vite.config.ts` uses `base: "./"`, so one build works at
  a server's root (Docker) and in a subfolder. `VITE_PUBLIC_BUILD=1` (in
  `main.ts`, `PUBLIC_BUILD` and `DEV_TOOLS`) hides `#dev-tools` (last move's
  events, identity, seed, share and replay links) unless `?dev`, renames
  the panel "Settings", shows a link back to the book on the title screen,
  and keeps `&dev` in share links. Local and Docker builds are unchanged.
- **Telemetry:** the web client sends none, so the public build collects
  nothing. When client telemetry lands (Ch 7), add a flag that's off in the
  public build, and ask for consent (Ch 6, Ch 10).
- **Tested** in the cloud with the recorded-replay stand-in for the WASM
  engine (no wasm32 target here): served from `/GameDataBook/play/`, no
  failed requests or console errors, dev tools hidden and shown with
  `?dev`. The first real WASM build happens on GitHub.
- **Docs:** README ("Play the game" and the status line), preface, and the
  Ch 1 and Ch 2 Status lines point to the URL first, Docker second.
- Also fixed: the title screen's "How to play" said the Sprinkler soaks a
  3x3 area; it's 5x5 (`BOMB_RADIUS` 2).

### Chapter order change (Dec 15, 2026)

From Gemini's review, accepted by Claude under Ben's "review and
incorporate": Experiments moves to the end of Part III, and Calibrating the
Simulator moves before Tuning Difficulty, so the player model is validated
before anything is tuned against it. Only chapters 17 to 24 changed:

| New | Chapter | Old |
|---|---|---|
| 17 | Experiments (now Part III) | 24 |
| 18 | Measuring Difficulty | 17 |
| 19 | Calibrating the Simulator | 22 |
| 20 | Tuning Difficulty | 18 |
| 21 | Playtesting with Bots | 19 |
| 22 | Bots That Play Like People | 20 |
| 23 | Generating Levels | 21 |
| 24 | Economy Design | 23 |

Files were renamed, footnote labels in those chapters renumbered (c24- to
c17- and so on), and current references updated. **Log entries above and
below this one, written before Dec 15, use the old numbers.** Cross-references
in chapters are by `@sec-` label, so they didn't change.

### Book plan after the reader review (Dec 15, 2026)

Ben shared a 3-star review of another free-to-play analytics book (outdated
on privacy and attribution, missing passes and live events, live ops
underweighted, no ML). Ben's calls: don't add a pass or events to Gem
Garden, discuss them (Empires & Puzzles as the example); privacy is a
thread, not the default; live ops plan is Claude's call (one chapter,
threaded); add a dynamic pricing section on what's legal (surveillance
pricing laws); mention LLM-written bots. Written into OUTLINE.md ("Threads")
and the planning notes and sources of chapters 6, 7, 8, 9, 10, 14, 17, 21,
24, 26, 28, 29 and 30 (new numbers). Legal facts are as of December 2026; recheck when
drafting.

### Figures added Dec 16 (evening)

- Ch 1's "What you'll build" (@fig-what-you-build) is now the systems map
  (`assets/book-systems.png`, from `scripts/figures/ch01_systems_figure.py`):
  engine, client, simulator, bots, game server, MMP, lake with truth
  tables, and what reads the lake, with chapter numbers. It replaced
  `assets/simulated-data-flow.png`, deleted with its SVG in the Dec 21
  cleanup.
- Ch 6 has @fig-identity-lifecycles (illustrative; `id_lifecycles()` in
  `scripts/figures/ch06_figures.py`): eight kinds of players over time, from
  never signing in to a shared tablet and declining analytics, and how the
  identity map counts each.

### Identity layer (Dec 16, 2026)

`sim/gemsim/identity.py`, on with `python -m sim.gemsim --identity` (and
`--identity-scale` to multiply the reinstall, browser, and storage-reset
rates). Off by default: with it off the writer's output is byte-for-byte
what it was before (checked by running old and new code on 300 players and
comparing every table), so the main `lake/` behind Ch 4 and 5 keeps one
install per person. It draws from its own random stream
(`default_rng([seed, 6, chunk])`), so turning it on changes the IDs on
events, not what players do.

- Per person, session by session: reinstalls (35% of sessions after a 3+
  day break, 0.2% of others), a browser as a second device (12% of people
  with 5+ sessions, then 35% of sessions), browser storage resets (half of
  browser sessions after 7+ idle days; 85% sign in again, else the browser
  is dropped), sign-in (50% of payers at first purchase, 12% of others at a
  random session, 70% again after a reinstall), iOS ATT opt-in 30% (the MMP
  then recognizes a reinstalled device: same `mmp_device_id`), analytics
  consent 70% in GB, DE, PL, ES (decliners' client events and attribution
  are dropped; server events stay). Parameters in `PARAMS`; Ch 6 states
  them as assumptions.
- Simplifications (stated in Ch 6): reinstalls keep progress, lives, and
  coins (as if restored by platform cloud save); browser players always sign
  in; a cleared browser is signed in again or dropped, never restarted.
- Writes `account_linked` (provider `apple` for iOS, `google` for Android
  and web; `apple` added to the contract), one `install` per install ID,
  `attribution` per mobile install (reinstalls organic), `seq` per install
  ID, and `truth/identity.parquet` (install to person, reason, account, MMP
  ID, consent) and `truth/sessions.parquet` (every session, including
  people who declined analytics).
- **Decision for Ben:** whether the main lake should turn identity on once
  Ch 8 and 9 need it. That would change Ch 4 and 5's numbers (more install
  IDs, per-install seq), so it's off until then.
- Ch 6's numbers: the template and fill script were in the cloud session's
  /tmp; to refresh, rerun `code/ch06/identity_metrics.py lake_identity` and
  update the numbers by hand from `out/ch06/identity.json` (every number in
  the chapter maps to a key there).

### Player simulator (Dec 14, 2026)

One simulator, two speeds, one bot (Ben agreed the design Dec 14):

- **The bot** is in the engine, `engine/core/src/bot.rs` (`bot_play`,
  `bot_score`): with probability *skill* it looks one move ahead over all
  legal non-hammer moves and scores only the move's **first cascade** (a
  cloned Game carries the RNG, so scoring more sees future refills);
  otherwise a random move. Python: `match3.bot_play(level, seed, skill,
  bot_seed)`.
- **Fast speed:** `engine/core/examples/skill_rates.rs` measures win rates
  by level and skill (100 games x 50 levels x skills 0, 0.1, ..., 0.6, 0.8,
  1) into `sim/data/skill_rates.csv`. Run from `engine/`:
  `cargo run --release --example skill_rates levels 100 0,0.1,0.2,0.3,0.4,0.5,0.6,0.8,1 > ../sim/data/skill_rates.csv`,
  then `python -m gemsim --stamp` in `sim/`. The skills every 0.1 to 0.6
  matter: with only every 0.2, linear interpolation under the concave curve
  made the table 1.4 points too hard (found by the played-attempt check).
- **Stamp:** `skill_rates.stamp.json` holds the rules version and a hash of
  the level files; gemsim refuses to run when they don't match.
- **Slow speed:** `--sample` (default 0.01) plays that share of attempts
  move by move with the same bot at the player's skill. They get real seeds,
  scores, and goals; replays go to `lake/replays/replays.parquet`, and
  `lake/replays/calibration.json` compares played vs table win rates.
- **seq and sessions (Dec 16):** every client event (install, heartbeat,
  level_start, level_end) gets `seq`, a per-install counter in time order
  (at the same instant an attempt's end comes before the next start), and
  `client_session_id`, a random UUID per simulated session, like the web
  game's new ID per page load (`ClientOrder` in `sim/gemsim/lake.py`).
  Server events get neither; `events/validate.py` now checks both rules.
  The install day's first session now starts at the install (it used to
  wait for the player's usual hour, leaving installs hours before any
  play), which moved Ch 4's numbers slightly.
- **Run:** `cd sim && python -m gemsim --installs 100000 --out ../lake`
  (about 28 minutes, ~2.8 GB), then from the root `code/ch04/population.py`,
  `grid_check.py`, `one_player.py`, `trace_player.py` (re-simulates that
  player with `simulate_player(..., trace=[])` to record F, B and the quit
  chance), `bot_speed.py`, `churn.py` (all take `lake`), and
  `sweep.py` (table only, ~1 minute), then `scripts/figures/ch04_figures.py`.
  `lake/` and `out/` are gitignored. Packages: `sim/requirements.txt`.
- **Ch 4 figures (Dec 14 pass):** 9 figures, all from
  `scripts/figures/ch04_figures.py`: two diagrams (sim-architecture,
  sim-session-flow) and data figures (sim-win-heatmap, sim-two-speeds,
  sim-population, sim-sweet-spot, sim-one-player, sim-retention-truth,
  sim-churn-model).

### Where we stopped (Dec 12, 2026)

Dec 12: all ten board mechanics from `engine/MECHANICS.md` are built.
**Rules v7** (`engine/RULES.md` is the spec; 51 engine tests pass, golden
replays regenerated). The level set is back to **10 showcase levels** for
testing the mechanics (Ben: "mostly end game levels... don't worry about
difficulty tuning"); the tuned 200-level curve is archived in
`engine/levels/curve/` with its `difficulty.csv`
(`python engine/levels/make_levels.py --curve` rebuilds it there;
without the flag it writes the 10 showcase levels).

| Level | Name | Shows | Moves | Random-bot win rate |
|---|---|---|---|---|
| 1 | Woodpile | Logs (1-3 hits) | 40 | 100% |
| 2 | Rock garden | Stones | 45 | 94% |
| 3 | Seed beds | Seed Pods | 40 | 100% |
| 4 | Flower bed | Flowers | 40 | 100% |
| 5 | Planters | Planter Boxes | 40 | 100% |
| 6 | Thorny path | Thorny Vines, Stones | 45 | 100% |
| 7 | Acorn drop | Acorns, Logs | 40 | 70% |
| 8 | Weed patch | Weeds | 40 | 88% |
| 9 | Storm front | Storm Clouds, Logs | 35 | 96% |
| 10 | The whole garden | Everything | 55 | 91% |

Decisions (Claude's calls under Ben's go-ahead; reverse any of them):

- **Log** (Ben's tree log, for the box mechanic) and **Stone** (Ben: loses
  health only to power-up clears) replace the roadmap's Crate and Geode.
  Both take 1 to 3 hits. A Stone takes hits from blasts only, and the
  Hammer counts as a blast.
- **Jelly is shown as Moss** in the game; the engine and level format keep
  `jelly`, `J` and `K`.
- An obstacle takes **at most one hit per cascade**, however many matches
  and blasts reach it. A Planter Box takes one hit for the whole box.
- **Gravity, v7:** gems fall straight down past holes but stop at
  obstacles and pinned (vined) gems; new gems spawn at the top of each
  column; cells nothing can reach from above fill by **diagonal slides**.
  That's what makes clearing obstacles open up room to match (Ben: players
  should progress by clearing tiles to make room).
- **Seed Pod:** the last hit bursts the 3x3 around it, which clears in the
  next cascade. **Flower:** one petal per color 0-3 by adjacent matches; a
  blast opens the first closed petal.
- **Weeds** grow onto one neighboring plain gem after any move that hit no
  weed. **Storm Clouds** count down from the level's `storm_moves`
  (default 10); one reaching 0 loses the level ("The storm broke").
  **Hummingbirds** hop to a random gem cell after each move (from the
  game's RNG, so replays hold) and are caught by an adjacent match or a
  blast.
- **Acorns** never match and can't be cleared or hammered; they're
  collected on reaching the bottom playable cell of their column (marked
  on the board). Shuffles move only plain, unpinned gems.
- **Butterfly targets:** obstacles score higher when a goal counts them,
  birds highest with a catch goal; acorns are never targets.
- New goals: break obstacles, collect acorns, catch hummingbirds (plus
  clear moss and collect a color). Telemetry contracts don't name these
  goal keys yet; add them when Ch 5 is next revised.
- Art: each obstacle sits on a colored plate that fills its cell (wood,
  stone gray, pod green, petal cream, weed green) so it never reads as a
  gem; dots or petals show health; all original drawing, no image files.
  Checked by filming recorded engine events per level headlessly.

- **Lives (Ben, Dec 12 playtest):** playing a level is free; losing it,
  or quitting after the first move, costs a life. Quitting covers a
  restart, New board, switching level, the menu, and closing the game
  mid-level (charged on the next load). Leaving before the first move is
  free (Claude's call). Leaving mid-level asks first ("Leave this level?
  You'll lose a life"). You still need a life to start a level.
- **Falls are slower (Ben):** gems accelerate down and bounce a little on
  landing, lowest first in each column, so big clears take a moment to
  rain down.
- **Bug fixed (Dec 12 playtest):** a gem stuck mid-fall, an empty cell and
  a frozen board, all one bug. The engine collects an acorn between two
  refills of one cascade; the board drew both refills as one batch and
  removed the wrong sprite, and the crash stalled every later animation.
  The board now lands each refill before the acorn leaves. Safety nets:
  a failed or hung animation (30 s) no longer freezes the board, which
  then snaps to the engine's state; the end-of-move check also replaces
  lost sprites and removes stray ones. `engine/core/examples/gap_check.rs`
  confirms the engine never leaves a fillable cell empty.

- **Butterfly takeoff (Ben, Dec 12):** a Butterfly always clears 12, 3, 6
  and 9 o'clock around itself and then flies, however it's set off (tap,
  combo, or a blast in a chain); the Rainbow swarm is the one exception.
  The engine already did this; the board now shows those four tiles
  clearing at takeoff instead of after the landing.

- **Clears follow their blasts (Ben, Dec 12: "tighter, more intuitive and
  cohesive"):** every tile pops the moment its effect reaches it, not all
  at once at the end. Matches pop at once and crack obstacles beside them;
  a hose sprays out both ways from itself (34 ms a cell); a Sprinkler
  splashes, then spreads one ring at a time (the 5x5 combo gets a bigger
  splash); a Rainbow flares and sends a beam to each gem it takes, nearest
  first; a Butterfly clears its plus at takeoff and its target on landing.
  A power-up hit by another goes off when the blast reaches it, so chains
  ripple outward. Obstacles take their hit when the blast arrives. Moss
  puffs as a layer breaks. Timing constants sit at the top of
  `web/src/board.ts`.
- **Storm Cloud readability (Ben asked "what's the 12?"):** a bigger dark
  cloud with the moves left in it and a lightning bolt; it turns red and
  shakes at 3 or fewer; the goals panel adds "⚡ Storm breaks in N moves"
  (pulsing red at 3 or fewer).

- **Three music tracks (Ben, Dec 12), one picked at random per session:**
  "First Frost" (the original winter loop), "Greenhouse Morning" (brighter,
  86 BPM, a rolling thumb-piano arpeggio, shaker) and "Moonlit Pond" (slow,
  62 BPM, B minor, glassy pads, sparse celesta, rain drops, a heartbeat
  kick). All in D major or B minor so the pentatonic effects stay in key.
  Hovering the music button shows the track's name. All original, all
  synthesized in `web/src/audio.ts`. "Greenhouse Morning" is the rhythmic
  one (Ben asked for one): 88 BPM swung lo-fi groove, syncopated kick, soft
  claps on 2 and 4, sixteenth hats, a bass locked to the kick, off-beat
  thumb piano. Per-song levels even out loudness (measured from
  recordings: 1, 1.5, 1.65).
- **Jukebox (Ben):** a CD button (simple line drawing) left of the music button plays the
  next song in a fixed order (First Frost, Greenhouse Morning, Moonlit
  Pond, repeat) with a short crossfade, shows "♪ name" for a moment, and
  turns the music on if it was off. The first song each session is still
  random.

- **Polish pass (Ben, Dec 12: "feel like a professionally made game"):**
  three rounds, each filmed headlessly. Look: gems with a shadow, a
  lighter top facet and gloss; cells with a lip for depth on a soil-dark
  bed in a beveled wood frame; a round moves badge, goals as icon cards
  showing what's left, boosters with count bubbles; help and developer
  tools (fast animations, event log, identity, seed) folded into two
  disclosures. Feel: a level-intro banner with the goals; collected pieces
  (gems of a collect color, moss layers, obstacles, acorns, birds) arc to
  their goal card, which ticks down and bumps as each lands; praise words
  for cascades 2-5+ ("Sweet!", "Lovely!", "Blooming!", "Garden party!", and
  one more "!" for every cascade past the fifth, Ben's call)
  with a chime; a "5 moves left!" banner; the moves counter drops the
  moment you move; the score rolls up; a ring and sparkles when a
  power-up forms; an idle glint on resting gems; buttons squash when
  pressed. Results: the gems do a wave on a win, then a card with a
  ribbon title, the goals, rays and confetti (a plain card on a loss).
  Long chains speed up after the third cascade (to 45% at most), and the
  animation safety net scales with the number of cascades. Tagline and
  help now say moss, not jelly.

- **Moss colors (Ben: hard to see 1 vs 2 deep):** thin moss is gold,
  thick moss is a deep rust with a second inner ring, so both stand out on
  the green cells and from each other. The goal icon matches. Praise words
  are half the size they were (27-32 px).

- **Every level's board is its goal (Ben, Dec 12):** whatever a level puts
  on the board to clear is one of its goals: moss means a clear-moss goal,
  any obstacle or vines a clear-obstacles goal, every acorn and every
  hummingbird counted. `make_levels.py` adds missing goals for every level
  it writes (showcase and curve), and the engine test
  `every_level_has_a_goal_for_what_is_on_its_board` fails on any level that
  breaks the rule. Level 10 gained its moss goal (random bot still wins 90%).

- **50 mechanics levels (Ben, Dec 12: "a good mix of mechanics and hard to
  really hard"):** the playable set is now 50 generated levels
  (`python engine/levels/make_levels.py`; table in
  `engine/levels/difficulty.csv`). Each mixes 2 to 5 of the eleven board
  mechanics (2 on levels 1-8, up to 5 from 39), rotated so each appears in
  16 or 17 levels; boards are mirrored left to right. Tiers: hard, with
  super hard every 5th level and for 41-50. Move limits come from a target
  random-bot win rate, about 45% at level 1 down to 8% at 50, dipping every
  5th and 10th level; levels too hard near the target get less on the
  board, too easy ones a color to collect. Storm timers are about 60% of
  the move limit so storms matter. Measured at the final limits, 49 of 50
  are within 6 points of their target (level 10 sits at the 15-move floor,
  37% vs 28%). A human beats the random bot by a wide margin; these are
  the yardstick, not the player's win rate.
- The 10 showcase levels moved to `engine/levels/showcase/`
  (`make_levels.py --showcase`); the engine tests and golden replays use
  them as fixed fixtures, so regenerating the playable levels never breaks
  a replay. `levels_load` checks both sets.
- **New rule, found by the 50 levels:** if the board can't be played at
  all even after a shuffle (no swap, no power-up, no hammer; weeds grew
  over it), the level is lost ("The garden is overgrown", `stuck` in the
  view). Before, the game softlocked. The state hash only includes it when
  set, so all existing replays still verify; no rules-version bump.
  `level_stats` now falls back to taps and hammers when no swap exists.

- **Six songs, each longer (Ben, Dec 12):** added "Seed Catalog" (jazzy,
  80 BPM: swung electric piano, walking bass, brushes and ride),
  "Lantern Walk" (68 BPM: music box over warm strings) and "Harvest
  Festival" (100 BPM: marimba, stomp and clap, hand drums). Every song is
  now arranged in 16-bar sections played in a form such as A B A~ B+ A:
  A and B are two chord progressions, "~" a breakdown without drums, "+"
  a lift with an extra bell line, with a short fill into each section; a
  loop runs about 3.5 to 5 minutes. Loudness matched from recordings
  (levels 1 to 1.75). The jukebox order is the list order in `audio.ts`.
- **Polish, round 2 (Ben):** (a level-map grid on the title screen was
  tried and removed at Ben's call; the dropdown stays.) Gems rain
  into the board at the start of a level, bottom rows first (a move waits
  for it). Every pop-up window bounces in the same way. After a loss, "Try
  again" is the main button.

- **Vertical-slice touches (Dec 12, Ben: "do the changes now"):**
  - Telemetry: `level_end.result` gains `storm` and `stuck`;
    `goals_remaining` keys are moss, obstacles, acorns, hummingbirds and
    a gem color by name. `lives_changed` follows today's lives rule:
    reasons `level_lost` and `level_quit` replace `level_start` and
    `level_won`. Chapter 5's text, example, contract excerpt and the
    attempt-events figure (the life is now taken at the loss, 214 s)
    match; the figure's tick labels sit on white chips.
  - First-time tips (`web/src/tips.ts`): the first time a board shows a
    mechanic the player hasn't seen, a "New in this level" card explains
    it in one line with a drawing; seen tips are kept per player, and
    "Show the mechanic tips again" in Settings resets them.
  - (A shaded, hatched cue on empty cells nothing can reach was tried and
    removed at Ben's call: keep it minimal, players will understand.)
  - Phones: the board scales to the screen (touch input maps through the
    scale), the header wraps under the corner buttons, pop-up cards fit,
    and very small phones get a tighter wallet. Checked at 360, 390, 768
    and 1280 px wide with no sideways scrolling.

- **Sprinkler 5x5, rules v8 (Ben, Dec 13):** a Sprinkler clears the 5x5
  around it (3x3 through v7), and Sprinkler + Sprinkler the 7x7 around
  the cell the Sprinkler is dragged into (5x5 through v7), so the combo
  stays a step above a single one and below the Rainbow combos. Tests
  rewritten, golden replays regenerated, RULES.md and the board's splash
  sizes updated, Chapter 5's example event says rules_version 8.
- **Variable board heights (Ben, Dec 13):** levels are always 9 wide and
  8 to 11 tall. The generator picks a height from the level's mechanics:
  acorns, weeds and storms lean tall (room to work, longer drops), stones
  and vines short and tight, the rest mostly 9. The 50 came out 6 at 8
  rows, 21 at 9, 12 at 10, 11 at 11 (`rows` column in difficulty.csv).
  Eight new mirrored hole designs use the space (twin ponds, funnel, arch,
  ledges, columns, keyhole, diamond, steps), alongside the older ones made
  height-aware; the showcase and curve sets still build exactly as before.
  Re-tuned: 48 of 50 within 6 points of target (level 4 at 55% vs 44%,
  level 10 at the 15-move floor). The engine test now requires 9 wide and
  8 to 11 tall. The web board shrinks to fit the window's height as well
  as its width.

- **Goal cards per obstacle kind (Ben, Dec 13):** the engine keeps one
  "clear the obstacles" goal, but the game shows a card for each kind on
  the board at the start (logs, stones, seed pods, flowers, planter boxes,
  weeds, vines), drawn like the board, with how many are left (a planter
  box counts once); collected pieces fly to their own card. Telemetry's
  `goals_remaining` uses the same per-kind keys.
- **Board size is set in code (`fitBoard` in main.ts):** beside the panel
  on wide screens and short enough for the window, full width on phones.
  The CSS fit from Dec 13 broke on high-DPI and scaled screens (the panel
  dropped below the board), so it's gone.

- **Drag to swap, reworked (Ben, Dec 15, screenshot):** the drag used to
  stop with both gems leaning 40% toward each other, and a swap was
  committed once the pointer moved about a third of a cell. Now the gem
  follows the pointer along the drag's main axis all the way into the
  neighbor's cell (`Board.drag(a, b, t)`, t from 0 to 1, the neighbor
  sliding the other way), and nothing is decided until release: past
  halfway (`SWAP_AT` 0.5) it's a swap, at halfway or less both gems glide
  home and no move is used. Dragging back below halfway undoes it. A
  release off the board uses the same rule; a lost drag (blur, pointer
  cancel, a mouse moving with no button) still reverts. A swap past halfway
  that makes no match still bounces back, with no move used. Click-click
  swapping is unchanged (no revert: the second click plays it). Tested in
  the cloud with the stand-in engine: 30%, 80% back to 30%, and 50%
  releases revert; 55% and 80% swap; a drag clamps at one cell;
  click-click swaps.
  A revert on release plays an eraser scrub (`sfx.revert()`: three short
  band-passed noise strokes, back and forth, over a faint 750 Hz rub);
  silent for wiggles under 15% of a cell (Ben, Dec 15).
  A legal swap (it matches, or it's a power-up swap, per
  `engine.legalSwaps()`, read once per press) locks in at 75% of a cell
  (`LOCK_AT`): both gems snap the rest of the way with a small pop (1.05x), a
  thin, soft gold outline (2.5 px, 75% alpha; Ben asked for subtler) marks both cells (`Board.lockIn`), and `sfx.lock()` clicks.
  Releasing plays the swap. Dragging back under 60% (`UNLOCK_AT`) or toward
  another neighbor unlocks it and the gem follows the pointer again. Swaps
  that make no match never lock (Ben, Dec 15). Tested with the stand-in
  engine: 70% no lock; 78% snaps to 1.0 with the outline; 65% stays locked;
  55% unlocks; 90% locks again and release plays 1 move; an illegal drag
  at 85% doesn't lock.
- **Input bugs fixed (Ben's "combo chain without touching", Dec 13):** a
  drag that ended without a swap (released off the board, dragged back, or
  a release the browser never reported) left its tile selected, so the
  next tap on a neighbor played a swap, and with two power-ups a combo.
  Now only a plain tap on a gem leaves it selected; any other ending
  clears the selection; a mouse moving with no button held, a window blur
  or a pointer cancel drops a stuck drag. A tap on a power-up always fires
  it (no click-click swap into one; drag instead). A press next to the
  selection is the second click only if released without moving; if it
  moves, it's a drag from that gem. Tapping the selected gem again
  deselects it (Ben: he plays by clicking one tile, then a neighbor).
  Checked with 11 scripted mouse tests (the old code failed 4, including
  Ben's exact case) and about 200 random clicks and drags compared
  against a model of these rules, with no mismatch. The engine itself never
  combines without a swap (0 in 5,457 simulated moves).
- **Why long chains still happen:** with 4 colors, most power-ups come
  from chain reactions, not the player's match (1.29 vs 0.17 a move on
  level 6). Ben keeps 4 colors on hard levels; super-hard levels, and any
  level still too easy with a full collect goal, use 5 (0.42 a move).
  Collect goals are capped at 50.
- **Acorns drop in during play (Ben, Dec 13):** a level's `acorn_drops`
  acorns arrive from the top as gems refill (while some are left to come
  and fewer than two are on the board, a new tile is an acorn 1 time in
  8, from the game's RNG); the goal counts placed plus dropped. Acorn
  levels now place 1 or 2 and drop 1 to 3. `Spawned` gains `special` (only
  for an acorn); levels without drops play and hash exactly as before, so
  golden replays didn't change. Test: `acorns_arrive_from_the_top_during_play`.
- Levels re-tuned: 49 of 50 within 6 points of target (level 41 is the
  hardest, 10% vs 25% at the 60-move cap); 20 levels use 5 colors.

- **The 50 walled levels (Ben, Dec 13: "more blockers ... constrained and
  then open up ... combines most mechanics ... 20 to 30 moves ... tune
  later"):** the playable set is now `make_levels.py` (default, `walls()`).
  Each board has an open band of 3 or 4 rows at the top where gems arrive,
  then a field of obstacles in bands, 2x2 chambers, pillars or a
  checkerboard, with gem pockets among them, so there's always a match
  beside a wall and breaking walls opens the board up (median 29% of cells
  start as obstacles, before moss, vines and other pieces). Levels 1-11
  each feature one mechanic on a base of logs (logs, moss, stones, seed
  pods, vines, planters, flowers, acorns, weeds, hummingbirds, storms),
  12-25 pair them, 26-40 use 3 or 4, 41-50 five or six. Move limits run 30
  down to 20 (two fewer every 5th level). Sizing is deliberately loose: a
  level thins a little only if the random bot almost never wins in the
  limit, and grows denser if the bot wins most games; 11 levels are ones
  the bot almost never wins at 20-22 moves. Tune with playtests. 5 colors on
  every 10th level and 45-50. `difficulty.csv` records rows, moves, the bot's
  win rate at the limit and the share of cells blocked.
- The previous 50 (variable heights, mixed mechanics) are kept in
  `engine/levels/mix/` (`make_levels.py --mix`), checked by the engine tests
  like the showcase set. New example `level_check` confirms each level can
  deal an opening board with a legal swap.

- **Smarter Butterfly, rules v9 (Ben, Dec 13: "the AI of the butterfly
  ... not too helpful"):** the old targeting preferred the toughest
  obstacles (score rose with hits left), aimed a carried hose or Sprinkler
  as a single hit, and ignored storms and acorns. Now each cell has a value
  for one hit there (`butterfly_value` in game.rs; the table is in
  RULES.md): a storm about to break first, then hummingbirds, finishing
  blows on obstacles (seed pods and stones extra, weeds before they
  spread), vines, moss, the collect color, the gem under an acorn. A
  carried hose or Sprinkler lands where its whole blast is worth most.
  Tests: finishing blow beats a fresh stone, a near storm beats an
  obstacle, a carried hose lands in the row with most to break. On the 50
  walled levels 84% of lone Butterflies land on something a goal counts;
  the random bot's average win rate rose from 32% to 35%. Golden replays
  regenerated; Chapter 5's example says rules_version 9.
- **Seed pod bursts clear before gravity, rules v10 (Ben, Dec 18: a
  Sprinkler fired during the refill on a Pixel 9a):** through v9 a broken
  pod marked its 3x3 *cells* to clear next cascade, after gravity and
  refill, so a power-up that fell into those cells fired with nothing
  touching it. `engine/core/examples/orphan_fire.rs` found it: in 116,914
  random-bot moves, 406 power-ups fired in a cascade with no match, all
  after a burst, 250 of them having fallen into the burst area. Fix (Ben
  chose option 1): the burst clears in the same cascade, before gravity,
  in a loop in `step` (a burst can fire power-ups and break more pods);
  obstacles hit earlier in the cascade aren't hit again, and power-ups
  created this cascade stay protected. After the fix, 0 in 117,378 moves.
  New test `no_power_up_fires_in_a_cascade_without_a_match`; the seed pod
  test now expects the burst in cascade 1. Golden replays regenerated,
  `sim/data/skill_rates.csv` re-measured and stamped at v10 (only the 17
  levels with seed pods changed; the skill bot's mean win rate across the
  table went from 71.4% to 69.7%, and levels 4, 23, 26, and 28 fell 7 to 9
  points, because a burst no longer also clears the gems that fell in), and the
  hard-coded version bumped in `sim/gemsim/lake.py`, `server/gemserver/app.py`,
  `server/check.py`, `server/smoke_http.py`, `code/ch07/replay_clients.py`.
  Not redone (Ben: rebuild rule-dependent figures near the end): chapter
  numbers and figures measured at v9, and Ch 5's example event, which says
  rules_version 9.
- **Board size limit (Ben):** always 9 columns, 8 to 11 rows (already
  enforced by `levels_load`; every set complies).
- **The levels are deliberately untuned (Ben, Dec 13):** the walled 50 are
  the book's "before". Difficulty tuning is a large part of the book (bots,
  then playtest and telemetry data), so don't tighten levels by feel.

- **One top bar (Ben, Dec 13: "collapse the top row ... not two rows"):**
  wallet, level controls and the music/sound buttons share one row
  (`#topbar` in index.html; the header moved out of `#game`). On the
  title screen the level controls are hidden. Below 1360px wide the
  "Gem Garden" name drops out of the bar; below 1060px the controls wrap
  to a second row. The wallet and sound buttons stay above dialogs; the
  level controls stay under them. `fitBoard` now measures the board's top
  instead of assuming 150px.

- **First tuning pass (Ben, Dec 13: "50 levels with all of the mechanics
  ... 20 to 30 moves ... completion rate 50-70% in aggregate ... we aren't
  locking mechanics or levels yet"; no automated playtester yet):**
  - The untuned walled 50 are kept in `engine/levels/untuned/` (with their
    csv) as the book's "before".
  - Stand-in for a person: the random bot made `SKILL = 1.6` times as
    efficient (a person with L moves ~ the bot with 1.6 L; storm timers
    are stretched the same way when measuring). A guess, to be replaced
    by a value fitted to playtests and telemetry.
  - Plan per level: win rate 0.75 falling to 0.63 on regular levels, 0.45
    on super-hard; move limit 22 rising to 28 (+2 on super-hard). The
    generator resizes each level (density, then hits per piece, then moss
    thickness) until the limit for its planned rate is within 2 moves of
    plan, keeps the closest of up to 14 tries, then sets the limit (20-30).
  - Generator fixes found on the way: seed pods in a wall chain-burst the
    whole wall in one move, so pods stand apart, at most 6 a level; a
    flower costs about four logs, so flowers go in a quarter as often.
  - Result (`difficulty.csv`, new columns planned_win, predicted_win,
    predicted_median_moves, scale): predicted completion 67% overall (74%
    regular, 41% super-hard), limits 20-30 (mean 24.5), 45 of 50 levels
    with a predicted median of 15-30 moves. Off plan: 12, 19, 33 too easy
    (limit already at 20); 20 (weed+moss) and 48 (weeds) too hard even at
    the smallest size: weeds are the first mechanic to look at.

- **Clearer hint (Ben, Dec 14: "barely visible ... unclear which piece"):**
  the hint was a faint dark tint under the gems. Now both gems get a
  pulsing white ring with a dark green edge, drawn above the pieces (it
  shows on grass, gold moss and wood), and the two gems nudge toward each
  other twice every 1.4 s. Any press clears it and puts the gems back
  (`Board.showHint`).

- **No speed-up on long chains (Ben, Dec 14: "the speed up ruins the flow
  of the game"):** falls used to get 12% faster per cascade from the third
  (down to 45%). Every cascade now falls at full speed. The move watchdog
  (15 s + 4 s a cascade) still leaves plenty of room.

- **No Hint button; goal tips (Ben, Dec 14):** the hint shows by itself
  after 6 s without a move, so the button is gone. Resting the pointer on
  a goal card (or tapping it, which focuses it) shows a short tip: how
  many are left, and how to clear that piece (`GOAL_HOW` in main.ts; it
  follows RULES.md; one short line each, Ben: "more concise"). Tips show only in the side
  panel, not on the level banner or the results screen.

- **Gem stuck leaning into a log (Ben, Dec 14, screenshot):** dragging a
  gem toward an obstacle previewed a swap with it; the engine rejected it,
  and `Board.bump` returned early because the obstacle cell has no gem
  sprite, so the gem was never put back. Fixed both ends: drags and
  click-click swaps only target gems without an obstacle, and `bump`
  nudges whichever sprites exist and always ends with both home.

- **Stuck-gem sweep (Ben, Dec 14: "check for other possible stuck gem
  states"):** a gesture fuzzer in the scene harness (taps, drags into
  obstacles, partial drags, releases off the board or outside the window,
  window blur, pokes during the level intro) found gems left half-lifted
  (scale 1.12, nothing selected) after 15 of 150 gestures. Cause: starting
  any tween stopped all of a sprite's tweens, so a move home killed a
  running scale-back (and a lift killed a move home). Fixes:
  - tweens are per property: a new tween takes over only the properties
    it animates; `stopTweens(obj, props)` stops just those;
  - no input while the gems rain in at a level's start (grabbing one
    mid-fall froze it above its cell);
  - a swap that can't be played (level just ended) sends both gems home;
    a release while busy undoes the drag preview;
  - safety net: once a second while idle, `Board.tidy` puts back any gem
    resting off its cell and logs a warning (should never fire).
  After: 0 stuck gems and 0 safety-net fires in 160 fuzzed gestures.
  `window.gemGarden.speed(k)` slows animations k times (for screenshots).
- **Power-ups form from their match (Ben, Dec 14):** a match that makes a
  power-up no longer pops in place: its gems slide into the cell where the
  power-up appears, shrinking as they go (farther gems take a little
  longer), then the power-up pops in with its ring and sparkles
  (`Board.animMerge`). Power-ups made by a Rainbow combo appear as before.

- **README refresh (Ben, Dec 14):** new `assets/gameplay.png` (level 42
  after one move: logs, seed pods, flowers, a planter box, acorns, a storm
  cloud, a hose; taken from the real engine's recorded play, since the
  cloud workspace can't build the WASM target); the play section names
  the power-ups, obstacles, goals, lives and store as they are now; new
  "From play to analytics" section with `assets/simulated-data-flow.svg`.
  RULES.md: board size now 9 wide x 8-11 tall, and the 5-color table
  (purple triangle on super-hard levels; orange only for experiments).
  The figure's target band (40-70%) is illustrative; the first tuning pass
  aimed at 50-70% overall.

- **Chapter cleanup (Ben, Dec 14):**
  - Undrafted chapters (2, 4, 6-12, 14-26, 28-33) are placeholders: a
    "Coming soon" note naming the chapter's question, the Sources list
    (Ben's work first), and the old coverage list and Try-It plan kept in
    a hidden `<!-- Planning notes -->` comment for drafting.
  - Drafted chapters brought up to rules v9: Ch 3 reran its numbers on the
    current engine (Rust ~440 and Python ~300 random-bot games a second on
    level 1; drift experiment on levels 1-3: refill change breaks every
    game, Butterfly tie change 94% at move 8 by the median, Rainbow tie
    change 4.5%; the golden replays catch refill at move 1 and Butterfly
    at move 10, and the Rainbow change passes all 57 tests).
    `scripts/figures/ch03_drift.py` patches the new refill loop
    (`for r in (0..=low).rev()`) and labels the Butterfly; the figure is
    regenerated. Game terms in the text: moss, Butterfly, Rainbow,
    power-ups. Ch 1 caption and alt text describe the new level-42
    screenshot. Ch 5 says extra moves are designed but not in the game.
  - Copyedit: serial commas, colons only before lists, shorter
    Conclusions. Still open in the text: the HTML notes for Ben.

- **Ch 2 drafted (Dec 14).** Sections: Why Match-3; The Board and a Move;
  Power-Ups (table; the rules we decided differently: placement,
  protection, Butterfly aim, 5x5 Sprinkler); Levels, Goals, and Obstacles
  (layout format, goals, pieces table with the kind of difficulty each
  adds, complexity staircase); A Small Economy; Rules Apart from
  Rendering; Following One Move (real engine events, level 1 seed 1, swap
  (2,0)-(2,1): a vertical 4 makes a row hose and hits two logs, 12
  events); First-Time Pitfalls (from this month's real bugs); Try it
  (edit a level; set BOMB_RADIUS to 1 and two tests fail: the 5x5 rule
  test and the golden replays at move 20 of replay 1). Sources: two
  PocketGamer.biz articles (John Davies, Jan 16, 2026; Fish 3.0 with
  Alena Rybik, Dec 4, 2025), Walsh and Guala et al. on NP-hardness, 80.lv.
  Open for Ben (HTML comments): Crazy Cake Swap level-generation details;
  Rule Sets A/B/C (A presumably Royal Match); whether Royal Match blasts
  new power-ups; the reason for the 5x5 Sprinkler.
  Figures (Dec 14, `scripts/figures/ch02_figures.py`): Figure 2.1
  `power-up-combos` (what each power-up and combo clears, from RULES.md
  sizes; targets and colors illustrative) and Figure 2.2
  `level-file-to-board` (level 42's layout beside the board the game
  draws, seed 11). The board image `assets/level-042-board.png` is a
  capture of the web client at the level's start, with the hint and idle
  sparkles switched off; the script's docstring says how to recapture it.

- **Layout pass (Ben, Dec 14):** no "First draft" callouts. No paragraph
  in running text (preface, index, drafted chapters, captions, placeholder
  notes, glossary, Appendix B prose) ends with a one-word last line in the
  PDF: about 40 rewrites, mostly a few words trimmed. Citations in Sources
  lists and Further Reading are left as published. Placeholder notes now
  read "It takes up one question: ... It draws on the sources below." Fixed
  a stray "[htbp]" under Table 27.2: Quarto rewraps raw LaTeX tables that
  carry a `tbl-` label, so don't give `\begin{table}` a placement option.
  To recheck after edits, render the PDF and scan it with PyMuPDF for
  single-word body-text lines that end a paragraph.
- **ChatGPT review of Part I and the TOC (Dec 16), applied:** Ch 3 adds
  determinism versus correctness to "Golden Replays" (replays lock in
  behavior; rule tests check it's right). Ch 4 adds: the bot's skill is a setting, not human
  skill; the simulated calendar is arbitrary; @tbl-sim-io, what the
  simulator reads and writes; and the three kinds of knowledge (simulator,
  game, analyst). Ch 2 adds @fig-level-progression (moves by level, pieces
  by level, from scripts/figures/ch02_figures.py::level_progression, which
  also writes out/ch02/progression.json) and corrects the staircase text:
  levels 1 to 11 bring in ten of the eleven pieces (level 7 adds none), the
  flower arrives at level 19, and later levels mix one to seven pieces (it
  said two to six). Preface: one positioning paragraph (free-to-play live
  service, not matchmaking, esports, or console and PC development in the
  same depth). Planning notes in Ch 14, 17, 19 to 23, 25, 26 and three new
  threads in OUTLINE.md (ground truth, the analytics loop, the shared
  engine). TOC unchanged: the review's possible bots-before-tuning swap was
  declined, and Ch 20 and 21 notes explain the order.
- **ChatGPT review of Parts I and II (Dec 18), applied (Ben: "do 1-6"):**
  the browser game sends no telemetry, now said the same way in the front
  page, preface, Ch 1 (Fig 1.5 redrawn: no client-to-server arrow, the
  simulator plays through the server), and Ch 7 (it had said the local
  build asks for consent and sends events; it doesn't); Ch 4
  @tbl-sim-validity (correctness, statistical fidelity, behavioral
  fidelity, predictive validity); preface @tbl-reference-runs (100,000,
  messy copy, 30,000 identity, 5,000 exercise) and the "Today" paragraph
  rewritten; Ch 9 net is before refunds and chargebacks; Ch 10
  @tbl-gov-four-removals (deletion, withdrawal, retention expiry,
  anonymization) with GDPR Recital 26; Ch 11 says it scales the design,
  not a deployment. Declined: a mechanics table (Ch 2 has one), a local
  vs production lake table (Ch 11's equivalents table), a Part II
  checkpoint page. Later: mark truth tables in pipeline figures at the
  figure rebuild; use the simulator to show where models fail, in Parts
  III to V.
- **Numbered lists (Dec 16):** seven numbered lists (two each in Ch 1, Ch 5,
  and Ch 13, one in Ch 2) had been merged into one paragraph each ("1. A 2. B
  3. C" on running lines), so the PDF printed them as one item. Cause: a
  reflow script that skipped bullets but not "1." items. Fixed in Ch 1, 2,
  5, and 13 (whitespace only). When rewrapping prose, leave any block that
  starts with "1. " alone, and keep each item on its own line with a
  three-space hanging indent.

Next: Ben playtests the 50 levels; then rebuild the 200-level curve with
the obstacles mixed in (the old curve's late levels were mostly jelly),
rerun Ch 3 on v7, and write Ch 2.

### Earlier: Dec 11, end of session

Dec 11: Ben playtested in Docker on Windows and the game works ("we have a
game now"). Built today: rules v6 (Rainbow + Butterfly swarm, power-ups
never match), Hammer inventory, synthesized audio, Butterfly (was Daisy),
plain hose and sprinkler tiles, prism Rainbow, swaps on release with
drag-back undo (a power-up fires only on a press and release on its own
tile), and a Windows line-ending fix in the Dockerfile. Ben commits on
branch `matching`, then merges to `main` (which publishes the web
edition). Next: combo screen shake, clearer Sprinkler water, then rerun
Ch 3 on v6 and write Ch 2.

Earlier notes (Dec 10):

Pick up here. Nothing from Dec 10 is committed; Ben reviews and commits.

- **Game is at rules v6**, all built and in the working tree: basic matches,
  colorless power-ups (Butterfly, Garden Hose, Sprinkler, Rainbow), tap or swap
  to fire, all 10 combos, the Hammer (free, 3 per level), 20 9x9 levels
  (`engine/levels/make_levels.py` regenerates 4-20), and a Sandbox level
  (last in the web menu; no goals, unlimited moves). `engine/RULES.md` is
  the spec. 38 engine tests pass. Docs and the in-game help use the garden
  names; the engine keeps `propeller`, `line_row`/`line_col`, `bomb`.
- **UI** is a sunny backyard look with print-safe CMYK greens (see the top
  of `web/src/style.css`); the board is light green squares in a wood frame.
- **Never run in a browser yet.** The WASM and Docker builds can't run in
  Claude's cloud workspace (Docker Hub and the Rust wasm target are
  blocked). Ben's `docker compose up --build` is the first real run; expect
  build or animation fixes.
- **Next: Ben playtests** the basic matches and combos in the Sandbox,
  then levels 1-20, and reports issues with `?level=&seed=` links or
  replay files. Validate the basics before adding mechanics.
- **Decided Dec 11 (Ben):** the game only needs to work, not be polished.
  No end-of-level bonus; input waits until the board settles (no play
  during cascades). Power-ups fire during Rainbow + Rainbow; Rainbow +
  power-up with no gems left just fires the power-up; a blasted Rainbow
  takes the most common color; a power-up swapped with an Acorn fires from
  the Acorn's cell and the Acorn takes the power-up's old spot. Keep the
  name Rainbow. The 2x2 power-up is the **Butterfly** (was Daisy): it
  clears around itself and flies to its target tile.
- **Look and sound (Ben, Dec 11):** the Rainbow is a prism gem (the old
  dark disc looked like a sports logo). Audio is all synthesized in
  `web/src/audio.ts`, no sound files: a calm, wintry lo-fi loop at 20%
  that never changes with game state, plus effects (swap, rising cascade
  chimes, power-ups, a build-and-impact combo sound, no parry-style clink).
  Music and effects start on, with speaker toggles top right. Inspirations
  stay unnamed and nothing is copied: original art, sound and music.
  Done: Butterfly flight (curved random path, grows to midway, shrinks
  as it lands), a plain hose tile (green bar, gold caps; direction only),
  a plain metal sprinkler head with arms at 45 degrees, and swaps that
  play only on mouse/touch release (tiles lean while dragging; drag back
  or release off the board to undo). Rainbow combos hold the converted
  pieces for a beat, and Butterflies launch one after another.
  Dec 12 animation pass: a carried hose or Sprinkler rides under the
  Butterfly and fires only when it lands; combos shake the screen;
  Sprinklers splash; cleared gems pop and spark; one points total floats up
  per cascade; snappier falls; the selected tile lifts; hover highlight;
  a hint after 6 idle seconds; the moves counter pulses red at 5 or fewer;
  goals flash when met. Checked by filming recorded engine events in a
  headless browser with a stand-in for the WebAssembly engine.
- **No score goals (Ben, Dec 12).** Levels use clear-jelly and collect
  goals only; hand-made levels 1, 5 and 12 now collect a color. The engine
  still supports a score goal, but no level uses it.
- **Rules v6 (Claude's call, Dec 11, under Ben's go-ahead):** Rainbow +
  Butterfly is a swarm: every Butterfly flies straight to its own target
  without clearing around itself (before, ~25 plus-clears wiped 77-81 of
  81 tiles, so it played like Rainbow + Rainbow). Power-ups never match,
  even the colored ones a Rainbow combo makes (the matcher skips them).
- **Ben handed Claude control of the game polish (Dec 11, "for the next
  week, no more back and forth").** Make reasonable calls, log each one
  here so Ben can reverse it, and still never run git.
- **Blasts clip, never shift (Ben, Dec 11):** a blast stays centered on its
  cell; the part off the board or on holes hits nothing. Hoses spray the
  whole row or column, past holes.
- **After the game settles:** rerun Ch 3's drift experiment and figures
  (measured on rules v3 and old move limits), then write Ch 2 (the match-3
  game) from `engine/RULES.md`, then the board mechanics in
  `engine/MECHANICS.md`, then chapters.
- Test commands (Windows, from the repo root): `docker compose up --build`
  (play at http://localhost:8080); rule tests:
  `docker run --rm -v "${PWD}\engine:/engine" -w /engine rust:1-slim cargo test --release -p match3-core`.

## Decisions made

- **Simulated data only** for hands-on work. Where the simulator doesn't
  exist yet, use clearly labeled stand-in data ("Stand-in data" on the
  figure, a callout in the chapter) shaped like the planned simulator
  tables, and note what to rerun later.
- **Hands-on code runs locally** (`docker compose up`: web game, then game
  server, simulator, dashboard as they're built). GCP is the reference
  architecture, with AWS, open-source, and Databricks equivalents discussed
  but not required.
- **Storage:** Parquet in `lake/bronze`, `lake/silver`, `lake/gold`, written
  atomically by partition; DuckDB in-process with a fresh in-memory
  connection per reader. Planned, not built yet: prebuilt gold tables
  (`data/gold/v1/`, seeded), committed so every part can be read on its own
  (the preface's choose-your-own-adventure guide depends on this).
- **One shared Rust engine** in `engine/` (`core` crate), compiled to WASM
  for the web game and to the `match3` Python package (PyO3, maturin) for
  the simulator and bots. `engine/RULES.md` is the spec readers read; they
  never need Rust. Later, a pure-Python reference engine kept in parity
  with the golden replays.
- **Rules (v7):** 9x9 board, 4 colors with shapes, jelly (shown as Moss), the ten obstacles and pieces (below), colorless
  power-ups (Garden Hose, Sprinkler, Butterfly, Rainbow), all 10 combos, and a
  hammer booster that costs no move. `engine/RULES.md` is the spec; the
  match and combo decisions are under "Match rules" below. Add mechanics
  one at a time, with tests and a `RULES_VERSION` bump if replays change.
  Chapters and event examples should quote the current version.
- **Board mechanics (built Dec 12, rules v7):** jelly is shown as **Moss**,
  plus ten garden-themed mechanics (Log, Stone, Thorny Vines, Seed Pod,
  Flower, Acorns, Planter Box, Weeds, Storm Cloud, Hummingbird), all 9x9
  with holes as level setup. `engine/MECHANICS.md` has the roadmap and
  why; `RULES.md` is the spec. The matching tie rules are unchanged.
- **Match rules (agreed with Ben, Dec 2026; in the engine as rules v6):**
  - 3 or more in a row, horizontal or vertical, is a match.
  - **All power-ups are colorless.** A power-up can be tapped to fire
    where it sits (costs a move), swapped with a gem to fire from the
    cell it moves into, or swapped with another power-up to combine.
  - A 2x2 square makes a **Butterfly** (the propeller). Its action is not
    settled yet.
  - 4 in a row makes an **arrow**, perpendicular to the match (industry
    standard): 4 horizontal makes a column arrow, 4 vertical a row arrow.
  - A T, L or plus shape (5 pieces, any crossing of a horizontal and a
    vertical run) makes a **Sprinkler** (the bomb), which
    clears the 3x3 around it.
  - 5 or more in a row makes a **rainbow**: one per run, and in runs of 6
    or more the extra gems just clear (garden name and action not settled).
  - **Priority when a match fits several rules:** Rainbow, then Sprinkler,
    then Butterfly, then Arrow. So any match with a 2x2 square makes a Butterfly
    unless it has a 5-run or a crossing (a 4-run with a square on it is a
    Butterfly, not an arrow). One match makes at most one power-up.
  - **Where a power-up appears:** on the player's move, on the gem the
    player moved. On a cascade (a match made by falling pieces), on a
    piece that just fell in to complete the match; if several did, the
    one nearest the middle of the match.
  - **Two matches from one swap** (one per moved gem) are judged
    separately, so one swap can make two power-ups.
  - **New power-ups are protected:** a power-up created in a cascade
    survives any blast in that same cascade and only goes off later.
    Ben finds Royal Match's handling of this annoying; this is the fix.
  - Follow-ons: two crossing 5-runs are one match and make one rainbow;
    matches after a hammer are cascade matches; refilled gems count as
    pieces that fell in.
  - Acorns can be swapped (they move, never match or trigger anything);
    the other board mechanics are frozen.
  - Basic matches are settled and in the engine (v6).
  - **Reference rule sets (Ben, Dec 2026).** Where our rules are silent, use
    Rule Set A as the default, then Rule Set B, then Rule Set C. Ben knows
    which games these are. Naming them, their studios, and their influence
    on Gem Garden is fine (Ben, Dec 14).
    Rule Set A decides: a tap uses a move; a swap with no match and no
    power-up bounces back free; new gems fall in from the top; a Butterfly aims
    at goal pieces first; only a swap of two power-ups makes a combo.
  - Also settled: power-ups never match; a power-up caught in a blast fires
    alone, arrows in their own direction; a tapped Rainbow takes the most
    common color.
  - **Combos (in the engine, rules v6).** All start at the swap cell.
    Butterfly + Butterfly: clear around, then 3 Butterflies to 3 different targets.
    Butterfly + Arrow or Sprinkler: clear around, fly to the best row, column or
    area, and the carried power-up fires there in its own direction.
    Arrow + Arrow: one row and one column. Arrow + Sprinkler: 3 rows and 3
    columns (a 3x9 and a 9x3 band through the swap cell, not a 3x3 blast). Sprinkler + Sprinkler: 5x5. Rainbow + power-up: every gem of
    the most common color becomes that power-up (arrows point at random)
    and all fire, each Butterfly to its own target. Rainbow + Rainbow: clear
    every tile on the board; jelly, boxes and other blockers take one hit
    (confirmed by Ben).
    Rainbow + power-up details: the swapped power-up fires too; converted
    gems count toward collect goals (key for later pot/unlock mechanics);
    each converted Butterfly clears around itself and flies to its own target;
    they fire one after another, quickly; no cap; ties for most common
    color break at random. A carrying Butterfly should help the goal, not find
    the ideal spot.
  - **Hammer (Ben, Dec 2026):** a premium booster. It does not use a move,
    and the player can only use it a limited number of times. **Decided
    (Dec 11): a player inventory** that carries from level to level
    (Rule Set A). Players earn hammers (placeholder: start with 3, +1 for
    each level's first win) and buy them with coins in the store. The game
    as built doesn't sell hammers mid-level (the Hammer button is disabled
    at 0 and the store's hammer pack is disabled during a level), so the
    Dec 16 contract update dropped `booster_used.coins_cost`, the
    `bought_on_spot` and coin `hammer` reasons, and the `hammer` store
    entry point; `booster_used` now carries `hammers_left`. The engine just
    starts a level with the hammers owned (`hammers` in the level JSON).
    The web game keeps the inventory in the browser until the Ch 7 game
    server holds it; the server is the authority, like coins. Prices,
    rewards and the mid-level purchase are not built yet (Ch 23). The
    Sandbox level was removed on Dec 12 (Ben).
  - Power-up names: the 4-in-a-row line power-up is the **Garden Hose**
    (engine `line_row`/`line_col`); it sprays left to right along a row or
    top to bottom down a column. "Arrow" above means the hose.
  - Power-up names settled: Butterfly (2x2, engine `propeller`), Garden
    Hose, Sprinkler, Rainbow.
- **Two simulation speeds, one simulator:** one engine bot measures the
  win-rate table and plays a sampled share of attempts move by move (Dec
  14; see "Player simulator").
- **Events:** typed events only, each described by a YAML contract in
  `events/contracts/` with a shared `_envelope.yaml`. No generic count
  call: Ch 5 presents the ZTrack-style single table as the approach to
  avoid, and its fix (contracts plus named tables) as the design. The
  contracts generate client and server code, collector validation, the
  event dictionary, and typed silver tables. `events/README.md` has the
  format and the change rules. Game server and simulator build against
  the contracts. **Dec 16 (Ben: "update the telemetry spec to what we now
  have in the game"):** each contract has `feature: in_game | planned |
  mobile_only` (validate.py rejects anything else). Planned:
  extra_moves_offered, experiment_exposure, replay_shared; mobile only:
  attribution. Matched to the web game: level_start entry points
  next_level, retry, new_board, level_select, board_link (replay_link
  dropped); level_end gains optional `hints_shown` (hint after 6 s idle)
  and a fuller quit description; account_linked triggers title_screen and
  account_chip plus `progress` (carried_over, kept_device, kept_account,
  already_linked, from identity.ts); store product ids lives_refill,
  hammers_3, coins_*; the envelope's install_id and client_session_id
  describe the web game's browser ID and per-page-load session ID. The web
  game still sends no events (the Ch 7 collector takes the simulated
  players' events; the web game sending them is not planned).
- **v1 economy (updated Dec 12, Ben):** 5 lives (a level start takes one,
  a win gives it back, one regenerates every 30 minutes, refill to 5 with
  coins), coins (earned by first wins, bought with real money in coin
  packs; real money only ever buys coins), the hammer inventory (bought
  with coins in packs), extra moves for coins, and a store. Lives, coins
  and hammers live on the server (`lives_changed`, `coins_changed`,
  `inventory_changed`). The web build keeps them in the browser and its
  store is a demo that takes no payment (`web/src/economy.ts`, with
  placeholder prices for Ch 23). No rewarded
  ads in the game. Kept simple and focused on difficulty tuning. Ch 24
  (Ben, Dec 22) simulates a rewarded ad and the out-of-moves offer in the
  simulator only (`economy` option), and discusses events and passes
  without building them; the web game has neither. Ch 27's plan for
  separate IAA LTV models stays on hold. Keep the demand side (bidding,
  DSPs) out; point to the AdtechBook.
- **Telemetry design calls (Ch 5):** the server logs anything it's the
  authority for (money, coins, sign-in, experiments); sessions are derived
  from `heartbeat` gaps in the pipeline, not reported by the client;
  analytics events are per-attempt summaries (`level_end`), not per move;
  experiment exposure is its own event; three tiers (standard, genre,
  game-specific) on every contract.
- **Replays:** seed plus moves stay with playtesting and bots. A share
  feature will save a compact binary `.replay` file (for example
  protobuf) as its own artifact; analytics only logs `replay_shared`.
- **MMP data vs. custom telemetry:** a recurring thread. Publishing
  analytics tends to use MMP data, studio analytics custom telemetry. The
  web build has no MMP; the simulator sends attribution callbacks, logged
  as `attribution` and joined on `install_id`.
- **Privacy** sits in the governance chapter. Statutes and platform changes
  go in dated sidebars; teach principles.
- **Pricing:** personalize offers (which bundle, when), not the price of the
  same item. Model-driven personal prices are a regulatory and ethical risk,
  in dated sidebars.
- **Early ML:** ch 4 ends with a first model (D7 churn from day-1 behavior,
  graded against true churn).
- **Appendices:** a glossary and Further Reading only. The event dictionary,
  simulator reference, and anything else that changes with the code live in
  repo docs.

## Writing rules

- **A course text, not a memoir.** Ben's experience appears only where it
  teaches a point, as a short first-person example. No "war story" sidebars,
  and don't ask Ben for anecdotes to fill chapters.
- Write plainly, in short sentences. Explain terms on first use. First person
  ("I", "my") wherever Ben's work comes up, never "the author".
- **Don't invent facts.** Every external claim needs a checked source.
  Results about models and experiments must be reproducible in code in this
  repo; every number in a chapter comes from a script. "In practice, teams
  do X" must come from Ben or a cited source. Flag anything uncertain in an
  HTML comment for Ben.
- **Write to last.** Keep product names and versions out of the main text
  where possible. Avoid "currently", "the latest", and market-share numbers.
- **Chapter shape: the AdtechBook's (Ben, Dec 14: "moving away from the
  textbook idea").** An untitled opening whose first paragraph says
  directly what the chapter covers, in order ("This chapter builds ...
  It starts with ... It ends with ..."; Ben, Dec 20: the story-first
  openings weren't directed enough), followed by a first-person story from
  Ben's work. The one exception is Ch 17, Experiments, which opens with
  Pincus's 2009 Stanford lecture because it's the bedrock of the chapter's
  message; its overview paragraph comes after the opening stories (Ben,
  Dec 20). The aim is a more structured, cohesive text, a slight move in
  the textbook direction (see "Frontload Ben's
  experience"); topic sections; a walkthrough
  on Gem Garden where it fits; "First-Time Pitfalls" (bold-lead bullets)
  in hands-on chapters, only when they earn it (see the rule below); a `{.callout-tip title="Try it on Gem Garden"}`
  with no *Status:* line (Ben removed them from every box, Dec 24), only where an
  exercise is worth it (see "Not every chapter needs an exercise"); "Conclusion" (prose
  summary that opens with the chapter's main point, not "In this chapter,
  we ..." (changed Dec 20 for pacing), then a sentence leading into the
  next chapter); footnotes. "Frontier Methods" stays where modeling is involved
  (see "Frontier Methods means the state of the art" below).
  Gone: "The question:", "What You Learned", "Hands-On", "Builds On", and
  "Portfolio Project". Ben's earlier work is cited in footnotes where the
  text uses it ("Ben Weber, "Title," venue."). Outlines: "What This
  Chapter Covers", "Try It on Gem Garden", and "Sources" with Ben's work
  first; the old question is kept as a `<!-- Focus: -->` comment for
  drafting. Drafted chapters carry no draft callout (Ben, Dec 14);
  hidden sourcing comments stay.
- **First-Time Pitfalls only when they earn it (Ben, Dec 21).** Include
  the section only when the chapter has mistakes a team really makes doing
  this work that the chapter's text doesn't already cover. Each bullet
  names the mistake, why it's easy to make, and the fix; a real case (Ben's
  or from building Gem Garden) is the best reason to include one. Never
  restate the chapter's lessons (the Conclusion does that). Two good
  bullets beat five padded ones; with fewer than two, fold what's left into
  the section of the text it belongs to and leave the section out. Applied
  to the drafted chapters on Dec 21: kept in Ch 2, 3, 4, 6, 7, 8, 9, 10, 11,
  and 16 (restating bullets cut, 1 to 5 per chapter); removed from Ch 12,
  13, 14, 15, 17, 18, 19, 20, and 27, whose bullets the text already
  covered (two sentences added, in Ch 19's calibration curves and Ch 20's
  pacing section). Ch 17 and 18's .qmd were edited directly as well as
  their templates (their reference JSON wasn't in the cloud session); run
  `build.py 17 --check` and `build.py 18 --check` to confirm they match.
  Don't add a book-wide lessons-learned section; an appendix checklist of
  the kept pitfalls is an option for the final cleanup.
- **No one-sentence paragraphs (Ben, Dec 18):** they read oddly in print
  and don't get taken seriously. Join a one-sentence paragraph to its
  neighbor. Exception: the connections between parts and chapters (a
  chapter's closing lead-in to the next, a part's transition). A
  one-sentence lead-in to a list is fine.
- **Every sentence stands on its own (Ben, Dec 20):** no short sentences
  that lean on the one before for their meaning, such as "It didn't feel
  right.", "I didn't say what the bots were for.", "It isn't the last.",
  "They wouldn't have.", "Real ones don't.", or "It doesn't say why." Ben
  finds them hard to read and calls them bad writing. Name the subject
  ("Rating levels by the average missed something"), or join the thought to
  the sentence it depends on ("A funnel says where players stop, but not
  why."). Short sentences are fine when they make sense read alone
    ("Most players are not very good.").
- **Few commas per sentence (Ben, Dec 20):** a sentence with four or more
  commas, outside a plain list, is hard to read. Split it into two or three
  sentences, each with its own subject.
- **No runts:** no paragraph or caption ends on a one-word last line in
  the PDF. Check with `scripts/checks/pdf_checks.py`; table cells, URLs,
  and Sources lists are exempt.
- **Every simulation-based prediction names what it rests on (ChatGPT
  review, Dec 21; Ben agreed).** From Part IV on, when a chapter predicts
  an outcome with the simulator or a bot, say in a sentence which
  assumption the prediction depends on and whether calibration pinned it
  down (Ch 19's identifiability: boredom tolerance in Ch 20, the planner's
  setup setting in Ch 21). Once per prediction, not a refrain.
- **Keep the examples recurring (ChatGPT review, Dec 21).** Level 12, the
  first ten levels, and the simulated players should keep reappearing in
  later chapters.
- **Hidden notes never contain `<!--`.** A nested opener ends the note
  early and prints the rest in the book; `pdf_checks.py` catches it.
- **Don't put reactions in Ben's mouth.** Write what he did and what
  happened. Say he was surprised, worried, or pleased only if he said so.


- **Punctuation:** colons only for literal lists, never for general sentence
  structure. No em dashes. Serial (Oxford) comma in every list of three or
  more, Chicago style, including author lists and chapter titles. Leave
  quoted titles of other works exactly as published.
- **Voice (Ben, Dec 15):** active voice. Ben's own experience is "I" ("In
  2015, I went to the Gaming Analytics Summit"); work Ben did with a team is
  "we" ("at Microsoft Studios, we staged game events in Cosmos"). Never "the
  author" or a distanced "a user researcher went to ..." for Ben's own
  stories. Technical passives ("the model is trained on labels") are fine.
- **Naming games and studios (Ben, Dec 14):** it's fine to name the studios
  and games that influenced Gem Garden (King, Zynga, Dream Games; Royal
  Match, Crazy Cake Swap, and others) and say how they shaped it. An
  earlier "don't say this anywhere" was about the citation design, which
  now matches the AdtechBook's. Zynga's legacy match-3 game is Crazy Cake
  Swap and can be named.
- Don't copy text from the AdtechBook. Chapters 6, 27, 28, and 30 overlap
  with it: cross-reference instead.
- Cite real companies and people only from the public record. Some details
  are Ben's calls: ROAS uses net revenue; "boosted labels" are described
  generally and never tied to King; ch 27's methods are a general approach,
  not a description of the Zynga model.

## Citations (same approach as the AdtechBook)

- Cite every source with a footnote that gives the citation in words:
  `...in the same room.[^c13-knopf]` and
  `[^c13-knopf]: Jonathan Knopf (Key Lime Interactive), "Recap: Gaming
  Analytics Summit 2015." <!-- url -->`. No author-date parentheticals and
  no links in chapter prose. Note numbers go after punctuation.
- Footnote text: author (affiliation), "Title," venue, year. Periods and
  commas inside closing quotes. Keep the URL in an HTML comment at the end
  of the note so it can be checked; readers don't see it.
- Prefix labels with the chapter (`c13-`); labels must be unique within a
  chapter (Pandoc warns "Duplicate note reference" otherwise). A source
  cited twice gets two notes.
- Chapters have no References section. Book-wide sources (Hopson, Ovans,
  van Dreunen, *Game Analytics*, *Game Data Science*, Wallner, *Games User
  Research*, Huyen, Kleppmann, Kohavi, Ben's books) are described in the
  preface's Recommended Reading and Related Work. Appendix B, "Further
  Reading," collects the rest by part, as plain citations (URLs in comments,
  except GitHub repos shown as `<url>`).
- Outline chapters keep a "Sources" list of what they'll draw on. When a
  chapter is drafted, sources the text uses become footnotes; move the rest
  to Appendix B and delete the Sources section.
- Ben's own work is cited in footnotes like any source (outlines list it
  first under Sources).
- Hopson's *The Secret Science of Games* by chapter: "The Perfect Player" →
  ch 19; "Fable's Golden Path" → ch 12; "Cheating the Trials of Osiris" →
  ch 15; "A Researcher's Definition of Fun" and "Why I Hate Fun" → ch 17;
  "Just Ask Them", "Science-ish", "Realism in Research" → ch 13; "Shaping
  Behavior" and "Balancing Destiny" → ch 23; "Extracting Truth from the
  Internet" → ch 30; Part Three, "Designers are Weird", "Who's the Boss?" →
  ch 32. The book itself couldn't be read online; ch 13's details come from
  reviews and interviews and are footnoted that way.

## Figures

- Scripts live in `scripts/figures/chNN_*.py` and write PNG and SVG to
  `assets/`. Never edit an asset by hand; change the script and rerun it.
  Charts need numpy, pandas, matplotlib, scipy, and scikit-learn.
- Palette: blue `#257de0`, orange `#f47230`, aqua `#00b894`, ink `#1f1f1f`,
  secondary ink `#6b6b6b`, grid `#e6e6e6`. DejaVu Sans. Width 6.6 in at
  200 dpi for a full-width figure. Ordered categories (like weekly cohorts)
  can use a multi-hue ramp; never cycle hues.
- Full color in print, but meaning never depends on color alone: direct
  labels, position, and text. Label stand-in or illustrative data on the
  figure itself. Every figure gets a caption and `fig-alt` text.
- Screenshots at 300 dpi at printed width (about 1,700 px full width);
  watch large dark areas, which print heavy.
- Full-width figures are drawn at 6.6 in and printed at the 5.375 in text
  width, about 81%. Draw text at 8.6 pt or larger so it prints at 7 pt or
  more (`ch05_figures.py` uses 8.6 to 12 pt).
- **Arrows and connecting lines touch their boxes (Ben, Dec 16, after Fig
  6.x unlinking).** Every arrow and line starts on one box's edge and ends
  on the other's, with no gap, as one smooth flow. In matplotlib:
  `annotate(..., arrowprops=dict(..., shrinkA=0, shrinkB=0))` (the default
  shrink leaves a gap of a few points); compute endpoints from the box's
  center, size, and `FancyBboxPatch` pad (which sits outside the width and
  height); aim at a straight side, not a rounded corner; and run plain
  lines slightly inside both boxes with `zorder` below them, so the box
  covers the overlap. Zoom in on every joint before calling a diagram
  done. Labels a diagram points to go in a box.
- **Multi-stage figures run top to bottom (Ben, Dec 16).** A figure that
  shows stages (before and after, steps of a process) stacks them top to
  bottom at full text width, not side by side, so text stays at 8.6 pt or
  more and IDs and labels can be written out in full. A full-page color
  illustration is welcome: readers like them (6.6 x 8.6 in, as in
  `identity-unlinking`). Give each stage a numbered one-line title.
- Code in the book: lines of 67 characters or fewer, or they overflow the
  print page.
- To do: redraw
  `engine-architecture.png` (ch 3) at book proportions (smallest text 7 pt
  at print size); recapture `gameplay.png` at 2x. Ch 1's `level-12-attempts`,
  `ltv-vs-cpi`, and `f2p-dau-walk` are illustrative placeholders, marked
  with `<!-- Placeholder -->` comments, to replace with simulator output.
- Ch 13's `segment-profile` uses stand-in data (seeded); rerun on
  simulator players later. Its hidden types are a natural ch 15 exercise
  (can clustering recover them?). `survey-bias` is from simulated players
  (Dec 18).
- **Ch 13 revision (Dec 18, Ben: "focus more on the Ryse story"):**
  survey = day 7, players who play that day; rating 4.0 - 0.8 F/patience -
  0.6 B/tolerance + N(0, 0.6), difficulty answer from the larger (lead
  0.2), 15% random; response logit -4.2 + 0.45 days + 4.0 (win - 0.65) +
  0.45 z(rating) (assumptions, stated in the text). Hidden state from
  re-simulating each surveyed player to day 7 with `trace`. Reference:
  19,862 shown, 3,077 answered (15.5%); rating truth 3.38, raw 3.60,
  weighted 3.61, DR 3.61; too hard 37.9%, raw 29.0%, weighted 38.1%, DR
  37.9%; too hard won 63%, too easy 78%; frustration quits 17% vs 5%,
  boredom 29% vs 9%; rating 2 vs 5: 66% vs 54% quit in 14 days. Drop-off
  table (@tbl-mm-dropoff): levels 1 to 4 lose 7 to 10% but 89 to 96% "no
  game reason"; levels 10, 30, 49 frustration 31%, 45%, 66%; last attempt
  lost 93% for frustration quitters, 37% for drift. Ryse release facts:
  Wikipedia (Crytek, Nov 22, 2013), Pure Xbox (launch
  title from May 2013). `code/ch13/survey.py` (the stand-in snippet)
  removed. The Halo 3 note for Ben is still open.

## Every example runs in Docker (Ben, Dec 16)

Like the AdtechBook, every example in the book runs with Docker, from the
repository's top folder, the same in bash and PowerShell. Readers install
Docker Desktop and nothing else.

- `docker-compose.yml`: `game` (started by `docker compose up --build`) and
  three tools services on one image (`tools/Dockerfile`, profile `tools`,
  repo mounted at /book): `sim` (entrypoint `python -m sim.gemsim`),
  `python` (any script, or a prompt), and `cargo` (in `engine/`; Rust build
  output in the `engine-target` volume, crates in `cargo-registry`). The
  image is `rust:1-slim-bookworm` plus Python 3.11 and the `match3` wheel
  built with maturin (abi3).
- `tools/requirements.txt` pins the exact versions the book's numbers come
  from (numpy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1, LightGBM 4.7.0, and
  the rest). Publish numbers only from that environment. Moving to it
  changed one number: Ch 4's boosted-trees AUC went from 0.690 to 0.689
  (0.707 to 0.706 against true quits), from the newer scikit-learn; Ch 5, 6,
  13, and 27 reproduced exactly.
- **One command per chapter (Ben, Dec 16: "the instruction to be a single
  command to run, which is pretty much what adtechbook was able to do").**
  A Try it box gives one command, `docker compose run --rm try <chapter>`,
  which shows the chapter's idea at a high level and prints a short
  summary; options vary it (`--installs`, `--level`, `--break`,
  `--identity-scale`). It runs from the top of the repository folder.
  `code/try_it.py` holds every chapter's exercise; the `try` service mounts
  `out/try/` as `out/` and `out/try/assets/` as `assets/`, so quick runs
  never overwrite the reference results or the book's figures.
  The command doesn't have to be the simulator: later chapters can call the
  game server, the pipeline, or a model, as long as it is one command with
  short output. Where a chapter has one, the output can be a page to open
  after the run, such as a dashboard of churn predictions (Ben, Dec 16).
  An exercise may ask for an edit first (a level file, a
  constant in a script) and then the same command. `WALKTHROUGH.md` opens
  with every `try` command and what it prints, then gives the detailed
  version per chapter: the scripts behind each command, one by one, with
  their expected results. A new example goes in both, and is tested in the
  tools environment. Try it boxes have no Status lines (Ben, Dec 24); tested versions go in WALKTHROUGH.md.
- **Not a textbook, but a course can lean on it heavily (Ben, Dec 16).**
  The target: a game analytics college course can lean on the book
  heavily, for its topics and for hands-on assignments. The book keeps its
  technical tone and personal stories, and has no end-of-chapter
  questions, problem sets, or syllabi. What makes it work for a course is
  coverage of the topics such a course teaches, and the game, simulator
  (with its known truth), and pipeline, on which instructors build their
  own assignments with real data and model fitting. Keep both in mind
  when drafting: cover the topics a course needs, and keep every Try it
  something an instructor can turn into an assignment
  (`course/README.md`).
- **Analytics and engineering are separate teams; product sits between
  them (Ben, Dec 16).** A running thread, like the ML team and the bidder
  team in the AdtechBook. In a studio, game engineering owns the client,
  the server, and the ledger, and doesn't take code from analytics;
  analytics consumes the data, tunes and calibrates, and builds models,
  but never touches ledger code. The teams must still communicate, and the
  product team (PMs) is the intermediary: it sets priorities, takes
  questions to analytics, and runs the live switches (flags, config,
  experiment groups). Models reach the game only as a table the server
  reads (precomputed, NoSQL lookups) or an endpoint it calls, never as
  code the server team must merge. Server-to-server telemetry is the most
  reliable kind. Write later chapters from the analytics side of that
  line ("for the analytics team, ...").
- **Ch 7 decisions (Ben, Dec 16).** Python and SQLite; the server is the
  authority on coins (soft currency), and (Dec 17) on lives and hammers too; the public game
  stays free and open, sending nothing; a fake store only as far as the
  examples need; `try 7` later, text first; the live ops calendar moves to
  Ch 29 and MMP postbacks to Ch 28. Opening story: EverQuest Landmark
  (Mahout prototype rewritten in C++ on the server by an engineer, a
  possible parity issue).
- **Frontload Ben's experience for authenticity (Ben, Dec 16).** Ground
  each chapter, from here on, in where Ben has seen the topic come up and
  why it mattered there. These aren't war stories; they are "where I've
  seen this and why it's important." Put at least a short version in the
  untitled opening, right after the problem is set up, as Ch 3 (Crazy Cake
  Swap's drifting simulator), Ch 4 (the same drift, and the fix: simulate
  on the real engine), Ch 5 (Ryse's missing telemetry), Ch 6 (Zynga's ZID
  and the MMP), Ch 13 (the 2015 summit), and Ch 27 (Zynga's in-house LTV
  model, then ad tech) do. Often the best shape is the short version up
  front and the details later in the chapter where they teach something,
  with the later passage pointing back ("That's what happened on Ryse").
  Not every chapter has to open this way, but every chapter should sound
  like Ben. The book can be personal (Ben, Dec 16: "Ch 6 breaks the fourth
  wall, we can be personal in this book"): Ben speaks to the reader in his
  own voice, says what he did, what surprised him, and what he'd do
  differently, and addresses the reader directly where it helps. Use only stories Ben has told; never invent or embellish his
  experience or opinions. Where a chapter has none, ask Ben, and leave a
  hidden note.
- **Frontier Methods means the state of the art (Ben, Dec 16).** For
  every future chapter, consider a "Frontier Methods" section on the
  up-to-date state of the art in game analytics for that topic: the
  methods, papers, and industry practice a reader should know about now.
  It does not mean frontier AI models. We don't build all of it: name each
  method, say in a sentence or two what it does and when it beats what
  the chapter built, and give references (papers, talks, open-source
  code). This addresses one of the biggest gaps in the game analytics
  literature, which mostly stops at the basics or is years out of date.
  Search for the latest work when drafting and cite it like any other
  source.
- **Frontier Methods gaps in the drafted chapters (check of Dec 16; written
  Dec 16).** Sections now in Ch 3, 4, 5, 6, and 13, and a paragraph in Ch 1
  ("The field"); the list below is what they drew on. Recheck when the
  chapters are revised.
  - Ch 4, high priority. Player simulation: human-like agents learned
    from player moves (King, Gudmundsson et al. 2018, CNN on Candy Crush
    moves predicting level difficulty); DRL agents plus a population model
    predicting pass and churn rates (Roohi et al. 2020, "Predicting Game
    Difficulty and Churn Without Players"; Rovio and Aalto 2021); LLM
    agents as difficulty testers (Xiao and Yang 2024, Wordle and Slay the
    Spire), for match-3 (Zhao and Tang, "Towards LLM-Based Automatic
    Playtest," FSE 2025), with personality traits (MIMIC 2025), and
    generative multi-agent simulation of an MMO (2025). Churn: survival
    models (Perianez and Bertens, survival ensembles), sequence plus
    aggregate models (Kristensen and Burelli 2022), self-supervised player
    embeddings (player2vec, King and KTH 2024). Survey to point to: "AI for
    Games in the Foundation Model Era" (arXiv 2609.16679, 2026).
  - Ch 6, high priority. Probabilistic record linkage (Fellegi-Sunter;
    Splink, open source, DuckDB or Spark); identity graphs and data clean
    rooms; privacy-preserving measurement (SKAdNetwork and
    AdAttributionKit, details in Ch 28), and the lesson of Google
    retiring the Privacy Sandbox APIs, including Attribution Reporting on
    Android, in October 2025; deletion and unlinking tooling.
  - Ch 13, medium-high. LLM-assisted qualitative coding with human
    validation (human codebook plus LLM coding of game reviews; LLMCode
    2025; cross-language game review analysis 2026; Aalto's CHI 2026 study
    of 152,143 Metacritic reviews); survey corrections beyond inverse
    propensity weights: MRP, multilevel calibration and double regression
    with post-stratification (Ben-Michael, Feller, and Hartman 2023),
    doubly robust estimation for non-ignorable nonresponse (Bailey 2025).
  - Ch 5, medium. Data contract standards (Open Data Contract Standard,
    Bitol, Linux Foundation, v3.2 September 2026), schema registries,
    typed self-describing events, event-time stream processing.
  - Ch 3, medium. Deterministic simulation testing outside games
    (FoundationDB's simulator, Antithesis), cross-platform floating-point
    determinism, and replay-based regression testing in studios.
  - Ch 1, low: one paragraph at the end of the history section on where
    the field is now, pointing to the chapters' Frontier sections.
  - Ch 2: none needed. Ch 27: has a section; recheck its references.
- **Not every chapter needs an exercise (Ben, Dec 16).** A Try it box earns
  its place when there is something worth doing by hand; otherwise leave it
  out. When there is one, it is one command and few steps (setup is not the
  point), and reproducing a figure goes in `WALKTHROUGH.md`, not the box.
- **Exercises run in 1 to 5 minutes on Ben's laptop (Ben, Dec 16).** The
  goal is interactive: change something, see the result. That means
  sampling. Try it boxes and the walkthrough use the quick sizes (5,000
  installs for Ch 4 and 5, 5,000 people for Ch 6), with expected results
  for exactly those runs; the chapters' own numbers come from the reference
  runs (100,000 installs, 30,000 people), and the walkthrough's "Scaling up"
  section says how to reproduce them. Ben's laptop runs about 1.5 times
  slower than a cloud session (2,000 installs: 49 s against 33 s), so time
  exercises here and multiply by 1.5. A sample can change a result's
  direction, not just its noise (Ch 4: on 5,000 installs boosted trees
  overfit and fall below logistic regression); say so in the Try it box
  rather than hiding it.
- Windows: avoid shell redirects (`>`) in reader commands; PowerShell 5.1
  writes UTF-16. Redirect inside the container instead
  (`docker compose run --rm --entrypoint sh cargo -c "... > file"`).
- The cloud sessions have no Docker daemon, so they test in a Python 3.11
  virtual environment with the same pinned versions and the same wheel;
  `docker compose config -q` checks the compose file. The image itself was
  first built on Ben's machine.

## Build notes

- `quarto render` builds the web edition, PDF, and EPUB into `_book/`;
  `--to pdf`, `--to html`, or `--to epub` for one. Filters:
  `filters/formula-box.lua` and `filters/code-breaks.lua`.
- The PDF needs XeLaTeX, TeX Gyre Heros and DejaVu Sans Mono as system
  fonts, and the `fontawesome5` LaTeX package. CI gets them from TinyTeX.
- GitHub Actions (`.github/workflows/build-and-publish.yml`) publishes the
  web edition on every push to `main`, and the PDF and EPUB on `v*` tags or
  manual runs, attached to the release (same as the AdtechBook).
- Template-filled chapters (17 to 19): `scripts/chapter_text/build.py NN`
  rebuilds a chapter's body from `chNN_body.md` and the reference run in
  `out/chNN/`. Checks on the rendered PDF: `scripts/checks/pdf_checks.py`.
- Known Quarto quirk: `@sec-player-features-at-portfolio-scale` renders as
  "1". Write "Chapter 16" as plain text instead.
- Engine: `cd engine && cargo test` runs rule tests and golden replays. If
  a rule change alters replays, bump `RULES_VERSION` in `core/src/game.rs`
  and regenerate with `GOLDEN_UPDATE=1 cargo test golden`. Python:
  `cd engine/python && maturin develop --release` in a venv. Measured on one
  core with a random bot on level 1: about 690 games a second in Rust, 380
  through Python.
- Engine gap found in ch 3: changing the rainbow tie-break (highest color
  instead of lowest) passes all 27 rule tests and all 3 golden replays. Add
  a targeted test and grow the golden suite with bot replays that exercise
  specials, then update ch 3's Golden Replays section.
- Web game: `web/` (TypeScript, Vite, PixiJS). It never applies rules: it
  sends moves to the WASM engine, animates the returned events, and checks
  its sprites against `view()`. `docker compose up --build` serves it at
  `localhost:8080`. `?level=&seed=` reproduces a board; "download replay"
  saves the moves in the golden-replay shape. Identity is an anonymous
  browser ID plus an optional dev sign-in with made-up `@example.com`
  accounts (HS256 tokens with Google's claim names); real Google sign-in
  belongs to a hosted version later.
- `AGENTS.md` (Dec 23) is the reader-facing guide for coding agents:
  layout, commands, and the rules (analysis never reads `lake/truth/`,
  keep seeds, change rules in the engine, main scripts write numbers and
  figure scripts only read). Keep it short, and update it when the layout
  changes. This file stays the author's notes.
- Ch 27's code: `code/ch27/` (simulator data `simdata.py`, `features.py`,
  `models.py`, and the main script `ltv.py`; moved from `code/ltv/` on
  Dec 23 to match the other chapters). Every number in the chapter comes
  from `out/ch27/ltv.json` (seed 27); `ltv.py` also writes the tables the
  figures and Ch 28 read to `out/ch27/ltv/` (`ltv_try/` for `--out
  ltv_try.json`). Figures from `scripts/figures/ch27_figures.py`, which
  only reads. Ch 28's `ua.py` takes `--ltv` to pick Ch 27's run. Ch 28's code is `code/ch28/ua.py`,
  built on Ch 27's cache, with numbers from `out/ch28/ua.json`.

## Working with Ben

- Ben handles git himself. Never run git commands that change the repo;
  hand over files or patches.
- **Delivery (Ben, Dec 21):** Ben's repo folder on his Mac
  (`~/vs_code/match3/GameDataBook`) is connected with write access. Build
  and test in the cloud copy, then copy the changed files straight into his
  working tree (and delete files the change removes). He reviews `git
  status` and the diff, then commits and pushes. No patches or bundles.
- **Engine and simulator changes don't ripple (Ben, Dec 18):** when
  changing the simulator or engine, don't fix other chapters' numbers,
  text, or figures to match. Hold those corrections until the book is
  mostly complete and the simulator and engine are stable; log what
  would change here instead.
- Game design: talk through one decision at a time and wait for his call;
  don't jump ahead to later rules or build before he says to. Log each
  decision here as it's made.
- Naming the reference games and studios behind Gem Garden is fine (Dec
  14). Art, UI, sound, and music stay original, never copied from other
  games.
- The book is a full-color KDP print; keep game colors print-safe.
- He adds detail from his own experience as chapters are written. Ask for
  facts behind existing items rather than filling gaps.
- His view, where it fits: roughly 2014 to 2018 was a collaborative period in
  game analytics (the Gaming Analytics Summit, #gamesUR, GDC), and that
  community faded. The book is partly an attempt to restore that shared
  knowledge. Get specifics from him.

## Source material

- `OUTLINE.md`: how much each chapter can build on Ben's earlier work.
- **Ben's Medium posts:** an export is in his Downloads folder
  (`medium-export-75f9658c…`); the zip index is corrupted but `unzip`
  recovers the files. Link posts as `https://medium.com/p/<id>`.
- **Papers:** "Modeling Player Retention in Madden NFL 11" (IAAI 2011; an
  early partial-dependence analysis, observational, which ch 18 contrasts
  with an experiment), "A Data Mining Approach to Strategy Prediction"
  (CIG 2009), and the dissertation (EISBot).
- **Talks and decks** (slideshare.net/BenWeber1): Game Analytics & ML
  lecture, Holding Effective Data Meetings, Mining the Madden Experience,
  EverQuest Landmark recommender (GDC 2015), behavior trees (GDC 2017),
  Zynga AutoModel decks, Building an Applied Science Portfolio.
- **Repos:** bgweber/StartupDataScience, GameAnalytics, DS_Production,
  eisbot, Twitch, JNIBWAPI, AdtechBook.
- **Ben's experience to draw on (ask for details):** Microsoft Studios user
  research (Xbox One launch titles *Sunset Overdrive* and *Ryse*, used in
  ch 13); EA (Madden); Sony Online Entertainment (subscription upsell,
  Sonamine as the baseline before bringing it in house); Zynga (level
  generation, then Spell Forest, then AutoModel; the in-house LTV model,
  built in 2019 instead of AlgoLift); Twitch (a mixed science team that
  later split into applied scientists embedded in engineering); Chartboost
  and Aarki.
- **Closest prior art:** Roohi et al. (Aalto and Rovio), "Predicting Game
  Difficulty and Churn Without Players," CHI PLAY 2020. Position the
  simulator against it in ch 4 and ch 19 (Calibrating, old ch 22).
- **Excluded sources:** Navid Aghdaie's 2015 EA deck, the EA DDA patent,
  sponsored GDC vendor sessions, and Goh's *Data-Driven Game Development*
  (2026). Keep Nick Lim (Sonamine) and Dmitri Williams (Ninja Metrics)
  GDC talks despite the vendor ties.

## Final cleanup (before publishing)

- **ChatGPT review (Dec 24; Ben: "add these to our final touches").**
  - *Simulated truth vs. empirical truth, as a recurring principle.* The
    simulator's truth is conditional on its assumptions. Make three levels
    of evidence explicit and keep them apart throughout: (1) correct
    against known simulated truth, (2) agrees with observed player
    behavior, (3) evidence that a decision improves real business
    outcomes. Candidate line: "A model can be correct about the simulator
    and still be wrong about the real world." Partly done Dec 24 (method
    vs. design findings in the Ch 20, 24, and 29 conclusions); the
    three-level frame is not yet in the book (Ch 1's limits paragraph and
    Ch 19 are natural homes).
  - *Strengthen the human validation story.* The 27 playtest replays
    (`playtest/ch22/`) are a strength; show more of where humans behave
    differently from the bots, so readers don't confuse a strong
    game-playing agent with a realistic model of people.
  - *Rules spec vs. engine version.* Done Dec 24: RULES.md and the engine
    both say v10, Ch 5's sample event now says 10, `sim/gemsim/lake.py`
    reads `match3.RULES_VERSION` instead of its own copy, and a test
    (`rules_md_matches_engine_version` in `engine/core/tests/rules.rs`)
    fails if RULES.md and `RULES_VERSION` disagree.
  - *The first 15 minutes.* Make clone, play Gem Garden, run one Try it,
    and see how the game connects to the analytics exceptionally smooth.
    Done so far: the stale-image check in `try` (Dec 24) and faster engine
    tests (`[profile.test] opt-level = 2`). Still to do: time a fresh clone
    on Windows and Mac end to end, and write the result into the README.
  - *The repository as part of the book's identity.* Done Dec 24: preface
    section "The Book and Its Repository," the welcome page (web and
    print), "What You'll Build," the README intro and callout, and Ch 1's
    map of the code.



- **Design voices (Ben, Dec 20 and 21).** Make room for designers and
  some of the field's greats, one anchor per place: the preface (who
  designs games and how the book serves them; *Game Balance*, Schreiber
  and Romero, 2021, and *Game Mechanics: Advanced Game Design*, Adams and
  Dormans, 2012, as the design books to read alongside; no Romeros-at-UCSC passage, Ben, Dec 21), the Part IV opener ("data informs, the
  designer decides," with Brenda Romero's Train, 2009, "The Mechanic is
  the Message"), Ch 20 (Game Balance; planning note there), and Ch 24
  (Machinations, Adams and Dormans; Ben's Ascend story). Decide after Part
  IV whether "Design" returns to the subtitle (option: "Simulation,
  Analytics, Experimentation, Design, and Personalization").

- **Design-side books, woven in (Ben, Dec 23: "expand the book
  audience").** Besides *Game Balance* and *Game Mechanics*: Will Luton,
  *Free-to-Play: Making Money From Games You Give Away* (New Riders, 2013;
  not "Free2Play"); Charlie Czerkawski, *Game Economy Design: Metagame,
  Monetization and Live Operations* (CRC Press, Oct 2024); Oscar Clark,
  *Playing with Balance: Game Economy Design* (CRC Press, 2026); Stanislav
  (not Miloš) Stanković, *Game Design for Free-to-Play Live Service*
  (Springer, 2024). Placed in the preface (a shelf paragraph after "Who
  This Book Is For"), Ch 20 (Clark beside Game Balance), Ch 24 (Luton,
  Czerkawski, Clark after Machinations), Ch 29's planning notes and
  Sources (Czerkawski, Clark, Stanković), and Appendix B. Claims about
  them come from publisher descriptions and tables of contents only;
  check against the books before saying more. Luton's Appendix C is an
  interview with Mark Pincus (March 2013), a possible link to Ch 17.
- **Audience (Ben, Dec 20 to 23).** The book is for everyone who builds
  and runs a live game: designers, PMs and producers, engineers (game,
  server, data, ML), analysts, data scientists, and user researchers,
  plus career changers and students. The preface's "Who This Book Is
  For" and reading paths (designer, PM, and engineer paths, Dec 23) say
  so. It isn't a textbook.
- **Never mention Train (Ben, Dec 24).** Brenda Romero's *Train* is out of
  the book; cite Ian Schreiber and Brenda Romero's *Game Balance* for design
  judgment instead.
- **Ch 30 plan (Dec 24).** The planning notes in `chapters/30-red-alerts.qmd`
  hold the anchor (Ben's S2S click tracking change, from "The ML Death
  Spiral"), supporting stories, the code reds sources (Cox's severity
  scale from GDC Online 2011, Riot, Roblox, Bungie), and option A (a
  tracking bug on a broken lake copy; Ben said yes). Ben's S2S details
  are in the notes; the code reds section stays general, with his ad tech
  example as the one first-hand story (also told in his AdtechBook Ch 40).
- **Ch 9's dashboard and the live ops calendar (Dec 24).** Ch 9 now says
  its dashboard doesn't draw the calendar yet and points to Ch 29's table.
  In the simulator and engine pass, consider adding calendar annotations
  (shaded event bands) to `code/ch09/dashboard.py`, then restore Ch 9's
  "comes with Chapter 29" wording.
- **Repo polish for readers' coding agents (Ben, Dec 23: "add a note to
  work on this at the end").** Already done on Dec 23: Ch 27's code moved
  from `code/ltv/` to `code/ch27/` like every other chapter, and
  `AGENTS.md` at the repo root covers `try_it.py`, `lake/bronze/` against
  `lake/truth/`, and the Rust and Python build. Confirmed Dec 23: the reference run
  from `code/ch27/` (200,000 installs, the tools image's package
  versions) rebuilt Ch 27 and Ch 28 with every number unchanged. At the
  end: (1) run `try 27` and `try 28` on Ben's laptop; (2) reread
  `AGENTS.md` against the final layout; (3) decide what a reader's Claude
  Code sees, since it loads `CLAUDE.md` automatically and this file is
  the author's notes (one option: move these notes elsewhere and make
  `CLAUDE.md` a short pointer to `AGENTS.md`).
- **Companion labs, later (Ben, Dec 23: "lets wait on adding this in
  later").** Keep each chapter's Try it as the quick start, and add deeper
  30 to 60 minute labs outside the manuscript (for example `course/labs/`,
  one markdown file per chapter). Each lab: a baseline run (the `try NN`
  command and reference numbers), two or three guided modifications drawn
  from the chapter's Try it and Frontier Methods, and a check against the
  simulator's truth (`lake/truth/` or a test script) with one or two
  design or product questions. A `labs/README.md` tip on pointing a
  coding agent at a lab file and its `code/chNN/` folder. Do this after
  the book is code complete, with the Try it pass, as part of completing
  the book (Ben, Dec 23). The labs sit outside the manuscript and don't
  change it. Example tasks from the suggestion: Ch 8's DAU shortfall from
  late events at `--offline 0.2`; Ch 28's postback schemes (the chapter
  compares two-day revenue in $1 steps, on an exponential scale, and
  predicted LTV, not "two-tower against equal-revenue buckets," so word
  the task from the chapter). File names like `course/labs/ch08_lake.md`.

Ben's plan (Dec 19): text first, then a simulator and engine pass, then
every Try it once the book is closer to code complete.

**Scaling simulations (Ben, Dec 20):** note that Cloud Dataflow can run
many more simulations in parallel (Ben's 2018 post "Scaling Game
Simulations with DataFlow": seeds in, one headless game per element,
results to BigQuery, autoscaled workers). PySpark is an option, but Ben
prefers building on the Dataflow approach. A figure of server-based,
scalable simulation would be good, probably in Ch 21 or Ch 23 rather
than Ch 18. Keep the book's Try it runs local.

**Reader feedback to address once the whole book is drafted (Dec 20,
outside review of Parts I to III; Ben: wait for the full draft):**

1. Part II reads as architecture-first. Add a sentence or two near the
   top of Ch 5 to 11 naming the player question each one makes possible
   (for example, Ch 6's identity map is why Ch 9 and 14's retention can
   be trusted).
2. Simulated truth isn't production. Ch 1 and Ch 4's validity table say
   it, but later chapters rarely do. Add one line wherever a chapter
   grades a model or test against the truth (AUCs, uplift, sample
   sizes): the simulator shows whether a method works, not how large its
   gains will be in a real game. Once per chapter, not a refrain.
3. Prerequisites undersell the book. Preface: say Docker is needed to run
   anything, and that lakes, identity resolution, production ML, and
   causal inference are taught from scratch, not assumed.
4. Part III (and later parts) can read like separate essays. Give the
   part pages (now title only) a short opening: the questions the part
   answers, in order, on the same Gem Garden players.
5. Studio versus publishing analytics fades after Ch 1. In the part
   openings, say who usually owns each chapter's methods and what
   decisions they support; Ch 16 should say up front it's publishing work.

**Simulator and engine pass (found Dec 19, auditing Ch 5 to 17):**

- **Engine:** nothing needed. Every rate table is stamped (rules v10),
  including `sim/data/level12_plus3.csv`.
- **Done Dec 19 (Ben asked): Ch 17's level 12 experiment now starts on
  the config's date.** `level_change["from"]`; exposure is the first level
  12 start after day 14; reference rerun. Original note:
  **Ch 17's level 12 experiment ignores the config's start date.**
  `server/config/v2.json` publishes it Jan 19 (sim day 14); Ch 7's replay
  respects that, but `code/ch17/experiments.py` gives treated players 23
  moves from day 0. Give `level_change` a start time, count exposure as
  the first level 12 start after it, rerun the Ch 17 reference (about 16
  minutes), and refill the chapter (template approach: every number from
  `out/ch17/experiments.json`). Players past level 12 before day 14 are
  never exposed, a point worth a sentence.
- **The reference lake doesn't play the config's experiments.** gemsim
  never applies them, so treated players played level 12 with 20 moves
  while Ch 7's server assigns them 23. Add a gemsim option that reads
  `server/config`, assigns with `events/assign.py`, plays treated players
  with `level_change`, and writes `experiment_exposure`. It changes the
  Ch 4 to 10 numbers, so do it in the same rerun as the tangled-installs
  fix below.
- **Events marked in_game that the simulator never writes:**
  `booster_used` and `store_viewed` (client), and `inventory_changed`,
  `purchase_reversed`, `experiment_exposure` (server, only after a Ch 7
  replay). Ch 8 to 16 read the simulator's lake, so they never see them
  (why Ch 8's gold is gross of reversals). Booster use and store views
  belong with Ch 24's store and booster model; simulated reversals with
  this rerun.
- **Deferred Try it fixes for Ch 8 to 10** (see the Ch 7 handoff): try 10
  needs `docker compose build sim` and a `run.json` check; Ch 10's
  deletion job should read the server's request queue; Ch 8's gold should
  net out reversals; Ch 9's "$0.00 against $0.00" without a truth table.

Things to do once the chapters are drafted, so the repository matches the
book as it ends up:

- **Simulator's tangled installs (Ben, Dec 18: "leave it, but make a note
  of this as a clean up once the full book is drafted").** In
  `sim/gemsim/play.py`, line 139 resets each day's clock to the player's
  favorite hour without checking where the previous day's play ended
  (sessions are 1.5 to 6 hours apart, line 235), so 225 of the Chapter 4
  lake's 5,000 installs play two stretches at once: levels go backward by
  time, or a level starts before the last one ends. Totals are right; only
  timestamps overlap. Fix: carry the clock across days,
  `t = max(t, p.install_ts, day * 86400 + ...)`, with `t` set before the
  day loop. Then rerun every simulated number, figure, and Try it in
  Chapters 4 to 10 (and later chapters by then); in Chapter 7, retell
  "Gem Garden's Server" in the past tense ("the first time we ran it, it
  caught a bug"), drop `tangled()` from the grade in
  `code/ch07/replay_clients.py` or keep it as a check that finds none,
  and update the 948 of 948 and 50 tangled in Ch 7, `WALKTHROUGH.md`,
  `code/try_it.py`, and `server/test_ch07.ps1`.
- **Story density pass (Ben, Dec 16: "once we have book draft we can
  sanitize it").** Keep drafting with Ben's stories for now. In the final
  pass, aim for one anchor story per chapter in the opening and at most one
  or two short supporting examples later, each ending on the general
  lesson; balance Zynga-heavy chapters with other studios' public
  examples; tell Crazy Cake Swap fully once (Ch 3) and reference it
  elsewhere; trim stories that are color rather than evidence (EISBot,
  Cosmos, Brood War replays). Heaviest as of Dec 16: Ch 3, 5, and 7. List
  every cut for Ben so he can restore any.
- **Course guide (Ben, Dec 16).** `course/README.md` describes how a
  course can use the book and the repository: what the repo provides, what
  an instructor can change (simulator flags, player traits, identity
  rates, levels, rules, contracts), a topic-to-chapter map, and where it
  could fit (UCSC's CMPM 230 and game design courses, Utah's Division of
  Games). Match it to the book as written: the chapter map to the final
  chapters, the list of things to change to the final simulator, pipeline,
  and game server, and the Docker requirements to the final setup.
  Recheck the course numbers and catalog facts (Utah's analytics hire and
  any new course).

## Book launch posts (later; Ben, Dec 24)

Ben will write launch posts with Claude later. Ideas saved for them:

- **The pitch (from ChatGPT's review, Dec 24; Ben wants it called out):**
  the strongest selling point may not be a comprehensive book about game
  data science. It's a small, inspectable game data science ecosystem that
  readers can learn from, run, challenge, and extend. The README features
  it as "What this is."
- **The framing that goes with it (same review):** the project is closer
  to a reproducible reference implementation of a game data science
  organization than to another book on SQL, dashboards, or predictive
  modeling. The book explains, the game is the environment, the simulator
  makes populations and ground truth, and the reader can change
  assumptions and see what happens. It ages well: tools change, and the
  problems and the simulated environment stay useful.
- **Proof points to show, not tell:** the epilogue's 15 levels written by a
  language model and tuned by a playtesting bot, playable after the
  islands; 27 human playtest replays; every Gem Garden number from a
  script; one command per chapter.

## Open items for Ben

- **Simulator locked as version 1.0 (Dec 24).** `sim/LOCK.json` holds
  hashes of `sim/gemsim/*.py`, `sim/data/`, the engine source (the same
  fingerprint as the tools image's), the shipped levels, and
  `tools/requirements.txt`. `python -m sim.gemsim.lock --check` fails on
  any change; CI runs it before rendering, and `try` prints a note. To
  change the simulator for good: make the change, `--bump` the version,
    regenerate every affected number and figure. Dec 24 port, still 1.0
  (nothing was published on it): the hidden population (`PARAMS`, `REAL`,
  `traits()`) moved from `code/ch19/calibrate.py` to
  `sim/gemsim/populations.py`, and Chapter 27's year-long simulator from
  `code/ch27/simdata.py` to `sim/gemsim/yearly.py` (`simdata.py` is now a
  shim with the same names and commands). Ch 20 and 23 to 30 import the
  population from the simulator. Checks: the ported code gives
  byte-identical tables (5,000 devices, and the full 200,000-device year
  against the old cache), and Ch 30's 150,000 installs give identical
  players and the same printed numbers (its revenue sums differ in the
  16th digit, from parallel addition). Chapter-level truth assumptions
  (Ch 12, 13, 25, 28, 29, 30) stay in the chapters, where the Try its edit
  them; the code lock covers them. The web client and the game server are
  reader exercises and stay unlocked (Ben, Dec 24). The game is locked too
  (Ben, Dec 26): the lock's `game_levels` part hashes every file under
  `engine/levels/`, the playtest islands and epilogue levels included.
  Before locking, the 19 levels after 50 were renumbered with no gaps
  (Ben, Dec 26): islands 901 to 904 are now 51 to 54, and the epilogue's
  905 to 919 are 55 to 69 (files, replays in `playtest/ch22/`, LLM drafts,
  code, and text). The web game labels every level "Level N". Ch 22 seeds
  its bot draws with the level ID, so it was rerun and rebuilt (small
  shifts, such as greedy's island win rate 94% to 86%); the epilogue's
  rerun matched exactly.
  The chapter code is locked too (Ben, Dec 26): the lock's `chapter_code`
  part hashes `code/` and `events/`, leaving out what .gitignore leaves out
  and the dbt models `code/ch11/dbt_run.py` regenerates. Before locking,
  22 listings were added to the chapters that build things (Ch 4, 6, 7,
  17 to 24, and 30), each an excerpt of the file it names, and
  `scripts/checks/listings.py` checks all 55 Python, SQL, YAML, and Rust
  listings against the repository (75% of a listing's tokens, in order,
  in one file; four illustrative listings exempt). The book went from
  360 to 376 pages. No code changed for the listings, so no Try it reran. `out/` is gitignored, so reference results live
  on each machine only; the regeneration remakes all of them. The book's
  numbers were regenerated on 1.0 (Dec 25 to 26), and the copyright page
  now says "version 1.0 of the player simulator and version 10 of the
  game's rules" (Dec 26).


- **Try it pass (Dec 24) and what the simulator lock must pick up.** Every
  Try it from Ch 1 to 31 and the epilogue was run (Ch 1 to 5 on Ben's
  Windows laptop, Ch 6 on in the cloud), except `try 26`, which needs the
  tools image's PyTorch: run it in Docker. Box text, WALKTHROUGH.md, and
  `try_it.py` were fixed to match; no simulator or engine code changed.
  Fixed in code: Ch 11's contract exercise crashed when a test failed (now
  reports the failure and the skipped models), Ch 23 needed the reference
  `out/ch19/calibrate.json` (now falls back to `try 19`'s fit, like Ch 20),
  Ch 27 crashed at 20,000 installs (bootstrap sizes above the test set are
  skipped; the 100,000 run is unchanged), and Ch 28 printed raw debug
  output (now a summary). Times were rescaled to Ben's laptop, which runs
  about 2.2 times slower than the cloud workspace. The regeneration after the
  lock is done (Dec 25 to 26, in the cloud). Ch 4 to 11 were made before
  rules v10 and the combo setting, so their data figures, tables, text
  numbers, and alt text were redone from new reference runs (`lake_ref`
  seed 4, `lake_ref_messy`, the 30,000-person `lake_identity`, and the
  5,000-install `lake` for Ch 7 and the WALKTHROUGH). The chapter notes
  below keep the numbers of their day; the chapters are the current ones.
  Ch 12 to 31 and the epilogue were rerun one at a time and matched the
  book, except Ch 23's button levels (win rate 13% to 16%, loop vs button
  +7.9 to +7.6 days and -$0.76 to -$0.81; a clean rerun agreed) and one
  Ch 13 table cell (level 30 "No game reason" 40% to 39%), both fixed.
  Ch 31's trace moved lake.py line numbers by one (the RULES_VERSION
  import); the book names only files.




- **Zynga and the iOS conversion value (Dec 16).** Ben's story of how
  Zynga approached the SKAdNetwork conversion value after ATT: a brief
  mention in Ch 6 ("What Privacy Rules and Browsers Change") and the
  details in Ch 28. Hidden notes are in both chapters; waiting on Ben's
  details.

- **Ch 6 opt-out and deletion (Dec 16): done.** "Opting Out and
  Deletion" section with `identity-unlinking` (Fig 6.5, full page,
  `fig-pos="p"`), GDPR Articles 7 and 17 and Recital 26 cited, and the
  pitfall "A map you can't take apart". Ch 7 and Ch 10 planning notes
  carry the server endpoint, deletion through every layer, and simulator
  requests.

- Preface: the Ovans publication year (2023 or 2024), the Zynga simulator
  lineage in "Why I Wrote This Book," the role summaries in "My Background
  in Games," and the acknowledgments (confirm Alex Champandard).
- Ch 3: answered Dec 14 (Crazy Cake Swap: Unity game, separate Java
  simulator for testing generated levels, no headless mode; the mismatch
  grew and parity problems cascaded).
- Ch 24: Ben's Ascend: Hand of Kul story (one currency, players ran out a
  few hours in); details to come, note in Ch 24's planning comment.
- Ch 12 (drafted Dec 18): Ben to review the Sunset Overdrive telling.
  Hopson's "Fable's Golden Path" is about the breadcrumb trail (Ben, from
  the book; now said in the text). The learning assumptions (30% never,
  median 40 attempts, setting 0.2) are provisional: the game is rebuilt in
  the tuning chapters, nothing is locked in (Ben, Dec 18); rerun Ch 12
  then.
- Ch 21: how to describe the book's own LLM-assisted bot building (drafted Dec 21 in "Teaching the Bot to Set Up Power-Ups"; confirm).
- Ch 29: anything from Zynga's side of Empires & Puzzles to share.
- Ch 13: the intended reading of the Halo 3 point ("we shouldn't take
  humans out of the loop").
- Ch 10, 17, 23: what to include about Zynga data governance. (The
  Crazy Cake Swap simulator measured the moves a bot needed to finish a
  level; see Ch 3. The Zynga Markov-chain economy simulation was removed
  from Ch 4 on Dec 17 at Ben's request; see the note in Ch 24.)
- Ch 5: the v1 price ladder behind `extra_moves_offered.price_coins`
  (extra moves are planned, not built), the heartbeat interval (draft 60 s), the Hands-On
  ports and paths (8080 game, 8081 collector with a file browser), the
  Halo Waypoint support article's title, the year of the SoCC paper on
  Cosmos, and a better source than Halopedia for Bungie.net stats.
- Preface: it says chapters end with "references," but chapters use
  footnotes and Appendix B. Its conventions section also says "Today,"
  which breaks the write-to-last rule.
- Sources with `TODO` comments: CausalImpact (Brodersen et al.), "Models as
  Web Endpoints," Hopson's 2001 "Behavioral Game Design," and the
  GamesIndustry.biz Luke Dicken interview.
- Level tuning (archived in `engine/levels/curve/`; the live set is the 10
  showcase levels): 200 levels (Dec 12). `engine/levels/make_levels.py` keeps
  the hand-made layouts of 1-20, generates 21-200 from fixed seeds, and sets
  every move limit from a target random-bot win rate (falling from about
  88% to 62% over the game; hard levels every 5th, about 18 points lower;
  super hard every 10th, about 33 lower; a breather after each spike).
  Later levels layer more of what exists: more goals at once, double
  jelly, trickier holes, a fifth color. `engine/levels/difficulty.csv` has
  the curve. The obstacles are now built; add them to `design()` when the curve is rebuilt.
  Retune after playtests.
- Possible forewords or blurbs: Ian Schreiber, Magy Seif El-Nasr.
- Before print: proof screenshot-heavy pages in color.
