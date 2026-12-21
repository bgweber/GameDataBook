"""Figures for Chapter 19, Calibrating the Simulator.

Writes three figures to assets/, as PNG, from out/ch19/calibrate.json:

- calibration-fit: the real population's daily retention against the
  default and calibrated simulators', and each telemetry statistic's gap
  from the real value before and after the fit
- calibration-recovery: each fitted setting with two standard errors,
  against its default and its hidden real value
- calibration-pspend: calibration curves for a first-day payer model
  trained on the calibrated simulator, on the real players and on a later
  population with a mismatched creative (its installs in 5 buckets, since
  few of them pay)

    python code/ch19/calibrate.py
    python scripts/figures/ch19_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
R = json.loads((ROOT / "out" / "ch19" / "calibrate.json").read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
LABELS = {"d1": "D1 retention", "d7": "D7 retention", "d30": "D30 retention", "active_days": "Active days",
          "one_session": "One session only", "attempts_per_day": "Attempts a day",
          "win_1_10": "Win rate, levels 1-10", "win_11_20": "Win rate, levels 11-20",
          "win_21_30": "Win rate, levels 21-30", "cleared": "Levels cleared", "payer": "Share who pay",
          "rev": "Revenue per install"}
PNAMES = {"skill_mean": "Skill, mean", "patience_median": "Patience, median losses",
          "boredom_median": "Boredom tolerance, median wins", "play_days_shift": "Chance of playing a day, shift",
          "spend_shift": "Willingness to pay, shift", "first_quit_shift": "Leaving after one session, shift"}


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.0,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    plt.close(fig)


def fit():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.8, 3.4), gridspec_kw={"width_ratios": [1, 1.25]})
    fig.subplots_adjust(left=0.09, right=0.98, top=0.9, bottom=0.15, wspace=0.75)
    rc = R["retention_curves"]
    d = np.arange(1, 30)
    a1.plot(d, 100 * np.array(rc["default"][1:]), color=ORANGE, lw=1.8, label="Default simulator")
    a1.plot(d, 100 * np.array(rc["calibrated"][1:]), color=BLUE, lw=1.8, label="Calibrated")
    a1.plot(d, 100 * np.array(rc["real"][1:]), color=INK, lw=1.2, ls="--", label="Real players")
    a1.set_xlabel("Days since install"); a1.set_ylabel("Played that day (%)")
    a1.set_ylim(0, None); a1.set_xlim(1, 29)
    a1.grid(color=GRID, lw=0.8); a1.set_axisbelow(True)
    a1.legend(frameon=False, fontsize=8, loc="upper right")
    a1.set_title("Retention", fontsize=9.5, loc="left", color=INK)
    stats = R["stats"][::-1]
    y = np.arange(len(stats))
    gd = [100 * R["gap_default"][k] for k in stats]
    gc = [100 * R["gap_calibrated"][k] for k in stats]
    a2.barh(y + 0.2, gd, height=0.38, color=ORANGE, label="Default")
    a2.barh(y - 0.2, gc, height=0.38, color=BLUE, label="Calibrated")
    a2.axvline(0, color=INK2, lw=0.8)
    a2.set_yticks(y, [LABELS[k] for k in stats], fontsize=8)
    a2.set_xlabel("Gap from real players (%)")
    a2.grid(axis="x", color=GRID, lw=0.8); a2.set_axisbelow(True)
    a2.legend(frameon=False, fontsize=8, loc="upper left")
    a2.set_title("Each statistic", fontsize=9.5, loc="left", color=INK)
    save(fig, "calibration-fit")


def recovery():
    P = R["params"]
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    fig.subplots_adjust(left=0.42, right=0.97, top=0.92, bottom=0.16)
    for i, p in enumerate(P[::-1]):
        lo, hi = p["low"], p["high"]
        s = lambda v: (v - lo) / (hi - lo)
        ax.plot([s(max(lo, p["fit"] - 2 * p["se"])), s(min(hi, p["fit"] + 2 * p["se"]))], [i, i],
                color=BLUE, lw=3, solid_capstyle="round", alpha=0.45)
        ax.plot(s(p["fit"]), i, "o", color=BLUE, ms=6, label="Fit, two standard errors" if i == 0 else None)
        ax.plot(s(p["real"]), i, "D", color=INK, ms=5, label="Real (hidden)" if i == 0 else None)
        ax.plot(s(p["default"]), i, "s", color=ORANGE, ms=5, label="Default" if i == 0 else None)
    ax.set_yticks(range(len(P)), [PNAMES[p["name"]] for p in P[::-1]], fontsize=8.5)
    ax.set_xlim(-0.03, 1.03)
    ax.set_xticks([0, 1], ["Low end of the search", "High end"])
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.3, 1.13), ncol=3)
    save(fig, "calibration-recovery")


def pspend():
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.1), sharey=True)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.17, wspace=0.08)
    panels = ((axes[0], [("Real players", R["curves"]["calibrated"], BLUE)], "Trained on the calibrated simulator"),
              (axes[1], [("Earlier campaigns", R["shift"]["curve_old"], BLUE),
                         ("New creative", R["shift"]["curve_new"], ORANGE)], "A month later, a new creative"))
    for ax, series, title in panels:
        for name, c, color in series:
            pr, ac = np.array(c["predicted"]), np.array(c["actual"])
            if name == "New creative":       # few payers: merge the 20 equal buckets into 5
                pr, ac = pr.reshape(5, 4).mean(1), ac.reshape(5, 4).mean(1)
            ax.plot(100 * pr, 100 * ac, "o-", color=color, ms=3.5, lw=1.2, label=name)
        lim = [0.08, 80]
        ax.plot(lim, lim, color=INK2, lw=0.8, ls="--")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(*lim); ax.set_ylim(*lim)
        t = [0.1, 0.3, 1, 3, 10, 30]
        ax.set_xticks(t, [str(v) for v in t]); ax.set_yticks(t, [str(v) for v in t]); ax.minorticks_off()
        ax.set_xlabel("Predicted share who pay (%)")
        ax.set_title(title, fontsize=9.5, loc="left", color=INK)
        ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    axes[0].set_ylabel("Actual share who pay (%)")
    save(fig, "calibration-pspend")


if __name__ == "__main__":
    style()
    fit()
    recovery()
    pspend()
