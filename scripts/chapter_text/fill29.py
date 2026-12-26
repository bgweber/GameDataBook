"""Fill Chapter 29's template from out/ch29/liveops.json.

    python scripts/chapter_text/fill29.py out/ch29/liveops.json scripts/chapter_text/ch29_body.md [try_minutes] [try_installs]

The reference run: python code/ch29/liveops.py (200,000 installs), then
python scripts/figures/ch29_figures.py.
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "two"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "20,000"


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def spc(x, n=0):
    return f"{100 * x:+.{n}f}%"


def usd(x):
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def susd(x):
    return f"-${-x:,.0f}" if x < 0 else f"+${x:,.0f}"


def check(cond, what):
    if not cond:
        raise SystemExit(f"fill29: claim no longer holds: {what}")


A, D, S, C = R["assumptions"], R["dst"], R["sales"], R["club"]
W, N, M = S["weekly"], S["weekly_no_wait"], S["monthly"]
v = {"try_minutes": try_min, "try_installs": try_installs,
     "sale_shift": f"{A['sale_shift']:g}", "wait": f"{A['wait']:g}", "club_shift": f"{C['shift']:g}"}

# --- 1. The calendar and the clock -------------------------------------------
base_other = W["revenue_none"] * (1 - W["sale_days"] / (R["days"] - A["sale_start"]))
other_drop = W["other_days"] / base_other
check(W["dashboard_lift"] > 0.3 and other_drop < 0, "sale days spike and other days fall")
v["calendar_sentence"] = (
    f"On Gem Garden, a sale weekend earns {pc(W['dashboard_lift'])} more a day than the other days of its "
    f"week. The other days earn {pc(-other_drop)} less than they would with no sales at all, as players "
    "spend coins they stocked up on and hold off for the next weekend.")
check(abs(D["lost_hour_share"] - 1 / 24) < 0.02, "the lost hour is about a 24th of a day")
check(D["attempts_pacific_change"] < D["attempts_utc_change"] - 0.02, "the Pacific day dips and the UTC day doesn't")
v["dst_sentence"] = (
    f"On Gem Garden, whose players are spread around the world, the missing hour holds {pc(D['lost_hour_share'], 1)} "
    "of a day's revenue. A single day's revenue is too noisy to show it cleanly, so @fig-liveops-dst uses level "
    f"attempts. Counted on Pacific days, March 8 is {pc(-D['attempts_pacific_change'], 1)} below the Sundays a week "
    f"before and after. Counted on UTC days, it's within {pc(abs(D['attempts_utc_change']), 1)} of them.")
pac = D["attempts_pacific_days"]
v["alt_dst"] = (
    "Line chart over 21 days from late February to mid-March 2026, two lines each scaled to its own average. "
    "The UTC line stays near 1.0 throughout. The Pacific line follows it except on March 8, where it dips about "
    f"{pc(-D['attempts_pacific_change'])} below its neighbors, labeled as the day with 23 hours.")
none, weekly = R["daily"]["none"], R["daily"]["weekly"]
v["alt_calendar"] = (
    f"Line chart of daily revenue from day {A['sale_start'] - 12} to day {R['days'] - 1}. A gray line with no "
    f"sales rises slowly from about {usd(none[A['sale_start'] - 12])} to about {usd(sum(none[-14:]) / 14)} a day. "
    "An orange line with double coins every weekend matches it until day 40, then spikes on every shaded "
    "Saturday and Sunday and runs slightly below the gray line on the days between.")

# --- 2. The sale ---------------------------------------------------------------
def row(name, x):
    return (f"| {name} | {spc(x['dashboard_lift'])} | {spc(x['true_change'], 1)} ({susd(x['true_incremental'])}) | "
            f"{susd(x['on_sale_days'])} | {susd(x['other_days'])} |")


v["sales_rows"] = "\n".join([row("Every weekend", W), row("Every weekend, no waiting", N),
                             row("One weekend in four", M)])
ratio = W["dashboard_incremental"] / W["true_incremental"]
check(ratio > 1.5, "the dashboard overstates the weekly sale")
v["sales_sentence"] = (
    f"The weekend sale looks like a hit, with sale days {pc(W['dashboard_lift'])} above the other days. "
    f"If you credit the sale with that gap on each of its {W['sale_days']} days, then it earned {usd(W['dashboard_incremental'])}. "
    f"However, it only added {usd(W['true_incremental'])}, {pc(W['true_change'], 1)} more revenue than no sales at all. "
    f"Sale days did earn {usd(W['on_sale_days'])} more, but the other days earned "
    f"{usd(-W['other_days'])} less.")
check(N["true_incremental"] > 1.5 * W["true_incremental"], "waiting costs the weekly sale much of its gain")
v["wait_sentence"] = (
    f"Without the waiting, the same sale would have added {usd(N['true_incremental'])}, about "
    + ("twice" if round(N['true_incremental'] / W['true_incremental']) == 2 else
       f"{N['true_incremental'] / W['true_incremental']:.0f} times") +
    " as much. Players who learn the calendar "
    "cost the sale half its gain. We can't see this on the dashboard, because it uses the other days for its comparison, "
    "and these are the days that fell.")
check(M["true_incremental"] < W["true_incremental"] and M["other_days"] > W["other_days"],
      "the rarer sale adds less but costs the other days less")
v["monthly_sentence"] = (
    f"A sale one weekend in four added {usd(M['true_incremental'])}, less in total. However, its other days lost "
    f"only {usd(-M['other_days'])}, since players rarely have a sale within a week to wait for.")
v["alt_sales"] = (
    "Grouped bars for three sale schedules. For every weekend, the dashboard's credit is about "
    f"{usd(W['dashboard_incremental'])}, the true change on sale days {susd(W['on_sale_days'])}, on other days "
    f"{susd(W['other_days'])}, and the total {susd(W['true_incremental'])}. Every weekend with no waiting: "
    f"{usd(N['dashboard_incremental'])}, {susd(N['on_sale_days'])}, {susd(N['other_days'])}, total "
    f"{susd(N['true_incremental'])}. One weekend in four: {usd(M['dashboard_incremental'])}, "
    f"{susd(M['on_sale_days'])}, {susd(M['other_days'])}, total {susd(M['true_incremental'])}.")

# --- 3. The club -----------------------------------------------------------------
v["club_join_sentence"] = (
    f"Of the {C['eligible']:,} installs who could join and were still playing in their second week, "
    f"{C['members']:,} did ({pc(C['join_rate'])}). Members had played {C['member_minutes']:.0f} minutes in their "
    f"first two weeks, against {C['other_minutes']:.0f} for the rest, and had spent ${C['member_pre_rev']:.2f} each "
    f"against ${C['other_pre_rev']:.2f}.")
check(C["true_lift"] > 0, "the club pays for itself at the main setting")
v["club_truth_sentence"] = (
    f"With the club, members spent {pc(C['true_lift'])} more over the eight weeks after joining than the same "
    f"players would have without it. We only know this because of the simulator.")


def crow(name, x):
    return f"| {name} | {spc(x)} | {spc(x - C['true_lift'])} |"


v["club_rows"] = "\n".join([crow("Members against non-members", C["naive"]),
                            crow("Members before and after joining", C["pre_post"]),
                            crow("Members against an LTV baseline", C["ltv"]),
                            f"| Truth | {spc(C['true_lift'])} | |"])
check(C["naive"] > C["true_lift"] + 0.3, "the naive comparison overstates")
v["club_naive_sentence"] = (
    f"Comparing members with non-members says the club raised spending by {pc(C['naive'])}. Most of this is "
    "because of who joined, since members were the more engaged players before the discount applied.")
check(C["pre_post"] < -0.4, "the plain before-and-after comparison understates")
v["club_prepost_sentence"] = (
    f"Comparing members with themselves has the opposite problem, {spc(C['pre_post'])}. A player's first two "
    "weeks are their most active, and spending falls as players age, discount or not. Measuring members' change "
    f"against non-members' change fixes most of that, at {spc(C['did'])}.")
check(abs(C["ltv"] - C["true_lift"]) < 0.06, "the LTV baseline lands near the truth")
v["club_ltv_sentence"] = (
    "The LTV baseline comes closest. A model trained on installs from before the club launched predicts what "
    f"each member would have spent from their first two weeks, and members beat it by {pc(C['ltv'])}, against a "
    f"true {pc(C['true_lift'])}. This is the method that I used at EA, and it works here for the same reason. The "
    "baseline is built from players who never had the choice, so it isn't biased by who joined.")
ls = C["lift_by_shift"]
sh = sorted(ls, key=float)
check(ls["0.0"] < -0.15, "with no leaning in, the club loses about the discount")
lo_be, hi_be = next((float(a), float(b)) for a, b in zip(sh, sh[1:]) if ls[a] < 0 <= ls[b])
v["club_shift_sentence"] = (
    f"The right panel of @fig-liveops-club shows why the assumption matters. If members don't lean in at all, "
    f"the club costs {pc(-ls['0.0'])} of their revenue, about the 20% discount, which is the cannibalization "
    f"concern. The club breaks even when members lean in by between {lo_be:g} and {hi_be:g} in log-odds, and at "
    f"{C['shift']:g}, it earns {pc(C['true_lift'])} more.")
v["alt_club"] = (
    "Two panels. Left, horizontal bars of the club's effect on members' revenue: members against non-members "
    f"{spc(C['naive'])}, before and after joining {spc(C['pre_post'])}, against an LTV baseline {spc(C['ltv'])}, "
    f"and the truth {spc(C['true_lift'])}. Right, a line of the true effect against how far members lean in, "
    f"from {spc(ls['0.0'])} at no leaning in, through zero between {lo_be:g} and {hi_be:g}, to {spc(ls[sh[-1]])} at "
    f"{float(sh[-1]):g}, with the main setting marked.")

# --- Conclusion ----------------------------------------------------------------
v["conc_dash"] = f"it earned {usd(W['dashboard_incremental'])}"
v["conc_true"] = f"{usd(W['true_incremental'])}"

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
