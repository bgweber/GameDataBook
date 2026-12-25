"""Figures for Chapter 27, Predicting LTV, from out/ch27/ltv.json and the
tables beside it in out/ch27/ltv/:

- ltv-curve-shapes: three shapes of LTV curve (an illustration, not Gem
  Garden's data)
- ltv-extrapolation: curves fit on 30 days, judged against the true year
- ltv-shap-importance and ltv-shap-dependence: what predicts a purchase
- ltv-deciles: predicted against true day-365 value, by decile
- ltv-campaign-roas: scale or cut, predicted against true ROAS
- ltv-bootstrap: how small a cohort can be

    python code/ch27/ltv.py
    python scripts/figures/ch27_figures.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch27"))
import models as m  # noqa: E402

ASSETS = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch27" / "ltv.json"
ART = SRC.parent / SRC.stem          # the tables ltv.py writes beside its results
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, TRUTH = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#1f1f1f"
NOTE = "Simulated Gem Garden players; assumptions in code/ch27/simdata.py"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.0, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False})


def new(w=6.6, h=3.4):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, name):
    fig.text(0.99, 0.005, NOTE, ha="right", va="bottom", fontsize=8.6,
             color=INK2, style="italic")
    fig.savefig(ASSETS / f"{name}.png")
    fig.savefig(ASSETS / f"{name}.svg")
    plt.close(fig)


def curve_shapes():
    """Three shapes of LTV curve. An illustration of how genres differ, not
    Gem Garden's data, so it carries its own note."""
    d = np.arange(0, 366)
    curves = [
        ("Front-loaded", 2.2 * (1 - np.exp(-d / 35)), BLUE),
        ("Long tail", 0.16 * d ** 0.5, ORANGE),
        ("Ad-driven", 0.45 * np.log1p(d / 8), AQUA),
    ]
    fig, ax = new()
    for name, y, c in curves:
        ax.plot(d, y, color=c, lw=2)
        ax.text(370, y[-1], name, color=INK, va="center", fontsize=8.6)
    ax.set_xlim(0, 365); ax.set_ylim(0, 3.4)
    ax.set_xticks([0, 30, 90, 180, 365])
    ax.set_xlabel("Days since install")
    ax.set_ylabel("Cumulative net revenue per install ($)")
    fig.subplots_adjust(right=0.76, bottom=0.2, top=0.96)
    fig.text(0.99, 0.01, "Illustrative data, not from a real game", ha="right",
             va="bottom", fontsize=8.6, color=INK2, style="italic")
    fig.savefig(ASSETS / "ltv-curve-shapes.png")
    fig.savefig(ASSETS / "ltv-curve-shapes.svg")
    plt.close(fig)


def extrapolation(curve, truth):
    fig, ax = new()
    obs = curve[curve.age <= 30]
    top = 0.8
    ax.axvspan(0, 30, color="#f3f3f3", lw=0)
    ax.text(34, 0.06, "Observed:\ndays 1 to 30", color=INK2, fontsize=8.6)
    x = np.arange(1, 366)
    ax.plot(truth.age, truth.rev, color=TRUTH, lw=2)
    ends = []
    for kind, c in (("power", ORANGE), ("log", BLUE), ("plateau", AQUA)):
        f = m.fit_curve(curve, kind, 30)
        y = f(x)
        ax.plot(x, y, color=c, lw=2, ls="--")
        ends.append((y[-1], f"{kind.title()} fit\n{y[-1]/f(30):.1f}x D30"))
    t365 = truth.rev.iloc[-1]
    ends.append((t365, f"True\n{t365 / truth.rev.iloc[29]:.1f}x D30"))
    # spread the labels so they don't overlap
    ends.sort()
    ys = [e[0] for e in ends]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + 0.11)
    for (_, label), yl in zip(ends, ys):
        ax.text(372, yl, label, va="center", fontsize=8.6, color=INK)
    ax.scatter(obs.age, obs.rev_per_install, s=16, color=INK, zorder=3,
               edgecolor="white", linewidth=0.8)
    ax.set_xlim(0, 365); ax.set_ylim(0, top)
    ax.set_xticks([0, 30, 90, 180, 270, 365])
    ax.set_xlabel("Days since install")
    ax.set_ylabel("Cumulative net revenue per install ($)")
    fig.subplots_adjust(right=0.78, bottom=0.2, top=0.96)
    save(fig, "ltv-extrapolation")
    return {k: round(float(m.fit_curve(curve, k, 30)(365)), 3)
            for k in ("power", "log", "plateau")}


NAMES = {
    "spend_7": "Spend, week 1", "purchases_7": "Purchases, week 1",
    "max_purchase_7": "Largest purchase, week 1",
    "first_purchase_day": "Day of first purchase", "spend_d1": "Spend, day 1",
    "spend_d4_d7": "Spend, days 4 to 7",
    "blocks_7": "4-hour blocks active", "days_active_7": "Days active, week 1",
    "sessions_7": "Sessions, week 1", "minutes_7": "Minutes played, week 1",
    "sessions_d1": "Sessions, day 1", "active_late_week": "Active on days 5 to 7",
    "attempts_7": "Level attempts, week 1", "wins_7": "Levels won, week 1",
    "win_rate_7": "Win rate, week 1", "max_level_7": "Highest level, week 1",
    "out_of_lives_7": "Times out of lives", "ran_out_of_lives": "Ran out of lives",
    "coins_d7": "Coins on day 7", "platform": "Platform",
    "country_tier": "Country tier", "campaign": "Campaign",
}


