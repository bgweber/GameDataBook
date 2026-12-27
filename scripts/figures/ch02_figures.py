"""Figures for Chapter 2: what each power-up and combo clears, and how a
level file's layout becomes a board.

    python scripts/figures/ch02_figures.py

The power-up panels follow the blast sizes in engine/RULES.md (rules v9):
a Sprinkler clears 5 x 5, two Sprinklers 7 x 7, a Hose and a Sprinkler
three rows and three columns. Butterfly targets and Rainbow colors are
illustrative, since the engine picks them from the board.

The level panel reads engine/levels/level_042.json and places it next to
assets/level-042-board.png, a capture of the web client drawing the same
level at its start (seed 11), cropped to the board. To recapture it, build
the web client, open http://localhost:8080/?level=42&seed=11, wait for the
intro, and screenshot the board canvas at 2x.
"""
import json
import pathlib
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"      # every figure, whatever fonts this machine has

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
CLEAR = "#bcd8f7"      # cleared cells: a light tint of the book's blue
LAND = "#9fe3d2"       # where a Butterfly lands: a light tint of aqua
N = 9                  # boards are 9 columns wide; 9 rows here


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9,
        "svg.fonttype": "none"})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=300, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")


# ---------------------------------------------------------------- power-ups

def board(ax, title):
    ax.set_xlim(-0.6, N - 0.4)
    ax.set_ylim(N - 0.4, -0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    for r in range(N):
        for c in range(N):
            ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor="white",
                                   edgecolor=GRID, linewidth=0.7))
    ax.set_title(title, fontsize=8.6, color=INK, pad=3, fontweight="bold")


def shade(ax, cells, color=CLEAR):
    for r, c in cells:
        if 0 <= r < N and 0 <= c < N:
            ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=color,
                                   edgecolor=GRID, linewidth=0.7))
            if color == LAND:  # a ring too, so landings don't rely on color
                ax.plot(c, r, marker="o", markersize=6.5, markerfacecolor="none",
                        markeredgecolor=INK, markeredgewidth=0.8, zorder=4)


def piece(ax, r, c, letter, ring=False):
    """A power-up: a dark tile with its letter (H, S, B, R)."""
    ax.add_patch(Rectangle((c - 0.42, r - 0.42), 0.84, 0.84, facecolor=INK,
                           edgecolor="white", linewidth=0.8, zorder=3))
    ax.text(c, r + 0.04, letter, ha="center", va="center", color="white",
            fontsize=6.8, fontweight="bold", zorder=4)


def star(ax, r, c):
    ax.plot(c, r, marker="*", color=BLUE, markersize=5.5, markeredgecolor="#173a8a",
            markeredgewidth=0.4, zorder=3)


def fly(ax, a, b):
    ax.add_patch(FancyArrowPatch((a[1], a[0]), (b[1], b[0]), arrowstyle="-|>",
                                 mutation_scale=6, color=INK, linewidth=0.9,
                                 connectionstyle="arc3,rad=-0.25", zorder=5,
                                 shrinkA=4, shrinkB=4))


