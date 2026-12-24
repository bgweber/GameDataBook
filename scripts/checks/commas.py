"""List sentences with four or more commas in chapter prose.

    python scripts/checks/commas.py chapters/28-*.qmd

The writing rules ask for fewer than four commas per sentence; lists are
exempt, and hits inside tables, alt text, and captions can be ignored.
Notes, code blocks, and footnote definitions are skipped.
"""
import re
import sys

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"```.*?```", "", s, flags=re.S)
    s = re.sub(r"^\[\^.*$", "", s, flags=re.M)
    for sen in re.split(r"(?<=[.!?])\s+", s.replace("\n", " ")):
        if sen.count(",") >= 4:
            print(f"{path}: {sen[:200]}")
