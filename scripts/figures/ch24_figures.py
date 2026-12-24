"""Figures for Chapter 24, Economy Design.

Writes three figures to assets/, as PNG, from out/ch24/economy.json:

- economy-coins: median coin balance of players still playing in week 4,
  on days 1, 7, 14, and 28, as built and with the out-of-moves offer
- economy-currencies: revenue and week-5 retention by refill price, with
  lives on a timer (two currencies) and lives bought only with coins (one)
- economy-offer: Chapter 20's move-limit experiment with and without the
  out-of-moves offer

    python code/ch24/economy.py
    python scripts/figures/ch24_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch24" / "economy.json"
R = json.loads(SRC.read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 8.6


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


def pct_axis(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))


def usd_axis(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:.2f}"))


def coins():
    refill = R["assumptions"]["refill_coins"]
    days = sorted(int(d) for d in R["coins"])
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.17)
    for src, color, label in ((R["coins"], BLUE, "as built"),
                              (R["offer"]["flows"]["coins"], ORANGE, "with the out-of-moves offer")):
        y = [src[str(d)]["median"] for d in days]
        ax.plot(days, y, "-o", color=color, lw=2, ms=5)
        ax.annotate(label, (days[-1], y[-1]), textcoords="offset points", xytext=(-6, 6), ha="right",
                    fontsize=FS, color=color)
    ax.axhline(refill, color=INK2, lw=1.2, ls="--")
    ax.annotate(f"one refill, {refill:,} coins", (days[-1], refill), textcoords="offset points",
                xytext=(0, -12), ha="right", fontsize=FS, color=INK2)
    ax.set_xticks(days)
    ax.set_xlabel("Day since install")
    ax.set_ylabel("Median coin balance")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylim(0, None)
    grid(ax)
    save(fig, "economy-coins")


def currencies():
    P = {(p["regen"], p["refill_coins"]): p for p in R["prices"]}
    prices = sorted({p["refill_coins"] for p in R["prices"]})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.2))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17, wspace=0.38)
    for mode, color, label in (("always", BLUE, "two currencies"), ("none", ORANGE, "one currency")):
        for ax, key in ((a1, "revenue_30"), (a2, "week5")):
            y = [P[(mode, c)][key] for c in prices]
            ax.plot(prices, y, "-o", color=color, lw=2, ms=5)
            if ax is a1:
                ax.annotate(label, (prices[1], y[1]), textcoords="offset points", xytext=(4, 9),
                            ha="right", fontsize=FS, color=color)
    a1.set_title("Revenue per player, 30 days", fontsize=10, color=INK, loc="left")
    a2.set_title("Still playing in week 5", fontsize=10, color=INK, loc="left")
    usd_axis(a1)
    pct_axis(a2)
    for ax in (a1, a2):
        ax.set_xticks(prices)
        ax.set_xticklabels([f"{c:,}" for c in prices])
        ax.set_xlabel("Refill price, coins")
        ax.set_ylim(0, None)
        grid(ax)
    save(fig, "economy-currencies")


def offer():
    e = R["experiment"]
    off = sorted({g["offset"] for g in e})
    X = {(g["offer"], g["offset"]): g for g in e}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.2))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17, wspace=0.38)
    for label, color, name in (("without", BLUE, "without the offer"), ("with", ORANGE, "with the offer")):
        for ax, key in ((a1, "revenue_30"), (a2, "week5")):
            y = [X[(label, d)][key] for d in off]
            se = [X[(label, d)][key + "_se"] for d in off]
            ax.errorbar(off, y, yerr=se, fmt="-o", color=color, lw=2, ms=4, capsize=2)
            if ax is a1:
                i = off.index(0)
                below = label == "without"
                ax.annotate(name, (off[i], y[i]), textcoords="offset points",
                            xytext=(-8, -18) if below else (8, 6), ha="right" if below else "left",
                            fontsize=FS, color=color)
    a1.set_title("Revenue per player, 30 days", fontsize=10, color=INK, loc="left")
    a2.set_title("Still playing in week 5", fontsize=10, color=INK, loc="left")
    usd_axis(a1)
    pct_axis(a2)
    for ax in (a1, a2):
        ax.set_xticks(off)
        ax.set_xticklabels([f"{d:+d}" if d else "0" for d in off])
        ax.set_xlabel("Moves added to every level")
        ax.set_ylim(0, None)
        grid(ax)
    save(fig, "economy-offer")


if __name__ == "__main__":
    style()
    coins()
    currencies()
    offer()
