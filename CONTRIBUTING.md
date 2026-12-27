# Contributing

Thanks for helping with this book. Corrections, exercises, simulator
features and code are all welcome.

## How to contribute

1. Open an issue first for anything bigger than a small fix, so we can agree
   on the approach.
2. Keep pull requests focused on one change.
3. For text changes, render the chapter you changed with `quarto preview`
   and check that it builds.

## Building the book

The book is written in [Quarto](https://quarto.org) and builds three
editions from the same source:

- the free web edition (`quarto render --to html`), published to GitHub Pages
  on every push to `main`
- a 7" x 10" print PDF (`quarto render --to pdf`)
- a free EPUB (`quarto render --to epub`)

The PDF needs XeLaTeX and two system fonts, TeX Gyre Heros and DejaVu Sans
Mono. The body font, Crimson Text, ships in `fonts/`. GitHub Actions builds
the PDF and EPUB on version tags and manual runs, and each release has the
EPUB.

## Broken links

The online edition is the main version of this book, and links to talks,
slides and blog posts break over time. Pull requests that fix them are
always welcome, with no issue needed first. Replace the dead link with the
source's new home if it has moved, or with an
[Internet Archive](https://web.archive.org/) snapshot if it hasn't. If you
can't find a working copy, say so in the pull request and we'll decide
whether to keep or drop the reference.

## Writing style

- Write plainly, in short sentences, and explain terms on first use.
- Cite sources for claims about companies, products and research, with a
  footnote that links to the source.
- Don't add anecdotes about real companies or people unless they are in the
  public record and cited.
- Say when a figure or number comes from the simulator or is illustrative.
- Keep product names and versions out of the main text where you can. They
  belong in the mapping table at the end of the scale chapter, or in the
  repository docs.

## Licensing of contributions

The book's text and figures are licensed under CC BY-NC-SA 4.0 and the code
under the MIT License. By contributing, you agree that your contribution is
licensed the same way.
