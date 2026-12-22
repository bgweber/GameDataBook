"""Figures for Chapter 21, Playtesting with Bots.

Writes three figures to assets/, as PNG, from out/ch21/bots.json:

- bots-ladder: each bot's win rate at the move limit, on the 50 shipped
  levels and on the 40 islands, and the moves it needed on islands
- bots-island: the sample island level's starting board, drawn from the
  engine's own view of it
- bots-setup: four boards from one game with the power-up planner: a setup
  move, the swap it set up, the power-up that swap made, and the blast
  when it was fired

Boards are drawn from the engine's view (match3.Game(...).view()), in the
game's gem colors and shapes; they're diagrams, not screenshots.

    python code/ch21/bots.py
    python scripts/figures/ch21_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle, RegularPolygon

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch21" / "bots.json"
R = json.loads(SRC.read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
CELL = "#e3f1dc"                       # a playable cell: a pale garden green
GEM = ["#e0453a", "#2f6fd6", "#2e9d4a", "#e8b923", "#8a4fc7", "#f08a2b"]
PLATE = {"log": "#a8743f", "stone": "#9a9a9a", "planter": "#c9a26b", "seed_pod": "#7fae55",
         "flower": "#f1e4c8", "weed": "#5c8f3a"}
SPECIAL = {"line_row": "H", "line_col": "H", "bomb": "S", "propeller": "B", "rainbow": "R"}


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


# ------------------------------------------------------------------ boards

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


def board(ax, view, title=None, marks=(), hits=()):
    """Draws the engine's view. `marks` are cells outlined in blue (a swap);
    `hits` are cells outlined in orange (what a blast reached)."""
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
    for (r, c) in hits:
        ax.add_patch(Rectangle((c - 0.46, r - 0.46), 0.92, 0.92, facecolor="none", edgecolor=ORANGE,
                               linewidth=2.0, linestyle=(0, (2, 1)), zorder=6))
    if title:
        ax.set_title(title, fontsize=9.5, color=INK, loc="left", pad=4)


def move_cells(m):
    if m["type"] == "swap":
        return [tuple(m["a"]), tuple(m["b"])]
    return [tuple(m["cell"])]


def island():
    import match3
    s = R["sample_island"]
    g = s["game"]
    L = s["level"]
    v = match3.Game(json.dumps(L), g["seed"] if g else 0).view()
    fig, ax = plt.subplots(figsize=(4.2, 4.6))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.02)
    board(ax, v)
    save(fig, "bots-island")


def setup():
    s = R["sample_island"]["game"]
    if s is None:
        print("no sample game in the results; skipping bots-setup")
        return
    views, moves = s["views"], s["moves"]
    before_hits = {(r, c) for r, row in enumerate(views[2]["board"]) for c, cell in enumerate(row)
                   if cell["blocker"]}
    after = {(r, c): cell["blocker"] for r, row in enumerate(views[3]["board"]) for c, cell in enumerate(row)}
    hit = [rc for rc in before_hits
           if after.get(rc) is None or after[rc]["hp"] < views[2]["board"][rc[0]][rc[1]]["blocker"]["hp"]]
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 7.6))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01, wspace=0.04, hspace=0.12)
    titles = ["1. The planner's setup move", "2. Next move: the swap it set up",
              "3. The power-up that swap made", "4. Fired: the obstacles it hit"]
    marks = [move_cells(moves[0]), move_cells(moves[1]), move_cells(moves[2]), []]
    for k, ax in enumerate(axes.ravel()):
        board(ax, views[k], titles[k], marks=marks[k], hits=hit if k == 3 else ())
    save(fig, "bots-setup")


def ladder():
    S = R["summary"]
    order = ["random", "greedy", "combos", "planner", "both", "search", "typical", "typical_planner"]
    names = R["bots"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 4.0), sharey=True,
                                 gridspec_kw={"width_ratios": [1.5, 1]})
    fig.subplots_adjust(left=0.3, right=0.97, top=0.88, bottom=0.18, wspace=0.08)
    y = np.arange(len(order))[::-1]
    h = 0.38
    base = [S[b]["base"]["win_at_limit"] for b in order]
    isl = [S[b]["island"]["win_at_limit"] for b in order]
    a1.barh(y + h / 2, base, h, color=BLUE)
    a1.barh(y - h / 2, isl, h, color=ORANGE)
    for yi, x in zip(y, base):
        a1.text(x + 0.01, yi + h / 2, f"{x:.1%}", va="center", fontsize=8.6, color=BLUE)
    for yi, x in zip(y, isl):
        a1.text(x + 0.01, yi - h / 2, f"{x:.1%}", va="center", fontsize=8.6, color=ORANGE)
    a1.set_yticks(y)
    a1.set_yticklabels([names[b] for b in order], fontsize=8.6)
    a1.set_xlim(0, 1.22)
    a1.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    a1.set_xlabel("Win rate at the move limit")
    a1.set_title("Wins", fontsize=10, loc="left", color=INK)
    a1.text(0.22, 1.02, "shipped levels", color=BLUE, fontsize=8.6, transform=a1.transAxes, va="bottom")
    a1.text(0.66, 1.02, "islands", color=ORANGE, fontsize=8.6, transform=a1.transAxes, va="bottom")
    med = [S[b]["island"]["median_moves_over_limit"] for b in order]
    shown = [m if np.isfinite(m) else 0 for m in med]
    a2.barh(y, shown, 0.55, color=ORANGE)
    for yi, m in zip(y, med):
        a2.text((m if np.isfinite(m) else 0) + 0.03, yi, f"{m:.1f}x" if np.isfinite(m) else "never", va="center",
                fontsize=8.6, color=INK)
    a2.axvline(1.0, color=INK2, lw=1, ls="--")
    a2.set_xlabel("Moves needed on islands,\nas a multiple of the limit")
    a2.set_title("Moves", fontsize=10, loc="left", color=INK)
    a2.set_xlim(0, max(shown) * 1.35 + 0.1)
    for ax in (a1, a2):
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
    save(fig, "bots-ladder")


if __name__ == "__main__":
    style()
    ladder()
    island()
    setup()
    print("wrote bots-ladder, bots-island, bots-setup")
