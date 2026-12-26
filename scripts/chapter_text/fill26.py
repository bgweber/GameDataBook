"""Fill Chapter 26's template from out/ch26/recs.json.

    python scripts/chapter_text/fill26.py out/ch26/recs.json scripts/chapter_text/ch26_body.md [try_minutes] [try_installs]
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "3"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "20,000"


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def usd(x, n=2):
    return f"-${-x:.{n}f}" if x < 0 else f"${x:.{n}f}"


def dusd(x, n=2):
    if abs(x) < 0.5 * 10 ** -n:
        return f"${0:.{n}f}"
    return f"-${-x:.{n}f}" if x < 0 else f"+${x:.{n}f}"


def num(x):
    return f"{x:,.0f}"


def words(n):
    return {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 10: "ten"}.get(n, str(n))


def check(cond, what):
    """The template's wording assumes these; fail loudly if a rerun changes them."""
    if not cond:
        raise SystemExit(f"fill26: the text no longer matches the results: {what}")


def table(label, cap, head, align, rows):
    md = ["::: {.content-visible unless-format=\"pdf\"}", "", "| " + " | ".join(head) + " |",
          "|" + "|".join(":--" if a == "l" else "--:" for a in align) + "|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    md += ["", f": {cap} {{#{label}}}", "", ":::", ""]

    def tex(s):
        return s.replace("$", "\\$").replace("%", "\\%").replace("&", "\\&")
    md += ["```{=latex}", "\\begin{table}", "\\centering", f"\\caption{{{tex(cap)}}}\\label{{{label}}}",
           "\\begin{tabular}{@{}" + "".join(align) + "@{}}", "\\toprule",
           " & ".join(tex(h) for h in head) + " \\\\", "\\midrule"]
    md += [" & ".join(tex(c) for c in r) + " \\\\" for r in rows]
    md += ["\\bottomrule", "\\end{tabular}", "\\end{table}", "```"]
    return "\n".join(md)


S, T, O, ON = R["settings"], R["train"], R["offline"], R["online"]
P, F4, CO, RK = R["offline_pages"], R["offline_fit4"], R["offline_cold"], R["ranking"]
v = {"installs": num(R["installs"]), "try_minutes": try_min, "try_installs": try_installs,
     "items": num(R["items"]), "creators": num(R["creators"]), "start_items": num(S["start_items"]),
     "new_per_day": num(S["new_per_day"]), "slots": words(S["slots"]), "page_new": words(S["page"] - 2),
     "tag_right": pc(S["tag_right"]), "candidates": num(S["candidates"]), "neighbors": "50", "seq": "30",
     "offline_n": num(R["offline_n"]), "test_visitors": num(R["test_visitors"])}

v["train_sentence"] = (
    f"Over those weeks, {num(T['visitors'])} players opened the store. They looked at a decoration "
    f"{num(T['looks'])} times and bought {num(T['purchases'])} decorations for ${T['revenue']:,.0f}. Of those "
    f"players, {num(T['buyers'])} bought at least one.")
v["tail_sentence"] = (
    f"The top 1% of decorations took {pc(T['top1pct_items_share'])} of purchases, and {num(T['items_sold'])} of "
    f"the {num(T['items_live'])} decorations on sale sold at least once. The top-sellers slots made "
    f"{pc(T['slot_share'])} of purchases.")

v["rank_sentence"] = (
    f"On the last week of that data, held out, the ranking model separated purchases from other impressions with "
    f"an AUC of {RK['auc']:.2f}, against {RK['auc_cos_only']:.2f} for the cosine alone.")
check(RK["auc"] > RK["auc_cos_only"], "ranking beats the cosine alone")

names = [("top", "Top sellers"), ("cf", "Collaborative filtering"), ("tower", "Two-tower")]
rows = [[n, pc(O[k]["at_4"]), pc(O[k]["at_20"]), pc(O[k]["at_100"]), pc(P[k]["at_4"]), f"{F4[k]:.2f}"]
        for k, n in names]
rows.append(["Random decorations", "", "", "", "", f"{F4['random']:.2f}"])
rows.append(["Best possible", "", "", "", "", f"{F4['best']:.2f}"])
v["tbl_offline"] = table(
    "tbl-recs-offline",
    "Offline test of the retrieval models. Share of held-out purchases in each recommender's top 4, 20, and 100; "
    "the same for purchases players found on theme pages; and the simulator's truth, the average fit between "
    "each player's taste and the top 4. Simulated data.",
    ["Recommender", "Top 4", "Top 20", "Top 100", "Pages, top 4", "Fit of top 4"],
    ["l", "r", "r", "r", "r", "r"], rows)
best_off = max(names, key=lambda kn: O[kn[0]]["at_4"])
v["offline_sentence"] = (
    f"Based on this measure, the three are close. {best_off[1]} found {pc(O[best_off[0]]['at_4'])} of the held-out "
    f"purchases in its top 4, top sellers {pc(O['top']['at_4'])}, and the two-tower model "
    f"{pc(O['tower']['at_4'])}, which put it last.")
check(O["tower"]["at_4"] < O["top"]["at_4"], "offline, the two-tower model trails top sellers")
v["exposure_sentence"] = (
    f"For the eight logged weeks, the store filled the \"For you\" slots with top sellers, and "
    f"{pc(T['slot_share'])} of purchases came from those slots.")
v["pages_sentence"] = (
    f"If we only count purchases that players found on theme pages, the two-tower model put "
    f"{pc(P['tower']['at_4'])} in its top 4 and collaborative filtering {pc(P['cf']['at_4'])}. Top sellers put "
    f"{pc(P['top']['at_4'])} there, because a theme page never repeated what the slots already showed.")
check(P["tower"]["at_4"] > P["cf"]["at_4"] > P["top"]["at_4"], "pages recall orders tower > cf > top")
v["fit_sentence"] = (
    f"Top sellers fit the average player at {F4['top']:.2f}, a little above {F4['random']:.2f} for random "
    f"decorations. Collaborative filtering reached {F4['cf']:.2f} and the two-tower model {F4['tower']:.2f}, "
    f"against {F4['best']:.2f} for the best four decorations each player could have seen.")
check(F4["tower"] > F4["cf"] > F4["top"], "taste fit orders tower > cf > top")

on_names = [("top", "Top sellers"), ("cf", "Collaborative filtering"), ("tower", "Two-tower"),
            ("tower_rank", "Two-tower, ranked")]
rows = []
for k, n in on_names:
    x = ON[k]
    rows.append([n, num(x["inc_purchases"]), dusd(x["inc_revenue_per_visitor"]), f"${x['inc_revenue_se']:.3f}",
                 pc(x["slot_conversion"], 1), pc(x["slot_bought_anyway"] / max(1, x["slot_purchases"])),
                 num(x["slot_items_shown"]), num(x["new_item_purchases"] - ON["none"]["new_item_purchases"])])
v["tbl_online"] = table(
    "tbl-recs-online",
    "Live test over four weeks against a store with no \"For you\" slots, on the same players and luck: "
    "purchases added, revenue added per visiting player (with its standard error), the share of slot "
    "impressions that sold, the share of slot purchases the player also made without the slots, the number of "
    "different decorations shown in the slots, and purchases of new decorations added. Simulated data.",
    ["Recommender", "Purchases", "Revenue", "SE", "Sold", "Anyway", "Shown", "New"],
    ["l", "r", "r", "r", "r", "r", "r", "r"], rows)
tr, tw, cf, top = ON["tower_rank"], ON["tower"], ON["cf"], ON["top"]
v["online_sentence"] = (
    f"In the live test, the order is reversed. Top sellers added {dusd(top['inc_revenue_per_visitor'])} a visiting player over "
    f"four weeks, collaborative filtering {dusd(cf['inc_revenue_per_visitor'])}, the two-tower model "
    f"{dusd(tw['inc_revenue_per_visitor'])}, and the two-tower model with ranking "
    f"{dusd(tr['inc_revenue_per_visitor'])}. With ranking, the two-tower model added "
    f"{pc(tr['inc_purchases'] / tw['inc_purchases'] - 1)} more purchases, but they were cheaper on average, so "
    "revenue rose less.")
check(tr["inc_revenue"] / tr["inc_purchases"] < tw["inc_revenue"] / tw["inc_purchases"],
      "ranking's added purchases are cheaper on average")
check(tr["inc_revenue_per_visitor"] >= tw["inc_revenue_per_visitor"] > cf["inc_revenue_per_visitor"]
      > top["inc_revenue_per_visitor"] > 0, "live order: ranked >= tower > cf > top > 0")
v["anyway_sentence"] = (
    f"Top sellers also sold the most to players who would have bought anyway. Of its slot purchases, "
    f"{pc(top['slot_bought_anyway'] / top['slot_purchases'])} were decorations that the same "
    "player bought in the store without slots, against "
    f"{pc(tr['slot_bought_anyway'] / tr['slot_purchases'])} for the ranked two-tower model.")
check(top["slot_bought_anyway"] / top["slot_purchases"] > tr["slot_bought_anyway"] / tr["slot_purchases"],
      "top sellers has the larger bought-anyway share")
base_new = ON["none"]["new_item_purchases"]
v["new_sentence"] = (
    f"Over the four weeks, players bought {num(base_new)} decorations released during the test in a store with "
    f"no slots. With the two-tower model alone, they bought {num(tw['new_item_purchases'])}, and with the ranked "
    f"two-tower model {num(tr['new_item_purchases'])}. New decorations made up {pc(tr['slot_new_share'])} of the "
    f"ranked model's slot impressions and {pc(tw['slot_new_share'])} of the two-tower model's alone. "
    f"Collaborative filtering and top "
    f"sellers showed almost none ({pc(cf['slot_new_share'], 1)} and {pc(top['slot_new_share'], 1)}).")
check(tr["new_item_purchases"] > base_new and tr["slot_new_share"] > 5 * max(cf["slot_new_share"], 1e-9),
      "the ranked two-tower model sells new decorations")

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
