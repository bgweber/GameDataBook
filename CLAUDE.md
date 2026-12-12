# CLAUDE.md: notes for writing this book

Context for an AI agent picking up work on this book. It's for the author
and agents writing the book, not for readers. Read it all before editing.
(A reader-facing AGENTS.md, like the AdtechBook's, comes later, once there is
code for readers to run.)

## The project

*Data Science in Games: Analytics, Experimentation, Simulation, and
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
- **Title:** chosen Dec 2026 to pair with *Data Science in Production*. The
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
| Ch 3, Determinism, Headless Play, and Replays | First draft | Real engine drift experiment |
| Ch 5, Telemetry Design | First draft | Contracts in `events/`; figures from `ch05_figures.py` |
| Ch 13, Mixed Methods | First draft | Survey and segment figures use stand-in data |
| Ch 27, Predicting LTV | First draft | Code in `code/ltv/`, stand-in data |
| All other chapters | Outlines | Covers, Hands-On, Builds On, Sources, Portfolio Project |

The game (Rust engine, web client, Docker) is built at rules v5; see "Where we
stopped" below. There's no game
server, simulator, or pipeline code yet. The web edition publishes from
`main` so readers can give feedback as chapters land.

Good next chapters that don't depend on the simulator: 31 and 32 (team and
function), 6 (identity), 10 (governance), 24 (experiments, with stand-in
data). Ch 2 and 4 wait on the game server and simulator.

### Where we stopped (Dec 10, 2026, end of session)

Pick up here. Nothing from Dec 10 is committed; Ben reviews and commits.

- **Game is at rules v5**, all built and in the working tree: basic matches,
  colorless power-ups (Daisy, Garden Hose, Sprinkler, Rainbow), tap or swap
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
- **Undecided (defaults built in, easy to change):** Hammer per level vs.
  a player inventory (recommended: inventory, for the economy chapters);
  power-ups fire during Rainbow + Rainbow; blasts clip at edges and holes;
  Rainbow + power-up with no gems left just fires the power-up; a blasted
  Rainbow takes the most common color; power-up + Acorn swap.
- **Rule Set A gaps Ben may want:** play during cascades, and an
  end-of-level bonus that turns leftover moves into power-ups.
- **Names still open:** the Rainbow's garden name, and the Daisy power-up
  vs. the Flower blocker (suggestion: rename the blocker).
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
  connection per reader. Prebuilt gold tables (`data/gold/v1/`, seeded) are
  committed so every part can be read on its own (the preface's
  choose-your-own-adventure guide depends on this).
- **One shared Rust engine** in `engine/` (`core` crate), compiled to WASM
  for the web game and to the `match3` Python package (PyO3, maturin) for
  the simulator and bots. `engine/RULES.md` is the spec readers read; they
  never need Rust. Later, a pure-Python reference engine kept in parity
  with the golden replays.
