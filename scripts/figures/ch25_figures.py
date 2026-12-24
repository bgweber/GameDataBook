"""Figures for Chapter 25, Propensity and Uplift, from out/ch25/propensity.json:

- propensity-stages: the three quarters (purchase model, random sample,
  uplift model), as a diagram
- uplift-model-stages: inside the two-model uplift model, as a diagram
- propensity-deciles: expected uplift by tenth of quarter three's payers,
  ranked by the purchase, response, and uplift models
- propensity-rules: expected revenue each targeting rule added a targeted payer
- uplift-refits: the uplift and response models refit on other random
  samples of three sizes

    python code/ch25/propensity.py --installs 600000
    python scripts/figures/ch25_figures.py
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
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch25" / "propensity.json"
R = json.loads(SRC.read_text())
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 8.8

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.0, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def money(ax, axis="y"):
    f = matplotlib.ticker.FuncFormatter(lambda v, _: f"-${-v:.2f}" if v < 0 else f"${v:.2f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def box(ax, x, y, w, h, title, body, color):
    """A box with a bold title and a body, in inches on a 1:1 canvas."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint(color, 0.14), ec=color, lw=1.3, zorder=2))
    ax.text(x + w / 2, y + h - 0.1, title, ha="center", va="top", fontsize=FS + 0.4,
            fontweight="bold", color=INK, zorder=3)
    if body:
        ax.text(x + w / 2, y + h - 0.36, body, ha="center", va="top", fontsize=FS,
                color=INK, zorder=3, linespacing=1.25)


def arrow(ax, a, b, color=INK2, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.2, color=color,
                                 shrinkA=0, shrinkB=0, zorder=1, connectionstyle=f"arc3,rad={rad}"))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def stages():
    w, h = 6.6, 1.78
    fig, ax = canvas(w, h)
    bw, bh, gap, y = 1.9, 1.34, 0.4, 0.4
    xs = [0.03, 0.03 + bw + gap, 0.03 + 2 * (bw + gap)]
    q1, q2, q3 = R["quarter1"], R["quarter2"], R["models"]
    box(ax, xs[0], y, bw, bh, "Quarter one",
        "Purchase model\npredicts who buys\nwithout an offer.\nOffer to the 30% least\nlikely, hold out a fifth.", BLUE)
    box(ax, xs[1], y, bw, bh, "Quarter two",
        "Random sample.\nOffer to a random half\nof all payers. Log who\ngot it, who bought,\nand what they spent.", ORANGE)
    box(ax, xs[2], y, bw, bh, "Quarter three",
        "Uplift model learns\nthe offer's effect from\nboth halves. Offer to\nthe top, keep a random\nholdout to measure it.", AQUA)
    for i in range(2):
        arrow(ax, (xs[i] + bw, y + bh / 2), (xs[i + 1], y + bh / 2))
    ax.text(w / 2, 0.17, f"Offers logged: {q1['offered']:,} in quarter one, {q2['offered']:,} in quarter two",
            ha="center", va="center", fontsize=FS, color=INK2)
    fig.savefig(OUT / "propensity-stages.png", dpi=200, facecolor="white")
    plt.close(fig)


def uplift_stages():
    w, h = 6.6, 4.0
    fig, ax = canvas(w, h)
    q2 = R["quarter2"]
    cx = w / 2
    # Row 1: the random sample.
    tw, th, ty = 3.2, 0.68, 3.28
    box(ax, cx - tw / 2, ty, tw, th, "Quarter two's random sample",
        f"{q2['offered'] + q2['held']:,} payers, a coin flip each", ORANGE)
    # Row 2: the two halves.
    hw, hh, hy = 2.55, 0.68, 2.3
    lx, rx = 0.3, w - 0.3 - hw
    box(ax, lx, hy, hw, hh, "Offered half", f"{q2['offered']:,} payers got the discount", BLUE)
    box(ax, rx, hy, hw, hh, "Held-out half", f"{q2['held']:,} payers didn't", INK2)
    arrow(ax, (cx - 0.6, ty), (lx + hw / 2, hy + hh))
    arrow(ax, (cx + 0.6, ty), (rx + hw / 2, hy + hh))
    # Row 3: one model each.
    mh, my = 0.86, 1.13
    box(ax, lx, my, hw, mh, "With-offer model",
        "Four weeks' spend\nfrom a payer's features", BLUE)
    box(ax, rx, my, hw, mh, "Without-offer model",
        "Four weeks' spend\nfrom the same features", INK2)
    arrow(ax, (lx + hw / 2, hy), (lx + hw / 2, my + mh))
    arrow(ax, (rx + hw / 2, hy), (rx + hw / 2, my + mh))
    # Row 4: the difference.
    bw, bh, by = 3.5, 0.86, 0.04
    box(ax, cx - bw / 2, by, bw, bh, "Predicted uplift",
        "With-offer spend minus without-offer\nspend, for each quarter-three payer", AQUA)
    arrow(ax, (lx + hw / 2, my), (cx - 0.9, by + bh))
    arrow(ax, (rx + hw / 2, my), (cx + 0.9, by + bh))
    fig.savefig(OUT / "uplift-model-stages.png", dpi=200, facecolor="white")
    plt.close(fig)


