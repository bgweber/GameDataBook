"""Figures for Chapter 5, Telemetry Design.

Writes four figures to assets/, as PNG and SVG:

- event-path: how an event travels from the game to storage
- count-vs-typed: a generic count table next to a named table
- attempt-events: the events of one level attempt, by sender
- heartbeat-sessions: sessions derived from heartbeat gaps
  (illustrative data)

    python scripts/figures/ch05_figures.py
"""
import pathlib

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def tint(hex_color, amount):
    """Mix a color with white; amount 0 is white, 1 the color."""
    rgb = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)])
    mixed = 255 - (255 - rgb) * amount
    return "#" + "".join(f"{int(round(v)):02x}" for v in mixed)


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.5,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "none"})


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, title, body, color, dashed=False):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
        fc=tint(color, 0.12), ec=color, lw=1.4,
        ls=(0, (4, 2.5)) if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.2, title, ha="center", va="top",
            fontsize=10.8, fontweight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.55, body, ha="center", va="top",
            fontsize=8.8, color=INK, linespacing=1.3)


def arrow(ax, start, end, label=None, color=INK2, dashed=False,
          label_xy=None, ha="center", rad=0.0):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=10, lw=1.2,
        color=color, ls=(0, (3, 2)) if dashed else "-",
        connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        lx, ly = label_xy or ((start[0] + end[0]) / 2,
                              (start[1] + end[1]) / 2 + 0.12)
        ax.text(lx, ly, label, ha=ha, va="bottom", fontsize=9.0,
                color=INK2, linespacing=1.2)


