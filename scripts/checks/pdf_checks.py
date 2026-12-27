"""Check the rendered PDF for layout problems the writing rules forbid.

Run from the repo root after `quarto render --to pdf`:

    python scripts/checks/pdf_checks.py [_book/game-data-book.pdf]

Reports three things:
- runts: a paragraph or caption whose last line is a single word. Fix the
  prose (rephrase or reorder); table cells, URLs, and Sources lists are
  exempt, so some hits are expected.
- leaked notes: any "<!--" in the page text, which means a hidden note
  contained a nested "<!--" and its rest printed. Must be 0.
- figures off the page: an image or text past the bottom of the page, or a
  figure that the text refers to with no caption in the PDF. Must be 0.
- chapter pages: the first page of each chapter, for reporting page ranges.
Needs PyMuPDF (pip install pymupdf).
"""
import re, sys
import fitz

def runts(doc):
    out=[]
    out=[]
    for pno in range(len(doc)):
        page=doc[pno]; d=page.get_text("dict")
        lines=[]
        for bl in d["blocks"]:
            for ln in bl.get("lines",[]):
                spans=[s for s in ln["spans"] if s["text"].strip()]
                if not spans: continue
                txt="".join(s["text"] for s in ln["spans"]).strip()
                font=spans[0]["font"]; size=spans[0]["size"]
                lines.append((ln["bbox"],txt,font,size))
        lines.sort(key=lambda l:(round(l[0][1],1),l[0][0]))
        # merge lines on the same baseline (spans split into separate lines)
        merged=[]
        for l in lines:
            if merged and abs(merged[-1][0][1]-l[0][1])<2 and abs(merged[-1][0][3]-l[0][3])<2:
                b0=merged[-1][0]; merged[-1]=((min(b0[0],l[0][0]),b0[1],max(b0[2],l[0][2]),b0[3]),merged[-1][1]+" "+l[1],merged[-1][2],merged[-1][3])
            else: merged.append(l)
        for i,(bb,txt,font,size) in enumerate(merged):
            if "Crimson" not in font or size<9.5: continue
            w=txt.split()
            if len(w)!=1 or i==0: continue
            pb,ptxt,pfont,psize=merged[i-1]
            if "Crimson" not in pfont or psize<9.5: continue
            if bb[1]-pb[3]>6: continue        # not a continuation of the line above
            if len(ptxt.split())<5: continue
            out.append((pno+1, txt, ptxt[-70:]))

    return out

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "_book/game-data-book.pdf"
    doc = fitz.open(path)
    rs = runts(doc)
    for page, word, before in rs:
        print(f"runt p.{page}: ...{before} | {word}")
    print(f"runts: {len(rs)}")
    leaks = [p.number + 1 for p in doc if "<!--" in p.get_text()]
    print(f"leaked notes: {len(leaks)}" + (f" on pages {leaks}" if leaks else ""))
    off = sorted({p.number + 1 for p in doc for im in p.get_image_info()
                  if im["bbox"][3] > p.rect.height - 36}
                 | {p.number + 1 for p in doc for b in p.get_text("blocks")
                    if b[4].strip() and b[3] > 710})
    text = "\n".join(p.get_text() for p in doc)
    lost = sorted(set(re.findall(r"(?:Figure|Table)\s\d+\.\d+(?!\d)", text.replace("\n", " ")))
                  - set(re.findall(r"((?:Figure|Table) \d+\.\d+):", text)))
    print(f"figures off the page: {len(off)}" + (f" on pages {off}" if off else "")
          + (f"; missing captions: {lost}" if lost else ""))
    starts = {}
    for p in doc:
        m = re.match(r"\s*Chapter (\d+)\.", p.get_text())
        if m and m.group(1) not in starts:
            starts[m.group(1)] = p.number + 1
    print("chapter pages: " + ", ".join(f"{k}:{v}" for k, v in starts.items()))
    print(f"pages: {len(doc)}")

if __name__ == "__main__":
    main()
