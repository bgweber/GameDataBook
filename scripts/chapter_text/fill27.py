"""Fill Chapter 27's template from out/ch27/ltv.json.

    python scripts/chapter_text/fill27.py out/ch27/ltv.json scripts/chapter_text/ch27_body.md [try_minutes] [try_installs]

The reference run: python code/ch27/simdata.py (200,000 installs), then
python code/ch27/ltv.py and python scripts/figures/ch27_figures.py.
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "two"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "20,000"

sys.path.insert(0, "code/ch27")
import simdata  # noqa: E402  (campaign costs and shares are assumptions, kept there)


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def spc(x, n=0):
    """Signed percent, with a real minus sign."""
    s = f"{100 * abs(x):.{n}f}%"
    return ("+" if x >= 0 else "\u2212") + s


def usd(x, n=2):
    return f"${x:,.{n}f}"


def num(x):
    return f"{x:,.0f}"


def words(n):
    return {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
            8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}.get(n, str(n))


def check(cond, what):
    """The template's wording assumes these; fail loudly if a rerun changes them."""
    if not cond:
        raise SystemExit(f"fill27: the text no longer matches the results: {what}")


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


v = {"try_minutes": try_min, "try_installs": try_installs, "ref_minutes": "nine"}
B, RAT, TC, F30 = R["bias"], R["ratios"], R["true_curve"], R["fit30_d365"]
tr = R["true_ratio"]

# --- the year's shape -----------------------------------------------------------
d30_share = TC["30"] / TC["365"]
d90_share = TC["90"] / TC["365"]
check(d30_share > 0.7 and d90_share > 0.9, "Gem Garden's year is front-loaded")
v["front_loaded"] = (
    f"Its installs earn {pc(d30_share)} of their first year's revenue by day 30 and "
    f"{pc(d90_share)} by day 90.")
fit = {k: F30[k] / TC["30"] for k in F30}  # each fit's day-365 value over the observed day 30
check(F30["power"] > F30["log"] > TC["365"] > F30["plateau"], "fit order: power > log > true > plateau")
v["fit30_sentence"] = (
    f"the power curve predicts {usd(F30['power'])} per install and the log curve {usd(F30['log'])}. "
    f"The plateau curve predicts {usd(F30['plateau'])}, against a true {usd(TC['365'])}.")
v["alt_extrapolation"] = (
    "Chart of cumulative net revenue per install from day 0 to day 365. Dots show observed values for "
    f"days 1 to 30, reaching about {usd(TC['30'])}. Power, log, and plateau fits pass through the dots, then "
    f"continue as dashed lines. The power fit reaches about {usd(F30['power'])} at day 365 and the log fit "
    f"about {usd(F30['log'])}. The true curve flattens after day 60 and ends near {usd(TC['365'])}, and the "
    f"plateau fit flattens just below it, near {usd(F30['plateau'])}.")

# --- the data -----------------------------------------------------------------------
paid = [c for c in simdata.CAMPAIGNS if c[0] != "organic"]
cpis = [c[4] for c in paid]
org = [c for c in simdata.CAMPAIGNS if c[0] == "organic"][0]
v["cpi_min"], v["cpi_max"] = usd(min(cpis)), usd(max(cpis))
v["installs_sentence"] = (
    f"In all, {num(R['installs'])} players install the game over {simdata.INSTALL_DAYS} days, "
    f"{pc(1 - org[2])} of them from {words(len(paid))} paid campaigns (five ad networks and a social "
    f"platform, each on iOS and Android) and the rest from organic search.")
check(len(paid) == 12 and len({c[0] for c in paid}) == 6, "twelve campaigns on six channels")
v["shape_sentence"] = (
    f"Over a year, a device earns {usd(R['true_ltv_d365'])} in net revenue on average, and "
    f"{usd(R['true_ltv_d30'])} of it by day 30. Only {pc(R['spender_share'], 1)} of installs spend anything in "
    f"any of their five simulated years. The top 1% of devices hold {pc(R['top1pct_share_true'])} of the "
    f"year's revenue. In addition, {pc(R['spenders_no_week1'])} of the devices that spend in their first year don't "
    "spend in their first week, so the model has to find them from how they play.")
