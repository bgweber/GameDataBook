"""Find pages whose text runs into the bottom margin.

Run from the repo root after `quarto render --to pdf`:

    python scripts/checks/overflow.py _book/game-data-book.pdf FIRST LAST

Prints, for each page from FIRST to LAST (PDF page numbers): the page
height, the lowest text block (the running footer or page number), and the
second lowest (the last line of body text). The fourth column must be 677
or less; a chapter's first page is exempt. Needs PyMuPDF.
"""
import sys
import fitz

d = fitz.open(sys.argv[1])
lo, hi = int(sys.argv[2]), int(sys.argv[3])
for i in range(lo - 1, hi):
    p = d[i]
    ys = sorted(b[3] for b in p.get_text("blocks") if b[4].strip())
    print(i + 1, round(p.rect.height), round(ys[-1]) if ys else None,
          round(ys[-2]) if len(ys) > 1 else None)