def deciles():
    M = R["quarter3"]
    fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.7), sharey=True)
    fig.subplots_adjust(left=0.12, right=0.99, top=0.88, bottom=0.2, wspace=0.1)
    for ax, key, title, color in ((axes[0], "by_purchase_decile", "Purchase model", BLUE),
                                  (axes[1], "by_response_decile", "Response model", ORANGE),
                                  (axes[2], "by_uplift_decile", "Uplift model", AQUA)):
        d = M[key]
        x = [r["decile"] + 1 for r in d]
        y = [r["uplift"] for r in d]
        ax.bar(x, y, color=[color if v >= 0 else INK2 for v in y], width=0.7)
        ax.axhline(0, color=INK, lw=0.8)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
        ax.set_xticks([1, 5, 10])
        ax.tick_params(labelsize=9)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
    axes[1].set_xlabel("Tenth of payers, lowest to highest score", fontsize=9.5)
    money(axes[0])
    axes[0].set_ylabel("Expected uplift a payer", fontsize=9.5)
    fig.savefig(OUT / "propensity-deciles.png", dpi=200, facecolor="white")
    plt.close(fig)


def rules():
    M = R["quarter3"]
    labels = [("everyone", "Every payer"), ("random", "A random group"),
              ("least_likely", "Least likely to buy"), ("most_likely", "Most likely to buy"),
              ("two_stage", "Two stages"), ("uplift_model", "Uplift model"), ("response", "Response model")]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    fig.subplots_adjust(left=0.25, right=0.96, top=0.95, bottom=0.17)
    for i, (k, name) in enumerate(labels):
        v, se = M[k]["per_targeted"], M[k]["per_targeted_se"]
        ax.barh(i, v, xerr=se, color=BLUE if v >= 0 else INK2, height=0.6,
                error_kw={"ecolor": INK, "lw": 1, "capsize": 2})
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels([n for _, n in labels])
    ax.axvline(0, color=INK, lw=0.8)
    money(ax, "x")
    ax.set_xlabel("Expected revenue added a targeted payer, four weeks")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(OUT / "propensity-rules.png", dpi=200, facecolor="white")
    plt.close(fig)


def refits():
    C = R["quarter3"]["curve"]
    fig, ax = plt.subplots(figsize=(6.6, 2.7))
    fig.subplots_adjust(left=0.13, right=0.8, top=0.95, bottom=0.18)
    xs = list(range(len(C)))
    for key, name, color, dx in (("response", "Response model", ORANGE, -0.08),
                                 ("uplift", "Uplift model", AQUA, 0.08)):
        mean = [c[f"{key}_mean"] for c in C]
        lo = [c[f"{key}_mean"] - c[f"{key}_min"] for c in C]
        hi = [c[f"{key}_max"] - c[f"{key}_mean"] for c in C]
        ax.errorbar([x + dx for x in xs], mean, yerr=[lo, hi], fmt="o-", color=color, lw=1.4, ms=5, capsize=3)
        ax.text(xs[-1] + 0.2, mean[-1], name, color=INK, fontsize=9.5, va="center")
    ax.hlines(0, -0.4, xs[-1] + 0.15, color=INK, lw=0.8)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{c['payers']:,} payers" for c in C])
    ax.set_xlim(-0.4, len(C) - 0.5)
    money(ax)
    ax.set_ylabel("Expected uplift a targeted payer", fontsize=9.5)
    ax.set_xlabel("Size of quarter two's random sample used to train")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(OUT / "uplift-refits.png", dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    stages()
    uplift_stages()
    deciles()
    rules()
    refits()
