"""Print a chapter's prose with hidden notes, code, and footnotes removed.

    python scripts/checks/prose.py chapters/18-measuring-difficulty.qmd

One paragraph per line, for reading pace and checking the writing rules
(sentence length, comma counts, leaning sentences) without markup noise.
"""
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
t = re.sub(r"```.*?```", "[code]", t, flags=re.S)
for p in t.split("\n\n"):
    p = " ".join(p.split())
    if not p or p.startswith("[^"):
        continue
    if p.startswith("!["):
        p = p[:p.find("{#")] + "..]" if "{#" in p else p[:120]
    print(re.sub(r"\[\^[a-z0-9-]+\]", "", p))