check(R["spenders_no_week1"] > 0.5, "most first-year spenders don't spend in week 1")

# --- baseline -------------------------------------------------------------------------
check(B["btyd"] > 0.5 and R["btyd_nonpayer_distinct"] == 1, "BG/NBD is far too high and flat for nonpayers")
v["btyd_sentence"] = (
    f"The baseline's overall average is far off, {pc(B['btyd'])} above the truth.")
v["btyd_detail"] = (
    f"The {pc(R['share_no_spend_week1'], 1)} of installs that make no purchase in their first week all "
    f"look the same to BG/NBD, so every one gets the same prediction, {usd(R['btyd_nonpayer_pred'])}, "
    f"more than twice their true average of {usd(R['nonpayer_true'])}. Those installs hold "
    f"{pc(R['rev_share_no_spend_week1'])} of the year's true revenue. The players who did spend are "
    f"predicted at {usd(R['btyd_payer_pred'])} on average, against a true {usd(R['payer_true'])}.")
check(R["btyd_nonpayer_pred"] > 2 * R["nonpayer_true"] and R["btyd_payer_pred"] > 2 * R["payer_true"],
      "BG/NBD more than doubles both groups")

# --- one and two stages -------------------------------------------------------------
bd = R["bias_d30"]
check(bd["single"] < -0.05 and abs(bd["two"]) < abs(bd["single"]) / 2, "single biased low; two much less")
v["single_sentence"] = (
    f"On the test installs, its day-30 predictions average {pc(-bd['single'])} below the truth.")
v["two_sentence"] = (
    f"The classifier separates future spenders well, with an AUC of {R['clf_auc']:.2f}, helped by the "
    f"installs that have already spent. The product of the two stages averages {pc(abs(bd['two']))} "
    f"{'below' if bd['two'] < 0 else 'above'} the true day-30 value, against "
    f"{pc(-bd['single'])} for the single-stage model.")
ce, cn = R["camp_err30_campaign"], R["camp_err30_network"]
check(ce < cn, "campaign as one feature beats network and platform")
v["campaign_feature"] = (
    "A campaign here is an ad network on one platform. With the network and the platform as two separate "
    f"features, the model's day-30 predictions for the worst campaign were {pc(cn)} off. With the campaign "
    f"as one feature, the worst was {pc(ce)} off.")

# --- curves --------------------------------------------------------------------------
v["true_ratio_sentence"] = f"The true ratio is {tr:.2f}."
ages = [(30, "7 to 30"), (60, "7 to 60"), (90, "7 to 90"), (R["curve_max_age"], f"7 to {R['curve_max_age']}")]
rows = [[lab, f"{RAT[f'power_{a}']:.2f}", f"{RAT[f'log_{a}']:.2f}", f"{RAT[f'plateau_{a}']:.2f}"]
        for a, lab in ages]
v["ratio_table"] = table("tbl-ltv-ratios",
                         f"Day-365 to day-30 ratio by curve and fitting window. The true ratio for Gem Garden's "
                         f"installs is {tr:.2f}.",
                         ["Ages fit", "Power curve", "Log curve", "Plateau curve"], "llll", rows)
pw = [RAT[f"power_{a}"] for a, _ in ages]
pl = [RAT[f"plateau_{a}"] for a, _ in ages]
check(all(x > tr * 1.15 for x in pw) and pw == sorted(pw, reverse=True), "power always high, falling with history")
check(all(abs(x / tr - 1) < 0.07 for x in pl[1:]), "plateau within 7% from 60 days on")
v["ratio_discussion"] = (
    f"The power curve is too high at every window, from {pw[0]:.2f} to {pw[-1]:.2f}, and the log curve too "
    f"({RAT['log_30']:.2f} to {RAT[f'log_{ages[-1][0]}']:.2f}). Both are the wrong shape for a game whose "
    "players leave early. You can also spot this problem without knowing the truth. The power curve's ratio "
    "falls every time we add more history, because each older age shows the revenue flattening more "
    "than the curve expected. If the ratio keeps changing as cohorts age, then the curve has the wrong shape. "
    f"The plateau curve barely moves, from {pl[0]:.2f} to {pl[-1]:.2f}, and from 60 days on it's within "
    f"{pc(max(abs(x / tr - 1) for x in pl[1:]))} of the truth. The pipeline uses the plateau curve fit on "
    "days 7 to 90, the ages with enough cohorts behind them.")
