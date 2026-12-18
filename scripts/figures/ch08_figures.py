"""Figures for Chapter 8, The Lake.

Writes six figures to assets/, as PNG and SVG:

- lake-gap: where raw events lived and where analysts could query them,
  at Microsoft Studios around 2013, EA in 2016, and Zynga in 2018
- bf1-timeline: the Battlefield 1 open beta and launch, from public dates
- lake-shifts: the three shifts that closed the gap, on a timeline
- storage-compute: storage and compute together, and apart
- lake-layers: Gem Garden's bronze, silver, and gold layers
- late-arrivals: how late client events land, and what closing a day at
  midnight does to DAU (from code/ch08/pipeline.py on the messy copy of
  the reference lake)

    python scripts/figures/ch08_figures.py
"""
import json
import pathlib
from datetime import date

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RESULTS = ROOT / "out" / "ch08"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 9.2


def tint(hex_color, amount):
    """Mix a color with white; amount 0 is white, 1 the color."""
    rgb = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)])
    mixed = 255 - (255 - rgb) * amount
    return "#" + "".join(f"{int(round(v)):02x}" for v in mixed)


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.0,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "none"})


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


class Box:
    """A box drawn with no pad, so its edges are exactly where they look."""

    def __init__(self, ax, x, y, w, h, title, body="", color=INK2,
                 dashed=False, fill=0.12, title_fs=FS + 0.6, body_fs=FS - 0.4,
                 lw=1.4, bold=True):
        self.x, self.y, self.w, self.h = x, y, w, h
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.1",
            fc=tint(color, fill), ec=color, lw=lw, zorder=2,
            ls=(0, (4, 2.5)) if dashed else "-"))
        if body:
            ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top",
                    fontsize=title_fs, fontweight="bold" if bold else "normal",
                    color=INK, zorder=3)
            ax.text(x + w / 2, y + h - 0.52, body, ha="center", va="top",
                    fontsize=body_fs, color=INK, linespacing=1.25, zorder=3)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                    fontsize=title_fs, fontweight="bold" if bold else "normal",
                    color=INK, zorder=3, linespacing=1.2)

    @property
    def left(self):
        return (self.x, self.y + self.h / 2)

    @property
    def right(self):
        return (self.x + self.w, self.y + self.h / 2)

    @property
    def top(self):
        return (self.x + self.w / 2, self.y + self.h)

    @property
    def bottom(self):
        return (self.x + self.w / 2, self.y)


def arrow(ax, a, b, color=INK2, lw=1.4, dashed=False, rad=0.0):
    ax.add_patch(FancyArrowPatch(
        a, b, arrowstyle="-|>", mutation_scale=11, lw=lw, color=color,
        ls=(0, (3, 2)) if dashed else "-", shrinkA=0, shrinkB=0,
        connectionstyle=f"arc3,rad={rad}", zorder=1))


def stage_title(ax, x, y, text):
    ax.text(x, y, text, ha="left", va="center", fontsize=FS + 1.4,
            fontweight="bold", color=INK)


def bracket(ax, x0, x1, y, text, color=AQUA):
    """A bracket under boxes from x0 to x1, with a label below it."""
    ax.plot([x0, x0, x1, x1], [y + 0.12, y, y, y + 0.12], color=color, lw=1.4)
    ax.text((x0 + x1) / 2, y - 0.1, text, ha="center", va="top",
            fontsize=FS - 0.2, color=color, fontweight="bold")


