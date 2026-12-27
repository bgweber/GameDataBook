"""Figures for Chapter 18, Measuring Difficulty.

Writes four figures to assets/, as PNG, from out/ch18/levels.csv,
out/ch18/evaluation.json, and out/ch18/evaluation_levels.csv:

- difficulty-gap: each level's win rate over the attempts players made,
  against a typical new player's true chance on it, by level
- difficulty-hard-bad: by quarter of true difficulty, the share of players
  who reach a level and quit there, and the revenue spent there per player
  who reaches it
- difficulty-eval: the evaluation function's score against the average
  moves each level needs, before and after the power-up-only feature, with
  the island levels marked
- difficulty-eval-hand: a hand-weighted evaluation of the starting board,
  with nothing fit to moves, against the average moves each level needs
- difficulty-spread: two levels with about the same average moves needed,
  and the share of plays that finish within each move limit

    python code/ch18/difficulty.py
    python code/ch18/evaluation.py
    python code/ch18/hand_eval.py
    python scripts/figures/ch18_figures.py
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
T = pd.read_csv(ROOT / "out" / "ch18" / "levels.csv")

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


def gap():
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.93, bottom=0.18)
    x = T.level
    ax.fill_between(x, 100 * T.true_win_typical, 100 * T.raw_win_rate, color=ORANGE, alpha=0.12, lw=0)
    ax.plot(x, 100 * T.raw_win_rate, color=ORANGE, lw=2, marker="o", ms=3,
            label="Win rate over the attempts players made")
    ax.plot(x, 100 * T.true_win_typical, color=BLUE, lw=2, marker="o", ms=3,
            label="A typical new player's true chance")
    ax.set_xlabel("Level")
    ax.set_ylabel("Win rate (%)")
    ax.set_ylim(0, 105)
    ax.set_xlim(0.5, T.level.max() + 0.5)
    ax.legend(loc="lower left", frameon=False, fontsize=8.4)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "difficulty-gap")


def hard_bad():
    q = pd.qcut(T.true_win_typical, 4, labels=["Hardest\nquarter", "Second", "Third", "Easiest\nquarter"])
    g = T.groupby(q, observed=True)
    quit_rate = g.quit_rate.mean() * 100
    rev = g.revenue_per_player.mean() * 100            # cents per player who reaches the level
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.35))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.86, bottom=0.2, wspace=0.35)
    for ax, v, title, fmt in ((axes[0], quit_rate, "Players who quit there (%)", "{:.1f}%"),
                              (axes[1], rev, "Revenue there, cents a player", "{:.1f}¢")):
        ax.bar(range(4), v.values, color=[ORANGE, ORANGE, BLUE, BLUE], width=0.62)
        for i, y in enumerate(v.values):
            ax.text(i, y, fmt.format(y), ha="center", va="bottom", fontsize=8.4, color=INK2)
        ax.set_xticks(range(4), list(v.index), fontsize=8.2)
        ax.set_title(title, fontsize=9.5, color=INK, loc="left")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_ylim(0, v.max() * 1.25)
    save(fig, "difficulty-hard-bad")


def evaluation():
    import numpy as np
    E = pd.read_csv(ROOT / "out" / "ch18" / "evaluation_levels.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.6), sharey=True)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.17, wspace=0.08)
    isl = E.kind == "island"
    for ax, col, title in ((axes[0], "eval_3", "Blockers, colors, cells, and swaps"),
                           (axes[1], "eval_4", "Adding power-up-only work")):
        x = np.exp(E[col])
        ax.scatter(x[~isl], E.mean_moves[~isl], s=9, color=BLUE, alpha=0.55, lw=0, label="Levels and variants")
        ax.scatter(x[isl], E.mean_moves[isl], s=16, color=ORANGE, alpha=0.9, lw=0, label="Islands")
        lim = [5, 170]
        ax.plot(lim, lim, color=INK2, lw=0.8, ls="--")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(*lim); ax.set_ylim(*lim)
        ticks = [10, 20, 50, 100]
        ax.set_xticks(ticks, [str(v) for v in ticks]); ax.set_yticks(ticks, [str(v) for v in ticks])
        ax.minorticks_off()
        ax.set_title(title, fontsize=9.5, color=INK, loc="left")
        ax.set_xlabel("Evaluation: predicted moves")
        ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
    axes[0].set_ylabel("Moves needed, average")
    axes[0].legend(loc="upper left", frameon=False, fontsize=8.2)
    save(fig, "difficulty-eval")


def evaluation_hand():
    import json
    E = pd.read_csv(ROOT / "out" / "ch18" / "evaluation_levels.csv")
    r = json.loads((ROOT / "out" / "ch18" / "hand_eval.json").read_text())
    fig, ax = plt.subplots(figsize=(6.6, 2.6))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.95, bottom=0.17)
    isl = E.kind == "island"
    ax.scatter(E.hand_score[~isl], E.mean_moves[~isl], s=10, color=BLUE, alpha=0.55, lw=0,
               label="Levels and variants")
    ax.scatter(E.hand_score[isl], E.mean_moves[isl], s=16, color=ORANGE, alpha=0.9, lw=0, label="Islands")
    xs = [float(b["band"].strip("(]").split(",")[0]) for b in r["bands"]]
    xe = [float(b["band"].strip("(]").split(",")[1]) for b in r["bands"]]
    ax.plot([(a + b) / 2 for a, b in zip(xs, xe)], [b["mean_moves"] for b in r["bands"]], color=INK, lw=1.6,
            marker="o", ms=3.5, label="Average by score, levels and variants")
    ax.set_xlabel("Hand-weighted evaluation of the starting board")
    ax.set_ylabel("Moves needed, average")
    ax.set_ylim(0, E.mean_moves.max() * 1.05)
    ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8.4, loc="upper left")
    save(fig, "difficulty-eval-hand")


def spread():
    import json
    import numpy as np
    r = json.loads((ROOT / "out" / "ch18" / "evaluation.json").read_text())
    lo, hi = str(r["spread_levels"]["lo"]), str(r["spread_levels"]["hi"])
    fig, ax = plt.subplots(figsize=(6.6, 2.45))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.93, bottom=0.18)
    n = r["plays"]
    names = {"base": "Level {b}", "variant": "Variant of level {b}", "island": "Island on level {b}"}
    for key in (hi, lo):
        q = r["spread_pair"][key]
        color = ORANGE if q["kind"] == "island" else BLUE
        u = np.array(r["cdf"][key])
        x = np.arange(0, 81)
        y = [(u <= v).sum() / n * 100 for v in x]
        ax.plot(x, y, color=color, lw=2,
                label=f"{names[q['kind']].format(b=q['base'])}: average {u.mean():.1f} moves, "
                      f"{100 * (u <= r['common_limit']).sum() / n:.0f}% within {r['common_limit']}")
    ax.axvline(r["common_limit"], color=INK2, lw=0.8, ls="--")
    ax.set_xlabel("Move limit")
    ax.set_ylabel("Plays won within it (%)")
    ax.set_ylim(0, 102); ax.set_xlim(0, 80)
    ax.legend(loc="lower right", frameon=False, fontsize=8.4)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    save(fig, "difficulty-spread")


if __name__ == "__main__":
    style()
    gap()
    hard_bad()
    evaluation()
    evaluation_hand()
    spread()