cr, ct = R["campaign_ratios"], R["campaign_true_ratios"]
errs = {k: cr[k] / ct[k] - 1 for k in cr}
worst = max(errs, key=lambda k: abs(errs[k]))
check(max(abs(x) for x in errs.values()) < 0.12, "campaign plateau ratios within 12% of truth")
v["campaign_ratio_sentence"] = (
    f"The fitted ratios run from {min(cr.values()):.2f} to {max(cr.values()):.2f}, and the true ones from "
    f"{min(ct.values()):.2f} to {max(ct.values()):.2f}. The largest miss is {worst.replace('_', ' ')}, "
    f"{cr[worst]:.2f} against a true {ct[worst]:.2f}.")

# --- SHAP ---------------------------------------------------------------------------
NAMES = {"minutes_7": "minutes played in the first week", "spend_7": "first-week spending",
         "win_rate_7": "the win rate", "sessions_7": "sessions", "attempts_7": "level attempts",
         "active_late_week": "playing late in the week", "purchases_7": "the number of purchases",
         "campaign": "the campaign"}
top4 = R["shap_rank"][:4]
check(top4[0] == "minutes_7" and "spend_7" in top4[:2] and "win_rate_7" in top4[:3],
      "SHAP top: minutes, spend, win rate")
v["shap_sentence"] = (
    "Minutes played in the first week is the strongest signal, followed by whether the player has already "
    "spent and by the win rate. Sessions come next. Platform matters little in this simulator, and the "
    "campaign and country tier matter a bit more.")
sv = R["shap_mean_abs"]
check(sv["platform"] < sv["campaign"] and sv["platform"] < sv["country_tier"], "platform matters least of the sources")
top12 = R["shap_rank"][:12]
LONG = {"minutes_7": "minutes played in week 1", "spend_7": "spend in week 1", "win_rate_7": "win rate in week 1",
        "sessions_7": "sessions in week 1", "attempts_7": "level attempts", "active_late_week": "active on days 5 to 7",
        "purchases_7": "purchases in week 1", "campaign": "campaign", "out_of_lives_7": "times out of lives",
        "country_tier": "country tier", "days_active_7": "days active", "blocks_7": "4-hour blocks active",
        "coins_d7": "coins on day 7", "sessions_d1": "sessions on day 1", "max_level_7": "highest level",
        "wins_7": "levels won", "max_purchase_7": "largest purchase", "platform": "platform"}
v["alt_importance"] = (
    "Horizontal bar chart of mean absolute SHAP value for the twelve most important features in the spend "
    f"classifier. {LONG[top12[0]].capitalize()} is largest at about {sv[top12[0]]:.2f}, then "
    + ", ".join(f"{LONG[f]} at {sv[f]:.2f}" for f in top12[1:6])
    + ", and " + ", ".join(LONG[f] for f in top12[6:11]) + f", and {LONG[top12[11]]} between "
    f"{sv[top12[11]]:.2f} and {sv[top12[6]]:.2f}.")
mq = R["shap_minutes_7_quintiles"]
check(mq["shap"] == sorted(mq["shap"]) and mq["shap"][0] < 0 < mq["shap"][-1], "minutes rises steadily")
v["dependence_sentence"] = (
    f"Players with under about 20 minutes are pushed below the average likelihood of spending, and the "
    "effect rises steadily from there, flattening only past a hundred minutes or so.")
v["alt_dependence"] = (
    "Scatter plot of SHAP value against minutes played in week 1 plus one, on a log scale, for installs with "
    "no spend in week 1. SHAP values sit between about minus 1.5 and minus 0.5 below 15 minutes, cross zero "
    "around 20 to 30 minutes, and rise to about plus 1.5 to 2 above 100 minutes.")
