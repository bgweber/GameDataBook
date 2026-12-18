"""Figure for Chapter 11: how one event travels from a player's
phone to the places that use it, at a studio's scale on Google Cloud.

    python scripts/figures/ch11_flow.py
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
BLUE, ORANGE, AQUA, PURPLE = "#257de0", "#f47230", "#00b894", "#8e5bd6"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
GEMS = ["#e5484d", "#257de0", "#00b894", "#f2b705"]
FS = 9.0


def tint(c, a):
    rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)])
    return "#" + "".join(f"{int(round(v)):02x}" for v in 255 - (255 - rgb) * a)


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint(color, 0.14), ec=color, lw=1.3, zorder=2))
    ax.text(x + w / 2, y + h - 0.17, title, ha="center", va="top", fontsize=FS + 0.6,
            fontweight="bold", color=INK, zorder=3)
    ax.text(x + w / 2, y + h - 0.45, body, ha="center", va="top", fontsize=FS,
            color=INK, zorder=3, linespacing=1.2)


def arrow(ax, a, b, label=None, side="right", color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.2,
                                 color=color, shrinkA=0, shrinkB=0, zorder=1))
    if label:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx = 0.08 if side == "right" else -0.08
        ax.text(mx + dx, my, label, ha="left" if side == "right" else "right", va="center",
                fontsize=FS - 0.4, color=INK2, style="italic")


def phone(ax, x, y, w, h):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
                                fc="#2b2b2b", ec=INK, lw=1.2, zorder=2))
    sx, sy, sw, sh = x + 0.07, y + 0.2, w - 0.14, h - 0.36
    ax.add_patch(FancyBboxPatch((sx, sy), sw, sh, boxstyle="round,pad=0,rounding_size=0.04",
                                fc="#dff3e4", ec="none", zorder=3))
    rng = np.random.default_rng(3)
    n = 5
    cell = sw / n
    for r in range(n):
        for c in range(n):
            ax.add_patch(Circle((sx + cell * (c + 0.5), sy + 0.08 + cell * (r + 0.5)), cell * 0.36,
                                fc=GEMS[rng.integers(4)], ec="none", zorder=4))
    ax.add_patch(Circle((x + w / 2, y + 0.1), 0.035, fc="#555555", ec="none", zorder=4))


fig = plt.figure(figsize=(6.6, 8.6))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 6.6)
ax.set_ylim(0, 8.6)
ax.axis("off")

R = 6.0   # right edge of the main column of boxes; the margin carries the scores line

# Row 1: the phone and the game server.
phone(ax, 0.45, 6.75, 0.95, 1.6)
ax.text(1.58, 7.95, "A player's phone", fontsize=FS + 0.6, fontweight="bold", color=INK, va="center")
ax.text(1.58, 7.35, "The game batches its events\n(level_end, heartbeat, ...)\nand sends them every minute,\nor later if it's offline",
        fontsize=FS, color=INK, va="center", linespacing=1.2)
box(ax, 4.0, 6.95, R - 4.0, 1.3, "Game server",
    "Purchases, coins,\nlives, and sign-ins,\nsent server to server", ORANGE)

# Row 2: the collector.
cx, cw = 1.2, 3.9
box(ax, cx, 5.45, cw, 1.0, "Collector",
    "Checks each event against its contract,\nstamps the server time, and publishes it", BLUE)
arrow(ax, (0.92, 6.75), (1.7, 6.45))
ax.text(0.15, 6.55, "HTTPS,\nseconds", fontsize=FS - 0.4, color=INK2, style="italic", va="center")
arrow(ax, (5.0, 6.95), (4.6, 6.45))

# Row 3: Pub/Sub.
box(ax, cx, 4.2, cw, 0.85, "Pub/Sub", "Holds every event until a reader takes it", BLUE)
arrow(ax, (cx + cw / 2, 5.45), (cx + cw / 2, 5.05))

# Row 4: bronze, two writers.
bw = 2.75
box(ax, 0.15, 2.75, bw, 1.0, "Bronze in Cloud Storage",
    "Parquet files, one folder\nper event and arrival day", PURPLE)
box(ax, R - bw, 2.75, bw, 1.0, "Bronze in BigQuery",
    "Written by a BigQuery\nsubscription or Dataflow", PURPLE)
arrow(ax, (2.15, 4.2), (1.52, 3.75))
arrow(ax, (4.15, 4.2), (4.63, 3.75))
ax.text(3.15, 3.95, "streamed,\nminutes", ha="center", va="center", fontsize=FS - 0.4,
        color=INK2, style="italic")

# Row 5: dbt builds silver and gold.
box(ax, cx, 1.35, cw, 1.0, "Silver and gold in BigQuery",
    "dbt runs the same SQL as the laptop pipeline,\nreading a window of recent arrivals", AQUA)
arrow(ax, (1.52, 2.75), (2.15, 2.35))
arrow(ax, (4.63, 2.75), (4.15, 2.35))
ax.text(3.15, 2.55, "daily batch", ha="center", va="center", fontsize=FS - 0.4,
        color=INK2, style="italic")

# Row 6: destinations.
dw, dh, dy = 1.38, 0.78, 0.12
dests = [("Analysts", "notebooks, SQL"), ("Dashboards", "daily metrics"),
         ("Alerts", "when a metric\ndrops"), ("Models", "Vertex AI,\nBigQuery ML")]
x0 = 0.15
gap = (R - x0 - 4 * dw) / 3
for i, (title, body) in enumerate(dests):
    x = x0 + i * (dw + gap)
    ax.add_patch(FancyBboxPatch((x, dy), dw, dh, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="white", ec=INK2, lw=1.1, zorder=2))
    ax.text(x + dw / 2, dy + dh - 0.15, title, ha="center", va="top", fontsize=FS + 0.3,
            fontweight="bold", color=INK, zorder=3)
    ax.text(x + dw / 2, dy + dh - 0.42, body, ha="center", va="top", fontsize=FS - 0.4,
            color=INK2, zorder=3, linespacing=1.1)
    arrow(ax, (cx + cw * (i + 0.5) / 4, 1.35), (x + dw / 2, dy + dh))

# Scores go back to the game: out of Models, up the margin, into the server.
xs = 6.3
ym, yg = dy + dh / 2, 7.6
ax.plot([R, xs, xs], [ym, ym, yg], color=ORANGE, lw=1.2, ls=(0, (4, 2)), zorder=1)
ax.add_patch(FancyArrowPatch((xs, yg), (R, yg), arrowstyle="-|>", mutation_scale=10, lw=1.2,
                             color=ORANGE, shrinkA=0, shrinkB=0, zorder=1))
ax.text(xs + 0.12, 4.0, "Scores the server reads, as a table", rotation=90, ha="center",
        va="center", fontsize=FS - 0.4, color=ORANGE, style="italic")

OUT.mkdir(exist_ok=True)
fig.savefig(OUT / "scale-event-flow.png", dpi=200, facecolor="white")
fig.savefig(OUT / "scale-event-flow.svg", facecolor="white")