def plus(r, c):
    return [(r, c), (r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]


def square(r, c, k):
    return [(rr, cc) for rr in range(r - k, r + k + 1) for cc in range(c - k, c + k + 1)]


def row(r):
    return [(r, c) for c in range(N)]


def col(c):
    return [(r, c) for r in range(N)]


def color_cells(seed=3, share=0.23):
    rng = random.Random(seed)
    return [(r, c) for r in range(N) for c in range(N) if rng.random() < share]


def power_ups():
    style()
    fig, axes = plt.subplots(3, 4, figsize=(6.6, 5.6))
    axes = axes.ravel()
    m = (4, 4)            # where a power-up sits, or the swap cell of a combo
    nb = (4, 3)           # the other power-up of a combo

    # Row 1: one power-up each.
    ax = axes[0]; board(ax, "Garden Hose")
    shade(ax, row(4)); piece(ax, *m, "H")
    ax = axes[1]; board(ax, "Sprinkler")
    shade(ax, square(*m, 2)); piece(ax, *m, "S")
    ax = axes[2]; board(ax, "Butterfly")
    t = (1, 7)
    shade(ax, plus(*m)); shade(ax, [t], LAND); piece(ax, *m, "B"); fly(ax, m, t)
    ax = axes[3]; board(ax, "Rainbow")
    gems = color_cells()
    shade(ax, gems); [star(ax, *g) for g in gems if g != m]; piece(ax, *m, "R")

    # Row 2: combos that blast an area.
    ax = axes[4]; board(ax, "Hose + Hose")
    shade(ax, row(4) + col(4)); piece(ax, *nb, "H"); piece(ax, *m, "H")
    ax = axes[5]; board(ax, "Hose + Sprinkler")
    shade(ax, [x for k in (3, 4, 5) for x in row(k) + col(k)])
    piece(ax, *nb, "H"); piece(ax, *m, "S")
    ax = axes[6]; board(ax, "Sprinkler + Sprinkler")
    shade(ax, square(*m, 3)); piece(ax, *nb, "S"); piece(ax, *m, "S")
    ax = axes[7]; board(ax, "Rainbow + Rainbow")
    shade(ax, square(4, 4, 4)); piece(ax, *nb, "R"); piece(ax, *m, "R")

    # Row 3: combos with a Butterfly or a Rainbow.
    ax = axes[8]; board(ax, "Butterfly + Butterfly")
    targets = [(0, 1), (1, 7), (7, 6)]
    shade(ax, plus(*m)); shade(ax, targets, LAND)
    piece(ax, *nb, "B"); piece(ax, *m, "B")
    for t in targets:
        fly(ax, m, t)
    ax = axes[9]; board(ax, "Butterfly + Sprinkler")
    t = (1, 6)
    shade(ax, plus(*m) + square(*t, 2)); shade(ax, [t], LAND)
    piece(ax, *nb, "B"); piece(ax, *m, "S"); fly(ax, m, t)
    ax = axes[10]; board(ax, "Rainbow + Hose")
    rng = random.Random(5)
    conv = [g for g in color_cells(seed=8, share=0.13) if g not in (m, nb)][:7]
    hit = row(4)
    for g in conv:
        hit += row(g[0]) if rng.random() < 0.5 else col(g[1])
    shade(ax, hit); [piece(ax, *g, "H") for g in conv]
    piece(ax, *nb, "R"); piece(ax, *m, "H")

    # The last panel is the key.
    ax = axes[11]; ax.axis("off")
    ax.set_xlim(0, 1); ax.set_ylim(1, 0)
    def key(y, draw, label):
        draw(y); ax.text(0.24, y, label, va="center", fontsize=7.6, color=INK)
    def tile(letter):
        def d(y):
            ax.add_patch(Rectangle((0.05, y - 0.045), 0.11, 0.09, facecolor=INK))
            ax.text(0.105, y + 0.004, letter, ha="center", va="center", color="white",
                    fontsize=6.8, fontweight="bold")
        return d
    def swatch(color, ring=False):
        def d(y):
            ax.add_patch(Rectangle((0.05, y - 0.045), 0.11, 0.09, facecolor=color, edgecolor=GRID))
            if ring:
                ax.plot(0.105, y, marker="o", markersize=7, markerfacecolor="none",
                        markeredgecolor=INK, markeredgewidth=0.8)
        return d
    ax.text(0.05, 0.06, "Key", fontsize=8.6, fontweight="bold", color=INK)
    key(0.19, tile("H"), "Garden Hose")
    key(0.31, tile("S"), "Sprinkler")
    key(0.43, tile("B"), "Butterfly")
    key(0.55, tile("R"), "Rainbow")
    key(0.69, swatch(CLEAR), "Cleared")
    key(0.81, swatch(LAND, ring=True), "Butterfly lands")
    key(0.93, lambda y: ax.plot(0.105, y, marker="*", color=BLUE, markersize=7,
                                markeredgecolor="#173a8a", markeredgewidth=0.4), "Gems of one color")

    fig.text(0.5, 0.005, "Combos start at the swap cell, shown at the middle of each board. "
             "Butterfly targets and Rainbow colors are illustrative.",
             ha="center", fontsize=7.4, color=INK2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.04, wspace=0.08, hspace=0.22)
    save(fig, "power-up-combos")


# ---------------------------------------------------------------- level file

LEGEND = [(".", "a random gem"), ("#", "a hole"), ("1 2 3", "a log, 1 to 3 hits"),
          ("7 8", "a seed pod, 1 or 2 hits"), ("F", "a flower"), ("P", "a planter box"),
          ("S", "a storm cloud on a gem"), ("A", "an acorn")]


def level_file():
    style()
    lv = json.loads((ROOT / "engine/levels/level_042.json").read_text())
    rows = lv["layout"]
    img = plt.imread(OUT / "level-042-board.png")
    fig = plt.figure(figsize=(6.6, 3.9))
    left = fig.add_axes([0.0, 0.2, 0.40, 0.72])
    right = fig.add_axes([0.50, 0.2, 0.50, 0.72])
    R, C = len(rows), len(rows[0])
    left.set_xlim(-0.5, C - 0.5); left.set_ylim(R - 0.5, -0.5)
    left.set_aspect("equal"); left.axis("off")
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            hole = ch == "#"
            left.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor="#f2f2f2" if hole else "white",
                                     edgecolor=GRID, linewidth=0.7))
            left.text(c, r + 0.05, ch, ha="center", va="center", family="DejaVu Sans Mono",
                      fontsize=9.5, color=INK2 if ch in ".#" else INK,
                      fontweight="normal" if ch in ".#" else "bold")
    left.set_title('"layout" in level_042.json', fontsize=8.6, color=INK, fontweight="bold", pad=4)
    right.imshow(img)
    right.axis("off")
    right.set_title("The board the game draws from it", fontsize=8.6, color=INK, fontweight="bold", pad=4)
    fig.add_artist(FancyArrowPatch((0.405, 0.56), (0.495, 0.56), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=12, color=INK2, linewidth=1.2))
    # The key, in three columns under both panels.
    for i, (ch, what) in enumerate(LEGEND):
        x = 0.03 + (i % 3) * 0.335
        y = 0.13 - (i // 3) * 0.055
        fig.text(x, y, ch, family="DejaVu Sans Mono", fontweight="bold", fontsize=8.4, color=INK)
        fig.text(x + 0.085, y, what, fontsize=7.6, color=INK)
    save(fig, "level-file-to-board")


# ---------------------------------------------------------------- level progression

# Layout characters for each of the 11 board pieces (engine/core/src/level.rs).
PIECE = {"J": "Moss", "K": "Moss", "1": "Log", "2": "Log", "3": "Log",
         "4": "Stone", "5": "Stone", "6": "Stone", "7": "Seed pod", "8": "Seed pod",
         "V": "Thorny vines", "P": "Planter box", "F": "Flower", "A": "Acorn",
         "W": "Weed", "S": "Storm cloud", "H": "Hummingbird"}


def level_progression(n_levels=50):
    """Which board pieces each of the 50 levels uses, and its move limit.
    Also writes out/ch02/progression.json, the numbers Chapter 2 quotes."""
    import json
    levels = []
    for i in range(1, n_levels + 1):
        d = json.loads((ROOT / "engine" / "levels" / f"level_{i:03d}.json").read_text())
        pieces = {PIECE[c] for row in d["layout"] for c in row if c in PIECE}
        levels.append({"id": i, "moves": d["moves"], "colors": d["colors"],
                       "super_hard": d["tier"] == "super_hard", "pieces": pieces})
    first = {}
    for lv in levels:
        for p in sorted(lv["pieces"]):
            first.setdefault(p, lv["id"])
    order = sorted(first, key=first.get)

    fig = plt.figure(figsize=(7.0, 4.0))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 2.9], hspace=0.22, left=0.15, right=0.985, top=0.93, bottom=0.11)
    top, mat = fig.add_subplot(gs[0]), fig.add_subplot(gs[1], sharex=None)
    xs = [lv["id"] for lv in levels]
    top.bar(xs, [lv["moves"] for lv in levels], width=0.78,
            color=[ORANGE if lv["super_hard"] else BLUE for lv in levels])
    top.set_xlim(0.4, n_levels + 0.6)
    top.set_ylim(0, 32)
    top.set_yticks([0, 10, 20, 30])
    top.set_ylabel("Moves", color=INK2)
    top.set_xticks([])
    top.grid(axis="y", color=GRID, lw=0.6)
    top.set_axisbelow(True)
    for s in ("top", "right", "bottom"):
        top.spines[s].set_visible(False)
    top.spines["left"].set_color(INK2)
    top.tick_params(colors=INK2, length=0)
    top.set_title("A  Move limit, by level", loc="left", fontsize=9.5, color=INK, pad=4)
    top.legend(handles=[Rectangle((0, 0), 1, 1, color=BLUE), Rectangle((0, 0), 1, 1, color=ORANGE)],
               labels=["Hard (4 colors)", "Super hard (5 colors)"], loc="lower right",
               bbox_to_anchor=(1.0, 0.98), ncol=2, frameon=False, fontsize=8, handlelength=1.0)

    for r, p in enumerate(order):
        for lv in levels:
            if p in lv["pieces"]:
                c = BLUE if lv["id"] == first[p] else CLEAR
                mat.add_patch(Rectangle((lv["id"] - 0.42, r - 0.42), 0.84, 0.84, facecolor=c, edgecolor="none"))
    mat.set_xlim(0.4, n_levels + 0.6)
    mat.set_ylim(len(order) - 0.5, -0.5)
    mat.set_yticks(range(len(order)))
    mat.set_yticklabels(order, color=INK)
    mat.set_xticks([1, 10, 20, 30, 40, 50])
    mat.set_xlabel("Level", color=INK2)
    for x in range(5, n_levels + 1, 5):
        mat.axvline(x + 0.5, color=GRID, lw=0.6, zorder=0)
    for s in ("top", "right", "left"):
        mat.spines[s].set_visible(False)
    mat.spines["bottom"].set_color(INK2)
    mat.tick_params(colors=INK2, length=0)
    mat.set_title("B  Board pieces each level uses", loc="left", fontsize=9.5, color=INK, pad=4)
    mat.legend(handles=[Rectangle((0, 0), 1, 1, color=BLUE), Rectangle((0, 0), 1, 1, color=CLEAR)],
               labels=["First appearance", "Used again"], loc="lower right",
               bbox_to_anchor=(1.0, 0.995), ncol=2, frameon=False, fontsize=8, handlelength=1.0)
    save(fig, "level-progression")
    plt.close(fig)

    later = [len(lv["pieces"]) for lv in levels if lv["id"] > max(first[p] for p in order if first[p] <= 11)]
    summary = {
        "first_level": first,
        "pieces_by_level_11": sum(1 for p in order if first[p] <= 11),
        "levels_1_11_without_new_piece": [i for i in range(1, 12) if i not in first.values()],
        "last_new_piece": max(first, key=first.get), "last_new_level": max(first.values()),
        "later_pieces_min": min(later), "later_pieces_max": max(later),
        "moves_min": min(lv["moves"] for lv in levels), "moves_max": max(lv["moves"] for lv in levels),
        "super_hard": [lv["id"] for lv in levels if lv["super_hard"]],
    }
    out = ROOT / "out" / "ch02"
    out.mkdir(parents=True, exist_ok=True)
    (out / "progression.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(summary)


if __name__ == "__main__":
    level_progression()
    power_ups()
    if (OUT / "level-042-board.png").exists():
        level_file()
    else:
        print("assets/level-042-board.png is missing: capture it first (see the docstring)")
