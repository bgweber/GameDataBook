# CLAUDE.md: notes for writing this book

Context for an AI agent picking up work on this book. This file is for the
author and agents writing the book, not for readers. (A reader-facing
AGENTS.md, like the adtech book's, comes later, once there is code to run.)

## The project

A free, open-source book on data science for games by Ben G Weber, built with
the same Quarto toolchain as his previous book, *Machine Learning in Mobile
AdTech* (github.com/bgweber/AdtechBook): a web edition on GitHub Pages, a 7x10
print PDF and an EPUB.

- **Working title:** *Playable Data: Data Science for Games, from Simulated
  Players to Live Ops*. Not final; Ben will decide later. To rename, edit
  `_quarto.yml`, `styles/preamble.tex`, `scripts/polish_epub.py` and
  `CITATION.cff`.
- **Status (December 2026):** outline only. 31 chapter stubs in six parts,
  a conclusion, a glossary and further reading. No game, server or simulator
  code yet. The web edition is published from `main` so readers can give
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
- **Game core and simulator:** leaning toward two implementations (TypeScript
  web game, Python simulator) kept in parity by golden replays, because that's
  the real-world problem and it makes chapter 3 worth reading. The
  alternative is one shared core (Rust to WASM plus Python bindings). Not
  final. Add mechanics one at a time, each with its own parity tests.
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

- Write plainly, in short sentences. Explain terms on first use.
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
Part Three (Communication), "Designers are Weird", "Who's the Boss?" → ch 31.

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

## Open items

- Title.
- References marked `TODO` in the chapter sources need checked links: the
  Madden paper, PCGML (Summerville et al.), ZILN (Wang et al.), CausalImpact
  (Brodersen et al.), "Models as Web Endpoints". John Hopson's 2001
  "Behavioral Game Design" article (for ch 23) also needs a checked link.
- The GamesIndustry.biz interview with Luke Dicken on generative AI (ch 21)
  couldn't be fetched; get the key points from Ben.
- Game core decision (two implementations plus parity, or one shared core).
- Name the match-3 game (original name, no trademark issues).
- Optional Redpanda (Kafka-compatible) compose profile for ch 11.
- Possible outreach for forewords or blurbs: Ian Schreiber (*Game Balance*),
  Magy Seif El-Nasr (*Game Data Science*, UC Santa Cruz).
- A good first chapter to write: ch 14 (retention) or ch 19 (bots), both
  strong on prior work and both test the simulator design early.
