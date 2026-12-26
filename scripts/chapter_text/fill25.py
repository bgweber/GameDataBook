"""Fill Chapter 25's template from out/ch25/propensity.json.

    python scripts/chapter_text/fill25.py out/ch25/propensity.json scripts/chapter_text/ch25_body.md [try_minutes] [try_installs]
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "5"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "100,000"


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
    return {2: "two", 3: "three", 4: "four", 5: "five", 10: "ten"}.get(n, str(n))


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


A = R["assumptions"]
F, P, Q1, Q2, Q3, MD = (R[k] for k in ("first_purchase", "payers", "quarter1", "quarter2", "quarter3", "models"))
v = {"installs": f"{R['installs']:,}", "try_minutes": try_min, "try_installs": try_installs,
     "payers": num(P["n"]), "q3": num(P["q3"]), "lapse_rate": pc(P["lapse_rate"]),
     "discount_off": pc(1 - A["price"]), "main_shift": f"{A['main_shift']:g}",
     "shift_list": " and ".join(f"{s:g}" for s in A["shifts"] if s != A["main_shift"]),
     "reps": words(R.get("reps", 5)), "target_share": pc(A["target"]), "holdout_share": pc(A["holdout"]),
     "q1_targeted": num(Q1["targeted"]),
     "q_payers": num(round((P["q1"] + P["q2"] + P["q3"]) / 3, -2))}

# Buy or build.
weeks = [w["week"] for w in F["weeks"]]
ords = {1: "second", 2: "third", 3: "fourth", 4: "fifth"}
ws = [ords[w] for w in weeks]
v["fp_weeks"] = ("the " + ", ".join(ws[:-1]) + (", and " if len(ws) > 2 else " and ") + ws[-1]
                 + " weeks of installs") if len(ws) > 1 else f"the {ws[0]} week of installs"
better = sum(w["in_house"]["auc"] > w["vendor"]["auc"] for w in F["weeks"])
v["fp_sentence"] = (f"The in-house model ranked players better in {better} of {len(weeks)} weeks, with a mean AUC "
                    f"of {F['in_house_auc']:.3f} against the vendor's {F['vendor_auc']:.3f}.")
v["fp_lift_sentence"] = (f"Among the tenth of players that each model ranked highest, first purchases were "
                         f"{F['in_house_lift']:.1f} times the average rate for the in-house model and "
                         f"{F['vendor_lift']:.1f} times for the vendor's.")
v["fp_numbers_sentence"] = (f"The backtest covers {num(F['players'])} players who played in their first three days "
                            f"and hadn't paid, {pc(F['rate'], 1)} of whom made a first purchase by day 30.")

# The payers and the four groups.
G = P["groups"]
gu = P["group_true_uplift"]
names = [("sure_thing", "Sure things", "bought with and without the offer"),
         ("persuadable", "Persuadables", "bought only with the offer"),
         ("sleeping_dog", "Sleeping dogs", "bought only without the offer"),
         ("lost_cause", "Lost causes", "didn't buy either way")]
rows = [[n, d, pc(G.get(k, 0.0), 1), usd(gu.get(k, 0.0))] for k, n, d in names if k in G]
v["tbl_groups"] = table(
    "tbl-propensity-groups",
    "Gem Garden's payers sorted by what one pair of runs, with and without the discount, did over the four weeks "
    "from day 14, and each group's expected uplift over five pairs. Simulated data.",
    ["Group", "In the pair", "Payers", "Expected uplift"], ["l", "l", "r", "r"], rows)
v["groups_sentence"] = (
    f"Most payers, {pc(G.get('lost_cause', 0))}, were lost causes over those four weeks, and "
    f"{pc(G.get('sure_thing', 0))} were sure things. Only {pc(G.get('persuadable', 0), 1)} were persuadables. The "
    "groups' expected uplifts are less extreme than one pair suggests, because a single pair mixes the offer's "
    "effect with luck.")
v["all_uplift"], v["all_uplift_se"] = dusd(P["uplift_all"], 3), f"${P['uplift_all_se']:.3f}"
bs = {float(k): x for k, x in P["uplift_by_shift"].items()}
lo, hi = min(bs), max(bs)
v["shift_sentence"] = (f"With one pair each, the change was {dusd(bs[lo], 2)} a payer at a shift of {lo:g} and "
                       f"{dusd(bs[hi], 2)} at {hi:g}, so whether a discount for everyone makes money depends on a "
                       "number that we haven't measured.")

S = Q3["by_spend"]
v["spend_sentence"] = (
    f"Most of the loss came from the biggest spenders. Among the fifth of payers most willing to pay, the offer's "
    f"expected effect was {dusd(S[-1]['uplift'])} a payer, because they buy the largest packs and most of them "
    f"bought anyway. In the other four fifths it was between {dusd(min(x['uplift'] for x in S[:-1]))} and "
    f"{dusd(max(x['uplift'] for x in S[:-1]))}.")


def check(cond, what):
    """The template's wording assumes these; fail loudly if a rerun changes them."""
    if not cond:
        raise SystemExit(f"fill25: the text no longer matches the results: {what}")


