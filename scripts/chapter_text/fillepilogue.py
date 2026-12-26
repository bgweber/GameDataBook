"""Fill the epilogue's template from out/epilogue/levels.json.

    python scripts/chapter_text/fillepilogue.py out/epilogue/levels.json scripts/chapter_text/epilogue_body.md [try_minutes]

The reference run: python code/epilogue/levels.py, then
python scripts/figures/epilogue_figures.py.
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "eight"


def check(cond, what):
    if not cond:
        raise SystemExit(f"fillepilogue: claim no longer holds: {what}")


def pc(x):
    return f"{100 * x:.0f}%"


L = [R["levels"][k] for k in sorted(R["levels"], key=int)]
check(all(l["stage"] == "passed" for l in L), "every level passed")
med = [l for l in L if l["tier"] == "medium"]
hard = [l for l in L if l["tier"] == "hard"]
check(len(med) == 10 and len(hard) == 5, "ten Medium and five Hard")
C = R["calibration"]
check(abs(C["bot_win"] - C["author_win"]) < 0.02, "the bot's playtest win rate matches the author's")
for l in L:
    check(abs(l["bot_win"] - l["target"]) <= R["tol"] + 1e-9, f"level {l['id']} within the tolerance")
MECH = {"moss": "moss", "log": "logs", "stone": "stone", "seed_pod": "seed pods", "flower": "flowers",
        "planter": "planters", "weed": "weeds", "vines": "vines", "acorn": "acorns", "bird": "hummingbirds",
        "storm": "storm clouds", "none": "gems only"}


def mech(l):
    return ", ".join(MECH[m] for m in l["mechanics"].split("+"))


def rows_of(ls):
    return "\n".join(f"| {l['id']} | {l['name']} | {l['limit']} | {pc(l['bot_win'])} | {pc(l['typical_win'])} |"
                     for l in ls)


rows = None
typ = [l["typical_win"] for l in L]
check(max(typ) <= 0.15, "the typical player rarely wins")
first_drafts_easy = sum(1 for l in L if l["version"] > 1)
v = {"passed": str(len(L)), "medium_n": "ten", "hard_n": "five", "first": str(L[0]["id"]), "last": str(L[-1]["id"]),
     "medium_target": pc(R["targets"]["medium"]), "hard_target": pc(R["targets"]["hard"]),
     "author_won": str(C["author_won"]), "author_games": str(C["games"]), "skill": f"{R['playtester']['skill']:g}",
     "bot_cal": f"{100 * C['bot_win']:.1f}%", "games": str(R["games"]), "revisions": str(R["revisions"]),
     "medium_rows": rows_of(med), "hard_rows": rows_of(hard), "try_minutes": try_min,
     "typical_sentence": (f"The typical bot from @sec-playtesting-with-bots, which represents a casual player, wins between "
                          f"{pc(min(typ))} and {pc(max(typ))} of its games at the same limits.")}
v["alt_levels"] = (
    "Six small game boards in two rows of three, each labeled with its number, name, tier, move limit, and "
    "the playtesting bot's win rate. Top row, Medium: Moss Ring, nested rings of moss; Log Cabin, a cabin "
    "of numbered logs; Twin Flowers, flowers in beds of moss. Bottom row, Hard: Stone Fortress, a wall of "
    "stone around moss; Storm Orchard, acorns along the top over rows of vines, with a storm cloud; Bird "
    "Cage, hummingbirds inside squares of vines over a planter box.")
check(first_drafts_easy >= 12, "most levels needed revising")
out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
