"""The epilogue's figure, from engine/levels/epilogue/ and
out/epilogue/levels.json:

- epilogue-levels: six of the fifteen new levels, three Medium and three
  Hard, drawn as simple boards like Chapter 23's (the starting board on
  seed 1), with each level's move limit and the playtesting bot's win rate

    python code/epilogue/levels.py
    python scripts/figures/epilogue_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, RegularPolygon

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
R = json.loads((ROOT / "out" / "epilogue" / "levels.json").read_text())
INK, INK2 = "#1f1f1f", "#6b6b6b"
CELL, HOLE = "#e3f1dc", "#5a4632"
GEM = ["#e0453a", "#2f6fd6", "#2e9d4a", "#e8b923", "#8a4fc7", "#f08a2b"]
PLATE = {"log": "#a8743f", "stone": "#9a9a9a", "planter": "#c9a26b", "seed_pod": "#7fae55",
         "flower": "#f1e4c8", "weed": "#5c8f3a"}
PICKS = [905, 906, 912, 915, 916, 918]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.0})


def gem(ax, r, c, color):
    col = GEM[color % len(GEM)]
    kw = dict(facecolor=col, edgecolor="white", linewidth=0.4, zorder=3)
    if color == 0:
        ax.add_patch(plt.Circle((c, r), 0.32, **kw))
    elif color == 1:
        ax.plot(c, r, marker="*", markersize=11, color=col, markeredgecolor="white", markeredgewidth=0.3, zorder=3)
    elif color == 2:
        ax.add_patch(Rectangle((c - 0.28, r - 0.28), 0.56, 0.56, **kw))
    elif color == 3:
        ax.add_patch(RegularPolygon((c, r), 4, radius=0.36, **kw))
    else:
        ax.add_patch(RegularPolygon((c, r + 0.04), 3, radius=0.36, orientation=np.pi, **kw))


def board(ax, L):
    """A level's starting board (seed 1), drawn as Chapter 23 draws them,
    with storm clouds as a gray ring on the gem they cover."""
    v = match3.Game(json.dumps(L), 1).view()
    ax.set_xlim(-0.6, L["cols"] - 0.4)
    ax.set_ylim(11 + 2.6, -0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    for r, row in enumerate(v["board"]):
        for c, cell in enumerate(row):
            if not cell["playable"]:
                ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=HOLE, edgecolor="white", lw=0.5, zorder=1))
                continue
            face = {1: "#f3d77a", 2: "#d9915a"}.get(cell["jelly"], CELL)
            ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=face, edgecolor="white", lw=0.5, zorder=1))
            b = cell["blocker"]
            if b:
                ax.add_patch(Rectangle((c - 0.47, r - 0.47), 0.94, 0.94, facecolor=PLATE.get(b["kind"], "#999999"),
                                       edgecolor="white", lw=0.4, zorder=2))
                if b["kind"] in ("log", "stone", "seed_pod"):
                    ax.text(c, r + 0.05, str(b["hp"]), ha="center", va="center", fontsize=8.6,
                            color="white" if b["kind"] != "seed_pod" else INK, fontweight="bold", zorder=3)
            t = cell["tile"]
            if t:
                if t["special"] == "acorn":
                    ax.add_patch(plt.Circle((c, r), 0.3, facecolor="#8b5a2b", edgecolor="white", lw=0.4, zorder=3))
                elif t["special"] == "none":
                    gem(ax, r, c, t["color"])
                if t.get("storm"):
                    ax.add_patch(plt.Circle((c, r), 0.44, facecolor="none", edgecolor="#4b5563", lw=1.6, zorder=4))
            if cell["vines"]:
                ax.plot([c - 0.45, c + 0.45], [r - 0.45, r + 0.45], color="#2e6b2e", lw=0.9, zorder=5)
                ax.plot([c - 0.45, c + 0.45], [r + 0.45, r - 0.45], color="#2e6b2e", lw=0.9, zorder=5)
            if cell["bird"]:
                ax.add_patch(RegularPolygon((c + 0.22, r - 0.22), 3, radius=0.26, orientation=np.pi / 2,
                                            facecolor="#123b2a", edgecolor="white", lw=0.4, zorder=6))


def main():
    fig, axes = plt.subplots(2, 3, figsize=(6.6, 6.4))
    for ax, i in zip(axes.flat, PICKS):
        L = json.loads((ROOT / "engine" / "levels" / "epilogue" / f"level_{i}.json").read_text())
        r = R["levels"][str(i)]
        board(ax, L)
        ax.text(-0.5, L["rows"] - 0.25,
                f"{i} {r['name']}\n{r['tier'].capitalize()}, {L['moves']} moves\nBot wins {100 * r['bot_win']:.0f}%",
                ha="left", va="top", fontsize=8.6, color=INK, linespacing=1.25)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.995, bottom=0.005, wspace=0.05, hspace=0.02)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "epilogue-levels.png", dpi=200, facecolor="white")
    plt.close(fig)
    print("Figure in assets/: epilogue-levels")


if __name__ == "__main__":
    main()