def event_path():
    fig = plt.figure(figsize=(6.6, 3.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.15, 13.35); ax.set_ylim(-0.1, 7.3); ax.axis("off")

    box(ax, 0.1, 4.1, 3.5, 1.5, "Game client",
        "builds and queues events,\nsends batches, retries", BLUE)
    box(ax, 0.1, 0.2, 3.5, 1.5, "Game server",
        "purchases, coins,\nsign-ins, experiments", ORANGE)
    box(ax, 4.8, 2.1, 3.6, 1.9, "Collector",
        "adds server time and\ncountry, checks each\n"
        "event against its contract", INK2)
    box(ax, 9.6, 4.1, 3.5, 1.5, "Bronze",
        "raw events, appended\nby date and hour", INK2)
    box(ax, 9.6, 0.2, 3.5, 1.5, "Quarantine",
        "events that failed,\nwith the reason", ORANGE, dashed=True)
    box(ax, 4.8, 5.5, 3.6, 1.5, "Event contracts",
        "one YAML file per event:\nfields, types, meanings", AQUA)

    arrow(ax, (3.6, 4.6), (4.8, 3.6), "client events\nover HTTPS",
          label_xy=(3.75, 4.75), ha="left")
    arrow(ax, (3.6, 1.2), (4.8, 2.5), "server\nevents",
          label_xy=(4.25, 1.15), ha="left")
    arrow(ax, (8.4, 3.6), (9.6, 4.6), "valid",
          label_xy=(8.95, 4.25), ha="right")
    arrow(ax, (8.4, 2.5), (9.6, 1.2), "invalid",
          label_xy=(8.85, 1.45), ha="right")
    ax.add_patch(FancyBboxPatch(
        (9.75, 2.35), 3.2, 1.0, boxstyle="round,pad=0,rounding_size=0.1",
        fc="white", ec=INK2, lw=1.0))
    ax.text(11.35, 2.85, "silver and gold tables\n(Chapter 8)",
            ha="center", va="center", fontsize=9.0, color=INK)
    arrow(ax, (11.35, 4.1), (11.35, 3.35), color=INK2)

    # Contracts feed the client's code and the collector's checks.
    arrow(ax, (4.8, 6.25), (3.6, 5.3), color=AQUA, dashed=True)
    ax.text(3.6, 6.35, "generated code", ha="right", va="center",
            fontsize=9.0, color=AQUA)
    arrow(ax, (6.6, 5.5), (6.6, 4.0), color=AQUA, dashed=True)
    ax.text(6.75, 4.75, "validation", va="center", fontsize=9.0,
            color=AQUA)

    # The MMP's attribution callback arrives at the server.
    ax.add_patch(FancyBboxPatch(
        (0.1, 2.45), 1.5, 0.9, boxstyle="round,pad=0,rounding_size=0.1",
        fc="white", ec=INK2, lw=1.0))
    ax.text(0.85, 2.9, "MMP", ha="center", va="center", fontsize=10.2,
            fontweight="bold", color=INK)
    arrow(ax, (0.85, 2.45), (0.85, 1.7), color=INK2)
    ax.text(1.05, 2.07, "attribution callback", va="center",
            fontsize=9.0, color=INK2)
    save(fig, "event-path")


def table(ax, x, y, cols, rows, widths, header_color, row_h=0.42,
          highlight=None, highlight_color=None):
    """Draws a small table with its top-left corner at (x, y)."""
    total = sum(widths)
    ax.add_patch(plt.Rectangle((x, y - row_h), total, row_h,
                               fc=tint(header_color, 0.25), ec="none"))
    cx = x
    for c, w in zip(cols, widths):
        ax.text(cx + 0.08, y - row_h / 2, c, va="center", fontsize=8.6,
                family="DejaVu Sans Mono", fontweight="bold", color=INK)
        cx += w
    for i, r in enumerate(rows):
        ry = y - row_h * (i + 2)
        if highlight is not None and i in highlight:
            ax.add_patch(plt.Rectangle((x, ry), total, row_h,
                                       fc=tint(highlight_color, 0.14),
                                       ec="none"))
        ax.plot([x, x + total], [ry + row_h, ry + row_h], color=GRID,
                lw=0.8)
        cx = x
        for v, w in zip(r, widths):
            ax.text(cx + 0.08, ry + row_h / 2, v, va="center",
                    fontsize=8.6, family="DejaVu Sans Mono", color=INK)
            cx += w
    bottom = y - row_h * (len(rows) + 1)
    ax.plot([x, x + total], [bottom, bottom], color=INK2, lw=0.8)
    return bottom


def count_vs_typed():
    fig = plt.figure(figsize=(6.6, 3.7))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.1, 13.2); ax.set_ylim(0, 7.4); ax.axis("off")
    h = 0.42

    ax.text(0.1, 7.3, "A  One generic table for every game",
            fontsize=12.0, fontweight="bold", color=INK, va="top")
    cols = ["game_id", "kingdom", "phylum", "class", "int1", "int2",
            "float1"]
    widths = [1.45, 1.35, 1.2, 1.55, 0.85, 0.85, 1.4]
    rows = [
        ["5000123", "level", "end", "success", "4", "3", "18250.0"],
        ["5000123", "level", "end", "boosters", "1", "0", ""],
        ["5000077", "poker", "hand", "played", "250", "1", ""],
        ["5000123", "level", "start", "", "12", "", ""],
    ]
    top = 6.75
    bottom = table(ax, 0.1, top, cols, rows, widths, INK2,
                   highlight={0, 1}, highlight_color=ORANGE)
    x_end = 0.1 + sum(widths)
    ax.plot([x_end + 0.15] * 2, [top - 3 * h + 0.04, top - h - 0.04],
            color=ORANGE, lw=1.8, solid_capstyle="butt")
    ax.text(x_end + 0.3, top - 2 * h, "one level end,\nsent as two rows",
            va="center", fontsize=9.0, color=ORANGE)
    ax.text(0.1, bottom - 0.15,
            "What int1, int2, and float1 mean isn't in the table. It "
            "lives with each\ngame team, in a spreadsheet or the game's "
            "code.", va="top", fontsize=9.0, color=INK2)

    ax.annotate("", xy=(3.0, 2.75), xytext=(3.0, 3.55),
                arrowprops=dict(arrowstyle="-|>", color=AQUA, lw=1.6,
                                mutation_scale=12))
    ax.text(3.25, 3.15, "a pipeline, driven by event contracts, "
            "writes one named table per event", va="center",
            fontsize=9.0, color=INK)

    ax.text(0.1, 2.55, "B  A named table for one kind of event",
            fontsize=12.0, fontweight="bold", color=INK, va="top")
    cols = ["level_id", "result", "moves_remaining", "score",
            "hammers_used"]
    widths = [1.45, 1.35, 2.75, 1.4, 2.2]
    rows = [["12", "win", "4", "18250", "1"]]
    bottom = table(ax, 0.1, 2.0, cols, rows, widths, AQUA)
    ax.text(0.1, bottom - 0.15,
            "Typed columns with real names, one row per level end, and "
            "every value of\nresult defined in the contract.", va="top",
            fontsize=9.0, color=INK2)
    save(fig, "count-vs-typed")


