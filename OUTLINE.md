# Outline

The plan for the book, kept in sync with `_quarto.yml`. The chapter files in
`chapters/` hold each chapter's outline and sources.

## The approach

- **A simulated game with ground truth.** Readers build a match-3 game,
  simulate the devices that play it, and check every metric, model and
  experiment against the truth, which no real game provides.
- **Hands-on code runs locally from this repository.** `docker compose up`
  starts the web game; the game server, the simulator, and every chapter's
  exercise run with `docker compose run`.
  Data lives as Parquet in bronze, silver and gold layers, queried with
  DuckDB in-process. Cloud services (GCP as the reference, with AWS, open
  source and Databricks equivalents) are discussed, not required.
- **Written to last.** Chapters teach ideas that don't change. Product
  names live in one mapping table at the end of the scale chapter, and
  anything that changes with the code (the event dictionary, the simulator
  reference) lives in the repository docs, not the book.
- **Every part stands alone.** Planned: prebuilt, seeded gold tables in
  `data/gold/v1/` (not built yet) let readers start any part without
  running the pipeline.
  The preface has a choose-your-own-adventure reading guide.
- **Every chapter** follows the AdtechBook's shape: an opening that sets up
  the problem, often with a story from the author's work, topic sections, a
  way to try the ideas on Gem Garden, and a conclusion that leads into the
  next chapter.
- **Grounded in sources.** Claims come from the author's own work, cited
  talks, books and papers, or results readers reproduce in the simulator.

## Table of contents

### Part I: The Game and Its Players

1. **Data Science for Games.** What do data teams in games actually do, and how does the free-to-play business shape that work?
2. **A Match-3 Game from Scratch.** What is the smallest match-3 game that still produces realistic data and interesting design problems?
3. **Determinism, Headless Play, and Replays.** How do you make sure the game in the browser and the game in the simulator behave exactly the same?
4. **Simulating Players.** How do you simulate a population of devices that install, play, pay and churn like real players, and what do you get from knowing the truth?

### Part II: Instrumentation and the Analytics Pipeline

5. **Telemetry Design.** Which events should a game send, and how should they be structured so they are still useful years later?
6. **Identity.** Who is a player, when most players never log in and devices, reinstalls and browsers keep splitting them into new IDs?
7. **The Game Server.** What does a game backend need to provide for analytics, experiments and live ops?
8. **The Lake.** How do raw events become tables that analysts and models can trust?
9. **Core Metrics and the Dashboard.** How do you define a game's core metrics once, so every report, notebook and alert agrees?
10. **Governance: Lineage, Quality, and Privacy.** How do you know where a number came from, whether it's right, and whether you're allowed to keep the data behind it?
11. **The Same Pipeline at Scale.** What changes when the same pipeline has to handle billions of events a day?

### Part III: Understanding Players, Quantitative and Qualitative

12. **Funnels and the First-Time User Experience.** Where do new players drop off, and how do you find out?
13. **Mixed Methods.** What can't telemetry tell you, and how do qualitative research and data work together?
14. **Retention and Churn.** Why do players leave, and which parts of the game keep them?
15. **Segmentation and Anomaly Detection.** Who are your players, and which of them aren't playing fair?
16. **Player Features at Portfolio Scale.** How do you build models for many games without hand-engineering features for each one?
17. **Experiments.** How do you run A/B tests on a game, from a harder level to a new offer, when the metrics that matter are skewed and revenue comes from a handful of players?

### Part IV: Designing the Game with Data

18. **Measuring Difficulty.** How hard is each level, for which players, and how do you tell difficulty from fun?
19. **Calibrating the Simulator.** How do you fit a player model to real behavior, and how do you know when it's good enough?
20. **Tuning Difficulty.** What win rate keeps players playing, and how do you find out without fooling yourself?
21. **Playtesting with Bots.** Can a bot tell you how hard a level is before any player sees it?
22. **Bots That Play Like People.** How do you build bots that play the way people do?
23. **Generating Levels.** Can you generate levels that hit a target difficulty curve, and check them without human playtesters?
24. **Economy Design.** How do coins, lives, and boosters flow through the game, and what breaks when they don't balance?

### Part V: Monetization and Growth

25. **Propensity and Uplift.** Should you target the players most likely to buy, or the players most likely to be persuaded?
26. **Recommendations and Personalized Offers.** Which offer should each player see in the store?
27. **Predicting LTV.** How much is a new player worth, and how early can you tell?
28. **User Acquisition and Attribution.** Which channels bring players worth more than they cost?

### Part VI: Running a Live Game

29. **Measuring Live Ops.** How do you run events, seasons, sales and content updates, and know what they did?
30. **Red Alerts.** DAU just dropped. Is it real, where is it, and what caused it?
31. **Building a Great Data Team.** How do you build the team that does the work in this book, and how does it turn findings into changes in the game? (Merged with Running the Analytics Function, Dec 23.)

**Epilogue** (unnumbered, drafted Dec 24). Fifteen new levels, 905 to 919, written by a language model and tuned with the book's methods; what the loop can't do; where the field is heading; make it yours.

**Appendices:** A. Glossary. B. Further reading, by part.

## Threads

Topics that run through several chapters instead of living in one. Planned
Dec 15, 2026, after a reader review of another free-to-play analytics book
marked it down for underweighting live ops, newer monetization models,
privacy-limited attribution, and ML.