# 1. The gap between where raw events lived and where analysts worked.
def lake_gap():
    fig = plt.figure(figsize=(6.6, 8.2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14.2); ax.set_ylim(0, 17.65); ax.axis("off")
    widths = [1.9, 3.15, 3.45, 4.1]
    gap = 0.38
    xs = [0.15]
    for w in widths[:-1]:
        xs.append(xs[-1] + w + gap)
    hot = {"fill": 0.2, "lw": 2.0}

    def row(y0, specs, h=2.55):
        boxes = []
        for x, w, (title, body, color, kw) in zip(xs, widths, specs):
            boxes.append(Box(ax, x, y0, w, h, title, body, color, **kw))
        for a, b in zip(boxes, boxes[1:]):
            arrow(ax, a.right, b.left)
        return boxes

    def notes(b, y, lake_note):
        bracket(ax, b[3].x, b[3].x + b[3].w, y, "what analysts could query")
        ax.text(b[1].x + b[1].w / 2, y - 0.1, lake_note, ha="center", va="top",
                fontsize=FS - 0.2, color=INK2)

    stage_title(ax, 0.15, 17.1, "1. Microsoft Studios, around 2013")
    b = row(13.75, [
        ("Games", "Xbox One\nlaunch\ntitles", BLUE, {}),
        ("Cosmos", "raw events staged\nas delimited text;\nbatch jobs only", INK2, {}),
        ("Bottleneck", "loading tables took\nwork from several\nengineering teams;\nlineage by hand",
         ORANGE, hot),
        ("SQL Server", "tables built for\nanalysts; where user\nresearch and analytics\nworked", AQUA, {}),
    ])
    notes(b, 13.45, "complete, but out\nof analysts' reach")

    stage_title(ax, 0.15, 11.45, "2. Electronic Arts, 2016: the Battlefield 1 beta")
    b = row(8.1, [
        ("Games", "13.2 million\nbeta\nplayers", BLUE, {}),
        ("Pond", "Hadoop and Hive:\nall raw telemetry;\nbatch HiveQL, not\ninteractive", INK2, {}),
        ("Bottleneck", "analytics writes\nthe HiveQL; a\nseparate team\nreviews and\npromotes it",
         ORANGE, hot),
        ("SQL data warehouse", "daily aggregates by\ngame, date, and\nplayer, for analysts\nand data scientists",
         AQUA, {}),
    ])
    notes(b, 7.8, "the match-level events\nmatchmaking needed")

    stage_title(ax, 0.15, 5.8, "3. Zynga, 2018: the raw table inside the warehouse")
    games = Box(ax, xs[0], 2.45, widths[0], 2.55, "Games", "dozens of\ngames,\none table", BLUE)
    wx0, wx1 = xs[1], xs[3] + widths[3]
    ax.add_patch(FancyBboxPatch((wx0, 2.45), wx1 - wx0, 2.55,
                                boxstyle="round,pad=0,rounding_size=0.1",
                                fc=tint(INK2, 0.06), ec=INK2, lw=1.4, zorder=2))
    ax.text((wx0 + wx1) / 2, 2.45 + 2.55 - 0.16, "Vertica warehouse, where analysts worked",
            ha="center", va="top", fontsize=FS + 0.6, fontweight="bold", color=INK, zorder=3)
    count = Box(ax, wx0 + 0.25, 2.7, 5.6, 1.7, "Count table",
                "every event from every game,\nbut only a few weeks of it",
                ORANGE, **hot)
    aggs = Box(ax, wx0 + 6.3, 2.7, wx1 - wx0 - 6.55, 1.7, "Aggregates",
               "daily\nsummaries", AQUA)
    arrow(ax, games.right, (wx0, games.right[1]))
    arrow(ax, count.right, aggs.left)
    ax.text((wx0 + wx1) / 2, 2.15, "reachable, but short on history, and slow with "
            "every analyst on one table",
            ha="center", va="top", fontsize=FS - 0.2, color=INK2)

    ax.text(7.1, 0.75,
            "Stages 1 and 2: complete raw data that analysts couldn't reach.\n"
            "Stage 3: raw data they could reach, but not for long.",
            ha="center", va="center", fontsize=FS, color=INK, style="italic",
            linespacing=1.4)
    save(fig, "lake-gap")


# 2. Battlefield 1's beta and launch, from public dates.
def bf1_timeline():
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    fig.subplots_adjust(left=0.03, right=0.97, top=0.97, bottom=0.17)
    d = lambda m, day: date(2016, m, day)
    ax.set_xlim(d(8, 8), d(10, 28)); ax.set_ylim(0, 4.2)
    ax.spines[["left", "top", "right"]].set_visible(False)
    ax.set_yticks([])
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.tick_params(axis="x", labelsize=FS)

    ax.axvspan(d(8, 30), d(9, 8), ymin=0, ymax=0.62, color=tint(BLUE, 0.25), lw=0)
    ax.text(d(9, 3) + (d(9, 4) - d(9, 3)) / 2, 1.55, "open beta\n13.2 million\nplayers",
            ha="center", va="center", fontsize=FS - 0.2, color=INK, fontweight="bold")
    marks = [
        (d(8, 15), 3.35, "beta announced"),
        (d(8, 30), 2.85, "Insiders\nstart early"),
        (d(9, 15), 3.35, "EA reports 13.2 million\nplayers, its biggest beta"),
        (d(10, 21), 3.35, "launch"),
    ]
    for x, y, label in marks:
        ax.plot([x, x], [0, y - 0.25], color=INK2, lw=1.0)
        ax.text(x, y, label, ha="center", va="bottom" if "\n" not in label else "center",
                fontsize=FS - 0.2, color=INK)
    ax.plot([d(10, 21)], [0], marker="o", color=ORANGE, ms=7, clip_on=False, zorder=3)
    ax.add_patch(FancyArrowPatch((mdates.date2num(d(9, 8)), 0.75), (mdates.date2num(d(10, 21)), 0.75),
                                 arrowstyle="-|>", mutation_scale=11, lw=1.6, color=ORANGE,
                                 shrinkA=0, shrinkB=0))
    ax.text(d(9, 16), 0.95,
            "43 days from the beta's last day\n"
            "to launch: get its match data to\n"
            "the analysts, then tune matchmaking",
            ha="left", va="bottom", fontsize=FS - 0.2, color=ORANGE, fontweight="bold",
            linespacing=1.25)
    save(fig, "bf1-timeline")


# 3. The three shifts that closed the gap.
def lake_shifts():
    fig, ax = plt.subplots(figsize=(6.6, 6.0))
    fig.subplots_adjust(left=0.025, right=0.975, top=0.99, bottom=0.06)
    H, G = 2.4, 0.25
    ax.set_xlim(2007.2, 2027.0); ax.set_ylim(-0.1, 4 * H + 3 * G + 0.05)
    ax.spines[["left", "top", "right"]].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks(range(2008, 2027, 2))
    ax.tick_params(axis="x", labelsize=FS)
    names = [("Where this chapter's stories happened", INK2),
             ("1. Interactive compute on the lake", BLUE),
             ("2. Storage separate from compute", AQUA),
             ("3. Catalogs and lineage", ORANGE)]
    lanes = []
    for i, (label, color) in enumerate(names):
        y = (3 - i) * (H + G)
        lanes.append(y)
        ax.add_patch(plt.Rectangle((2007.2, y), 19.8, H, fc=tint(color, 0.08), ec="none"))
        ax.text(2007.4, y + H - 0.22, label, ha="left", va="center", fontsize=FS + 0.4,
                fontweight="bold", color=color if color != INK2 else INK)

    def mark(x, lane, text, color, below=False, ha="center"):
        y = lanes[lane] + 0.95
        ax.plot([x], [y], marker="o", ms=6.5, color=color, zorder=3)
        ax.text(x, y - 0.25 if below else y + 0.25, text, ha=ha,
                va="top" if below else "bottom", fontsize=FS - 0.4, color=INK,
                linespacing=1.15)

    mark(2013, 0, "Microsoft\nStudios", INK2)
    mark(2016, 0, "EA, Battlefield 1\nbeta", INK2)
    mark(2018, 0, "Zynga's\ncount table", INK2, ha="left")
    mark(2008, 1, "Hive: SQL\non Hadoop", BLUE, ha="left")
    mark(2010, 1, "Spark open\nsourced", BLUE, below=True)
    mark(2013, 1, "Databricks\nfounded", BLUE)
    mark(2017, 1, "Riot and Zynga\non Databricks", BLUE, below=True)
    mark(2023, 1, "EA moves its ETL\nto Spark on EMR", BLUE)
    mark(2019.9, 2, "Redshift RA3:\nmanaged storage", AQUA, ha="right")
    mark(2020.9, 2, "Zynga moves\nto RA3", AQUA, below=True, ha="left")
    mark(2008, 3, "Hive\nMetastore", ORANGE, ha="left")
    mark(2023, 3, "EA: Glue\ncatalog", ORANGE, below=True, ha="right")
    mark(2024.45, 3, "Unity Catalog\nopen sourced", ORANGE, ha="center")
    mark(2026.3, 3, "DuckLake\n1.0", ORANGE, below=True, ha="right")
    save(fig, "lake-shifts")


def node(ax, x, y, w, h, label, color):
    Box(ax, x, y, w, h, label, "", color, title_fs=FS - 0.2, bold=False)


# 4. Storage and compute together, and apart.
def storage_compute():
    fig = plt.figure(figsize=(6.6, 5.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14.2); ax.set_ylim(0, 12.0); ax.axis("off")

    stage_title(ax, 0.15, 11.5, "1. Together: each node holds data and does the work")
    for i in range(6):
        x = 0.35 + i * 1.3
        dashed = i >= 4
        ax.add_patch(FancyBboxPatch((x, 7.75), 1.1, 3.0, boxstyle="round,pad=0,rounding_size=0.1",
                                    fc="white", ec=INK2, lw=1.2, ls=(0, (4, 2.5)) if dashed else "-"))
        node(ax, x + 0.15, 9.35, 0.8, 1.15, "CPU", BLUE)
        node(ax, x + 0.15, 7.95, 0.8, 1.15, "disk", AQUA)
        ax.plot([x + 0.55, x + 0.55], [9.05, 9.4], color=INK2, lw=1.2, zorder=1)
    ax.text(8.35, 9.25, "the dashed nodes:\ntwice the history\nmeans twice the\nnodes, used or not",
            ha="left", va="center", fontsize=FS, color=INK)
    ax.text(0.35, 7.1, "A warehouse like Zynga's Vertica cluster grows in whole nodes, so keeping "
            "a raw table's history\nis a hardware bill. The count table kept a few weeks.",
            ha="left", va="center", fontsize=FS - 0.2, color=INK2)

    stage_title(ax, 0.15, 5.75, "2. Apart: one copy of the data, compute sized to the work")
    engines = [("SQL\nwarehouse", 0.35), ("Spark\njobs", 3.25), ("A laptop\nwith DuckDB", 6.15)]
    boxes = []
    for label, x in engines:
        b = Box(ax, x, 3.55, 2.5, 1.55, label, "", BLUE, title_fs=FS)
        boxes.append(b)
    store = Box(ax, 0.35, 0.85, 8.3, 1.45, "Object storage", "Parquet files: years of history, "
                "priced by the gigabyte", AQUA)
    for b in boxes:
        arrow(ax, b.bottom, (b.bottom[0], store.y + store.h), color=INK2)
        arrow(ax, (b.bottom[0] + 0.3, store.y + store.h), (b.bottom[0] + 0.3, b.y), color=INK2)
    ax.text(9.1, 3.0, "keeping more history\ncosts storage only;\n"
            "compute starts and\nstops with the work,\nand several engines\nread the same files",
            ha="left", va="center", fontsize=FS, color=INK)
    save(fig, "storage-compute")


# 5. Gem Garden's lake.
def lake_layers():
    fig = plt.figure(figsize=(6.6, 3.95))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14.2); ax.set_ylim(2.8, 11.3); ax.axis("off")

    src = Box(ax, 0.2, 9.45, 4.0, 1.6, "Collector or simulator",
              "writes each event as it\narrives (Chapters 4 and 7)", INK2)
    truth = Box(ax, 9.95, 9.45, 4.05, 1.6, "Truth tables",
                "the simulator's answers;\nfor grading only", INK2, dashed=True)

    col_w, top, h = 4.3, 8.55, 4.2
    xs = [0.2, 4.95, 9.7]
    layers = [
        ("Bronze", "what arrived, untouched",
         ["one folder per event", "8 events, as sent", "partitioned by the day",
          "each event arrived", "never edited; the place", "to rebuild everything from"], INK2),
        ("Silver", "one row per event",
         ["duplicates removed", "payload as columns", "partitioned by the day",
          "each event happened", "plus sessions and", "attempts, consent on", "every row"], BLUE),
        ("Gold", "answers, by day or player",
         ["daily: installs, DAU,", "sessions, attempts, revenue", "levels: attempts and",
          "win rates", "installs: one row per", "install, source to revenue"], ORANGE),
    ]
    boxes = []
    for x, (name, sub, lines, color) in zip(xs, layers):
        b = Box(ax, x, top - h, col_w, h, name, sub + "\n\n" + "\n".join(lines), color,
                title_fs=FS + 2.0, body_fs=FS)
        boxes.append(b)
    arrow(ax, src.bottom, (src.bottom[0], top))
    for a, b in zip(boxes, boxes[1:]):
        arrow(ax, (a.x + a.w, top - 1.4), (b.x, top - 1.4))
    arrow(ax, (truth.bottom[0], truth.y), (truth.bottom[0], top), dashed=True)
    ax.text(truth.bottom[0] + 0.15, (truth.y + top) / 2, "checks", ha="left", va="center",
            fontsize=FS - 0.2, color=INK2)

    readers = [
        "Read by: the pipeline,\nand audits",
        "Read by: analysts and\ndata scientists, models",
        "Read by: dashboards\n(Ch 9), difficulty (Ch 18)",
    ]
    for x, text in zip(xs, readers):
        ax.text(x + col_w / 2, top - h - 0.25, text, ha="center", va="top",
                fontsize=FS, color=INK)
    ax.text(7.1, 3.15, "lake/{bronze,silver,gold}/ as Parquet, queried with DuckDB",
            ha="center", va="center", fontsize=FS - 0.2, color=INK2, family="DejaVu Sans Mono")
    save(fig, "lake-layers")


# 6. Late events, from the pipeline's run on the messy copy.
def late_arrivals():
    path = RESULTS / "pipeline_lake_ref_messy.json"
    if not path.exists():
        path = RESULTS / "pipeline_lake_messy.json"
    r = json.loads(path.read_text())["lateness"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 5.6), gridspec_kw={"height_ratios": [1, 1.15]})
    fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.1, hspace=0.62)

    share = r["share_by_days_late"]
    days = list(range(8))
    vals = [share.get(str(d), 0.0) * 100 for d in days]
    labels = ["same\nday"] + [str(d) for d in range(1, 7)] + ["7 or\nmore"]
    bars = a1.bar(days, vals, color=[AQUA] + [ORANGE] * 7, width=0.7)
    a1.set_yscale("log")
    a1.set_ylim(0.001, 300)
    a1.set_yticks([0.001, 0.01, 0.1, 1, 10, 100], ["0.001", "0.01", "0.1", "1", "10", "100"])
    a1.minorticks_off()
    a1.set_xticks(days, labels, fontsize=FS - 0.2)
    a1.set_ylabel("% of client events", fontsize=FS)
    a1.set_xlabel("days between the day an event happened and the day it arrived", fontsize=FS)
    for b, v in zip(bars, vals):
        if v > 0:
            a1.text(b.get_x() + b.get_width() / 2, v * 1.35,
                    f"{v:.1f}%" if v >= 1 else (f"{v:.2f}%" if v >= 0.01 else f"{v:.3f}%"),
                    ha="center", va="bottom", fontsize=FS - 0.6, color=INK)
    a1.set_title("A. How late client events arrive", loc="left", fontsize=FS + 1.2,
                 fontweight="bold", color=INK)

    # Days with play only from a few stragglers (the simulation's last
    # day) are left out; one late event there swings the percentage.
    peak = max(d["final"] for d in r["daily"])
    daily = [d for d in r["daily"] if d["final"] >= 0.05 * peak]
    x = np.arange(1, len(daily) + 1)
    for key, color, label in [("day0", ORANGE, "closed at midnight"),
                              ("day1", BLUE, "closed one day later"),
                              ("day3", AQUA, "closed three days later")]:
        under = [100 * (1 - d[key] / d["final"]) for d in daily]
        a2.plot(x, under, color=color, lw=1.6, label=label)
    a2.legend(frameon=False, fontsize=FS - 0.2, loc="upper center", ncol=3,
              handlelength=1.4, columnspacing=1.2)
    a2.set_xlim(1, len(daily))
    a2.set_ylim(0, 1.45)
    a2.set_xlabel("day of the simulation", fontsize=FS)
    a2.set_ylabel("DAU undercount (%)", fontsize=FS)
    a2.grid(axis="y", color=GRID, lw=0.8)
    a2.set_title("B. DAU as first reported, against the final count", loc="left",
                 fontsize=FS + 1.2, fontweight="bold", color=INK)
    for a in (a1, a2):
        a.tick_params(labelsize=FS - 0.2)
    save(fig, "late-arrivals")


if __name__ == "__main__":
    style()
    lake_gap()
    bf1_timeline()
    lake_shifts()
    storage_compute()
    lake_layers()
    late_arrivals()
