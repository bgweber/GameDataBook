# CLAUDE.md: notes for writing this book

Context for an AI agent picking up work on this book. This file is for the
author and agents writing the book, not for readers. (A reader-facing
AGENTS.md, like the adtech book's, comes later, once there is code to run.)

> **Before the v1.0 publish:** clean up this file. Merge the dated session
> notes at the end into the sections above, drop items that are done or
> stale, and decide whether any of it should become the reader-facing
> AGENTS.md.

## The project

A free, open-source book on data science for games by Ben G Weber, built with
the same Quarto toolchain as his previous book, *Machine Learning in Mobile
AdTech* (github.com/bgweber/AdtechBook): a web edition on GitHub Pages, a 7x10
print PDF and an EPUB.

- **Working title:** *Playable Data: Data Science for Games, from Simulated
  Players to Live Ops*. Not final; Ben will decide later. To rename, edit
  `_quarto.yml`, `styles/preamble.tex`, `scripts/polish_epub.py` and
  `CITATION.cff`.
- **Status (December 2026):** chapter 27 (Predicting LTV) is the first
  chapter drafted, with its code in `code/ltv/` running on stand-in data.
  The other chapters are stubs in six parts, plus a conclusion, a glossary
  and further reading. The game (Rust engine, web client, Docker) is
  playable; no game server, simulator or pipeline code yet. The web edition is published from `main` so readers can give
  feedback as chapters are written.
- **The pitch:** readers build a small match-3 game they can play in a
  browser, simulate the devices that play it, and do the work of a game data
  team on the data it produces. The simulator knows the ground truth (each
  level's difficulty, each player's skill, true LTV, true uplift), so every
  metric, model and experiment can be checked against it. Existing books are
  academic surveys or edited volumes; none has a game and a ground truth.
- **Audience:** broader than the adtech book: analysts, data scientists,
  data engineers, ML engineers, designers, PMs and user researchers in games,
  plus students and job-seekers.

## Decisions made

- **Simulated data only** for the book's hands-on work. A playable public
  version will be a separate, locked-down fork later.
- **Hands-on code runs locally from this repo** (`docker compose up`: web
  game, game server, simulator, dashboard). GCP is the reference
  architecture, with AWS, open-source and Databricks equivalents, discussed
  but not required.
- **Storage:** Parquet as the source of truth in `lake/bronze`, `lake/silver`,
  `lake/gold`, written atomically by partition. DuckDB in-process (not a
  sidecar), with a fresh in-memory connection per reader.
- **Prebuilt gold tables** (`data/gold/v1/`, seeded) are committed so every
  part can be read on its own. This is what makes the preface's
  choose-your-own-adventure guide work.
- **The game is Gem Garden** (the same name as the match-3 example in the
  adtech book). Check the app stores before the live version ships.
- **Game core: one shared Rust engine** in `engine/` (`core` crate), compiled
  to WASM for the web game and to a Python package (`match3`, via PyO3 and
  maturin) for the simulator and bots. `engine/RULES.md` is the spec readers
  read; they never need Rust. Docker builds the WASM, and readers run
  `docker compose up` and open the game on a local port (planned:
  `localhost:8080`). Once the Rust engine is code complete, add a pure-Python
  reference implementation for readers, kept in parity with the golden
  replays (that parity work is chapter 3's real-world story).
- **Starting rules:** 9x9 board, 4 colors with shapes (red circle, blue star,
  green square, yellow diamond), jelly, a hammer booster. Specials (rules
  v2): 4 in a row makes a line, a T or L makes a bomb (clears 3x3,
  `BOMB_RADIUS`), 5 in a row makes a rainbow (clears a color), and a 2x2
  square makes a propeller (rules v3): it clears a plus shape, then flies to
  a target chosen by goal priority (jelly, then colors still to collect, then
  any tile; ties drawn from the game's RNG, so replays stay deterministic).
  The targeting rule is a difficulty lever worth a sidebar in the design
  chapters. Add mechanics one at a time, each with tests and a
  `RULES_VERSION` bump if replays change.
- **Two simulation speeds:** move-level bots for design chapters, and
  attempt-level outcomes (calibrated from move level) for large populations.
- **Event design:** a shared envelope, typed events plus a ZTrack-style
  generic count call with a five-level taxonomy, YAML contracts from which the
  event dictionary is generated.
- **Identity:** account, install, vendor and advertising IDs, plus web
  storage; an identity map; device-level versus person-level metrics.
- **Privacy** sits in the governance chapter with lineage and data quality.
  Statutes and platform changes go in dated sidebars; teach principles.
- **Appendices:** only a glossary and further reading. The event dictionary,
  simulator reference and anything else that changes with the code live in
  repo docs. The cloud mapping table ends chapter 11.
- **Early ML:** chapter 4 ends with a first model (D7 churn from day-1
  behavior, graded against true churn) so ML readers don't wait 200 pages.
- **Not a career narrative.** Ben's work appears where it helps a topic, as
  examples and sidebars, not as the book's storyline.

## Writing rules

- **Point readers to frontier methods.** A goal of the book is that readers
  know the state of the art, even where the book doesn't build it. Chapters
  that touch modeling have a "Frontier Methods" section: short pointers with
  sources (for example, transformer player embeddings, two-tower retrieval,
  foundation models for recommendation, contextual bandits). Build a small
  version only where it fits the simulator; always say what a method is good
  for, when a simpler baseline is enough, and grade it against the
  simulator's truth when it is built.
- **Pricing:** personalize offers (which bundle, when), not the price of the
  same item. Population price tests are fine. Model-driven personal prices
  are treated as a regulatory and ethical risk, in dated sidebars.


- Write plainly, in short sentences. Explain terms on first use.
- Write in the first person ("I", "my") wherever Ben's own experience
  or work comes up, never "the author". "Builds On" lists open with
  "My earlier work that this chapter draws on:".
- **Don't invent facts.** Every external claim needs a source that has been
  checked: a paper, a talk, a book or official docs. Results about models and
  experiments should be reproducible in the simulator; if the simulator
  doesn't show it, it doesn't go in. "In practice, teams do X" must come from
  Ben's experience or a cited source. When drafting, flag which claims come
  from sources and which from general knowledge.
- **Write to last.** Teach ideas that won't change; keep product names and
  versions out of the main text where possible (the mapping table and repo
  docs hold them). Avoid "currently", "the latest" and market-share numbers.
  Ben regrets how *Data Science in Production* (2020) tied itself to tools
  like ECS that dated quickly.
- Every chapter opens with the question it answers, ends with what was
  learned, and closes with a portfolio project. Designers should be able to
  follow without reading the code.
- Don't copy text from the adtech book. Chapters 6, 27, 28 and 30 overlap
  with it: cross-reference instead.
- Cite real companies and people only from the public record.
- Footnote links in print (`links-as-notes`), so keep reference text short.

## Working with Ben

- Ben handles git himself (commits, pushes, merges). Never run git commands
  that change the repo; hand over files or patches.
- He'll provide more detail from his own experience as chapters are written.
  Ask for it rather than filling gaps.
- Ben's view, to carry into the book where it fits: roughly 2014 to 2018 was
  a fun and collaborative period in game analytics. Studios shared openly at
  the Gaming Analytics Summit (Innovation Enterprise, San Francisco; Ben
  presented there in 2015), the #gamesUR summits and GDC, with leaders like
  Riot Games setting the pace. That community didn't live on, and GDC didn't
  fill the gap. Chapter 1 has a sidebar stub for this in his voice; the book
  itself is partly an attempt to restore that shared knowledge. Get the
  specifics (people, talks, what Riot did) from Ben rather than inventing
  them.

## Source material

`OUTLINE.md` has a table of how much each chapter can build on Ben's earlier
work (strong, partial or new). Each chapter stub lists its "Builds On" and
"References" sections. Key sources:

- **Ben's Medium posts:** a full export is in his Downloads folder
  (`medium-export-75f9658c…`). The zip's index is corrupted (every file shows
  0 bytes), but `unzip` recovers the content with CRC warnings. Link posts as
  `https://medium.com/p/<id>`, using the id at the end of each export file
  name.
- **Papers:** "Modeling Player Retention in Madden NFL 11" (Weber, John,
  Mateas, Jhala; IAAI 2011) is in Downloads as a PDF. The method (unique
  effect g(k, v), feature impact summed across models) is an early partial
  dependence analysis; the optimal-win-ratio result is observational, which
  chapter 18 contrasts with a randomized experiment. "A Data Mining Approach
  to Strategy Prediction" (CIG 2009) and the dissertation (EISBot, GDA,
  particle model tuned on replays).
- **Talks and decks** (slideshare.net/BenWeber1): Game Analytics & ML
  lecture, Holding Effective Data Meetings (Daybreak: team structure,
  meeting types, four ways to act on insights), Mining the Madden Experience,
  EverQuest Landmark recommender (GDC 2015), behavior trees (GDC 2017 AI
  Summit), Zynga AutoModel decks (2019, 2020), Building an Applied Science
  Portfolio, and the Game Developer article "Portfolio-Scale Machine Learning
  at Zynga".
- **Repos:** bgweber/StartupDataScience, GameAnalytics, DS_Production,
  eisbot, Twitch (bootstrapped DiD, CausalImpact, recommenders), JNIBWAPI,
  AdtechBook (the toolchain and the simulator approach).
- **Ben's experience to draw on** (ask him for details): Microsoft Studios
  and Twitch user research; EA (Madden); Daybreak (DCUO churn and
  membership uplift, KPIs); Zynga, first on Luke Dicken's team doing
  procedural level generation for the match-3 game Crazy Cake Swap (he
  reimplemented a subset of the Unity game's rules in Java, and parity broke
  on later mechanics), then Spell Forest, then AutoModel; Twitch; Chartboost
  and Aarki.
- **External anchors:** King (level 65 A/B test, "Human-Like Playtesting with
  Deep Learning", GDC talks), Zynga (ZTrack post by Kendall Willets;
  Amplitude's "Zynga Analytics at its Peak"), *Game Balance* (Schreiber and
  Romero), *The Secret Science of Games* (John Hopson; its chapter-to-chapter
  mapping is below), *Games User Research*, *AI and Games*, Doom demos and
  StarCraft replays for determinism, GDC talks listed in each chapter.

**Hopson mapping:** "The Perfect Player" → ch 19 (bots); "Fable's Golden
Path" → ch 12 (FTUE); "Cheating the Trials of Osiris" → ch 15 (anomalies);
"A Researcher's Definition of Fun" and "Why I Hate Fun" → ch 17; "Just Ask
Them", "Science-ish", "Realism in Research" → ch 13; "Shaping Behavior" and
"Balancing Destiny" → ch 23; "Extracting Truth from the Internet" → ch 30;
Part Three (Communication), "Designers are Weird", "Who's the Boss?" → ch 32.

## Build notes

- `quarto render` builds all three editions into `_book/`; `--to pdf`,
  `--to html` or `--to epub` for one.
- The PDF needs XeLaTeX, TeX Gyre Heros and DejaVu Sans Mono as system fonts,
  and the `fontawesome5` LaTeX package (Quarto's callouts load it). CI gets it
  from TinyTeX. On Debian/Ubuntu: `texlive-fonts-extra`.
- The chapter stubs were generated from a script with each chapter's data;
  edit the `.qmd` files directly from now on.
- GitHub Actions: `.github/workflows/build-and-publish.yml` publishes the web
  edition on every push to `main`; PDF and EPUB on `v*` tags or manual runs.
  GitHub Pages must be set to deploy from GitHub Actions.

- Engine: `cd engine && cargo test` runs the rules tests and golden replays.
  If a rule change alters replays, bump `RULES_VERSION` in
  `core/src/game.rs` and regenerate with `GOLDEN_UPDATE=1 cargo test golden`.
  `cargo run --release --example random_play` prints random-bot win rates.
  Python: `cd engine/python && maturin develop --release` in a venv. The
  WASM crate needs the `wasm32-unknown-unknown` target and wasm-pack, which
  the cloud sandbox can't install; build it in Docker or locally.

- Web game: `web/` (TypeScript, Vite, PixiJS). It never applies rules: it
  sends moves to the WASM engine and animates the returned events, then
  checks its sprites against `view()` (a console warning means the
  animation drifted). `docker compose up --build` serves it at
  `localhost:8080` (`web/Dockerfile`: Rust to WASM, then Vite, then nginx).
  `window.gemGarden` exposes `play`, `view`, `engine` and `identity` for tests.
  Identity (`web/src/identity.ts`): an anonymous browser ID in local
  storage, a session ID per page load, and an optional **dev sign-in** with
  made-up `@example.com` accounts. It issues HS256 tokens with Google's
  claim names, signed with a published dev key, so a server can verify them
  later the same way it would verify Google's. Progress is kept per identity;
  signing in links the browser to the account (carry-over, or a "which
  progress do you keep?" conflict prompt), and the links are logged. Decided:
  sign-in is optional (Royal Match / Zynga Facebook Connect style), readers
  never need a Google client ID, real Google sign-in belongs to the hosted
  version (optionally a sidebar for readers with their own client ID), and
  everything stays local until the game server exists. URL
  parameters `?level=&seed=` reproduce a board; "download replay" saves the
  moves in the golden-replay shape. For local dev: `npm run wasm` then
  `npm run dev` in `web/`. The cloud sandbox can't pull Docker Hub images,
  so the Docker build has to be tested on Ben's Mac; the sandbox runs the
  same steps natively (Ubuntu's `rustc-1.97` and
  `libstd-rust-1.97-dev-wasm32` packages give a wasm32 toolchain).

## Open items

- Title.
- References marked `TODO` in the chapter sources need checked links:
  CausalImpact (Brodersen et al.), "Models as Web Endpoints". John Hopson's 2001
  "Behavioral Game Design" article (for ch 23) also needs a checked link.
- The GamesIndustry.biz interview with Luke Dicken on generative AI (ch 21)
  couldn't be fetched; get the key points from Ben.
- Pure-Python reference engine, after the Rust engine is code complete.
- Level design: the three starter levels in `engine/levels/` are tuned only
  roughly (random bot wins about 53%, 49%, 31% under rules v3).
- Optional Redpanda (Kafka-compatible) compose profile for ch 11.
- Possible outreach for forewords or blurbs: Ian Schreiber (*Game Balance*),
  Magy Seif El-Nasr (*Game Data Science*, UC Santa Cruz).
- A good first chapter to write: ch 14 (retention) or ch 19 (bots), both
  strong on prior work and both test the simulator design early.

## Buy-versus-build stories (author's experience)

- SOE used Sonamine's models as the baseline for subscription upsells before
  bringing the work in house (ch 14, 25, 31).
- Zynga evaluated AlgoLift for LTV; Ben built the in-house LTV model in 2019,
  and a second version is still in use (ch 27, 31).
- Keep Nick Lim (Sonamine) and Dmitri Williams (Ninja Metrics) GDC talks
  despite the vendor affiliations: Lim for churn models, Williams for his
  academic (USC) and industry perspective.

## Closest prior art

- Roohi et al. (Aalto and Rovio), "Predicting Game Difficulty and Churn
  Without Players," CHI PLAY 2020: AI agents plus a simulated player
  population (skill, persistence, boredom) predicting per-level pass and
  churn rates on a real match-3. Cite it when writing ch 4 and ch 22, and
  position the book's simulator relative to it (ours is open, end to end, and
  carries ground truth for every downstream model).

## Where academic work happens

- The most active game data research is at European universities with local
  mobile studio partners: ITU Copenhagen (Burelli, with Tactile), Aalto
  (Hämäläinen, with Rovio), KTH (with King), SDU (Drachen), Malta
  (Yannakakis, Liapis), York. UCSC's GUII Lab (Seif El-Nasr, now EIC of IEEE
  Transactions on Games) is the main US group. Noted in the appendix's
  Academic Papers intro.

## Session notes, 2026-12-08

- **Excluded sources:** Navid Aghdaie's 2015 EA deck, the EA DDA patent,
  sponsored ("Presented by") GDC vendor sessions, and Nicklaus Goh's *Data
  Driven Game Development* (2026; too broad and expensive to be useful to
  readers). Keep Nick Lim (Sonamine) and Dmitri Williams (Ninja Metrics) GDC
  talks: Lim for churn models, Williams for his USC academic perspective.
- **New chapter 31, "Building a Great Data Team,"** modeled on the adtech
  book's ch 39 and ch 40 (structure, then culture). "Running the Analytics
  Function" is now ch 32 and covers process only; the conclusion is ch 33.
- **References:** about 240 chapter references, 83 Builds On entries and
  about 180 appendix entries. Treat chapter lists as reading lists; after
  drafting, keep 5 to 12 per chapter and move the rest to the appendix.
  Ch 13 is heavy; ch 22, 28, 9 and 30 are thin.
- **Appendix sections added:** "GDC Talks for Game Data Science" (a virtual
  track in ten blocks) and "Academic Papers" (AIIDE, CIG/CoG, IEEE ToG, FDG,
  CHI PLAY), with a note that the most active work is at European
  universities with local mobile studio partners.
- **Online edition is the main version.** Link rot is handled by reader PRs
  (`CONTRIBUTING.md` has a "Broken links" section). No archive links needed
  before publishing.
- **Preface structure** (first full draft, modeled on the adtech book):
  opening, What You Will Learn, Who This Book Is For, Prerequisites, How
  This Book Is Organized, Choose Your Own Adventure, Why I Wrote This Book
  (four reasons), My Background in Games, Recommended Reading, Code Examples
  and Conventions, A Note on AI, Feedback, Acknowledgments (Academic and
  Professional).
- **Ben's background, as he describes it:** studied AI and games at UC Santa
  Cruz (advisors Michael Mateas and Arnav Jhala); user research at Microsoft
  Studios and Twitch; e-commerce analytics at Sony Online Entertainment and
  Electronic Arts (EA internship supported by Michael John and Richard
  Hilleman); publishing analytics at Zynga; mobile ad tech for games at
  Chartboost and Aarki. His StarCraft work (case-based reasoning for build
  orders, AIIDE 2009; the AIIDE 2010 StarCraft competition) is cited in the
  AlphaStar Nature paper (2019).
- **Acknowledgments named so far:** Mateas, Jhala, Michael John, Richard
  Hilleman, Julian Togelius, Georgios Yannakakis, Alex Champandard (Paris
  Game AI Conference; confirm the name), Blizzard and the AlphaStar team;
  the user research groups at Microsoft Studios and Twitch; the Zynga
  analytics community (Chartboost, Zynga Analytics, Applied AI); and the
  mid-2010s game data community.
- **Preface items for Ben to confirm:** the Zynga simulator lineage in "Why
  I Wrote This Book," the examples in its third reason, the role summaries
  in "My Background in Games," and whether to keep "A Note on AI."

## Session notes, 2026-12-09

- **Game Developer post** "The Rise and Quiet Decline of Game Analytics,
  and a Way Back" submitted (Business topic, formatting and headline edits
  only). Figures: `assets/engine-architecture.png` and
  `assets/simulated-data-flow.png` (both rendered from their SVGs at 2x).
