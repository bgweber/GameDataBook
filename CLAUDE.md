# CLAUDE.md: working rules for this book

Are you helping a reader run the exercises or change the code? Follow
`AGENTS.md`, imported here, and skip the rest of this file:

@AGENTS.md

Everything below is for helping to write or edit the text of *Making Games
with Data: Simulation, Analytics, Experimentation, and Personalization*, by
Ben G Weber.

## The project

- Readers build a match-3 game (Gem Garden), simulate its players, and do
  the work of a game data team on the data. The simulator knows the truth,
  so every metric, model, and experiment can be checked against it.
- The book is complete: a preface, 31 chapters in six parts, an epilogue,
  and two appendices (a glossary and Further Reading). The game (levels 1
  to 69, rules v10) and the simulator (version 1.0) are locked.
- It's built with Quarto, like its companion, *Machine Learning in Mobile
  AdTech* (github.com/bgweber/AdtechBook). Don't copy text from that book.
  Cross-reference it instead.
- Text and figures are CC BY-NC-SA 4.0 and code is MIT. In reader-facing
  text, name the online edition, the EPUB, and the print edition only.

## Working rules

- **Ben handles git.** Never commit, push, pull, stash, or branch. Reading
  with `status`, `log`, and `diff` is fine.
- **This repository is public.** Don't put planning notes, sourcing logs,
  or questions in any committed file. They go in `private/` or
  `CLAUDE.local.md`, which are gitignored. If those files exist, read them.
- **Don't change the locked simulator or engine** unless Ben asks.
  `python3 -m sim.gemsim.lock --check` must pass. It also covers the
  chapters' code.
- **Never invent Ben's experience or opinions.** Use only stories that he
  has told, and say what happened instead of how he felt about it.
- **Every external claim needs a checked source**, and every Gem Garden
  number comes from a script in this repository.
- **Check the PDF that ships.** `scripts/check_pdf.py` runs after every
  render and stops the build if a page can't be printed. Never turn it off
  or loosen it to get a build through. GitHub's TeX is newer than most local
  ones, so a PDF built locally doesn't show that the release is good. Run the
  check on the release's own PDF before anyone calls it ready to print, and
  add a test to it whenever a new kind of print problem turns up.
- All art, sound, and level design is original. No example should make a
  real company look bad.

## Voice

- Write like Ben talks: plain, first person, and active. "I" is for his own
  work, and "we" is for team work and for walkthroughs with the reader.
- Sentences run about 20 words, with the point joined to its reason. No
  aphorisms, clipped fragments, "X, not Y" constructions, personification,
  or cute closing lines.
- Every sentence makes sense read alone. Split a sentence with four or more
  commas unless it's a plain list.
- No one-sentence paragraphs, except a lead-in to a list or the last lead-in
  to the next chapter.
- Vary the structure. Chapters shouldn't all open with "In this chapter,
  we'll" or close with "In the next chapter, we'll".
- No em dashes. Use serial commas. Use colons only before a literal list.
- Avoid "currently", "the latest", and market-share numbers.
- Tell a story in full once. Later chapters refer to it.

## Chapters

- The shape is an untitled opening that says what the chapter covers, topic
  sections with a Gem Garden walkthrough, then where they earn a place,
  Frontier Methods, First-Time Pitfalls, and a Try it box, and a Conclusion.
  Chapter 17 opens with the Pincus story.
- Refer to chapters with `@sec-...`, never a typed number.
- Frontier Methods covers the state of the art for the topic, with sources.
- When a result depends on an assumption in the simulator, say so once.
- A Try it is one command, `docker compose run --rm try <chapter>`. Test it,
  and record what it prints in `WALKTHROUGH.md`. Avoid shell redirects,
  because PowerShell 5.1 writes UTF-16.
- The two sides of a studio stay separate: engineering owns the client,
  server, and ledger, analytics works from the data, and product sits
  between them.

## Citations

- Each source is a footnote in words, with its URL in a comment:
  `[^c13-knopf]: Jonathan Knopf, "Title," venue, 2015. <!-- url -->`.
  Labels start with the chapter and are unique within it.
- Sources that the text doesn't use go in Appendix B, by part.
- Those URL comments and the `<!-- BODY: generated ... -->` markers are the
  only comments that belong in the book's files.

## Figures and code

- Figures come from `scripts/figures/chNN_figures.py`, which only reads
  results. Never edit an asset by hand.
- Draw full-width figures at 6.6 inches, with text at 8.6 pt or larger.
  Stack the stages of a process from top to bottom. Arrows touch the boxes
  that they connect.
- Meaning never depends on color alone. Every figure has a caption and
  `fig-alt` text.
- Code lines are 67 characters or fewer. Listings must match the source,
  which `scripts/checks/listings.py` checks.

## Building and checking

- **Chapters 17 to 31 and the epilogue are generated.** Edit
  `scripts/chapter_text/chNN_body.md`, then run
  `python3 scripts/chapter_text/build.py NN`. Text above the BODY marker in
  the `.qmd` is edited by hand.
- `quarto render --to pdf` writes `_book/`. Then run `pdf_checks.py`,
  `overflow.py`, `listings.py`, and `commas.py` from `scripts/checks/`, and
  `build.py NN --check`.
- **Every chapter ends on an even page count.** Recheck after any text edit,
  since one added line can spill onto a new page.
- `filters/no-runts.lua` keeps the last two words of a paragraph together,
  so no paragraph ends on a one-word line.
- `cargo test` in `engine/` runs the rule tests and the golden replays. A
  rule change that alters a replay needs a new `RULES_VERSION`.
- `.github/workflows/` publishes the web edition on a push to `main`, and
  the PDF and EPUB on a `v*` tag.