- **Rules (v3):** 9x9 board, 4 colors with shapes, jelly, a hammer booster.
  Specials: 4 in a row makes a line, T or L a bomb (3x3), 5 in a row a
  rainbow, 2x2 a propeller (clears a plus, then flies to a target by goal
  priority, ties drawn from the game's RNG). Add mechanics one at a time,
  with tests and a `RULES_VERSION` bump if replays change.
- **Board mechanics (planned, Dec 2026):** jelly becomes **Moss**, plus ten
  garden-themed mechanics (Crate, Geode, Thorny Vines, Seed Pod, Flower,
  Acorns, Planter Box, Weeds, Storm Cloud, Hummingbird) across about 120
  levels, all 9x9 with holes as level setup. Plan and phases in
  `engine/MECHANICS.md`; `RULES.md` stays the spec of what's implemented.
  Revisit the matching tie rules first.
- **Match rules (agreed with Ben, Dec 2026; in the engine as rules v5):**
  - 3 or more in a row, horizontal or vertical, is a match.
  - **All power-ups are colorless.** A power-up can be tapped to fire
    where it sits (costs a move), swapped with a gem to fire from the
    cell it moves into, or swapped with another power-up to combine.
  - A 2x2 square makes a **Daisy** (the propeller). Its action is not
    settled yet.
  - 4 in a row makes an **arrow**, perpendicular to the match (industry
    standard): 4 horizontal makes a column arrow, 4 vertical a row arrow.
  - A T, L or plus shape (5 pieces, any crossing of a horizontal and a
    vertical run) makes a **Sprinkler** (the bomb), which
    clears the 3x3 around it.
  - 5 or more in a row makes a **rainbow**: one per run, and in runs of 6
    or more the extra gems just clear (garden name and action not settled).
  - **Priority when a match fits several rules:** Rainbow, then Sprinkler,
    then Daisy, then Arrow. So any match with a 2x2 square makes a Daisy
    unless it has a 5-run or a crossing (a 4-run with a square on it is a
    Daisy, not an arrow). One match makes at most one power-up.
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
  - Basic matches are settled and in the engine (v5).
  - **Reference rule sets (Ben, Dec 2026).** Where our rules are silent, use
    Rule Set A as the default, then Rule Set B, then Rule Set C. Ben knows
    which games these are; never name the games in the repo or the book.
    Rule Set A decides: a tap uses a move; a swap with no match and no
    power-up bounces back free; new gems fall in from the top; a Daisy aims
    at goal pieces first; only a swap of two power-ups makes a combo.
  - Also settled: power-ups never match; a power-up caught in a blast fires
    alone, arrows in their own direction; a tapped Rainbow takes the most
    common color.
  - **Combos (in the engine, rules v5).** All start at the swap cell.
    Daisy + Daisy: clear around, then 3 Daisies to 3 different targets.
    Daisy + Arrow or Sprinkler: clear around, fly to the best row, column or
    area, and the carried power-up fires there in its own direction.
    Arrow + Arrow: one row and one column. Arrow + Sprinkler: 3 rows and 3
    columns (a 3x9 and a 9x3 band through the swap cell, not a 3x3 blast). Sprinkler + Sprinkler: 5x5. Rainbow + power-up: every gem of
    the most common color becomes that power-up (arrows point at random)
    and all fire, each Daisy to its own target. Rainbow + Rainbow: clear
    every tile on the board; jelly, boxes and other blockers take one hit
    (confirmed by Ben).
    Rainbow + power-up details: the swapped power-up fires too; converted
    gems count toward collect goals (key for later pot/unlock mechanics);
    each converted Daisy clears around itself and flies to its own target;
    they fire one after another, quickly; no cap; ties for most common
    color break at random. A carrying Daisy should help the goal, not find
    the ideal spot.
  - **Hammer (Ben, Dec 2026):** a premium booster. It does not use a move,
    and the player can only use it a limited number of times. In v5 a
    level starts with `hammers` (default 3); per level vs. a player
    inventory across levels is still to decide. A sandbox level
    (`"sandbox": true`, listed last in the web menu) has no goals and
    unlimited moves and hammers, for playtesting rules.
  - Power-up names: the 4-in-a-row line power-up is the **Garden Hose**
    (engine `line_row`/`line_col`); it sprays left to right along a row or
    top to bottom down a column. "Arrow" above means the hose.
  - Still to discuss: the rainbow's garden name, and the Daisy power-up vs.
    the Flower blocker name clash.
- **Two simulation speeds:** move-level bots for design chapters,
  attempt-level outcomes (calibrated from move level) for big populations.
- **Events:** typed events only, each described by a YAML contract in
  `events/contracts/` with a shared `_envelope.yaml`. No generic count
  call: Ch 5 presents the ZTrack-style single table as the approach to
  avoid, and its fix (contracts plus named tables) as the design. The
  contracts generate client and server code, collector validation, the
  event dictionary, and typed silver tables. `events/README.md` has the
  format and the change rules. Game server and simulator build against
  the contracts.
- **v1 economy:** coins, the in-level hammer, buying extra moves, and a
  store. No lives (maybe later, mainly for the simulator) and no rewarded
  ads. Kept simple and focused on difficulty tuning. Ch 23, 24, and 27
  plans that assumed rewarded ads (ads as a faucet, hybrid ad and IAP
  tests, separate IAA LTV models) are on hold. Keep the demand side
  (bidding, DSPs) out; point to the AdtechBook.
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
- **Chapter shape:** "The question:" at the top; "What You Learned" (bullet
  summary); "Hands-On"; "Frontier Methods" where modeling is involved (short
  pointers to the state of the art, saying when a simple baseline is
  enough); "Builds On" (opens "My earlier work that this chapter draws
  on:"); "Portfolio Project". Drafted chapters carry a "First draft" callout.
- **Punctuation:** colons only for literal lists, never for general sentence
  structure. No em dashes. Serial (Oxford) comma in every list of three or
  more, Chicago style, including author lists and chapter titles. Leave
  quoted titles of other works exactly as published.
- **Zynga's match-3 game:** never name it (it's Crazy Cake Swap, but write
  "a legacy match-3 game at Zynga").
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
- Builds On lists Ben's own work with links; `links-as-notes` turns those
  into URL footnotes in print.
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
- Diagram arrows start and end on box edges (no gap); labels a diagram
  points to go in a box.
- Code in the book: lines of 67 characters or fewer, or they overflow the
  print page.
- To do: redraw `simulated-data-flow.svg` (Fig 1.1) and
  `engine-architecture.png` (ch 3) at book proportions (smallest text 7 pt
  at print size); recapture `gameplay.png` at 2x. Ch 1's `level-12-attempts`,
  `ltv-vs-cpi`, and `f2p-dau-walk` are illustrative placeholders, marked
  with `<!-- Placeholder -->` comments, to replace with simulator output.
- Ch 13's `survey-bias` and `segment-profile` use stand-in data (seeded);
  rerun on simulator players later. The segment profile's hidden types are
  a natural ch 15 exercise (can clustering recover them?).

## Build notes

- `quarto render` builds the web edition, PDF, and EPUB into `_book/`;
  `--to pdf`, `--to html`, or `--to epub` for one. Filters:
  `filters/formula-box.lua` and `filters/code-breaks.lua`.
- The PDF needs XeLaTeX, TeX Gyre Heros and DejaVu Sans Mono as system
  fonts, and the `fontawesome5` LaTeX package. CI gets them from TinyTeX.
- GitHub Actions (`.github/workflows/build-and-publish.yml`) publishes the
  web edition on every push to `main`, and the PDF and EPUB on `v*` tags or
  manual runs, attached to the release (same as the AdtechBook).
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
- Ch 27's code: `code/ltv/` (stand-in generator `standin.py`, models,
  `run_all.py`, figures). Every number in the chapter comes from
  `out/ltv/results.json` (seed 27). When the simulator exists, replace
  `standin.generate()` and update the numbers.

