"""Fill Chapter 21's template from out/ch21/bots.json.

    python scripts/chapter_text/fill21.py out/ch21/bots.json scripts/chapter_text/ch21_body.md [try_minutes] [try_games]
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "5"
try_games = sys.argv[4] if len(sys.argv) > 4 else "4"

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
         10: "ten", 11: "eleven", 12: "twelve"}
POWER = {"line_row": "row hose", "line_col": "column hose", "bomb": "Sprinkler", "propeller": "Butterfly",
         "rainbow": "Rainbow"}


def pc(x, n=0):
    v = 100 * x
    if v == 100:
        return "100%"
    if 0 < v < 1 and n == 0:
        return f"{v:.1f}%"
    return f"{v:.{n}f}%"


def word(n):
    return WORDS.get(n, str(n))


S, K = R["summary"], R["ranking"]
KEYS = {"random": "r", "greedy": "g", "combos": "c", "planner": "p", "both": "b", "typical": "t",
        "typical_planner": "tp", "search": "s"}
v = {"games": str(R["games"]), "search_games": str(R["search_games"]),
     "rollouts": word(R["search"]["rollouts"]), "depth": word(R["search"]["depth"]),
     "try_minutes": try_min, "try_games": try_games}
for bot, k in KEYS.items():
    b, i = S[bot]["base"], S[bot]["island"]
    v.update({f"{k}_bw": pc(b["win_at_limit"], 1), f"{k}_iw": pc(i["win_at_limit"], 1),
              f"{k}_bm": f"{b['median_moves_over_limit']:.1f}", f"{k}_im": f"{i['median_moves_over_limit']:.1f}",
              f"{k}_isetup": f"{i['setup_moves']:.1f}", f"{k}_bsetup": f"{b['setup_moves']:.1f}",
              f"{k}_iplanned": f"{i['planned_power_ups']:.1f}"})
    if bot != "typical":
        v[f"{k}_rb"] = f"{K[bot]['spearman_moves_base']:.2f}"
        v[f"{k}_ri"] = f"{K[bot]['spearman_moves_island']:.2f}"

# The ranking sentence: which ladder bots rank shipped levels worst.
ladder = ["greedy", "combos", "planner", "both", "search"]
worst = sorted(ladder, key=lambda b: K[b]["spearman_moves_base"])[:2]
names = {"greedy": "the greedy bot", "combos": "greedy + combos", "planner": "greedy + planner",
         "both": "greedy + combos + planner", "search": "the search bot"}
v["rank_sentence"] = (f"On the shipped levels, the lowest agreement comes from {names[worst[0]]} "
                      f"({K[worst[0]]['spearman_moves_base']:.2f}) and {names[worst[1]]} "
                      f"({K[worst[1]]['spearman_moves_base']:.2f}), and the highest from the random bot "
                      f"({K['random']['spearman_moves_base']:.2f}) and the typical player with the planner "
                      f"({K['typical_planner']['spearman_moves_base']:.2f}).")
dr = K["random"]["spearman_moves_base"] - K["greedy"]["spearman_moves_base"]
v["random_vs_greedy"] = "about as well as" if abs(dr) < 0.1 else ("better than" if dr > 0 else "worse than")

si = R["sample_island"]
L, g = si["level"], si["game"]
goals = {x["type"]: x for x in L["goals"]}
v.update({"s_base": str(si["base_level"]), "s_rows": str(L["rows"]), "s_cols": str(L["cols"]),
          "s_colors": word(L["colors"]), "s_limit": str(L["moves"]),
          "s_acorns": word(goals["collect_acorns"]["count"]) if "collect_acorns" in goals else "no",
          "s_typ": pc(si["typical_win"]), "s_typp": pc(si["typical_planner_win"]),
          "s_cells": str(g["island_cells"]), "s_move": str(g["move"] + 1),
          "s_power": POWER.get(g["created"]["special"], g["created"]["special"]),
          "s_hits": word(g["island_hits"])})

P = R["per_level"]
ft, ftp = P["typical"][:10], P["typical_planner"][:10]
lv = max(range(10), key=lambda i: (ftp[i] - ft[i], -i))
v.update({"ften_t": pc(sum(ft) / 10), "ften_tp": pc(sum(ftp) / 10), "ften_lv": str(lv + 1),
          "ften_lv_t": pc(ft[lv]), "ften_lv_tp": pc(ftp[lv])})

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out
sys.stdout.write(out)
