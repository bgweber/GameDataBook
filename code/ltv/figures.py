"""Figures for chapter 27, drawn from the outputs of run_all.py.

    cd code/ltv && python run_all.py && python figures.py
"""
from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import models as m

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT, ASSETS = ROOT / "out" / "ltv", ROOT / "assets"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, TRUTH = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#1f1f1f"
NOTE = "Stand-in data; to be replaced with simulator output"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False})


def new(title, w=6.6, h=4.2):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_title(title, loc="left", color=INK, fontsize=13, pad=10)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, name):
    fig.text(0.99, 0.01, NOTE, ha="right", va="bottom", fontsize=8.5,
             color=INK2, style="italic")
    fig.savefig(ASSETS / f"{name}.png")
    fig.savefig(ASSETS / f"{name}.svg")
    plt.close(fig)


def extrapolation(curve, truth):
    fig, ax = new("Fit on 30 days, judged against a year")
    obs = curve[curve.age <= 30]
    ax.axvspan(0, 30, color="#f3f3f3", lw=0)
    ax.text(4, 2.0, "Observed: days 1 to 30", color=INK2, fontsize=9)
    x = np.arange(1, 366)
    ax.plot(truth.age, truth.rev, color=TRUTH, lw=2, label="True")
    for kind, c in (("power", ORANGE), ("log", BLUE)):
        f = m.fit_curve(curve, kind, 30)
        y = f(x)
        ax.plot(x, y, color=c, lw=2, ls="--")
        dy = 0.1 if kind == "power" else 0
        ax.text(372, y[-1] + dy, f"{kind.title()} fit\n{y[-1]/f(30):.1f}x D30",
                va="center", fontsize=10.5, color=INK)
    t365 = truth.rev.iloc[-1]
    ax.text(372, t365 - 0.12, f"True\n{t365 / truth.rev.iloc[29]:.1f}x D30",
            va="center", fontsize=10.5, color=INK)
    ax.scatter(obs.age, obs.rev_per_install, s=16, color=INK, zorder=3,
               edgecolor="white", linewidth=0.8)
    ax.set_xlim(0, 365); ax.set_ylim(0, 2.2)
    ax.set_xticks([0, 30, 90, 180, 270, 365])
    ax.set_xlabel("Days since install")
    ax.set_ylabel("Cumulative net revenue per install ($)")
    fig.subplots_adjust(right=0.76, bottom=0.16)
    save(fig, "ltv-extrapolation")


NAMES = {
    "spend_7": "Spend, week 1", "purchases_7": "Purchases, week 1",
    "max_purchase_7": "Largest purchase, week 1",
    "first_purchase_day": "Day of first purchase", "spend_d1": "Spend, day 1",
    "spend_d4_d7": "Spend, days 4 to 7", "opened_store": "Opened the store",
    "blocks_7": "4-hour blocks active", "days_active_7": "Days active, week 1",
    "sessions_7": "Sessions, week 1", "moves_7": "Moves, week 1",
    "sessions_d1": "Sessions, day 1", "active_late_week": "Active on days 5 to 7",
    "tutorial_done": "Finished tutorial", "added_friend": "Added a friend",
    "joined_team": "Joined a team", "platform": "Platform",
    "country_tier": "Country tier", "network": "Ad network",
}


def shap_importance(sv):
    imp = sv.abs().mean().sort_values().tail(12)
    fig, ax = new("What predicts a purchase by day 30", h=4.6)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, lw=1)
    ax.barh([NAMES[c] for c in imp.index], imp.values, color=BLUE, height=0.65)
    ax.set_xlabel("Mean |SHAP value| (log-odds of spending)")
    ax.tick_params(axis="y", length=0)
    fig.subplots_adjust(left=0.36, bottom=0.17)
    save(fig, "ltv-shap-importance")


def shap_dependence(sv, X, feat="moves_7"):
    fig, ax = new("More play in week 1, more likely to spend")
    nonpay = X.spend_7 == 0
    x = X.loc[nonpay, feat] + 1
    ax.scatter(x, sv.loc[nonpay, feat], s=8, alpha=0.35, color=BLUE, lw=0)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("Match-3 moves in week 1 (log scale)")
    ax.set_ylabel("SHAP value (log-odds of spending)")
    ax.text(0.02, 0.95, "Installs with no spend in week 1", transform=ax.transAxes,
            color=INK2, fontsize=9, va="top")
    fig.subplots_adjust(bottom=0.17)
    save(fig, "ltv-shap-dependence")