## Working with Ben

- Ben handles git himself. Never run git commands that change the repo;
  hand over files or patches.
- Game design: talk through one decision at a time and wait for his call;
  don't jump ahead to later rules or build before he says to. Log each
  decision here as it's made.
- Never name the reference games behind Rule Sets A, B and C in the repo
  or the book. Art and UI are original, never copied from other games.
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
  simulator against it in ch 4 and ch 22.
- **Excluded sources:** Navid Aghdaie's 2015 EA deck, the EA DDA patent,
  sponsored GDC vendor sessions, and Goh's *Data-Driven Game Development*
  (2026). Keep Nick Lim (Sonamine) and Dmitri Williams (Ninja Metrics)
  GDC talks despite the vendor ties.

## Open items for Ben

- Preface: the Ovans publication year (2023 or 2024), the Zynga simulator
  lineage in "Why I Wrote This Book," the role summaries in "My Background
  in Games," and the acknowledgments (confirm Alex Champandard).
- Ch 3: which mechanics drifted in the Zynga simulator, and how it was found.
- Ch 13: the intended reading of the Halo 3 point ("we shouldn't take
  humans out of the loop").
- Ch 10, 17, 23: what to include about Zynga data governance, what the
  legacy simulator measured per level, and what the Zynga Markov-chain
  simulation modeled.
- Ch 5: the v1 prices behind `booster_used.coins_cost` and
  `extra_moves_offered.price_coins` (whether the hammer costs coins, the
  extra-moves ladder), the heartbeat interval (draft 60 s), the Hands-On
  ports and paths (8080 game, 8081 collector with a file browser), the
  Halo Waypoint support article's title, the year of the SoCC paper on
  Cosmos, and a better source than Halopedia for Bungie.net stats.
- Preface: it says chapters end with "references," but chapters use
  footnotes and Appendix B. Its conventions section also says "Today,"
  which breaks the write-to-last rule.
- Sources with `TODO` comments: CausalImpact (Brodersen et al.), "Models as
  Web Endpoints," Hopson's 2001 "Behavioral Game Design," and the
  GamesIndustry.biz Luke Dicken interview.
- Level tuning: 20 levels under rules v5; the random bot wins about 81-90%
  of levels 1-10, 73-79% of 11-16 and 63-70% of 17-20. Retune after playtests.
- Possible forewords or blurbs: Ian Schreiber, Magy Seif El-Nasr.
- Before print: proof screenshot-heavy pages in color.