wq = R["shap_win_rate_7_quintiles"]
check(wq["shap"][-1] < -0.5 and wq["shap"][0] > 0, "high win rate pushes spending down")
v["winrate_sentence"] = (
    f"The win rate has the opposite effect from what you might expect. The fifth of players who win most, "
    f"{pc(wq['x'][-1])} of their attempts on average, are pushed {abs(wq['shap'][-1]):.1f} in log-odds "
    f"toward not spending. The fifth who win least, at {pc(wq['x'][0])}, are pushed {wq['shap'][0]:.1f} "
    "toward spending.")

# --- bias ------------------------------------------------------------------------------
BR = R["bias_recent"]
rows = [["BG/NBD", spc(B["btyd"]), spc(BR["btyd"])],
        ["Single stage, plateau curve", spc(B["single"]), spc(BR["single"])],
        ["Two stage, power curve", spc(B["power"]), spc(BR["power"])],
        ["Two stage, plateau curve", spc(B["pooled"]), spc(BR["pooled"])],
        ["Two stage, plateau by campaign", spc(B["two"]), spc(BR["two"])]]
v["bias_table"] = table("tbl-ltv-bias", "Bias of day-365 predictions against true LTV.",
                        ["Model", "All scored installs", "Recent installs"], "lll", rows)
check(B["power"] > 0.2 and abs(B["two"]) < 0.08 and abs(B["pooled"]) < 0.08, "power curve far high; plateau close")
v["bias_discussion"] = (
    f"The same two-stage day-30 predictions come out {spc(B['power'])} with the power curve and "
    f"{spc(B['two'])} with the plateau curve. This means that most of the error at day 365 comes from the curve and not the model. "
    f"The recent installs, with one week of data, look like the rest, which is a good sign. "
    f"I'd recommend checking bias at each step, instead of only at the end. The single-stage model's {spc(B['single'])} is the "
    "day-30 bias it started with, carried through.")
check(abs(BR["two"] - B["two"]) < 0.03, "recent like the rest")

# --- deciles and the multiplier ----------------------------------------------------------
check(R["top_decile_rev_share"] > 0.7 and R["low9_err"] < -0.3, "top decile dominates; rest predicted low")
v["deciles_sentence"] = (
    "Both LightGBM models rank installs well, from a tenth of a cent to a few dollars, and their top decile "
    f"lands close to its true value. Below the top decile, both sit above the diagonal. The "
    f"two-stage model predicts the bottom nine deciles at {pc(-R['low9_err'])} below their true value "
    f"in total. BG/NBD has only two distinct groups, every install with no purchase in one, at the same "
    "prediction.")
v["alt_deciles"] = (
    "Log-log chart of mean true D365 value against mean predicted D365 value for ten deciles of prediction, "
    "with a diagonal line for perfect calibration. The single-stage and two-stage models rise together from "
    "about a tenth of a cent to about $3.50, above the diagonal for the lower deciles and close to it at the "
    f"top. BG/NBD shows its nine lower deciles stacked at {usd(R['btyd_nonpayer_pred'])} predicted and one "
    "point, for the installs that spent, predicted far above its true value.")
v["multiplier_sentence"] = (
    "The reason is the multiplier. Every device in a campaign gets the same day-365 to day-30 ratio, but the "
    f"truth differs by player. For the top decile, mostly players who already spent, the true ratio is "
    f"{R['top_decile_true_ratio']:.2f}. For the other nine deciles together it's {R['low9_true_ratio']:.2f}, "
    "because many of them start spending after day 30. The top decile holds "
    f"{pc(R['top_decile_rev_share'])} of the year's revenue, so a campaign's total comes out close.")