- **Chapter 27 (Predicting LTV) is the first chapter drafted.** Written
  from Ben's notes: why LTV matters for UA (King CTO, UXDX 2023), bidder
  versus in-game prediction, two-stage spend x amount models (logistic fit
  on amounts capped at $1,000 and scaled to 0 to 1), partial and lagged
  labels, predict D30 at D7 then extrapolate with a cohort power or log
  curve, device versus cohort models, universal versus per-game models
  (Ben leans universal; separate iOS and Android), feature groups, grading
  (AlgoLift's validation posts), and sharing pLTV with ad partners.
  Ben's calls: ROAS uses net revenue (after the ~30% store share and any
  IP license share); "boosted labels" (predicted D365 values shared with a
  DSP) are described generally and never tied to King; the methods are a
  general approach related to, not a description of, the Zynga model.
- **ZILN link checked:** arxiv.org/abs/1912.07753 (Wang, Liu, Miao, 2019).
- **Possible additions from the post** (not yet made): ch 22 bullet on
  fitting to shareable aggregate curves; a "where the field goes" section
  in ch 33; staying connected in ch 32; a "Where the field meets" list in
  appendix B.
- **Chapter 27 walkthrough** (second pass, same day): `code/ltv/` holds a
  stand-in data generator (`standin.py`, same shape as the planned
  simulator tables, with true expected LTV per device), features, models
  (BG/NBD + Gamma-Gamma, single-stage LightGBM Tweedie, two-stage LightGBM
  with the capped, scaled cross-entropy amount model, weighted power/log
  cohort curves), `run_all.py` (time split, grading, SHAP, UA report) and
  `figures.py`. Every number in the chapter comes from
  `out/ltv/results.json` (seed 27). The chapter shows only key snippets
  and points to the repo. When the simulator exists, replace
  `standin.generate()` and update the numbers and the stand-in callout.
  Stand-in findings to recheck on the simulator: single-stage Tweedie
  under-predicts D30 by ~17%; the SHAP ranking (opened_store first is an
  artifact of the generator).

