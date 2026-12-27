"""Figures for Chapter 17, Experiments.

Writes three figures to assets/, as PNG, from out/ch17/experiments.json:

- rollout-bias: level attempts per player per day around a staged
  rollout, for the players who installed the new build in its first week
  (with and without it) and for everyone else
- experiment-truth: each experiment's estimate and 95% interval next to
  the simulator's true effect
- peeking: the share of A/A tests that have looked significant at least
  once, by the day of the test, against the 5% a test should have

    python code/ch17/experiments.py
    python scripts/figures/ch17_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = json.loads((ROOT / "out" / "ch17" / "experiments.json").read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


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


def rollout_bias():
    d = RES["rollout"]["daily"]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    fig.subplots_adjust(left=0.115, right=0.97, top=0.93, bottom=0.18)
    x = d["day"]
    ax.axvline(-0.5, color=INK2, lw=0.9, ls=(0, (2, 2)))
    ax.text(-0.9, 0.4, "New build\nin the store", fontsize=8.4, color=INK2, ha="right", va="bottom")
    ax.plot(x, d["test"], color=ORANGE, lw=2, label="Updated in the first week")
    ax.plot(x, d["test_without"], color=ORANGE, lw=1.4, ls=(0, (3, 2)), label="The same players, without the build")
    ax.plot(x, d["control"], color=BLUE, lw=2, label="Everyone else")
    ax.legend(loc="upper left", frameon=False, fontsize=8.4, handlelength=2.2)
    ax.set_xlabel("Days from the release")
    ax.set_ylabel("Level attempts\nper player")
    ax.set_ylim(0, max(d["test"]) * 1.35)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "rollout-bias")


def experiment_truth():
    L, R, O = RES["level12"]["metrics"], RES["rollout"], RES["offer"]
    rows = []
    for name, m in (("Level 12: attempts on level 12", L["level12_attempts"]),
                    ("Level 12: attempts in 14 days", L["attempts"])):
        c = m["control"]
        rows.append((name, m["estimate"] / c, m["lo"] / c, m["hi"] / c, m["true_relative"]))
    cf = R["post_attempts"]["control"]
    rows.append(("Rollout: comparing the groups", R["naive_relative"], R["naive_lo"] / cf, R["naive_hi"] / cf,
                 R["true_relative"]))
    rows.append(("Rollout: difference in differences", R["did_relative"], R["did_boot_lo"], R["did_boot_hi"],
                 R["true_relative"]))
    rv = O["revenue"]
    c = rv["control_mean"]
    rows.append(("Booster: revenue", rv["estimate"] / c, rv["lo"] / c, rv["hi"] / c, rv["true"] / c))
    rows.append(("Booster: revenue, with CUPED", rv["cuped"] / c, rv["cuped_lo"] / c, rv["cuped_hi"] / c,
                 rv["true"] / c))
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    fig.subplots_adjust(left=0.42, right=0.96, top=0.9, bottom=0.16)
    for i, (name, est, lo, hi, true) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([100 * lo, 100 * hi], [y, y], color=BLUE, lw=2, solid_capstyle="round")
        ax.scatter([100 * est], [y], s=36, color=BLUE, zorder=3)
        ax.scatter([100 * true], [y], s=70, marker="D", facecolor="white", edgecolor=ORANGE, lw=1.8, zorder=4)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1], fontsize=8.8)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Effect, % of the comparison group")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.scatter([], [], s=36, color=BLUE, label="Estimate, with 95% interval")
    ax.scatter([], [], s=70, marker="D", facecolor="white", edgecolor=ORANGE, lw=1.8, label="True effect")
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, frameon=False, fontsize=8.4,
              handletextpad=0.3, columnspacing=1.2)
    save(fig, "experiment-truth")


def peeking():
    P = RES["peeking"]
    x = list(range(1, P["looks"] + 1))
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    fig.subplots_adjust(left=0.1, right=0.8, top=0.93, bottom=0.2)
    y = [100 * v for v in P["ever_by_day"]]
    ax.plot(x, y, color=ORANGE, lw=2)
    end = 100 * P["significant_at_end"]
    ax.plot([x[0], x[-1]], [end, end], color=BLUE, lw=1.6, ls=(0, (3, 2)))
    ax.text(x[-1] + 0.8, y[-1], "Looked significant\nat least once", color=ORANGE, fontsize=8.4, va="center")
    ax.text(x[-1] + 0.8, end, f"Significant on\nday {P['looks']}, {end:.1f}%", color=BLUE, fontsize=8.4, va="center")
    ax.set_xlabel("Days into the test, one look a day")
    ax.set_ylabel("A/A tests (%)")
    ax.set_ylim(0, max(y) * 1.15)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "peeking")


if __name__ == "__main__":
    style()
    rollout_bias()
    experiment_truth()
    peeking()
