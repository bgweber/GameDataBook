"""Fill Chapter 28's template from out/ch28/ua.json.

    python scripts/chapter_text/fill28.py out/ch28/ua.json scripts/chapter_text/ch28_body.md [try_minutes] [try_installs]

The reference run: Chapter 27's (code/ch27/simdata.py, ltv.py), then
python code/ch28/ua.py and python scripts/figures/ch28_figures.py.
"""
import json
import re
import sys

import numpy as np

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "three"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "20,000"

sys.path.insert(0, "code/ch28")
import ua  # noqa: E402  (the assumptions live there)


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def usd(x, n=0):
    return f"-${-x:,.{n}f}" if x < 0 else f"${x:,.{n}f}"


def num(x):
    return f"{x:,.0f}"


def words(n):
    return {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
            7: "seven", 8: "eight", 9: "nine", 10: "ten"}.get(n, str(n))


def check(cond, what):
    """The template's wording assumes these; fail loudly if a rerun changes them."""
    if not cond:
        raise SystemExit(f"fill28: the text no longer matches the results: {what}")


def table(label, cap, head, align, rows):
    md = ["::: {.content-visible unless-format=\"pdf\"}", "", "| " + " | ".join(head) + " |",
          "|" + "|".join(":--" if a == "l" else "--:" for a in align) + "|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    md += ["", f": {cap} {{#{label}}}", "", ":::", ""]

    def tex(s):
        return (s.replace("$", "\\$").replace("%", "\\%").replace("&", "\\&")
                .replace("\u2212", "$-$"))
    md += ["```{=latex}", "\\begin{table}", "\\centering", f"\\caption{{{tex(cap)}}}\\label{{{label}}}",
           "\\begin{tabular}{@{}" + "".join(align) + "@{}}", "\\toprule",
           " & ".join(tex(h) for h in head) + " \\\\", "\\midrule"]
    md += [" & ".join(tex(c) for c in r) + " \\\\" for r in rows]
    md += ["\\bottomrule", "\\end{tabular}", "\\end{table}", "```"]
    return "\n".join(md)


def name(c):
    return c.replace("_", " ")


M, INC, Y = R["measurement"], R["incrementality"], R["yield"]
v = {"try_minutes": try_min, "try_installs": try_installs,
     "opt_in": pc(M["opt_in"]), "window": words(M["window_days"]),
     "fine": str(ua.FINE), "coarse": str(ua.COARSE), "ios_installs": num(M["ios_installs"]),
     "step": pc(M["step"], 1), "rounding": pc(M["rounding_max_rel_err"], 1),
     "weeks": str(Y["weeks"]), "geos": str(ua.GEOS)}

# --- the iOS campaigns ---------------------------------------------------------
truth, cpi = M["truth"], M["cpi"]
prof = [c for c in truth if truth[c] / cpi[c] >= 1]
check(M["true_calls_profitable"] == len(prof), "profitable count")
v["truth_sentence"] = (
    f"Their true LTV runs from {usd(min(truth.values()), 2)} to {usd(max(truth.values()), 2)} per install "
    f"across the six iOS campaigns, and {words(len(prof))} of the six earns back its cost over a year. Only "
    f"{pc(M['share_payers_by_d2'], 1)} of installs spend anything in their first two days, and they are "
    f"{pc(M['share_true_spenders_by_d2'])} of the installs that spend in their first year.")
check(M["share_true_spenders_by_d2"] < 0.5, "most first-year spenders haven't spent by day 2")

ROWS = [("opted_in_only", "Opted-in players only"), ("rev_linear", "Two-day revenue, $1 steps"),
        ("rev_exp", "Two-day revenue, exponential"), ("pltv_exp", "Predicted LTV, exponential"),
        ("rev_exp_cal", "Two-day revenue, calibrated"), ("pltv_exp_cal", "Predicted LTV, calibrated")]
rows = [[lab, pc(M[k]["mean_abs_err"]), pc(M[k]["max_abs_err"]), f"{M[k]['spearman']:.2f}",
         f"{M[k]['calls_right']} of 6"] for k, lab in ROWS]
v["tbl_postbacks"] = table(
    "tbl-ua-postbacks",
    "Each iOS campaign's value per install, measured six ways, against true LTV over six campaigns. "
    "Rank is the rank correlation with the truth, and calls are scale or cut decisions at the campaign's cost.",
    ["Measured from", "Mean error", "Worst", "Rank", "Calls right"], "lllll", rows)
o, rl, re_, pl, rc, pcal = (M[k] for k, _ in ROWS)
check(pl["mean_abs_err"] < re_["mean_abs_err"] and pl["spearman"] >= re_["spearman"], "pLTV beats revenue")
check(abs(rl["mean_abs_err"] - re_["mean_abs_err"]) < 0.03, "the two revenue scales are about the same")
check(pcal["mean_abs_err"] < min(o["mean_abs_err"], pl["mean_abs_err"]), "calibrated pLTV is best")
check(pcal["mean_abs_err"] <= rc["mean_abs_err"], "calibrated pLTV at least as good as calibrated revenue")
fine_share = re_["levels"].get("fine", 0)
v["postback_sentence"] = (
    "The two revenue mappings do about the same, "
    + (f"both {pc(rl['mean_abs_err'])} off " if pc(rl['mean_abs_err']) == pc(re_['mean_abs_err']) else
       f"{pc(rl['mean_abs_err'])} and {pc(re_['mean_abs_err'])} off ") +
    "on average. Gem Garden sells only a few coin packs, so a scale with finer steps doesn't add much "
    "for two days of revenue. The bigger problem is that so few players have spent by then. Predicted LTV "
    f"does better, {pc(pl['mean_abs_err'])} off with the campaigns in the right order, because it scores the "
    "players who haven't spent yet from how they play. It still pulls every campaign toward the middle. "
    "The model on the device doesn't know which campaign the player came from, and committed campaigns "
    f"keep their players longer. The opted-in players alone are {pc(o['mean_abs_err'])} off. We score them "
    f"with the seven-day model from the last chapter, with only about {num(o['n_per_campaign'])} players a "
    "campaign. With "
    f"enough installs, {pc(fine_share, 1)} of postbacks carried the fine value.")
v["alt_postbacks"] = (
    "Dot plot of percent error in value per install for six iOS campaigns, one row each, with four dots "
    "per row: opted-in players only, two-day revenue, predicted LTV, and predicted LTV calibrated. The "
    "calibrated dots sit closest to zero on most rows. Two-day revenue and predicted LTV fall below zero "
    "for net a, net b, and net e and above zero for net c, net d, and social, by up to about 35%.")
v["calibration_sentence"] = (
    f"After calibration, predicted LTV is {pc(pcal['mean_abs_err'])} off on average and gets "
    f"{words(pcal['calls_right'])} of six calls right, and calibrated revenue {pc(rc['mean_abs_err'])}.")
sm = M["small_studio"]
check(sm["pltv_exp"]["levels"].get("fine", 0) < 0.05, "small studio gets almost no fine values")
v["small_sentence"] = (
    "If we run the same campaigns with a tenth of the installs, about nine a day each, then "
    f"{pc(sm['pltv_exp']['levels'].get('none', 0))} of postbacks carry no value and the rest only a coarse "
    f"one. Predicted LTV is then {pc(sm['pltv_exp']['mean_abs_err'])} off and two-day revenue "
    f"{pc(sm['rev_exp']['mean_abs_err'])}. For a small studio, a postback mostly tells you which campaign brought an install, "
    "so you'd need to rely more on opted-in players and tests.")

# --- incrementality ------------------------------------------------------------
nets = [n for n in INC if n != "designs"]
sh = {n: INC[n]["true_share"] for n in nets}
v["incr_min"], v["incr_max"] = pc(min(sh.values())), pc(max(sh.values()))
low = min(sh, key=sh.get)
ra = {n: INC[n]["roas_attributed"] for n in nets}
ri = {n: INC[n]["roas_incremental"] for n in nets}
check(low == max(ra, key=ra.get), "the least incremental network has the best attributed ROAS")
check(sum(r >= 1 for r in ri.values()) == 0, "no network pays back on incremental value")
v["incr_sentence"] = (
    f"The lowest goes to {name(low)}, whose players are the most committed, to represent a network that finds players who are already "
    f"looking for the game. This makes it the best network on attributed ROAS, {ra[low]:.2f} over a year, "
    f"and among the worst on the installs that it caused, {ri[low]:.2f}. On attributed ROAS, "
    f"{words(sum(r >= 1 for r in ra.values()))} of the six networks pay back. On incremental ROAS, none does.")
D = INC["designs"]
v["short_desc"] = f"{pc(D['short']['holdout'])} of regions held out for {words(D['short']['weeks'])} weeks"
v["long_desc"] = f"{pc(D['long']['holdout'])} for {words(D['long']['weeks'])}"
cov = {k: sum(INC[n][k]["ci"][0] <= sh[n] <= INC[n][k]["ci"][1] for n in nets) for k in ("short", "long")}
hw = {k: float(np.median([(INC[n][k]["ci"][1] - INC[n][k]["ci"][0]) / 2 for n in nets])) for k in ("short", "long")}
check(cov["long"] == len(nets), "the long design's intervals all cover the truth")
lo_long = INC[low]["long"]
others_lo = min(INC[n]["long"]["ci"][0] for n in nets if n != low)
v["geo_sentence"] = (
    f"The longer design's 95% intervals cover the true share for all {words(len(nets))} networks, about "
    f"{hw['long']:.2f} wide on each side. The short one's cover {words(cov['short'])}, with intervals about "
    f"{hw['short']:.2f} wide on each side, and it misses {name(low)}'s. Both put {name(low)} below the rest: "
    f"the longer test estimates {lo_long['estimate']:.2f} ({lo_long['ci'][0]:.2f} to {lo_long['ci'][1]:.2f}) "
    f"against a true {sh[low]:.2f}.")
check(cov["short"] < cov["long"], "the short design covers fewer")
v["alt_incr"] = (
    "Two panels. Left, a bar chart of attributed and incremental ROAS over a year for six networks, with a "
    f"line at 1.0: {name(low)}'s attributed bar is the tallest, near {ra[low]:.2f}, and its incremental bar "
    f"falls to about {ri[low]:.2f}; every incremental bar is below 1. Right, for each network the geo test's "
    f"estimated incremental share with a 95% interval and a tick at the true share; {name(low)}'s estimate "
    "sits near 0.5 and the others between about 0.8 and 1.0.")

# --- yield curves --------------------------------------------------------------
nv = Y["nets"]
viable = [n for n in nv if nv[n]["viable"]]
v["viable_sentence"] = (
    f"{words(len(viable)).capitalize()} of the six networks get a usable fit. The other "
    f"{words(6 - len(viable))} (" + ", ".join(name(n) for n in [m for m in nv if not nv[m]["viable"]][:-1]) +
    ", and " + name([m for m in nv if not nv[m]["viable"]][-1]) +
    ") fit with $a$ above 1, which means that even their first dollar loses money.")
check(all(nv[n]["a"] >= 1 for n in nv if not nv[n]["viable"]), "non-viable fits have a >= 1")
P, T = Y["profit"], Y["total"]
check(P["current"] < 0 and P["roas_rule"] == 0 and P["fitted"] > 0.8 * P["best"], "plans' order")
v["plans_sentence"] = (
    f"At the current budgets of {usd(T['current'])} a week, Gem Garden loses "
    f"{usd(-P['current'])} a week on what its ads cause. Every network's average incremental ROAS is below 1, "
    "so the rule of cutting networks whose ROAS is below 1 cuts them all and earns nothing. The fitted "
    f"curves say to spend {usd(T['fitted'])} a week, mostly on " + ", ".join(
        name(n) for n in sorted(viable, key=lambda m: -Y['spend']['fitted'][m])[:-1]) + ", and " +
    name(sorted(viable, key=lambda m: -Y['spend']['fitted'][m])[-1]) +
    f". That earns {usd(P['fitted'])} a week. On the true curves, the best plan spends {usd(T['best'])} "
    f"and earns {usd(P['best'])}, so the fitted curves get {pc(P['fitted'] / P['best'])} of the best profit. "
    "The first dollars spent on these networks were profitable, but we couldn't see this from the average.")
pts = np.array(nv["net_a"]["points"])
fa = Y["spend"]["fitted"]["net_a"]
check(fa < pts[:, 0].min(), "the profit point lies below every observed week")
v["extrapolation_sentence"] = (
    f"There's a problem that you can see in the left panel. The weeks of history for net a ran from {usd(pts[:, 0].min())} to "
    f"{usd(pts[:, 0].max())}. The profit point the fit chose, {usd(fa)}, is below all of them. The "
    "curve is extrapolating, and in the simulator the true curve rises much faster at small budgets than "
    "the fit does. For this reason, I'd recommend cutting the budget in steps, and refitting with each new week of data.")
check(T["fitted_attributed"] > 1.5 * T["fitted"] and P["fitted_attributed"] < P["fitted"],
      "attributed fit overspends and earns less")
v["attributed_sentence"] = (
    "If we fit the same weeks on attributed ROAS, before the geo test, the curves say to spend "
    f"{usd(T['fitted_attributed'])} a week, which earns {usd(P['fitted_attributed'])}. This means that you need an accurate "
    "measure of return before fitting a yield curve.")
v["alt_yield"] = (
    "Two panels. Left, weekly ROAS against weekly spend for net a, about 26 points between roughly $350 and "
    "$1,750, with a fitted curve that falls from about 1.2 and a true curve that falls steeply from far "
    "above it at small budgets and then runs just above the fit. Right, grouped bars of weekly spend for "
    "six networks under three plans: now, at the fitted curves' profit point, and at the true curves'. "
    f"Current spend totals {usd(T['current'])}, the fitted plan {usd(T['fitted'])}, and the true plan "
    f"{usd(T['best'])}; the fitted plan spends nothing on {words(6 - len(viable))} networks.")

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
