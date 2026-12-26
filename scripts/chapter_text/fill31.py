"""Fill Chapter 31's template from out/ch31/trace.json.

    python scripts/chapter_text/fill31.py out/ch31/trace.json scripts/chapter_text/ch31_body.md [try_minutes]

The reference trace: a 5,000-install lake with the daily reward from day
20 (python -m sim.gemsim --installs 5000 --out lake_ch31
--daily-reward-day 20), Chapter 8's pipeline, then
python code/ch31/trace.py lake_ch31.
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "two"


def check(cond, what):
    if not cond:
        raise SystemExit(f"fill31: claim no longer holds: {what}")


E = {e["event"]: e for e in R["events"]}
L, D = E["level_end"], E["daily_reward_claimed"]
check(L["stops_after"] is None and L["reaches_metrics"], "level_end runs end to end")
check(D["stops_after"] == "in silver" and not D["gold"], "daily_reward_claimed stops at silver")
check(L["bronze_rows"] == L["silver_rows"] and D["bronze_rows"] == D["silver_rows"], "silver keeps every row")
check(len(L["metrics"]) == R["metrics_total"], "level_end reaches every metric")
check(len(L["gold"]) == 4, "four gold tables")


def files(e):
    fs = sorted({h.split(":")[0] for h in e["emitters"]})
    return ", ".join(f"`{f}`" for f in fs)


def gold(e):
    return ", ".join(f"`{g.split('.')[1]}`" for g in e["gold"]) or "None"


rows = [
    ("Contract", *(f"`{e['contract']['path'].split('/')[-1]}`, version {e['contract']['version']}" for e in (L, D))),
    ("Logged in", files(L), files(D)),
    ("Rows in bronze", f"{L['bronze_rows']:,}", f"{D['bronze_rows']:,}"),
    ("Rows in silver", f"{L['silver_rows']:,}", f"{D['silver_rows']:,}"),
    ("Gold tables downstream", gold(L), gold(D)),
    ("Metrics that read it", f"All {R['metrics_total']}, through `player_days`", "None"),
]
v = {"installs": f"{R['installs']:,}", "reward_day": str(D["first_day"]), "try_minutes": try_min,
     "trace_rows": "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows)}
v["trace_sentence"] = (
    f"Level ends make it through every step. The simulator and the game server's collector both log them, and "
    f"all {L['bronze_rows']:,} reach silver. Four gold tables are built from them, including "
    f"`player_days`, which all {R['metrics_total']} of the metrics in @sec-core-metrics-and-the-dashboard read. The daily reward stops "
    f"partway. Its contract exists, the simulator logs it, and all {D['bronze_rows']:,} claims reach "
    "silver, but no gold table reads them. This means that no metric, dashboard, or alert can see how many players "
    "claim the reward. The features in @sec-player-features-at-portfolio-scale read the event straight from bronze, "
    "outside of the pipeline, so the churn model can see the reward but no report can.")
check(any(e for e in R["events"]), "trace has events")
out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