# --- campaigns ---------------------------------------------------------------------------
sp = R["campaign_spearman"]
n = R["campaigns"]
check(n == 12 and R["roas_decisions_agree"] > R["roas_decisions_agree_power"], "plateau by campaign beats power")
v["campaign_sentence"] = (
    f"Both LightGBM models rank the {words(n)} paid campaigns well, with a rank correlation of "
    f"{sp['two']:.2f} with the truth. However, a UA team needs to know which campaigns "
    "clear break-even, and this depends on the level of the prediction, which the curve sets.")
wrong = R["wrong_calls_two"]
check(len(wrong) == n - R["roas_decisions_agree"], "wrong calls listed")
rt, r2 = R["roas_true"], R["roas_two"]
wr = "; ".join(f"{w.replace('_', ' ')}, predicted at {r2[w]:.2f} against a true {rt[w]:.2f}" for w in wrong)
v["calls_sentence"] = (
    f"{words(R['campaigns_profitable']).capitalize()} of the {words(n)} campaigns truly earn back their cost. "
    f"The model makes the same scale or cut call as the truth for {words(R['roas_decisions_agree'])} of "
    f"them. The {'one' if len(wrong) == 1 else words(len(wrong))} it gets wrong "
    f"{'is' if len(wrong) == 1 else 'are'} close to break-even ({wr}). With one plateau curve for the whole "
    f"game, it gets {words(R['roas_decisions_agree_pooled'])} right, and with the power curve only "
    f"{words(R['roas_decisions_agree_power'])}, since that curve calls nearly every campaign profitable. "
    "An LTV model's error matters most for these close calls, so I'd recommend showing the UA team a "
    "range instead of a single number.")
v["calls_short"] = f"{words(R['roas_decisions_agree'])} of {words(n)} calls right"
check(all(abs(r2[w] / rt[w] - 1) < 0.25 for w in wrong), "wrong calls are near misses")
v["alt_campaigns"] = (
    f"Scatter plot of true D365 ROAS against predicted D365 ROAS for {n} paid campaigns, with reference "
    f"lines at 1.0 on both axes. {words(R['roas_decisions_agree']).capitalize()} campaigns fall in the "
    "quadrants where the predicted and true calls agree. "
    + " ".join(f"{w.replace('_', ' ')} is predicted at {r2[w]:.2f} but has a true ROAS of {rt[w]:.2f}."
               for w in wrong))

# --- bootstrap -------------------------------------------------------------------------
bs = {int(k): x for k, x in R["bootstrap_median_err"].items()}
check(bs[100] > bs[1000] > bs[10000], "error falls with size")
ipd = R["installs_per_campaign_day"]
check(300 < 7 * ipd < 1000, "a week of a campaign's installs falls between 300 and 1,000")
v["bootstrap_sentence"] = (
    f"At 100 installs, the error is around {pc(bs[100])}, which is mostly noise. It falls to "
    f"{pc(bs[300])} at 300 installs, {pc(bs[1000])} at 1,000, {pc(bs[3000])} at 3,000, and {pc(bs[10000])} "
    f"at 10,000 for the two-stage model. A typical campaign here brings about {ipd} installs a day, so "
    "a week of its installs falls between 300 and 1,000, with an error between those two. A campaign that "
    "small needs a few weeks of installs before its prediction is close enough to act on, at least in "
    "this data.")
v["alt_bootstrap"] = (
    "Line chart of median error in percent against installs in the cohort on a log scale from 100 to "
    f"10,000. Both models fall together, the two-stage model from about {pc(bs[100])} at 100 installs to "
    f"{pc(bs[300])} at 300, {pc(bs[1000])} at 1,000, {pc(bs[3000])} at 3,000, and {pc(bs[10000])} at 10,000.")

# --- report -----------------------------------------------------------------------------
check(R["wrong_calls_close"] == len(wrong), "every wrong call is flagged close")
v["report_sentence"] = (
    f"With a margin of 15%, {words(R['close_calls'])} of the {words(n)} campaigns are close calls, and "
    f"the {'one' if len(wrong) == 1 else words(len(wrong))} the model gets wrong "
    f"{'is' if len(wrong) == 1 else 'are'} among them. The margin should come from measured error, like "
    "the bootstrap above, instead of a round number.")

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