# Quarter one: the purchase model, with a holdout.
v["q1_auc"] = f"{Q1['auc']:.3f}"
z = abs(Q1["estimate"] - Q1["true"]) / Q1["estimate_se"]
v["q1_sentence"] = (
    f"The holdout put the offer's effect on the targeted payers at {dusd(Q1['estimate'])} a payer, with a standard "
    f"error of ${Q1['estimate_se']:.2f}, from {Q1['offered']:,} offered and {Q1['held']:,} held out. The truth "
    f"averaged over five pairs was {dusd(Q1['true'])}, so the estimate missed by {z:.1f} standard errors. A studio "
    "running this test wouldn't be able to see this error.")
v["q1_lapse"], v["q1_sure"] = pc(Q1["lapse"]), pc(Q1["sure_things"])
check(abs(Q1["true"]) < 0.1, "quarter one's true effect is near zero")

# Quarter two: the random sample.
v["q2_offered"], v["q2_held"] = num(Q2["offered"]), num(Q2["held"])
v["q2_sentence"] = (
    f"The sample put the offer's average effect at {dusd(Q2['estimate'])} a payer (standard error "
    f"${Q2['estimate_se']:.2f}), against a true {dusd(Q2['true'])}. The estimate is unbiased, but it isn't precise. The top 1% of "
    f"payers brought {pc(Q2['top_share_of_revenue'])} of the sample's revenue over four weeks, so a few big spenders "
    "landing in one half or the other move the estimate by more than the offer does. Capping each payer's revenue "
    f"at {usd(Q2['cap'])}, the 99th percentile, cut the standard error to ${Q2['estimate_capped_se']:.2f}, still "
    "too wide to tell a small loss from a small gain.")
v["q2_sale"] = pc(Q2["sale_rate"])
v["cap"] = usd(Q2["cap"])

# Quarter three: the uplift model, its refits, and the response model.
C = Q3["curve"]
full = C[-1]
um, rm = Q3["uplift_model"], Q3["response"]
v["two_n"], v["two_share"] = num(Q3["two_stage"]["n"]), pc(Q3["two_stage"]["share"])
v["curve_sentence"] = (
    f"Trained on quarter two's sample, the uplift model's top {num(um['n'])} payers in quarter three gained "
    f"{dusd(um['per_targeted'])} each. Refit on {words(R.get('draws', 10))} other random halves of the same quarter, it "
    f"averaged {dusd(full['uplift_mean'])} and ranged from {dusd(full['uplift_min'])} to "
    f"{dusd(full['uplift_max'])}. Training on a quarter or half of the sample did no better, "
    f"{dusd(C[0]['uplift_mean'])} and {dusd(C[1]['uplift_mean'])} on average (@fig-uplift-refits).")
