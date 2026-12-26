"""Check that every code listing in the book comes from the repository.

The book's listings are excerpts of the code that runs, trimmed to the
lines that carry an idea, and sometimes lightly simplified for the page.
This check finds, for each fenced Python, SQL, YAML, or Rust listing in the
chapters, the repository file whose code it covers best, and fails when
less than 75% of the listing's tokens appear there in order (comments and
spacing ignored). A listing that fails has drifted from the code, or was
written for the book alone. Listings that are deliberately illustrative,
such as SQL that a script generates or a usage example, are listed in
ILLUSTRATIVE with the reason.

    python scripts/checks/listings.py            # report; exit 1 on drift
    python scripts/checks/listings.py --verbose  # every listing and its file
"""

import difflib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LANGS = {"python": {".py"}, "sql": {".sql", ".py"}, "yaml": {".yml", ".yaml", ".py"},
         "rust": {".rs"}}
SOURCES = ["code", "sim", "server", "engine/python", "engine/core/src", "engine/core/tests", "events", "tools",
           "scripts/figures"]
SKIP = {"node_modules", "target", "__pycache__", ".git", "dist"}
THRESHOLD = 0.75
FENCE = re.compile(r"^```\{?\.?([A-Za-z]+)?[^\n]*\n(.*?)^```", re.S | re.M)

# first line of the listing -> why it isn't an excerpt
ILLUSTRATIVE = {
    "import json": "Ch 3, how a reader checks a downloaded replay; try_it.py does the same",
    "WITH beats AS (": "Ch 5, the sessionization the pipeline does, written as one query",
    "SELECT install_id,": "Ch 16, a sample of the SQL that features.py generates",
    "CREATE OR REPLACE MODEL gem_garden.first_purchase_bt": "Ch 16, BigQuery ML, run outside the repository",
}


def tokens(s):
    s = re.sub(r"#[^\n]*|--[^\n]*|//[^\n]*", "", s)
    return re.findall(r"[A-Za-z_]\w*|\d+\.?\d*|\S", s)


def main():
    verbose = "--verbose" in sys.argv
    files = {}
    for d in SOURCES:
        for f in (ROOT / d).rglob("*"):
            if f.is_file() and not SKIP & set(f.parts) and f.suffix in {".py", ".sql", ".yml", ".yaml", ".rs"}:
                files[f] = tokens(f.read_text(encoding="utf-8", errors="replace"))
    bad = n = 0
    for page in sorted(ROOT.glob("chapters/*.qmd")):
        text = re.sub(r"<!--.*?-->", "", page.read_text(encoding="utf-8"), flags=re.S)
        for m in FENCE.finditer(text):
            lang = (m.group(1) or "").lower()
            if lang not in LANGS:
                continue
            n += 1
            body = m.group(2)
            first = next(ln.strip() for ln in body.splitlines() if ln.strip())
            where = f"{page.name}:{text.count(chr(10), 0, m.start()) + 1}"
            if first in ILLUSTRATIVE:
                if verbose:
                    print(f"exempt  {where}  {ILLUSTRATIVE[first]}")
                continue
            want = tokens(body)
            best, best_f = 0.0, None
            for f, have in files.items():
                if f.suffix not in LANGS[lang]:
                    continue
                sm = difflib.SequenceMatcher(None, want, have, autojunk=False)
                k = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(want))
                if k > best:
                    best, best_f = k, f
                if best > 0.999:
                    break
            src = best_f.relative_to(ROOT) if best_f else "-"
            if best < THRESHOLD:
                bad += 1
                print(f"DRIFT   {where}  {best:.0%} of it in {src}: {first[:50]}")
            elif verbose:
                print(f"ok      {where}  {best:.0%} in {src}")
    print(f"{n} listings checked, {bad} below {THRESHOLD:.0%}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
