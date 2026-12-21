"""Figures for Chapter 16, Player Features at Portfolio Scale.

Writes two figures to assets/, as PNG, from out/ch16/features.json:

- feature-importance: the generated features the churn model leans on
  most, by permutation importance on the next snapshot

- feature-leak: churn AUC offline (a holdout from the training snapshot)
  and live (the next snapshot), with and without point-in-time features,
  and the lift from the new event's features, which no one wrote by hand

    python code/ch16/features.py
    python scripts/figures/ch16_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = json.loads((ROOT / "out" / "ch16" / "features.json").read_text())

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


def leak():
    L = RES["leak"]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    fig.subplots_adjust(left=0.30, right=0.95, top=0.92, bottom=0.2)
    rows = [("Leaky features", L["leaky_holdout_auc"], L["leaky_model_live_auc"]),
            ("Point-in-time features", L["honest_holdout_auc"], L["honest_model_live_auc"])]
    for i, (name, off, live) in enumerate(rows):
        y = 1 - i
        ax.plot([live, off], [y, y], color=GRID, lw=6, solid_capstyle="round", zorder=1)
        ax.scatter([off], [y], s=70, color=ORANGE, zorder=2)
        ax.scatter([live], [y], s=70, color=BLUE, zorder=2)
        ax.text(off + 0.006, y + 0.18, f"{off:.3f}", color=ORANGE, fontsize=9, ha="center")
        ax.text(live - 0.006, y + 0.18, f"{live:.3f}", color=BLUE, fontsize=9, ha="center")
    ax.set_yticks([1, 0], [r[0] for r in rows])
    ax.set_ylim(-0.6, 1.45)
    ax.set_xlim(0.75, 1.0)
    ax.set_xlabel("Churn model AUC")
    ax.text(0.999, 0.62, "offline: a holdout from the training snapshot", color=ORANGE, fontsize=8.6, ha="right")
    ax.text(0.999, 0.42, "live: the next snapshot, 14 days later", color=BLUE, fontsize=8.6, ha="right")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "feature-leak")


def importance():
    imp = RES["importance_churn"]
    names = list(imp)[:8][::-1]
    vals = [imp[n] for n in names]
    fig, ax = plt.subplots(figsize=(6.6, 3.1))
    fig.subplots_adjust(left=0.47, right=0.95, top=0.95, bottom=0.17)
    colors = [ORANGE if "daily_reward" in n else BLUE for n in names]
    ax.barh(range(len(names)), vals, color=colors, height=0.6)
    ax.set_yticks(range(len(names)), [n.replace("__", " . ") for n in names], fontsize=8.4,
                  fontfamily="DejaVu Sans Mono")
    for i, v in enumerate(vals):
        ax.text(v + 0.003, i, f"{v:.3f}", va="center", fontsize=8.4, color=INK2)
    ax.set_xlabel("Drop in churn AUC when the feature is shuffled")
    ax.set_xlim(0, max(vals) * 1.18)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "feature-importance")


if __name__ == "__main__":
    style()
    leak()
    importance()
