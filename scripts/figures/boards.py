"""Board diagrams for the book's figures, drawn from the engine's view
(match3.Game(...).view()) in the game's gem colors and shapes. They're
diagrams, not screenshots. The same drawing as Chapter 21's figures
(scripts/figures/ch21_figures.py), shared here for later chapters.

Power-ups are dark tiles with a letter: H, Garden Hose (an aqua bar shows
its direction); S, Sprinkler; B, Butterfly; R, Rainbow.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle, RegularPolygon

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK = "#1f1f1f"
CELL = "#e3f1dc"                       # a playable cell: a pale garden green
GEM = ["#e0453a", "#2f6fd6", "#2e9d4a", "#e8b923", "#8a4fc7", "#f08a2b"]
PLATE = {"log": "#a8743f", "stone": "#9a9a9a", "planter": "#c9a26b", "seed_pod": "#7fae55",
         "flower": "#f1e4c8", "weed": "#5c8f3a"}
SPECIAL = {"line_row": "H", "line_col": "H", "bomb": "S", "propeller": "B", "rainbow": "R"}


def gem(ax, r, c, color):
    col = GEM[color % len(GEM)]
    kw = dict(facecolor=col, edgecolor="white", linewidth=0.6, zorder=3)
    if color == 0:
        ax.add_patch(plt.Circle((c, r), 0.32, **kw))
    elif color == 1:
        ax.plot(c, r, marker="*", markersize=13, color=col, markeredgecolor="white", markeredgewidth=0.5, zorder=3)
    elif color == 2:
        ax.add_patch(Rectangle((c - 0.28, r - 0.28), 0.56, 0.56, **kw))
    elif color == 3:
        ax.add_patch(RegularPolygon((c, r), 4, radius=0.36, **kw))
    elif color == 4:
        ax.add_patch(RegularPolygon((c, r + 0.04), 3, radius=0.36, orientation=np.pi, **kw))
    else:
        ax.add_patch(RegularPolygon((c, r), 6, radius=0.32, **kw))


def power_up(ax, r, c, special):
    ax.add_patch(FancyBboxPatch((c - 0.34, r - 0.34), 0.68, 0.68, boxstyle="round,pad=0.02",
                                facecolor=INK, edgecolor="white", linewidth=0.8, zorder=3))
    ax.text(c, r + 0.03, SPECIAL.get(special, "?"), ha="center", va="center", color="white",
            fontsize=9, fontweight="bold", zorder=4)
    if special in ("line_row", "line_col"):    # a bar along the hose's direction
        if special == "line_row":
            ax.plot([c - 0.28, c + 0.28], [r + 0.24, r + 0.24], color=AQUA, lw=1.6, zorder=4)
        else:
            ax.plot([c + 0.24, c + 0.24], [r - 0.28, r + 0.28], color=AQUA, lw=1.6, zorder=4)


def blocker(ax, r, c, b):
    ax.add_patch(Rectangle((c - 0.47, r - 0.47), 0.94, 0.94, facecolor=PLATE.get(b["kind"], "#999999"),
                           edgecolor="white", linewidth=0.6, zorder=2))
    ax.text(c, r + 0.03, str(b["hp"]), ha="center", va="center", fontsize=8.6,
            color="white" if b["kind"] in ("log", "stone", "weed") else INK, fontweight="bold", zorder=3)


def board(ax, view, title=None, marks=(), hits=(), marks2=()):
    """Draws the engine's view. `marks` are cells outlined in blue (a swap);
    `hits` are cells outlined in dashed orange (what a blast reached);
    `marks2` are cells outlined in solid orange (a second move)."""
    rows, cols = view["rows"], view["cols"]
    ax.set_xlim(-0.6, cols - 0.4)
    ax.set_ylim(rows - 0.4, -0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    for r, row in enumerate(view["board"]):
        for c, cell in enumerate(row):
            if not cell["playable"]:
                continue
            face = CELL
            if cell["jelly"]:
                face = "#f3d77a" if cell["jelly"] == 1 else "#d9915a"
            ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=face, edgecolor="white",
                                   linewidth=0.8, zorder=1))
            if cell["blocker"]:
                blocker(ax, r, c, cell["blocker"])
            t = cell["tile"]
            if t:
                if t["special"] == "none":
                    gem(ax, r, c, t["color"])
                elif t["special"] == "acorn":
                    ax.add_patch(plt.Circle((c, r), 0.3, facecolor="#8b5a2b", edgecolor="white", zorder=3))
                else:
                    power_up(ax, r, c, t["special"])
            if cell["vines"]:
                ax.plot([c - 0.45, c + 0.45], [r - 0.45, r + 0.45], color="#2e6b2e", lw=1.2, zorder=5)
                ax.plot([c - 0.45, c + 0.45], [r + 0.45, r - 0.45], color="#2e6b2e", lw=1.2, zorder=5)
    for (r, c) in marks:
        ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor="none", edgecolor=BLUE, linewidth=2.4,
                               zorder=6))
    for (r, c) in marks2:
        ax.add_patch(Rectangle((c - 0.42, r - 0.42), 0.84, 0.84, facecolor="none", edgecolor=ORANGE,
                               linewidth=2.4, zorder=6))
    for (r, c) in hits:
        ax.add_patch(Rectangle((c - 0.46, r - 0.46), 0.92, 0.92, facecolor="none", edgecolor=ORANGE,
                               linewidth=2.0, linestyle=(0, (2, 1)), zorder=6))
    if title:
        ax.set_title(title, fontsize=9.5, color=INK, loc="left", pad=4)


def move_cells(m):
    if m["type"] == "swap":
        return [tuple(m["a"]), tuple(m["b"])]
    return [tuple(m["cell"])]