- **Live ops.** One chapter (29), threaded through the rest: content
  cadence in the simulator (4), the calendar served by remote config and
  stamped on events (7), calendar annotations on the dashboard (9), events and retention (14), testing events (17), event currencies and passes in the economy (24), LTV under an event calendar (27), live ops incidents
  (30). Gem Garden doesn't get a season pass or events. Chapters 24 and 29
  discuss them with real games, led by Empires & Puzzles, and use the
  simulator for what Gem Garden can show, such as content cadence against
  difficulty tuning.
- **Privacy.** Not the default framing, but present wherever it changes the
  method: the logged-in and logged-out states and consent (6), the states
  carried as columns (8), metrics with partial coverage (9), the rules
  themselves, including EU rules aimed at games (10), personalized pricing
  (26), and privacy-limited attribution next to deterministic attribution
  (28).
- **ML and AI.** Already the spine of Parts III to V. Additions: a dynamic
  pricing section, with where personalized pricing is and isn't legal (26),
  and LLM-written bots (21), which is how this book's own bots were built.
- **Ground truth (Dec 16 review).** Chapter 4 names three kinds of
  knowledge: what the simulator knows, what the game logs, and what an
  analyst can infer. Every later chapter that estimates something reports
  the estimate next to the truth: stopping versus quitting (14), observed
  versus true experiment effects (17), assumptions versus fitted parameters
  (19), bot versus player win rates (20, 21), and propensity versus true
  uplift (25, 26).
- **The analytics loop (Dec 16 review).** Chapter 1's loop (Question,
  Record, Analyze, Refine) is the book's working method. Name it, with
  those four words, where a later chapter runs through it: a difficulty
  change (18 to 20), an experiment (17), an economy change (24), and a live
  ops incident (30).
- **The shared engine (Dec 16 review).** Chapter 3's one engine and golden
  replays are why bots and generated levels can be trusted; Chapters 21 to
  23 refer back to them.
- **Drafted chapters to revisit for the threads:** Chapter 1 (an Empires &
  Puzzles line in "Games as a service"), Chapter 5 (a config-version or
  event-context field, if the contract lacks one), and Chapter 27 (event-
  driven spend in LTV).

## Source material by chapter

How much each chapter can draw on the author's earlier work, from the review
of posts, talks, papers and repositories, and where each chapter stands:

| Ch | Title | Prior work | Status (Dec 21, 2026) |
|---|---|---|---|
| 1 | Data Science for Games | Strong | Drafted |
| 2 | A Match-3 Game from Scratch | Partial | Drafted |
| 3 | Determinism, Headless Play, and Replays | Strong | Drafted |
| 4 | Simulating Players | Partial | Drafted |
| 5 | Telemetry Design | Strong | Drafted |
| 6 | Identity | Partial | Drafted |
| 7 | The Game Server | Partial | Drafted |
| 8 | The Lake | Strong | Drafted |
| 9 | Core Metrics and the Dashboard | Strong | Drafted |
| 10 | Governance: Lineage, Quality, and Privacy | New | Drafted |
| 11 | The Same Pipeline at Scale | Strong | Drafted |
| 12 | Funnels and the First-Time User Experience | Partial | Drafted |
| 13 | Mixed Methods | Partial | Drafted |
| 14 | Retention and Churn | Strong | Drafted |
| 15 | Segmentation and Anomaly Detection | Strong | Drafted |
| 16 | Player Features at Portfolio Scale | Strong | Drafted |
| 17 | Experiments | Partial | Drafted |
| 18 | Measuring Difficulty | New | Drafted |
| 19 | Calibrating the Simulator | Partial | Drafted |
| 20 | Tuning Difficulty | Partial | Drafted |
| 21 | Playtesting with Bots | Strong | Drafted |
| 22 | Bots That Play Like People | Partial | Drafted (Ben's 27-game playtest) |
| 23 | Generating Levels | Strong | Drafted |
| 24 | Economy Design | New | Drafted (Ascend story; economy experiments) |
| 25 | Propensity and Uplift | Strong | Drafted (SOE buy-or-build and two-stage story; offer targeting) |
| 26 | Recommendations and Personalized Offers | Strong | Drafted (Landmark and Riot; UGC decoration store; CF vs two-tower retrieval and ranking; offline vs live) |
| 27 | Predicting LTV | Partial | Drafted (simulated players, Dec 23) |
| 28 | User Acquisition and Attribution | Strong | Drafted |
| 29 | Measuring Live Ops | Strong | Drafted |
| 30 | Red Alerts | Strong | Drafted |
| 31 | Building a Great Data Team | Strong | Drafted |

*Strong*: directly builds on published work or shipped systems.
*Partial*: earlier work covers part of it, with new methods or updated code
needed. *New*: little prior material; needs the most research.

## Decisions so far

- The hands-on work uses simulated data only. The public game is published
  with the web edition (`/play/`) and sends no telemetry.
- The game core and the simulator are kept in parity with golden replays.
- Identity covers logged-in and anonymous players, and the web client.
- Privacy is part of governance, alongside lineage and data quality.
- Appendices are limited to the glossary and further reading.
- Live ops stays one chapter, threaded through the book; Gem Garden doesn't
  add a pass or events, and the book discusses them (Dec 15, 2026).
- Privacy is a thread, not the default framing (Dec 15, 2026).
- Chapter 26 adds a dynamic pricing section on what's legal; Chapter 21
  adds LLM-written bots (Dec 15, 2026).
