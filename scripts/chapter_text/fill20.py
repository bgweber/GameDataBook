"""Fill Chapter 20's template from out/ch20/tuning.json.

    python scripts/chapter_text/fill20.py out/ch20/tuning.json scripts/chapter_text/ch20_body.md [try_minutes]
"""
import json
import re
import sys

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "3"


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def pts(x, n=1):
    """A change in a share, in percentage points, with its sign."""
    v = 100 * x
    return f"{v:+.{n}f}" if round(abs(v), n) > 0 else f"{0:.{n}f}"


def days(x):
    return f"{x:+.2f}" if abs(x) >= 0.005 else "0.00"


def usd(x, n=2):
    return f"-${-x:.{n}f}" if x < 0 else f"${x:.{n}f}"


def dusd(x):
    return f"-${-x:.3f}" if x < -0.0005 else (f"+${x:.3f}" if x > 0.0005 else "$0.000")


WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
         10: "ten"}

L, O, E, T, D = R["live"], R["observed"], R["experiment"], R["tuning"], R["dda"]
arm = {g["offset"]: g for g in E}
bins = O["bins"]
peak = max(bins, key=lambda b: b["week5"])
best_week5 = max(E, key=lambda g: g["week5"])
best_days = max(E, key=lambda g: g["active_days_30"])
extra = {int(k): v for k, v in T["extra"].items()}
changed = [l for l, d in extra.items() if d != 0]
pr, rl, rb = T["predicted_change"], T["real_change"], T["predicted_change_real_boredom"]
mean = lambda d: sum(d.values()) / len(d)
within_peak = {}
for name, d in O["within_skill"].items():
    have = {k: v for k, v in d.items() if v is not None}
    within_peak[name] = None
    if have:
        k = max(have, key=have.get)
        within_peak[name] = "under 50%" if k == "0%" else f"the {k[:-1]}s"


def arm_label(d):
    return "the designed limits" if d == 0 else f"{abs(d)} {'more' if d > 0 else 'fewer'} moves"


v = {
    "installs": f"{R['installs']:,}",
    "live_week5": pc(L["week5"], 1), "live_days": f"{L['active_days_30']:.2f}",
    "live_rev": usd(L["revenue_30"]), "live_win": pc(L["week1_win_rate"]),
    "live_frust": pc(L["quit_frustration"]), "live_bored": pc(L["quit_boredom"]),
    "obs_players": f"{O['players']:,}", "obs_corr": f"{O['skill_win_corr']:.2f}",
    "obs_peak_bin": peak["bin"], "obs_peak": pc(peak["week5"]), "obs_peak_skill": f"{peak['mean_skill']:.2f}",
    "obs_low": pc(bins[0]["week5"]), "obs_low_skill": f"{bins[0]['mean_skill']:.2f}",
    "obs_high": pc(bins[-1]["week5"]), "obs_high_skill": f"{bins[-1]['mean_skill']:.2f}",
    "within_low_peak": within_peak.get("low skill") or "none",
    "within_mid_peak": within_peak.get("middle") or "none",
    "within_high_peak": within_peak.get("high skill") or "none",
    "arm_n": f"{E[0]['players']:,}",
    "best_week5_arm": arm_label(best_week5["offset"]), "best_days_arm": arm_label(best_days["offset"]),
    "rev_up": f"{arm[-6]['revenue_30'] / arm[0]['revenue_30']:.1f}",
    "rev_down": pc(1 - arm[6]["revenue_30"] / arm[0]["revenue_30"]),
    "chg_n": str(len(changed)), "chg_words": WORDS.get(len(changed), str(len(changed))),
    "extra_max": str(max(extra.values())), "extra_min": str(min(extra.values())),
    "before_mean": pc(mean(T["before_real"])), "after_cal_mean": pc(mean(T["after_calibrated"])),
    "after_real_mean": pc(mean(T["after_real"])),
    "below_after": str(sum(x < R["target"] - 0.05 for x in T["after_real"].values())),
    "dda_attempts": pc(D["attempts_helped"], 1), "dda_players": pc(D["players_helped"]),
    "dda_win": pc(D["win_helped"]),
    "dda_days": days(D["change"]["active_days_30"]), "dda_days_se": f"{D['change']['active_days_30_se']:.2f}",
    "dda_week5": pts(D["change"]["week5"]), "dda_rev": dusd(D["change"]["revenue_30"]),
    "dda_rev_se": f"{D['change']['revenue_30_se']:.3f}",
    "dda_rev_pct": pc(-D["change"]["revenue_30"] / L["revenue_30"]),
    "dda_frust": pts(D["change"]["quit_frustration"]), "dda_bored": pts(D["change"]["quit_boredom"]),
    "try_minutes": try_min,
    "pr_bored_abs": f"{abs(100 * pr['quit_boredom']):.1f}", "rl_bored_abs": f"{abs(100 * rl['quit_boredom']):.1f}",
    "best_week5": pc(best_week5["week5"], 1),
    "best_gain": f"{100 * (best_week5['week5'] - arm[0]['week5']):.1f}",
    "overshoot": pc((pr["active_days_30"] - rl["active_days_30"]) / rl["active_days_30"]),
}
pos = [d for d in extra.values() if d > 0]
neg = [l for l, d in extra.items() if d < 0]
sent = (f"The tool changed {'all ten' if len(changed) == 10 else WORDS[len(changed)] + ' of the ten'} levels. "
        f"It added between {min(pos)} and {max(pos)} moves to {WORDS[len(pos)]} of them")