def attempt_events():
    fig = plt.figure(figsize=(6.6, 2.95))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 13.2); ax.set_ylim(-3.2, 2.75); ax.axis("off")

    def tx(seconds):
        return 1.8 + seconds * (9.2 / 214)

    ax.plot([tx(-6), tx(220)], [0, 0], color=INK2, lw=1.0)
    for t in (0, 60, 120, 180, 214):
        ax.plot([tx(t)] * 2, [-0.07, 0.07], color=INK2, lw=1.0)
        ax.text(tx(t), -0.18, f"{t} s", ha="center", va="top", zorder=5,
                bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"),
                fontsize=8.4, color=INK2)
    ax.text(0.1, 1.0, "Client", fontsize=10.8, fontweight="bold",
            color=BLUE, va="center")
    ax.text(0.1, -1.2, "Server", fontsize=10.8, fontweight="bold",
            color=ORANGE, va="center")

    def event(t, height, name, detail, color, ha="center"):
        x = tx(t)
        ax.plot([x, x], [0, height], color=color, lw=1.3)
        ax.plot([x], [height], "o", ms=5, color=color)
        lines = detail.count("\n") + 1 if detail else 0
        if height > 0:
            if detail:
                ax.text(x, height + 0.16, detail, ha=ha, va="bottom",
                        fontsize=8.6, color=INK2, linespacing=1.2)
            ax.text(x, height + 0.2 + 0.3 * lines, name, ha=ha,
                    va="bottom", fontsize=9.4, family="DejaVu Sans Mono",
                    fontweight="bold", color=INK)
        else:
            ax.text(x, height - 0.16, name, ha=ha, va="top",
                    fontsize=9.4, family="DejaVu Sans Mono",
                    fontweight="bold", color=INK)
            ax.text(x, height - 0.5, detail, ha=ha, va="top",
                    fontsize=8.6, color=INK2, linespacing=1.2)

    event(0, 1.5, "level_start", "level 12, attempt 3", BLUE, ha="left")
    event(95, 1.5, "booster_used", "hammer, at move 11", BLUE)
    event(203, 1.5, "extra_moves_offered", "response: declined", BLUE,
          ha="right")
    event(214, 0.75, "level_end", "out_of_moves", BLUE, ha="left")
    event(214, -1.0, "lives_changed",
          "reason: level_lost,\n4 lives left", ORANGE, ha="right")
    event(95, -1.0, "inventory_changed",
          "reason: used, with the\nhammers left", ORANGE)
    for t in (60, 120, 180):
        ax.plot([tx(t)], [0.32], marker="v", ms=5, color=BLUE)
    ax.text(tx(150), 0.55, "heartbeat every 60 s", ha="center",
            va="bottom", fontsize=8.6, color=INK2)
    ax.text(6.6, -3.1, "The attempt's events share its attempt_id "
            "(as ref_id in the server's events),\nso the attempt joins back "
            "together exactly. Only a lost or quit attempt costs a life.", ha="center",
            va="bottom", fontsize=9.1, color=INK)
    save(fig, "attempt-events")


# Illustrative heartbeat data for one install's day, as
# (start, end) in hours. Heartbeats run every minute inside each
# burst of play.
PLAY = [(7.15, 7.42), (12.50, 12.70), (12.97, 13.17),
        (18.00, 18.33), (19.00, 19.50), (22.25, 22.66)]


def heartbeats():
    beats = []
    for start, end in PLAY:
        beats.extend(np.arange(start, end + 1e-9, 1 / 60))
    return np.array(beats)


def sessions(beats, gap_minutes):
    gaps = np.diff(beats) * 60
    return 1 + int((gaps > gap_minutes).sum())


def heartbeat_sessions():
    beats = heartbeats()
    fig, (a, b) = plt.subplots(
        2, 1, figsize=(6.6, 4.1), gridspec_kw={"height_ratios": [1, 1.25],
                                              "hspace": 0.8})
    fig.subplots_adjust(left=0.1, right=0.95, top=0.9, bottom=0.13)

    a.set_xlim(6, 24); a.set_ylim(0, 1.5)
    a.vlines(beats, 0.2, 0.65, color=BLUE, lw=0.6)
    gaps = np.diff(beats) * 60
    starts = [beats[0]] + list(beats[1:][gaps > 30])
    ends = list(beats[:-1][gaps > 30]) + [beats[-1]]
    for i, (s, e) in enumerate(zip(starts, ends), start=1):
        a.add_patch(plt.Rectangle((s, 0.1), e - s, 0.65,
                                  fc=tint(BLUE, 0.15), ec="none",
                                  zorder=0))
        a.text((s + e) / 2, 0.85, str(i), ha="center", va="bottom",
               fontsize=9.6, fontweight="bold", color=INK)
    for x, label in [(12.835, "16 min"), (18.67, "40 min")]:
        a.text(x, 1.3, label, ha="center", va="center", fontsize=8.6,
               color=ORANGE)
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.set_xticks(range(6, 25, 3))
    a.set_xticklabels([f"{h}:00" for h in range(6, 25, 3)])
    a.set_title("A  One install's heartbeats, and its sessions at a "
                "30-minute gap", loc="left", fontsize=11.4,
                fontweight="bold", color=INK)

    thresholds = np.arange(2, 121)
    counts = [sessions(beats, t) for t in thresholds]
    b.step(thresholds, counts, where="post", color=BLUE, lw=2)
    for t in (15, 30, 60):
        n = sessions(beats, t)
        b.plot([t], [n], "o", color=INK, ms=4, zorder=3)
        b.text(t + 2, n + 0.25, f"{t} min: {n}", fontsize=9.0,
               color=INK)
    b.set_xlim(0, 120); b.set_ylim(0, 8.5)
    b.set_xticks([0, 15, 30, 60, 90, 120])
    b.set_yticks([0, 2, 4, 6, 8])
    b.grid(axis="y", color=GRID); b.set_axisbelow(True)
    b.set_xlabel("Gap that starts a new session (minutes)")
    b.set_ylabel("Sessions")
    b.set_title("B  The session count depends on the gap you choose",
                loc="left", fontsize=11.4, fontweight="bold", color=INK)
    fig.text(0.99, 0.01, "Illustrative data", ha="right", va="bottom",
             fontsize=8.4, color=INK2, style="italic")
    save(fig, "heartbeat-sessions")


if __name__ == "__main__":
    style()
    event_path()
    count_vs_typed()
    attempt_events()
    heartbeat_sessions()
