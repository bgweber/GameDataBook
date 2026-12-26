"""Rebuild the body of a template-filled chapter from its reference run.

Chapters 17 to 28 have bodies generated from a template, so every
Gem Garden number in the text comes from a script's JSON output. Edit the
template (chNN_body.md here), never the generated text in the chapter, then
run from the repo root:

    python scripts/chapter_text/build.py 18        # rewrite the chapter
    python scripts/chapter_text/build.py 18 --check  # only report drift

Everything in the chapter above the BODY marker comment (title, sourcing
note, planning notes) is kept as is and edited directly in the .qmd.
Placeholders look like ⟪key⟫ (Ch 18 to 25) or ⟪json.path|format⟫ (Ch 17).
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
         ["fill19.py", "out/ch19/calibrate.json", "ch19_body.md", "five"]),
    20: ("chapters/20-tuning-difficulty.qmd",
         ["fill20.py", "out/ch20/tuning.json", "ch20_body.md", "five"]),
    21: ("chapters/21-playtesting-with-bots.qmd",
         ["fill21.py", "out/ch21/bots.json", "ch21_body.md", "five", "4"]),
    22: ("chapters/22-bots-that-play-like-people.qmd",
         ["fill22.py", "out/ch22/humanlike.json", "ch22_body.md", "10 to 15"]),
    23: ("chapters/23-generating-levels.qmd",
         ["fill23.py", "out/ch23/design_loop.json", "ch23_body.md", "4"]),
    24: ("chapters/24-economy-design.qmd",
         ["fill24.py", "out/ch24/economy.json", "ch24_body.md", "10 to 15"]),
    25: ("chapters/25-propensity-and-uplift.qmd",
         ["fill25.py", "out/ch25/propensity.json", "ch25_body.md", "eight"]),
    26: ("chapters/26-recommendations-and-personalized-offers.qmd",
         ["fill26.py", "out/ch26/recs.json", "ch26_body.md", "two"]),
    27: ("chapters/27-predicting-ltv.qmd",
         ["fill27.py", "out/ch27/ltv.json", "ch27_body.md", "two"]),
    28: ("chapters/28-user-acquisition-and-attribution.qmd",
         ["fill28.py", "out/ch28/ua.json", "ch28_body.md", "two"]),
    29: ("chapters/29-live-ops.qmd",
         ["fill29.py", "out/ch29/liveops.json", "ch29_body.md", "one"]),
    30: ("chapters/30-red-alerts.qmd",
         ["fill30.py", "out/ch30/redalerts.json", "ch30_body.md", "one"]),
    31: ("chapters/31-building-a-great-data-team.qmd",
         ["fill31.py", "out/ch31/trace.json", "ch31_body.md", "two"]),
    "epilogue": ("chapters/epilogue.qmd",
                 ["fillepilogue.py", "out/epilogue/levels.json", "epilogue_body.md", "15 to 20"]),
}

def fill(n):
    qmd, args = CHAPTERS[n]
    args = [str(HERE / a) if a.endswith((".py", "_body.md")) else a for a in args]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable] + args, cwd=ROOT, check=True, env=env,
                          capture_output=True, text=True, encoding="utf-8").stdout

def main():
    n = sys.argv[1]; n = int(n) if n.isdigit() else n; check = "--check" in sys.argv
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