def deciles(t):
    fig, ax = new("Predicted against true D365, by decile of prediction")
    lim = [0.01, 40]
    ax.plot(lim, lim, color=INK2, lw=1)
    ax.text(25, 18, "Perfect", color=INK2, fontsize=9, rotation=38)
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
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="x", color=GRID, lw=1)
    fig.subplots_adjust(bottom=0.17)
    save(fig, "ltv-deciles")


def campaigns(camp):
    fig, ax = new("Scale or cut: predicted against true ROAS by campaign", h=4.6)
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
                    textcoords="offset points", fontsize=9, ha="center")
    ax.set_xlim(0.5, 1.75); ax.set_ylim(0.5, 1.75)
    ax.text(1.72, 0.53, "Predicted: scale", ha="right", color=INK2, fontsize=9)
    ax.text(0.52, 0.53, "Predicted: cut", color=INK2, fontsize=9)
    ax.set_xlabel("Predicted D365 ROAS (two-stage model)")
    ax.set_ylabel("True D365 ROAS")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="x", color=GRID, lw=1)
    fig.subplots_adjust(bottom=0.17)
    save(fig, "ltv-campaign-roas")


def bootstrap(t, sizes=(100, 300, 1000, 3000, 10000), reps=400):
    rng = np.random.default_rng(27)
    fig, ax = new("How small can a cohort be?")
    for col, c, name in (("pred365_single", BLUE, "Single stage"),
                         ("pred365_two", ORANGE, "Two stage")):
        med = []
        for k in sizes:
            errs = []
            for _ in range(reps):
                i = rng.choice(len(t), k, replace=False)
                s = t.iloc[i]
                with np.errstate(divide="ignore"):
                    errs.append(abs(s[col].mean() / s.realized_d365.mean() - 1))
            med.append(np.median(errs))
        ax.plot(sizes, np.array(med) * 100, color=c, lw=2, marker="o", ms=6,
                markeredgecolor="white", label=name)
    ax.set_xscale("log")
    ax.set_xticks(sizes); ax.set_xticklabels([f"{s:,}" for s in sizes])
    ax.set_xlabel("Installs in the cohort")
    ax.set_ylabel("Median error of cohort LTV (%)")
    ax.set_ylim(0, None)
    ax.legend(frameon=False)
    fig.subplots_adjust(bottom=0.17)
    save(fig, "ltv-bootstrap")
    return dict(zip(sizes, med))


def true_curve():
    from standin import generate, _retention, _mean_amount, NET_SHARE
    i = generate()["installs"]
    sp = i[i.spender]
    r = _retention(sp.ret_a.values, sp.ret_b.values, np.arange(365))
    v = sp.buy_rate.values * _mean_amount(np.log(sp.spend_scale.values))
    daily = (r * v[:, None]).sum(0) * NET_SHARE / len(i)
    return pd.DataFrame({"age": np.arange(1, 366), "rev": daily.cumsum()})


if __name__ == "__main__":
    scored = pd.read_parquet(OUT / "scored.parquet")
    curve = pd.read_parquet(OUT / "curve.parquet")
    camp = pd.read_parquet(OUT / "campaigns.parquet")
    camp["roas_true"] = camp.true / camp.cpi
    camp["roas_two"] = camp.two / camp.cpi
    sv = pd.read_parquet(OUT / "shap_clf.parquet")
    X = pd.read_parquet(OUT / "shap_sample.parquet").reset_index(drop=True)
    extrapolation(curve, true_curve())
    shap_importance(sv)
    shap_dependence(sv, X)
    deciles(scored)
    campaigns(camp)
    b = bootstrap(scored)
    res = json.loads((OUT / "results.json").read_text())
    res["bootstrap_median_err"] = {str(k): round(float(v), 3) for k, v in b.items()}
    res["wrong_calls"] = list(camp.index[(camp.roas_true >= 1) != (camp.roas_two >= 1)])
    (OUT / "results.json").write_text(json.dumps(res, indent=2))
    print(res["bootstrap_median_err"], res["wrong_calls"])
