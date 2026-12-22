"""Rebuild the body of a template-filled chapter from its reference run.

Chapters 17 to 21 have bodies generated from a template, so every
Gem Garden number in the text comes from a script's JSON output. Edit the
template (chNN_body.md here), never the generated text in the chapter, then
run from the repo root:

    python scripts/chapter_text/build.py 18        # rewrite the chapter
    python scripts/chapter_text/build.py 18 --check  # only report drift

Everything in the chapter above the BODY marker comment (title, sourcing
note, planning notes) is kept as is and edited directly in the .qmd.
Placeholders look like ⟪key⟫ (Ch 18 to 21) or ⟪json.path|format⟫ (Ch 17).
The JSON inputs are under out/ (gitignored); regenerate them with the
chapter's code/chNN scripts (see WALKTHROUGH.md) if they are missing.
"""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MARKER = "<!-- BODY: generated from scripts/chapter_text/"

CHAPTERS = {
    17: ("chapters/17-experiments.qmd",
         ["fill17.py", "out/ch17/experiments.json", "ch17_body.md",
          "out/ch17/experiments_try.json", "out/ch17/planning.json",
          "out/ch17/planning_try.json"]),
    18: ("chapters/18-measuring-difficulty.qmd",
         ["fill18.py", "out/ch18/difficulty.json", "out/ch18/evaluation.json",
          "ch18_body.md", "2"]),
    19: ("chapters/19-calibrating-the-simulator.qmd",
         ["fill19.py", "out/ch19/calibrate.json", "ch19_body.md", "2"]),
    20: ("chapters/20-tuning-difficulty.qmd",
         ["fill20.py", "out/ch20/tuning.json", "ch20_body.md", "2"]),
    21: ("chapters/21-playtesting-with-bots.qmd",
         ["fill21.py", "out/ch21/bots.json", "ch21_body.md", "2", "4"]),
}

def fill(n):
    qmd, args = CHAPTERS[n]
    args = [str(HERE / a) if a.endswith((".py", "_body.md")) else a for a in args]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable] + args, cwd=ROOT, check=True, env=env,
                          capture_output=True, text=True, encoding="utf-8").stdout

def main():
    n = int(sys.argv[1]); check = "--check" in sys.argv
    path = ROOT / CHAPTERS[n][0]
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    i = text.find(MARKER)
    if i < 0:
        sys.exit(f"{path.name}: no BODY marker")
    j = text.index("-->", i) + 3
    head, old = text[:j] + "\n\n", text[j:].lstrip("\n")
    new = fill(n)
    if check:
        print(f"{path.name}: {'in sync' if new == old else 'DIFFERS from template'}")
        return
    path.write_text(head + new, encoding="utf-8", newline="\r\n" if crlf else "\n")
    print(f"{path.name}: body rebuilt ({len(new):,} chars)")

if __name__ == "__main__":
    main()
