"""Stop the build if the print PDF has a page that can't be printed.

Quarto runs this after every render (post-render in _quarto.yml), on GitHub
and on a laptop, so a release can't ship with a bad page. TeX versions differ
between machines, and the same source can lay out well on one and run off the
page on another, so check the PDF you ship, not one built somewhere else.

    python scripts/check_pdf.py [_book/game-data-book.pdf]

It fails, with the page numbers, if:
- a page isn't 7 x 10 inches, or a font isn't embedded
- text, a figure, or a rule is outside the margins that KDP needs
- a figure would print below 300 dots per inch
- the text refers to a figure or table whose caption isn't in the PDF
- a footnote rule has no footnote under it
- a hidden note from the source was printed

scripts/checks/pdf_checks.py reports style problems, such as a last line with
one word, which don't stop a build. Needs PyMuPDF (pip install pymupdf).
"""
import os
import re
import sys

WIDTH, HEIGHT = 7 * 72, 10 * 72
INSIDE = 0.625 * 72          # KDP's gutter for 301 to 500 pages
OUTSIDE = 0.25 * 72          # KDP's minimum at the other three edges
MIN_DPI = 299                # KDP asks for 300, less rounding
SLACK = 1                    # points


def boxes(page):
    """(x0, y0, x1, y1, what) for everything printed on the page."""
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for s in line["spans"]:
                if s["text"].strip():
                    # From the baseline, because a font's own box is taller than its letters.
                    y = s["origin"][1]
                    yield s["bbox"][0], y - 0.75 * s["size"], s["bbox"][2], y + 0.25 * s["size"], repr(s["text"].strip()[:40])
    for im in page.get_image_info():
        yield *im["bbox"], "a figure"
    for d in page.get_drawings():
        yield *d["rect"], "a rule or box"


def problems(path):
    import pymupdf
    doc = pymupdf.open(path)
    out, fonts = [], set()
    for page in doc:
        n = page.number + 1
        if abs(page.rect.width - WIDTH) > SLACK or abs(page.rect.height - HEIGHT) > SLACK:
            out.append(f"page {n} is {page.rect.width / 72:.2f} x {page.rect.height / 72:.2f} inches, not 7 x 10")
        left, right = (INSIDE, OUTSIDE) if n % 2 else (OUTSIDE, INSIDE)     # odd pages are on the right
        for x0, y0, x1, y1, what in boxes(page):
            edges = [name for name, over in (("left", left - x0), ("right", x1 - (WIDTH - right)),
                                             ("top", OUTSIDE - y0), ("bottom", y1 - (HEIGHT - OUTSIDE))) if over > SLACK]
            if edges:
                out.append(f"page {n}: {what} is past the {' and '.join(edges)} margin")
        for im in page.get_image_info():
            dpi = im["width"] / ((im["bbox"][2] - im["bbox"][0]) / 72)
            if dpi < MIN_DPI:
                out.append(f"page {n}: a figure prints at {dpi:.0f} dots per inch, below 300 (raise dpi in its scripts/figures/ script)")
        words = page.get_text("words")
        for d in page.get_drawings():
            x = d["rect"]                                                   # the rule is 0.4 of the text's width
            if x.height < 1 and abs(x.width - 154.8) < 6 and x.y0 > 200 and not any(w[1] > x.y0 - 2 for w in words):
                out.append(f"page {n}: a footnote rule has no footnote under it")
        if "<!--" in page.get_text():
            out.append(f"page {n} has a hidden note from the source")
        fonts |= {(f[3], f[1]) for f in page.get_fonts()}
    out += [f"the font {name} isn't embedded" for name, ext in sorted(fonts) if ext == "n/a"]
    text = " ".join(page.get_text().replace("\n", " ") for page in doc)
    named = set(re.findall(r"(?:Figure|Table) \d+\.\d+(?!\d)", text))
    captions = set(re.findall(r"((?:Figure|Table) \d+\.\d+):", text))
    out += [f"{x} has no caption, so it may have run off a page" for x in sorted(named - captions)]
    return len(doc), out


def main():
    paths = sys.argv[1:] or [p for p in os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", "").splitlines()
                             if p.endswith(".pdf")]
    paths = [p for p in paths if os.path.exists(p)]
    if not paths:
        return                                                              # no PDF in this render
    try:
        import pymupdf  # noqa: F401
    except ImportError:
        note = "check_pdf: PyMuPDF isn't installed, so the PDF wasn't checked (pip install pymupdf)"
        sys.exit(note) if os.environ.get("CI") else print(note)
        return
    bad = False
    for path in paths:
        pages, found = problems(path)
        if found:
            bad = True
            print(f"check_pdf: {path} is NOT ready to print:", file=sys.stderr)
            print("\n".join("  - " + f for f in found[:40]), file=sys.stderr)
        else:
            print(f"check_pdf: {pages} pages, nothing outside the margins, every caption present -> {path}")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