if len(neg) == 1:
    sent += (f" and took {'a move' if extra[neg[0]] == -1 else str(-extra[neg[0]]) + ' moves'} away from "
             f"level {neg[0]}, which was already above the target")
elif neg:
    sent += f" and took moves away from {WORDS[len(neg)]}"
v["chg_sentence"] = sent + "."
TB = R["tables"]
for d, k in ((-6, "m6"), (0, "z"), (6, "p6")):
    v[f"tab_{k}"] = pc(TB[str(d)]["mean"])
    v[f"tab2_{k}"] = pc(TB[str(d)]["skill_0.2"])
for d in R["offsets"]:
    g = arm[d]
    k = {-6: "m6", -3: "m3", 0: "z", 3: "p3", 6: "p6"}[d]
    v.update({f"{k}_win": pc(g["week1_win_rate"]), f"{k}_week5": pc(g["week5"], 1),
              f"{k}_week5_se": f"{100 * g['week5_se']:.1f}",
              f"{k}_days": f"{g['active_days_30']:.2f}", f"{k}_rev": usd(g["revenue_30"]),
              f"{k}_frust": pc(g["quit_frustration"]), f"{k}_bored": pc(g["quit_boredom"]),
              f"{k}_cleared": f"{g['levels_cleared_30']:.1f}"})
for name, c in (("pr", pr), ("rl", rl), ("rb", rb)):
    v.update({f"{name}_days": days(c["active_days_30"]), f"{name}_days_se": f"{c['active_days_30_se']:.2f}",
              f"{name}_week5": pts(c["week5"]), f"{name}_rev": dusd(c["revenue_30"]),
              f"{name}_rev_se": f"{c['revenue_30_se']:.3f}",
              f"{name}_frust": pts(c["quit_frustration"]), f"{name}_bored": pts(c["quit_boredom"]),
              f"{name}_cleared": f"{c['levels_cleared_30']:+.1f}", f"{name}_win": pts(c["week1_win_rate"])})
for l in range(1, 11):
    v[f"x{l}"] = f"{extra[l]:+d}" if extra[l] else "0"
    v[f"b{l}"] = pc(T["before_real"][str(l)])
    v[f"a{l}"] = pc(T["after_real"][str(l)])
    v[f"m{l}"] = str(T["moves"][str(l)])
    v[f"t{l}"] = str(T["moves"][str(l)] + extra[l])
    v[f"p{l}"] = pc(T["after_calibrated"][str(l)])

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out
sys.stdout.write(out)
