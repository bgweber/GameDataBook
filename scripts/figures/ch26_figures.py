"""Figures for Chapter 26, Recommendations and Personalized Offers, from
out/ch26/recs.json:

- recs-two-tower: the two-tower model, as a diagram
- recs-retrieval-ranking: retrieval, then ranking, as a diagram
- recs-offline-online: offline recall beside the revenue each recommender
  added live

    python code/ch26/recs.py
    python scripts/figures/ch26_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch26" / "recs.json"
R = json.loads(SRC.read_text())
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 8.8

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.0, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint(color, 0.14), ec=color, lw=1.3, zorder=2))
    ty = y + h - 0.1 if body else y + h / 2
    ax.text(x + w / 2, ty, title, ha="center", va="top" if body else "center", fontsize=FS + 0.4,
            fontweight="bold", color=INK, zorder=3)
    if body:
        ax.text(x + w / 2, y + h - 0.36, body, ha="center", va="top", fontsize=FS, color=INK, zorder=3,
                linespacing=1.25)


def arrow(ax, a, b, color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.2, color=color,
                                 shrinkA=0, shrinkB=0, zorder=1))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def two_tower():
    w, h = 6.6, 3.9
    fig, ax = canvas(w, h)
    bw = 2.75
    lx, rx = 0.15, w - 0.15 - bw
    # Inputs.
    box(ax, lx, 2.9, bw, 0.9, "A player's history",
        "Recent looks and purchases,\nplus platform and country", BLUE)
    box(ax, rx, 2.9, bw, 0.9, "A decoration",
        "ID, tag, creator, and price\n(ID dropped at random in training)", ORANGE)
    # Towers.
    box(ax, lx, 1.55, bw, 0.95, "Player tower",
        "Each past decoration through the\nitem tower, attention pooling,\nthen a small network", BLUE)
    box(ax, rx, 1.55, bw, 0.95, "Item tower",
        "Embeddings summed,\nthen a small network", ORANGE)
    arrow(ax, (lx + bw / 2, 2.9), (lx + bw / 2, 2.5))
    arrow(ax, (rx + bw / 2, 2.9), (rx + bw / 2, 2.5))
    # Score.
    cw = 3.3
    box(ax, w / 2 - cw / 2, 0.1, cw, 0.95, "Cosine similarity",
        "Player vector against decoration vector.\nVectors are precomputed and looked up.", AQUA)
    arrow(ax, (lx + bw / 2, 1.55), (w / 2 - 0.8, 1.05))
    arrow(ax, (rx + bw / 2, 1.55), (w / 2 + 0.8, 1.05))
    fig.savefig(OUT / "recs-two-tower.png", dpi=200, facecolor="white")
    plt.close(fig)


def retrieval_ranking():
    S = R["settings"]
    w, h = 6.6, 1.65
    fig, ax = canvas(w, h)
    bw, gap, y, bh = 1.45, 0.27, 0.12, 1.4
    xs = [0.03 + i * (bw + gap) for i in range(4)]
    box(ax, xs[0], y, bw, bh, "Catalog", f"{R['items']:,} decorations\nby {R['creators']} creators,\nnew ones daily", INK2)
    box(ax, xs[1], y, bw, bh, "Retrieval", f"Two-tower cosine\nfor every decoration\non sale; keep the\ntop {S['candidates']}", BLUE)
    box(ax, xs[2], y, bw, bh, "Ranking", "Boosted trees on\nthe cosine and eight\nmore features;\nreorder the list", ORANGE)
    box(ax, xs[3], y, bw, bh, "For you", f"The top {S['slots']} that\nthe player doesn't\nown yet", AQUA)
    for i in range(3):
        arrow(ax, (xs[i] + bw, y + bh / 2), (xs[i + 1], y + bh / 2))
    fig.savefig(OUT / "recs-retrieval-ranking.png", dpi=200, facecolor="white")
    plt.close(fig)


def offline_online():
    off, on = R["offline"], R["online"]
    names = [("top", "Top\nsellers"), ("cf", "Collab.\nfiltering"), ("tower", "Two-\ntower"),
             ("tower_rank", "Two-tower,\nranked")]
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.9), gridspec_kw={"width_ratios": [3, 4]})
    fig.subplots_adjust(left=0.07, right=0.99, top=0.86, bottom=0.25, wspace=0.35)
    ax = axes[0]
    xs = range(3)
    vals = [off[k]["at_4"] for k, _ in names[:3]]
    ax.bar(xs, vals, color=[INK2, BLUE, BLUE], width=0.6)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.01, f"{v:.0%}", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([n for _, n in names[:3]], fontsize=8.6)
    ax.set_ylim(0, max(vals) * 1.25)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_title("Offline: held-out purchase\nin the top 4", fontsize=10, loc="left", color=INK)
    ax = axes[1]
    xs = range(4)
    vals = [on[k]["inc_revenue_per_visitor"] for k, _ in names]
    ses = [on[k]["inc_revenue_se"] for k, _ in names]
    ax.bar(xs, vals, yerr=ses, color=[INK2, BLUE, BLUE, BLUE], width=0.6,
           error_kw={"ecolor": INK, "lw": 1, "capsize": 2})
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.012, f"${v:.2f}", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([n for _, n in names], fontsize=8.6)
    ax.set_ylim(0, max(vals) * 1.25)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:.2f}"))
    ax.set_title("Live: revenue added a visitor,\nfour weeks", fontsize=10, loc="left", color=INK)
    for a in axes:
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
    fig.savefig(OUT / "recs-offline-online.png", dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    two_tower()
    retrieval_ranking()
    offline_online()
