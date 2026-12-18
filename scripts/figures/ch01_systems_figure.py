"""Chapter 1's map of the systems the book builds, and the chapters that
build them (Figure "What you'll build").

    python scripts/figures/ch01_systems_figure.py
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
GRAY = "#8a8a8a"


def tint(hex_color, amount):
    rgb = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)])
    mixed = 255 - (255 - rgb) * amount
    return "#" + "".join(f"{int(round(v)):02x}" for v in mixed)


def box(ax, x, y, w, h, title, body, color, dashed=False, fill=0.12):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
        fc=tint(color, fill), ec=color, lw=1.3, ls=(0, (4, 2.5)) if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.2, title, ha="center", va="top", fontsize=9.8, fontweight="bold", color=INK)
    if body:
        ax.text(x + w / 2, y + h - 0.58, body, ha="center", va="top", fontsize=8.2, color=INK, linespacing=1.3)


def arrow(ax, start, end, both=False, dashed=False, color=INK2):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="<|-|>" if both else "-|>", mutation_scale=10,
                                 lw=1.2, color=color, ls=(0, (3, 2)) if dashed else "-", shrinkA=0, shrinkB=0))


def systems():
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    fig = plt.figure(figsize=(6.6, 5.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.35, 13.35)
    ax.set_ylim(-1.55, 10.15)
    ax.axis("off")

    # The engine, shared by everything that plays the game.
    box(ax, 0.3, 8.65, 12.8, 1.15, "Shared game engine",
        "the rules in Rust, built for the browser and for Python · Ch 2–3", BLUE)
    # What runs the engine.
    box(ax, 0.3, 6.6, 3.8, 1.45, "Game client", "the browser game; it\nsends no events · Ch 2", BLUE)
    box(ax, 4.8, 6.6, 3.8, 1.45, "Player simulator", "players, sessions, and\nidentity · Ch 4, 6", ORANGE)
    box(ax, 9.3, 6.6, 3.8, 1.45, "Bots and levels", "playtesting bots and a\nlevel generator · Ch 18–23", ORANGE)
    arrow(ax, (2.2, 8.65), (2.2, 8.05))
    arrow(ax, (6.7, 8.65), (6.7, 8.05))
    arrow(ax, (11.2, 8.65), (11.2, 8.05), both=True)
    # What sends events.
    box(ax, 0.3, 4.55, 3.8, 1.45, "Game server", "accounts, store, identity;\nsimulated players · Ch 7", BLUE)
    box(ax, 9.3, 4.55, 3.8, 1.45, "MMP", "credits installs to\nad campaigns · Ch 28", GRAY)
    # The simulator's players play through the server (Ch 7's replay).
    ax.plot([5.3, 5.3], [6.62, 5.275], color=INK2, lw=1.2, zorder=0, solid_capstyle="projecting")
    arrow(ax, (5.3, 5.275), (4.1, 5.275))
    # The lake, with the truth the simulator writes beside the events.
    box(ax, 0.3, 1.85, 12.8, 2.1, "", "", GRAY, fill=0.06)
    ax.text(0.55, 3.75, "Data lake · Ch 8, 10, 11", ha="left", va="top", fontsize=9.8, fontweight="bold", color=INK)
    box(ax, 0.6, 2.05, 7.6, 1.2, "Events", "bronze, silver, and gold tables", GRAY, fill=0.16)
    box(ax, 8.7, 2.05, 4.1, 1.2, "Truth tables", "simulator only, for grading", ORANGE, dashed=True)
    arrow(ax, (2.2, 4.55), (2.2, 3.95))
    arrow(ax, (6.7, 6.6), (6.7, 3.95))
    arrow(ax, (11.2, 4.55), (11.2, 3.95))
    # What reads the lake.
    w, gap = 2.975, 0.3
    reads = [("Metrics, alerts", "dashboard and red\nalerts · Ch 9, 30"),
             ("Analysis", "funnels, retention,\nexperiments · Ch 12–17"),
             ("Model training", "features, uplift,\nLTV · Ch 16, 24–27"),
             ("Live ops", "events, sales, and\nsettings · Ch 29")]
    for i, (title, body) in enumerate(reads):
        x = 0.3 + i * (w + gap)
        box(ax, x, -0.25, w, 1.45, title, body, GRAY, fill=0.16)
        arrow(ax, (x + w / 2, 1.85), (x + w / 2, 1.2))
    # What goes back to the game.
    y = -0.6
    for i in (1, 2, 3):
        x = 0.3 + i * (w + gap) + w / 2
        ax.plot([x, x], [-0.25, y], color=INK2, lw=1.1, ls=(0, (3, 2)))
    ax.plot([0.3 + 3 * (w + gap) + w / 2, -0.15], [y, y], color=INK2, lw=1.1, ls=(0, (3, 2)))
    ax.plot([-0.15, -0.15], [y, 5.275], color=INK2, lw=1.1, ls=(0, (3, 2)))
    arrow(ax, (-0.15, 5.275), (0.3, 5.275), dashed=True)
    ax.text(6.7, -0.95, "Dashed: experiments, models, and live ops settings go back to the game server",
            ha="center", va="top", fontsize=8.2, color=INK2)
    fig.savefig(OUT / "book-systems.png", dpi=200, facecolor="white")
    fig.savefig(OUT / "book-systems.svg", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    systems()
