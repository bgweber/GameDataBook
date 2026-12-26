"""Fill Chapter 30's template from out/ch30/redalerts.json.

    python scripts/chapter_text/fill30.py out/ch30/redalerts.json scripts/chapter_text/ch30_body.md [try_minutes] [try_installs]

The reference run: python code/ch30/redalerts.py (150,000 installs), then
python scripts/figures/ch30_figures.py.
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "one"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "30,000"


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def usd(x):
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def check(cond, what):
    if not cond:
        raise SystemExit(f"fill30: claim no longer holds: {what}")


A, C, Dt, L = R["assumptions"], R["cost"], R["detectors"], R["ltv"]
v = {"try_minutes": try_min, "try_installs": try_installs, "installs": f"{R['installs']:,}",
     "outage_day": str(A["outage_day"]), "quarantine_day": str(A["quarantine_day"]),
     "score_from": "28"}

# --- The incidents and their cost ------------------------------------------------
dau = [sum(x) for x in zip(*R["dau"])]
dq = [sum(x) for x in zip(*R["dau_quiet"])]
crash_last = A["crash_days"][1] - 1
crash_dau = dau[crash_last] / dq[crash_last] - 1
check(C["crash_reached_4"] < C["crash_reached_4_quiet"] - 0.2, "the crash stops new players")
check(abs(crash_dau) < 0.05, "the crash barely moves DAU")
check(abs(C["outage_dau_change"]) < 0.05, "the outage barely moves the day's DAU")
check(C["misconfig_coins"] > 5 * C["misconfig_coins_quiet"], "the sale gives away far too many coins")
check(C["track_android_drop"] > 0.25, "the lake loses much of Android's revenue")
h0, h1 = A["outage_hours"]
v["incident_rows"] = "\n".join([
    f"| Crash | Android build 1.4.0, installed on days {A['crash_days'][0]} to {A['crash_days'][1] - 1}, crashes on "
    f"starting level 3 {pc(A['crash_p'])} of the time | {C['crash_installs']:,} installs hit; "
    f"{pc(C['crash_reached_4'])} reached level 4 on day one, against {pc(C['crash_reached_4_quiet'])}; first-week "
    f"revenue {usd(C['crash_rev7'])}, against {usd(C['crash_rev7_quiet'])} |",
    f"| Outage | The iOS app won't load on day {A['outage_day']}, {h0}:00 to {h1}:00 UTC | "
    f"{C['outage_lost_sessions']:,} sessions lost; that day's DAU fell {pc(-C['outage_dau_change'])} |",
    f"| Misconfigured sale | The double-coins weekend on days {A['misconfig_days'][0]} and {A['misconfig_days'][1]} "
    f"grants {A['misconfig_coins']:g} times the coins, not {A['sale']['coins']:g} | {C['misconfig_coins'] / 1e6:.1f} "
    f"million coins granted, against {C['misconfig_coins_quiet'] / 1e6:.1f} million; {usd(-C['misconfig_two_weeks'])} "
    f"less revenue over two weeks ({pc(-C['misconfig_change'], 1)}) |",
    f"| Tracking bug | Android build 1.5.0 drops the player ID from purchase events, days {A['track_days'][0]} "
    f"to {A['track_days'][1] - 1} | Nothing for players; the lake misses {pc(C['track_android_drop'])} of Android's "
    f"revenue and {pc(C['track_total_drop'])} of the total |"])
v["crash_sentence"] = (
    f"The crash stopped most of the new Android players it hit, but on its worst day, DAU was within "
    f"{pc(abs(crash_dau), 1)} of the quiet quarter's, since new installs are a small share of who plays on any day. "
    f"The outage took iOS players away for four hours and moved the day's DAU by {pc(abs(C['outage_dau_change']))}.")

# --- The detectors -----------------------------------------------------------------
NAMES = {"daily_totals": "Daily alarms on totals", "hourly_total": "Hourly bands on totals",
         "hourly_platform": "Hourly bands by platform", "calendar_and_checks": "Calendar bands, drilldowns, and checks"}
INC = ["crash", "outage", "misconfigured sale", "tracking bug"]


def hrs(x):
    if not x["caught"]:
        return "Missed"
    n = int(round(x["hours"])) + 1     # the page comes when its last hour is over
    return "1 hour" if n == 1 else f"{n} hours"


v["detector_rows"] = "\n".join(
    f"| {NAMES[k]} | " + " | ".join(hrs(Dt[k]["incidents"][i]) for i in INC) + f" | {Dt[k]['false_alarms']} |"
    for k in NAMES)
d = Dt["daily_totals"]
di = d["incidents"]
late = [i for i in ("crash", "outage", "misconfigured sale") if di[i]["caught"]]
check(all(di[i]["by"] == ["revenue"] for i in late), "the daily alarm's other catches are revenue pages")
check(d["false_alarms"] >= 6 and d["false_alarms_calendar"] >= 0.7 * d["false_alarms"],
      "the daily alarm's false alarms come from the calendar")
check(di["tracking bug"]["caught"] and di["tracking bug"]["hours"] <= 24, "the daily alarm sees the tracking bug's first day")
check(not di["outage"]["caught"], "the daily alarm misses the outage")
v["daily_sentence"] = (
    f"Over the quarter, it paged {d['false_alarms']} times when nothing was wrong, and {d['false_alarms_calendar']} "
    "of those came in the week before a sale or just after one. It never saw the outage. It paged at the end of "
    "the tracking bug's first day, because the lake's revenue fell, but this page doesn't tell you "
    "why. Its other pages inside an incident's window came from the revenue dips the "
    "calendar produces every month, so they caught those incidents by luck.")
v["daily_false"] = str(d["false_alarms"])
for k in ("hourly_total", "hourly_platform", "calendar_and_checks"):
    check(Dt[k]["incidents"]["outage"]["caught"] and Dt[k]["incidents"]["outage"]["hours"] <= 1,
          f"{k} catches the outage within an hour")
v["outage_sentence"] = (
    "Every hourly detector paged on the outage within two hours, on iOS sessions and level attempts "
    f"(@fig-redalerts-outage). The daily alarm missed it, since four hours without iOS players moved the day's "
    f"DAU by only {pc(abs(C['outage_dau_change']))}.")
for k in ("hourly_total", "hourly_platform"):
    for i in ("crash", "misconfigured sale", "tracking bug"):
        check(not Dt[k]["incidents"][i]["caught"], f"{k} misses the {i}")
check(Dt["hourly_total"]["false_alarms"] <= 2 and Dt["hourly_platform"]["false_alarms"] <= 2, "the bands are quiet")
v["bands_sentence"] = (
    "This is the only incident that the hourly bands caught, on totals or by platform. "
    + ("They raised no false alarms, unlike the daily alarm. "
       if Dt['hourly_total']['false_alarms'] + Dt['hourly_platform']['false_alarms'] == 0 else
       f"They paged {Dt['hourly_total']['false_alarms'] + Dt['hourly_platform']['false_alarms']} times between "
       "them when nothing was wrong, far fewer than the daily alarm. ")
    + "However, the crash touched only new Android installs, the sale left "
    "sessions and attempts alone, and hourly revenue on one platform is too noisy for a band to see the tracking "
    "bug's drop.")
b = Dt["calendar_and_checks"]
bi = b["incidents"]
check(all(bi[i]["caught"] for i in INC), "the best detector catches all four")
check(b["false_alarms"] <= 2, "the best detector rarely cries wolf")
check("funnel android" in bi["crash"]["by"] and "coins per dollar" in bi["misconfigured sale"]["by"]
      and "receipts android" in bi["tracking bug"]["by"], "each check catches its incident")
v["best_sentence"] = (
    f"The last detector caught all four. The Android funnel caught the crash in {bi['crash']['hours'] + 1:.0f} hours, "
    "since a day's installs need a day to play before we can use the funnel. The bands caught the outage, the "
    f"coins check caught the sale within its first hour, and the receipts check caught the tracking bug in "
    f"{bi['tracking bug']['hours'] + 1:.0f} hours. It paged "
    f"{'once' if b['false_alarms'] == 1 else str(b['false_alarms']) + ' times'} when nothing was wrong"
    + (", on a dip in the iOS funnel." if b["false_alarms"] == 1 else "."))
v["misconfig_sentence"] = (
    f"Gem Garden's sale granted {C['misconfig_coins'] / 1e6:.1f} million coins instead of "
    f"{C['misconfig_coins_quiet'] / 1e6:.1f} million. The revenue it cost over the next two weeks, "
    f"{usd(-C['misconfig_two_weeks'])} or {pc(-C['misconfig_change'], 1)}, was too small and too spread out for "
    "any band to notice, though the coins stay in players' wallets long after.")
v["tracking_sentence"] = (
    f"During the bug's week, the lake counted {pc(C['track_android_drop'])} less Android revenue than the store's "
    f"receipts, and {pc(C['track_total_drop'])} less in total (@fig-redalerts-tracking). The receipts check paged "
    f"at the end of the first day, {bi['tracking bug']['hours'] + 1:.0f} hours in, and it also showed which kind of incident "
    "this was. The daily alarm paged at the same time, but it read the drop as players spending less.")
check(abs(bi["tracking bug"]["hours"] - di["tracking bug"]["hours"]) < 1, "both page at the end of the first day")
v["alt_outage"] = (
    f"Line chart of iOS sessions by hour from day {A['outage_day'] - 2} to day {A['outage_day'] + 1}, with a "
    "daily cycle. The live line follows the dashed forecast and the gray quiet-quarter line, except for four "
    f"shaded hours on day {A['outage_day']} where it falls to zero, followed by a spike above the forecast as "
    "players come back.")
v["alt_tracking"] = (
    f"Line chart of Android revenue by day from day {A['track_days'][0] - 14} to day {A['track_days'][1] + 13}. "
    "The lake line and the receipts line are the same except in the shaded week, where the lake line falls "
    f"about {pc(C['track_android_drop'])} below the receipts and then rejoins them.")

# --- The change timeline ---------------------------------------------------------------
import datetime as dt
start = dt.date.fromisoformat(R["start"])
v["timeline_rows"] = "\n".join(
    f"| Day {c['day']}, {(start + dt.timedelta(days=c['day'])).strftime('%B')} "
    f"{(start + dt.timedelta(days=c['day'])).day}, {c['hour']:02d}:00 | {c['kind'].capitalize()} | "
    f"{'All' if c['platform'] is None else ('iOS' if c['platform'] == 'ios' else 'Android')} | {c['change']} |"
    for c in R["timeline"])
J = R["timeline_joins"]
check(len(J["crash"]) == 1 and "1.4.0" in J["crash"][0], "the crash's page joins to build 1.4.0")
check(len(J["misconfigured sale"]) == 1 and "Sale config" in J["misconfigured sale"][0], "the sale's page joins to its config")
check(len(J["tracking bug"]) == 1 and "1.5.0" in J["tracking bug"][0], "the tracking bug's page joins to build 1.5.0")
check(J["outage"] == [], "the outage joins to nothing")
check(not any("Matchmaking" in x for xs in J.values() for x in xs), "the decoy deploy joins to nothing")
v["join_sentence"] = (
    "You can join a page to the timeline with one query, which lists the changes that finished rolling out in the two days "
    "before the page, on the page's platform or on all of them. The crash's page waits a day for the funnel, so "
    "its query looks back three. For three of Gem Garden's four incidents, the query returns exactly one row: "
    "build 1.4.0 for the crash, the sale config for the sale, and build 1.5.0 for the tracking bug. The "
    "matchmaking deploy never comes up, because no page followed it. For the outage, the query returns nothing, "
    "which is also useful. When nothing in the game changed, the cause is usually in the servers or the "
    "network, and you can send the page to the people who run them.")

# --- The model ------------------------------------------------------------------------
check(L["min_ratio"] < 0.8, "the model falls well below during the bug")
check(L["ratio_at_fix"] < 0.9, "the model is still low on the day of the fix")
check(L["days_low_after_fix"] >= 7 and L["days_low_after_fix_quarantined"] <= 3, "quarantine shortens the tail")
v["ltv_low"] = pc(1 - L["min_ratio"])
v["overbid"] = pc(L["overbid_to_hold"])
v["ltv_sentence"] = (
    f"While the bug ran, the model's predictions fell as much as {pc(1 - L['min_ratio'])} below what the same "
    "model predicted on correct data, partly because new installs' first two days were missing purchases too "
    f"(@fig-redalerts-ltv). On the day the bug was fixed, the model was still {pc(1 - L['ratio_at_fix'])} low, "
    "because it had learned from the broken week. If we don't do anything, it stays low until day "
    f"{L['last_low_day']}, about {pc(-L['after_fix_mean'])} low on average, when the broken cohorts age out of "
    f"its training window. If we quarantine the broken days from day {A['quarantine_day']}, it's back to normal from "
    f"day {L['last_low_day_quarantined'] + 1}.")
v["alt_ltv"] = (
    "Line chart of the model's prediction against the same model on correct data, from day 28 to day 90. Both "
    f"lines sit at zero until the shaded week, where they fall to about {pc(L['min_ratio'] - 1)}. After the week, "
    f"the quarantined line returns to zero within a couple of days, while the other stays a few percent low until "
    f"about day {L['last_low_day']}.")

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
