"""Figures for Chapter 20, Tuning Difficulty.

Writes three figures to assets/, as PNG, from out/ch20/tuning.json:

- tuning-observed: week-5 retention by a player's first-week win rate in the
  live game's telemetry, and the same curve within thirds of true skill
- tuning-experiment: the randomized move-limit experiment, week-5
  retention by group against the observed curve, and why players quit in
  each group
- tuning-first-ten: levels 1 to 10 before and after tuning to an 80% win
  rate, as the calibrated simulator predicted and as the real players
  played them, with the moves added to each

    python code/ch20/tuning.py
    python scripts/figures/ch20_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch20" / "tuning.json"
R = json.loads(SRC.read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
MIDS = [0.25, 0.55, 0.65, 0.75, 0.85, 0.95]   # bin centers for 0-50%, 50-60%, ..., 90-100%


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


def grid(ax):
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def pct_axis(ax, axis="y"):
    f = matplotlib.ticker.PercentFormatter(1.0, decimals=0)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


LABELS = ["<50", "50s", "60s", "70s", "80s", "90s"]


def observed():
    o = R["observed"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.4), sharey=True)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.8, bottom=0.17, wspace=0.1)
    x = np.arange(len(o["bins"]))
    y = [b["week5"] for b in o["bins"]]
    a1.plot(x, y, "-o", color=BLUE, lw=2, ms=5)
    a1.set_title("All players", fontsize=10, color=INK, loc="left", pad=22)
    for xi, b in zip(x, o["bins"]):
        a1.text(xi, 1.02, f"{b['mean_skill']:.2f}", transform=a1.get_xaxis_transform(), ha="center",
                va="bottom", fontsize=8.6, color=INK2)
    a1.text(-0.6, 1.02, "skill", transform=a1.get_xaxis_transform(), ha="right", va="bottom",
            fontsize=8.6, color=INK2)
    a1.set_ylabel("Still playing in week 5")
    colors = {"low skill": ORANGE, "middle": AQUA, "high skill": BLUE}
    names = {"low skill": "lowest third", "middle": "middle third", "high skill": "highest third"}
    handles = []
    for name, d in o["within_skill"].items():
        pts = [(i, v) for i, v in enumerate(d.values()) if v is not None]
        if not pts:
            continue
        xs, ys = zip(*pts)
        h, = a2.plot(xs, ys, "-o", color=colors[name], lw=1.8, ms=4, label=names[name])
        handles.append(h)
    a2.set_title("Within thirds of true skill", fontsize=10, color=INK, loc="left", pad=22)
    a2.legend(handles=handles, loc="lower center", frameon=False, fontsize=8.6)
    for ax in (a1, a2):
        ax.set_xlim(-0.5, len(LABELS) - 0.5)
        ax.set_xticks(range(len(LABELS)))
        ax.set_xticklabels(LABELS)
        ax.set_xlabel("First-week win rate (%)")
        grid(ax)
    pct_axis(a1)
    a1.set_ylim(0, None)
    save(fig, "tuning-observed")


def experiment():
    e = R["experiment"]
    o = R["observed"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.3))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.86, bottom=0.17, wspace=0.35)
    xo = [b["mean_win"] for b in o["bins"]]
    a1.plot(xo, [b["week5"] for b in o["bins"]], "--", color=INK2, lw=1.4)
    a1.annotate("observed", (xo[0], o["bins"][0]["week5"]), textcoords="offset points", xytext=(0, 6),
                ha="center", fontsize=8.6, color=INK2)
    x = [g["week1_win_rate"] for g in e]
    y = [g["week5"] for g in e]
    a1.plot(x, y, "-o", color=BLUE, lw=2, ms=5)
    for g in e:
        a1.annotate(f"{g['offset']:+d}" if g["offset"] else "0", (g["week1_win_rate"], g["week5"]),
                    textcoords="offset points", xytext=(0, 6), ha="center", fontsize=8.6, color=BLUE)
    a1.annotate("experiment", (x[0], y[0]), textcoords="offset points", xytext=(6, -12), ha="left",
                fontsize=8.6, color=BLUE)
    a1.set_title("Retention by win rate", fontsize=10, color=INK, loc="left")
    a1.set_xlabel("First-week win rate")
    a1.set_ylabel("Still playing in week 5")
    pct_axis(a1)
    pct_axis(a1, "x")
    a1.set_ylim(0, None)
    grid(a1)
    off = [g["offset"] for g in e]
    a2.plot(off, [g["quit_frustration"] for g in e], "-o", color=ORANGE, lw=2, ms=4)
    a2.plot(off, [g["quit_boredom"] for g in e], "-o", color=AQUA, lw=2, ms=4)
    a2.annotate("frustration", (off[0], e[0]["quit_frustration"]), textcoords="offset points", xytext=(6, 2),
                fontsize=8.6, color=ORANGE)
    a2.annotate("boredom", (off[-1], e[-1]["quit_boredom"]), textcoords="offset points", xytext=(-6, 4),
                ha="right", fontsize=8.6, color=AQUA)
    a2.set_title("Quit by day 30, by reason", fontsize=10, color=INK, loc="left")
    a2.set_xlabel("Moves added to every level")
    a2.set_xticks(off)
    a2.set_xticklabels([f"{d:+d}" if d else "0" for d in off])
    pct_axis(a2)
    a2.set_ylim(0, None)
    grid(a2)
    save(fig, "tuning-experiment")


def first_ten():
    t = R["tuning"]
    lv = sorted(int(k) for k in t["before_real"])
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    fig.subplots_adjust(left=0.11, right=0.98, top=0.84, bottom=0.15)
    x = np.arange(len(lv))
    w = 0.26
    before = [t["before_real"][str(l)] for l in lv]
    pred = [t["after_calibrated"][str(l)] for l in lv]
    real = [t["after_real"][str(l)] for l in lv]
    ax.bar(x - w, before, w, color=GRID, edgecolor=INK2, lw=0.6)
    ax.bar(x, pred, w, color=AQUA)
    ax.bar(x + w, real, w, color=BLUE)
    ax.axhline(R["target"], color=ORANGE, lw=1.4, ls="--")
    ax.annotate(f"target {R['target']:.0%}", (len(lv) - 0.5, R["target"]), textcoords="offset points",
                xytext=(0, 4), ha="right", fontsize=8.6, color=ORANGE)
    for i, l in enumerate(lv):
        d = t["extra"][str(l)]
        ax.annotate(f"{d:+d}" if d else "0", (i, 1.0), ha="center", va="bottom", fontsize=8.6, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels([str(l) for l in lv])
    ax.set_xlabel("Level")
    ax.set_ylabel("Win rate, first 30 days")
    ax.set_ylim(0, 1.1)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    pct_axis(ax)
    grid(ax)
    hs = [plt.Rectangle((0, 0), 1, 1, color=c, ec=e, lw=0.6) for c, e in
          ((GRID, INK2), (AQUA, AQUA), (BLUE, BLUE))]
    ax.legend(hs, ["before, real players", "after, calibrated simulator", "after, real players"],
              loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=3, frameon=False, fontsize=8.6)
    save(fig, "tuning-first-ten")


if __name__ == "__main__":
    style()
    observed()
    experiment()
    first_ten()
    print("wrote tuning-observed, tuning-experiment, tuning-first-ten")
