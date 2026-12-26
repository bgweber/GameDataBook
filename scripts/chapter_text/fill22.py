"""Fill Chapter 22's template from out/ch22/humanlike.json.

    python scripts/chapter_text/fill22.py out/ch22/humanlike.json scripts/chapter_text/ch22_body.md [try_minutes]
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "3"

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
         10: "ten", 11: "eleven", 12: "twelve"}
NAMES = {"regret": "how far a move's score falls below the best move's",
         "goal_hits": "goal hits", "makes_power_up": "making a power-up",
         "reach": "the reach of a power-up made now", "setup_reach": "setup reach",
         "uses_power_up": "firing a power-up", "combo": "combining power-ups", "tap": "taps"}
BOTS = {"greedy": "the greedy bot", "combos": "greedy + combos", "planner": "greedy + planner",
        "both": "greedy + combos + planner", "search": "the search bot"}


def pc(x):
    return f"{100 * x:.0f}%"


M, G = R["match"], R["groups"]
v = {"games": str(R["games"]), "positions": f"{R['positions']:,}", "try_minutes": try_min,
     "sample_plays": WORDS[dict((a, b) for a, b in R["protocol"])[51]],
     "n_features": WORDS[len(M["imitation"]["weights"])]}
for k, code in (("random", "r"), ("typical", "t"), ("greedy", "g"), ("combos", "c"), ("planner", "p"),
                ("both", "b"), ("search", "s"), ("imitation", "i")):
    v[f"{code}_top1"] = pc(M[k]["top1"])
    if M[k].get("top3") is not None:
        v[f"{code}_top3"] = pc(M[k]["top3"])
v["avg_moves"] = str(round(1 / M["random"]["top1"]))

g1 = M["greedy"]["top1"]
p1, c1 = M["planner"]["top1"], M["combos"]["top1"]
if p1 < g1 - 0.01 and c1 < g1 - 0.01:
    v["planner_effect"] = "lowers"
elif p1 > g1 + 0.01 and c1 > g1 + 0.01:
    v["planner_effect"] = "raises"
else:
    v["planner_effect"] = "barely changes"
s1 = M["search"]["top1"]
v["search_sentence"] = ("It finds strong moves by looking a few moves ahead, and most of these aren't the move that a "
                        "person picks when looking at the board." if s1 < g1 else
                        "Looking a few moves ahead brings it closer to the person than the greedy bot.")

isl, ften = G["islands"], G["first_ten"]
f1 = lambda x: f"{x:.1f}"
v.update({"isl_person": f1(isl["person_setup"]), "isl_greedy": f1(isl["greedy_setup"]),
          "isl_planner": f1(isl["planner_setup"]), "isl_typical": f1(isl["typical_setup"]),
          "isl_tplanner": f1(isl["typical_planner_setup"]),
          "ften_person": f1(ften["person_setup"]), "ften_greedy": f1(ften["greedy_setup"]),
          "ften_planner": f1(ften["planner_setup"])})
imp = R["implied_setup"]
v["implied_pct"] = pc(imp)
v["implied"] = f"{imp:.1f}"
L = R["learning"]
v["learn_first"] = f1(L["first_half_setup"])
v["learn_second"] = f1(L["second_half_setup"])
if L["second_half_setup"] > L["first_half_setup"] + 0.25:
    v["learning_sentence"] = ("I set up more power-ups as the island became familiar, similar to how players in "
                              "@sec-funnels-and-the-first-time-user-experience learned combos.")
elif L["second_half_setup"] < L["first_half_setup"] - 0.25:
    v["learning_sentence"] = ("I set up fewer power-ups as the island became familiar, though eight games are too few "
                              "to say whether this is learning.")
else:
    v["learning_sentence"] = "Replaying the island didn't change how often I set up a power-up."

hand = {k: M[k]["top1"] for k in BOTS}
best = max(hand, key=hand.get)
v["best_top1"] = pc(hand[best])
i1 = M["imitation"]["top1"]
gap = i1 - hand[best]  # within 2 points is noise on this many positions
v["imitation_sentence"] = (f"This is {'about the same as' if abs(gap) <= 0.02 else 'more than' if gap > 0 else 'no more than'} the best hand-written bot, "
                           f"{BOTS[best]}, at {pc(hand[best])}.")
W = M["imitation"]["weights"]
top = max(W, key=lambda k: abs(W[k]))
v["top_weight"] = NAMES[top]
v["top_weight_sentence"] = (f"The largest weight, {W[top]:.2f}, is on {NAMES[top]}"
                            + (", which means that I seldom played a move that did much less for the goals than "
                               "the best one." if top == "regret" and W[top] > 0 else "."))
v["w_setup"] = f"{W['setup_reach']:.2f}"
v["w_reach"] = f"{W['reach']:.2f}"

# How the person played: win rates beside the bots'.
I, F = G["islands"], G["first_ten"]
v["isl_games"] = str(I["games"])
v["isl_person_win_n"] = str(round(I["person_win"] * I["games"]))
v["isl_person_win"] = pc(I["person_win"])
v["isl_greedy_win"] = pc(I["greedy_win"])
v["isl_planner_win"] = pc(I["planner_win"])
v["isl_typical_win"] = pc(I["typical_win"])
v["isl_tp_win"] = pc(I["typical_planner_win"])
v["ften_person_win_n"] = f"{round(F['person_win'] * F['games'])}" if F["person_win"] < 1 else f"all {F['games']}"
v["ften_typical_win"] = pc(F["typical_win"])
near = I["person_win"] >= I["greedy_win"] - 0.15
times = I["person_win"] / max(I["typical_win"], 1e-9)
v["win_sentence"] = ("This means that I win "
                     + ("almost as often as the greedy bot" if near else "less often than the greedy bot")
                     + (" and several times as often as the typical player that the simulator uses."
                        if times >= 3 else " and more often than the typical player that the simulator uses."))

# Where the person and greedy disagree.
D = R["disagreements"]
B = R["boards"]
si, ft = B["sample_island"], B["first_ten"]
v["island_moves_sentence"] = (
    f"In the replays, a median of {si['median_goal_moves']:.0f} legal moves a position there did anything for "
    f"the goals in their first cascade, against {ft['median_goal_moves']:.0f} on levels 1 to 10. At "
    f"{pc(si['no_goal_move'])} of its positions, no legal move touched a goal.")
rb = B["rainbow"]
v["rainbow_sentence"] = (
    "On an island, I found a Rainbow helps clear the walls only when it's combined with another "
    f"power-up, so I held mine for a combination. With a Rainbow on the board, I left it there at {rb['left']} of "
    f"{rb['positions']} positions, combined it at {rb['combined']}, and fired it alone at {rb['fired_alone']}. "
    f"Greedy's best move at the same positions fired it alone at {rb['greedy_alone']} and combined it at "
    f"{rb['greedy_combined']}.")
v["dis_n"] = str(D["disagree"])
v["dis_pct"] = pc(D["disagree"] / D["positions"])
T = D["table"]
fire = ("fires a power-up", "combines power-ups")
rows = ["plain match", "makes a power-up", "sets up a power-up", "fires a power-up", "combines power-ups"]
label = {"plain match": "A plain match", "makes a power-up": "Makes a power-up",
         "sets up a power-up": "Sets up a power-up", "fires a power-up": "Fires a power-up",
         "combines power-ups": "Combines two power-ups"}
cap = ("What the person's move did at the positions where it wasn't among the greedy bot's best moves, "
       "and how many of them had greedy's best move firing or combining power-ups.")
rows_md = []
for k in rows:
    rows_md.append((label[k], sum(T[k].values()), sum(T[k][g] for g in fire)))
rows_md.append(("All", D["disagree"], sum(T[k][g] for k in rows for g in fire)))
# HTML and EPUB get a markdown table; print gets a small floating table,
# since a longtable here shares its page with the chapter's figures and
# overflows the page (as in Chapter 27).
md = ["::: {.content-visible unless-format=\"pdf\"}", "",
      "| The person's move | Positions | Where greedy's best fired a power-up |", "|:--|--:|--:|"]
md += [f"| {a} | {b} | {c} |" for a, b, c in rows_md]
md += ["", f": {cap} {{#tbl-humanlike-disagree}}", "", ":::", "",
       "```{=latex}", "\\begin{table}", "\\centering",
       f"\\caption{{{cap}}}\\label{{tbl-humanlike-disagree}}",
       "\\begin{tabular}{@{}lrr@{}}", "\\toprule",
       "The person's move & Positions & Where greedy's best fired a power-up \\\\", "\\midrule"]
md += [f"{a} & {b} & {c} \\\\" for a, b, c in rows_md]
md += ["\\bottomrule", "\\end{tabular}", "\\end{table}", "```"]
v["dis_table"] = "\n".join(md)
v["dis_g_fire"] = str(sum(T[k][g] for k in rows for g in fire))
v["dis_kept"] = str(D["kept_power_up"])
v["dis_ff"] = str(T["fires a power-up"]["fires a power-up"] + T["combines power-ups"]["combines power-ups"]
                  + T["fires a power-up"]["combines power-ups"] + T["combines power-ups"]["fires a power-up"])
v["dis_setup"] = str(sum(T["sets up a power-up"].values()))
ex = D["example"]
ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth"}
k = 1 + sum(1 for g in R["per_game"] if g["level"] == ex["level"] and g["order"] < ex["order"])
v["ex_game"] = ORD.get(k, f"{k}th")
v["ex_level"] = "the sample island" if ex["level"] == 51 else f"level {ex['level']}"
v["ex_greedy"] = {"plain match": "a plain match", "makes a power-up": "a match that made a power-up",
                  "fires a power-up": "firing a power-up", "combines power-ups": "a combo"}[ex["greedy"]]
v["ex_reach"] = str(ex["next_reach"])

if R["standin"]:
    v["standin_callout"] = ("::: {.callout-warning title=\"Stand-in data\"}\n"
                            "The playtest's replays aren't in yet. Until they are, this chapter's numbers and "
                            "figures come from stand-in replays, played by a stand-in player (a softmax over "
                            "the engine's move features, `STANDIN` in `code/ch22/humanlike.py`) on the same "
                            "27 games. They show how the analysis works, not how a person plays, and they "
                            "will change when the analysis is rerun on the replays.\n:::")
    v["standin_caption"] = "Stand-in replays, until the playtest's replays are in."
else:
    v["standin_callout"] = ""
    v["standin_caption"] = "One person's replays; simulated levels."

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