def shap_importance(sv):
    imp = sv.abs().mean().sort_values().tail(12)
    fig, ax = new(h=3.8)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, lw=1)
    ax.barh([NAMES[c] for c in imp.index], imp.values, color=BLUE, height=0.65)
    ax.set_xlabel("Mean |SHAP value| (log-odds of spending)")
    ax.tick_params(axis="y", length=0)
    fig.subplots_adjust(left=0.36, bottom=0.2, top=0.96)
    save(fig, "ltv-shap-importance")


def shap_dependence(sv, X, feat="minutes_7"):
    fig, ax = new()
    nonpay = X.spend_7 == 0
    x = X.loc[nonpay, feat] + 1
    ax.scatter(x, sv.loc[nonpay, feat], s=8, alpha=0.35, color=BLUE, lw=0)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("Minutes played in week 1, plus one (log scale)")
    ax.set_ylabel("SHAP value (log-odds of spending)")
    ax.text(0.02, 0.95, "Installs with no spend in week 1", transform=ax.transAxes,
            color=INK2, fontsize=8.6, va="top")
    fig.subplots_adjust(bottom=0.2, top=0.96)
    save(fig, "ltv-shap-dependence")


def deciles(t):
    fig, ax = new()
    lim = [0.001, 20]
    ax.plot(lim, lim, color=INK2, lw=1)
    for col, c, name in (("pred365_btyd", AQUA, "BG/NBD"),
                         ("pred365_single", BLUE, "Single stage"),
                         ("pred365_two", ORANGE, "Two stage")):
        q = pd.qcut(t[col].rank(method="first"), 10, labels=False)
        g = t.groupby(q).agg(p=(col, "mean"), y=("true_ltv_d365", "mean"))
        ax.plot(g.p, g.y, color=c, lw=2, marker="o", ms=6,
                markeredgecolor="white", label=name)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(*lim); ax.set_ylim(*lim)
    ax.set_xlabel("Mean predicted D365 ($, log scale)")
    ax.set_ylabel("Mean true D365 ($, log scale)")
    ax.legend(frameon=False, fontsize=8.6, loc="upper left")
    ax.grid(axis="x", color=GRID, lw=1)
    fig.subplots_adjust(bottom=0.2, top=0.96)
    box = ax.get_position()
    angle = np.degrees(np.arctan2(box.height * fig.get_figheight(), box.width * fig.get_figwidth()))
    ax.text(1.0, 0.45, "Perfect", color=INK2, fontsize=8.6, rotation=angle, rotation_mode="anchor")
    save(fig, "ltv-deciles")


def campaigns(camp):
    fig, ax = new(h=3.8)
    ax.axvline(1, color=INK2, lw=1); ax.axhline(1, color=INK2, lw=1)
    agree = (camp.roas_true >= 1) == (camp.roas_two >= 1)
    ax.scatter(camp.roas_two[agree], camp.roas_true[agree], s=60, color=BLUE,
               edgecolor="white", linewidth=1.5, zorder=3, label="Same call")
    ax.scatter(camp.roas_two[~agree], camp.roas_true[~agree], s=60,
               color=ORANGE, edgecolor="white", linewidth=1.5, zorder=3,
               label="Wrong call")
    for k, (name, r) in enumerate(camp[~agree].sort_values("roas_two").iterrows()):
        ax.annotate(name.replace("_", " "), (r.roas_two, r.roas_true),
                    xytext=(0, 12 if k % 2 == 0 else -18),
                    textcoords="offset points", fontsize=8.6, ha="center")
    ax.set_xlim(0.4, 1.6); ax.set_ylim(0.4, 1.6)
    ax.text(1.57, 0.43, "Predicted: scale", ha="right", color=INK2, fontsize=8.6)
    ax.text(0.43, 0.43, "Predicted: cut", color=INK2, fontsize=8.6)
    ax.set_xlabel("Predicted D365 ROAS (two-stage model)")
    ax.set_ylabel("True D365 ROAS")
    ax.legend(frameon=False, fontsize=8.6, loc="upper left")
    ax.grid(axis="x", color=GRID, lw=1)
    fig.subplots_adjust(bottom=0.2, top=0.96)
    save(fig, "ltv-campaign-roas")


def bootstrap(curves):
    fig, ax = new()
    sizes = [int(k) for k in curves["pred365_two"]]
    for col, c, name in (("pred365_single", BLUE, "Single stage"),
                         ("pred365_two", ORANGE, "Two stage")):
        med = [curves[col][str(k)] for k in sizes]
        ax.plot(sizes, np.array(med) * 100, color=c, lw=2, marker="o", ms=6,
                markeredgecolor="white", label=name)
    ax.set_xscale("log")
    ax.set_xticks(sizes); ax.set_xticklabels([f"{s:,}" for s in sizes])
    ax.set_xlabel("Installs in the cohort")
    ax.set_ylabel("Median error of cohort LTV (%)")
    ax.set_ylim(0, None)
    ax.legend(frameon=False, fontsize=8.6)
    fig.subplots_adjust(bottom=0.2, top=0.96)
    save(fig, "ltv-bootstrap")


if __name__ == "__main__":
    res = json.loads(SRC.read_text())
    scored = pd.read_parquet(ART / "scored.parquet")
    curve = pd.read_parquet(ART / "curve.parquet")
    camp = pd.read_parquet(ART / "campaigns.parquet")
    camp["roas_true"] = camp.true / camp.cpi
    camp["roas_two"] = camp.two / camp.cpi
    sv = pd.read_parquet(ART / "shap_clf.parquet")
    X = pd.read_parquet(ART / "shap_sample.parquet").reset_index(drop=True)
    curve_shapes()
    extrapolation(curve, pd.read_parquet(ART / "true_curve.parquet"))
    shap_importance(sv)
    shap_dependence(sv, X)
    deciles(scored)
    campaigns(camp)
    bootstrap(res["bootstrap_curves"])