v["response_sentence"] = (
    f"A response model, trained on the offered half alone to predict who buys on the discount, averaged "
    f"{dusd(full['response_mean'])} over the same refits ({dusd(full['response_min'])} to "
    f"{dusd(full['response_max'])}).")
check(full["response_min"] > full["uplift_mean"] and full["response_mean"] > full["uplift_max"] - 0.2,
      "the response model is steadier and better than the uplift model over refits")
check(abs(full["uplift_mean"]) < 0.1, "the uplift model averages about zero over refits")
check(um["per_targeted"] > full["uplift_mean"] + 0.1, "the reference uplift model did better than its refits")

D = {k: [x["uplift"] for x in Q3[k]] for k in ("by_purchase_decile", "by_response_decile", "by_uplift_decile")}
r, u = D["by_response_decile"], D["by_uplift_decile"]
best_u = max(range(10), key=lambda i: u[i])
ordn = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "top"]
v["decile_sentence"] = (
    f"Ranked by the response model, the top tenth of quarter three's payers gained {dusd(r[-1])} each, and no other "
    f"tenth gained more than {dusd(max(r[:-1]))}. Ranked by the uplift model, the best tenth was the "
    f"{ordn[best_u]} ({dusd(u[best_u])})" + (f", not the top ({dusd(u[-1])})." if best_u != 9 else ".") +
    f" Ranked by the purchase model, the tenth most likely to buy anyway gained {dusd(D['by_purchase_decile'][-1])}, "
    f"and the tenth least likely {dusd(D['by_purchase_decile'][0])}.")
check(r[-1] == max(r), "the response model's top tenth is its best")

labels = [("everyone", "Every payer"), ("random", "A random group"),
          ("least_likely", "Least likely to buy (purchase model)"), ("most_likely", "Most likely to buy (purchase model)"),
          ("two_stage", "Two stages (SOE)"), ("uplift_model", "Uplift model"), ("response", "Response model")]
rows = [[n, num(Q3[k]["n"]), dusd(Q3[k]["per_targeted"]), f"${Q3[k]['per_targeted_se']:.2f}",
         dusd(Q3[k]["per_payer"], 3), pc(Q3[k]["sure_things"])] for k, n in labels]
v["tbl_rules"] = table(
    "tbl-propensity-rules",
    "Targeting rules for the discount, graded on quarter three's payers by the expected revenue each added over "
    "four weeks: a targeted payer (with its standard error) and spread over every payer in the quarter, and the "
    "share of targeted payers who were sure things in their pair. Simulated data.",
    ["Rule", "Payers", "Per targeted", "SE", "Per payer", "Sure things"], ["l", "r", "r", "r", "r", "r"], rows)
ev, ll, ts = Q3["everyone"], Q3["least_likely"], Q3["two_stage"]
v["rules_sentence"] = (
    f"In quarter three, offering to every payer changed revenue by {dusd(ev['per_targeted'])} a payer. The purchase model's rule "
    f"changed it by {dusd(ll['per_targeted'])} a targeted payer, since few of its targets came back to the store. "
    f"The response model added {dusd(rm['per_targeted'])} a targeted payer and the uplift model "
    f"{dusd(um['per_targeted'])}, both with wide standard errors. The two-stage approach that we used at SOE added {dusd(ts['per_targeted'])}, "
    "because the purchase cutoff had already removed most of the payers that the offer could reach.")
check(abs(ll["per_targeted"]) < 0.05 and abs(ts["per_targeted"]) < 0.05, "the purchase rule and two stages are near zero")
check(rm["per_targeted"] > um["per_targeted"] > 0, "response beats the uplift model in the reference run")
h = Q3["uplift_holdout"]
v["holdout_sentence"] = (
    f"A studio would measure the uplift model's rule with a holdout inside its group. Here that holdout estimated "
    f"{dusd(h['estimate'])} a payer (standard error ${h['estimate_se']:.2f}, {h['held']} held out) against a true "
    f"{dusd(h['true'])}.")

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
