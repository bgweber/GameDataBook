"""Figures for Chapter 10, Governance: Lineage, Quality, and Privacy.

Writes four figures to assets/, as PNG and SVG:

- privacy-timeline: privacy rules, platform rules, and enforcement aimed
  at games, 2017 to 2026 (dates from the chapter's sources)
- two-sources: how a platform's session count and a game's own telemetry
  see the same three sessions, and what that does to a funnel
  (illustrative)
- lineage-graph: the lake's lineage, read from the pipeline's SQL, with
  the tables that carry player IDs marked (out/ch10/lineage.json)
- deletion-proof: rows carrying the requesters' IDs before and after the
  deletion job, and the installs the identity map couldn't tie to a
  request (out/ch10/deletion_lake_identity.json)

    python code/ch10/lineage.py lake_identity
    python code/ch10/deletion.py lake_identity
    python scripts/figures/ch10_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RESULTS = ROOT / "out" / "ch10"

BLUE, ORANGE, AQUA, PURPLE = "#257de0", "#f47230", "#00b894", "#8e5bd6"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 9.2


def tint(hex_color, amount):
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


def save(fig, name, svg=True):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    if svg:
        fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, color, fill=0.14, fs=FS, dashed=False, bold=False, lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint(color, fill), ec=color, lw=lw, zorder=2,
                                ls=(0, (3, 2)) if dashed else "-"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            zorder=3, fontweight="bold" if bold else "normal", linespacing=1.15)


def arrow(ax, a, b, color=INK2, lw=1.0, dashed=False, head=True, z=1):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>" if head else "-", mutation_scale=9, lw=lw,
                                 color=color, ls=(0, (3, 2)) if dashed else "-",
                                 shrinkA=0, shrinkB=0, zorder=z))


# 1. The rules keep moving.
EVENTS = [
    ("Dec 2017", "law", "California's privacy initiative cleared to gather signatures;\n"
                        "NYT finds TV-listening code in 250+ mobile games"),
    ("May 2018", "law", "GDPR applies across the EU"),
    ("Jun 2018", "law", "CCPA signed, to take effect in 2020"),
    ("Jan 2020", "law", "CCPA in force"),
    ("Apr 2021", "platform", "Apple's App Tracking Transparency required (iOS 14.5)"),
    ("Dec 2022", "games", "FTC and Epic: $275M penalty under COPPA, plus deletion"),
    ("Jan 2025", "games", "FTC and HoYoverse (Genshin Impact): $20M, deletion,\n"
                          "no loot boxes for under-16s without a parent"),
    ("Mar 2025", "consumer", "EU consumer network's principles on virtual currencies"),
    ("Apr 2025", "law", "Amended COPPA Rule: written retention limits (comply by Apr 2026)"),
    ("Dec 2025", "law", "Texas sues five TV makers over viewing data"),
    ("Sep 2026", "consumer", "EU consumer network acts on nine games' virtual currencies"),
    ("Nov 2026", "consumer", "EU Digital Fairness Act proposed: loot boxes, minors, prices"),
]
KINDS = {"law": ("Privacy law and enforcement", BLUE),
         "platform": ("Platform rule", PURPLE),
         "games": ("Enforcement against a game", ORANGE),
         "consumer": ("Consumer rules for games", AQUA)}


def privacy_timeline():
    n = len(EVENTS)
    fig = plt.figure(figsize=(6.6, 5.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 10); ax.set_ylim(-1.45, n + 0.2); ax.axis("off")
    x_line = 1.45
    ax.plot([x_line, x_line], [0.0, n - 0.35], color=GRID, lw=2.2, zorder=0)
    for i, (when, kind, text) in enumerate(EVENTS):
        y = n - 1 - i
        color = KINDS[kind][1]
        ax.scatter([x_line], [y], s=70, color=color, zorder=3, edgecolor="white", lw=1.2)
        ax.text(x_line - 0.22, y, when, ha="right", va="center", fontsize=FS, color=INK2)
        ax.text(x_line + 0.28, y, text, ha="left", va="center", fontsize=FS, color=INK, linespacing=1.15)
    lx = 0.35
    for j, (k, (label, color)) in enumerate(KINDS.items()):
        xx, yy = lx + (j % 2) * 4.7, -0.55 - (j // 2) * 0.45
        ax.scatter([xx], [yy], s=60, color=color, edgecolor="white", lw=1.0)
        ax.text(xx + 0.2, yy, label, va="center", fontsize=FS, color=INK)
    save(fig, "privacy-timeline")


# 2. Two sources, one game.
def two_sources():
    fig = plt.figure(figsize=(6.6, 5.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 13.2); ax.set_ylim(0, 10.8); ax.axis("off")
    ax.text(0.2, 10.5, "1. Three sessions, as each source sees them", fontsize=FS + 0.8,
            fontweight="bold", va="center", color=INK)
    x0, scale = 3.1, 0.5           # minutes to plot units
    rows = [("Plays 12 minutes", 12, None), ("Quits after 2 minutes", 2, None),
            ("Crashes while loading", 0.4, "crash")]
    for r, (label, minutes, end) in enumerate(rows):
        y = 9.45 - r * 1.2
        ax.text(0.2, y, label, va="center", fontsize=FS, color=INK)
        ax.add_patch(Rectangle((x0, y - 0.17), max(minutes * scale, 0.12), 0.34, fc=tint(INK2, 0.25),
                               ec="none", zorder=1))
        if end == "crash":
            ax.text(x0 + 0.35, y, "crash", va="center", fontsize=FS - 0.4, color=INK2)
        ax.scatter([x0], [y + 0.36], marker="v", s=60, color=BLUE, zorder=3)
        for t in (5, 10):
            if t <= minutes:
                ax.scatter([x0 + t * scale], [y - 0.36], marker="^", s=60, color=ORANGE, zorder=3)
    for t in range(0, 13, 5):
        ax.text(x0 + t * scale, 6.3, f"{t} min", ha="center", fontsize=FS - 0.4, color=INK2)
    ax.scatter([0.35], [5.95], marker="v", s=60, color=BLUE)
    ax.text(0.6, 5.95, "Platform: logs the session as the game starts loading",
            va="center", fontsize=FS, color=INK)
    ax.scatter([0.35], [5.45], marker="^", s=60, color=ORANGE)
    ax.text(0.6, 5.45, "Game telemetry: caches events and sends a batch every few minutes",
            va="center", fontsize=FS, color=INK)
    tx = 11.35
    ax.text(tx, 9.95, "Sessions counted", ha="center", fontsize=FS, color=INK2, va="center")
    ax.text(tx - 0.85, 8.95, "3", ha="center", va="center", fontsize=FS + 6, color=BLUE, fontweight="bold")
    ax.text(tx + 0.85, 8.95, "1", ha="center", va="center", fontsize=FS + 6, color=ORANGE, fontweight="bold")
    ax.text(tx - 0.85, 8.15, "platform", ha="center", fontsize=FS - 0.2, color=BLUE)
    ax.text(tx + 0.85, 8.15, "telemetry", ha="center", fontsize=FS - 0.2, color=ORANGE)

    ax.plot([0.2, 13.0], [4.85, 4.85], color=GRID, lw=1.0)
    ax.text(0.2, 4.45, "2. A funnel step, divided by each count", fontsize=FS + 0.8,
            fontweight="bold", va="center", color=INK)
    box(ax, 0.4, 2.15, 3.6, 1.6, "Players who\ndid X\n(from telemetry)", ORANGE, fs=FS)
    box(ax, 5.0, 2.95, 3.6, 0.95, "÷ the platform's count:\ntoo low", BLUE, fs=FS)
    box(ax, 5.0, 1.75, 3.6, 0.95, "÷ telemetry's count:\ntoo high", ORANGE, fs=FS)
    arrow(ax, (4.0, 3.15), (5.0, 3.42)); arrow(ax, (4.0, 2.75), (5.0, 2.22))
    ax.text(9.0, 2.85, "The true share lies\nbetween the two. The\nfirst misses X events that\n"
            "were never sent; the\nsecond misses the short\nsessions.", va="center", fontsize=FS, color=INK, linespacing=1.2)
    ax.text(0.2, 0.75, "Illustrative. The platform is the source of truth for sessions; only the\n"
            "game's telemetry has the detailed events.", fontsize=FS - 0.2, color=INK2, va="center",
            linespacing=1.2)
    save(fig, "two-sources")


# 3. The lake's lineage, read from its SQL.
def lineage_graph():
    g = json.loads((RESULTS / "lineage.json").read_text())
    ds = g["datasets"]
    cols = {"bronze": 0.95, "silver": 4.75, "gold": 8.55}
    bronze = sorted(n for n in ds if n.startswith("bronze."))
    silver_ev = [n.replace("bronze.", "silver.") for n in bronze]
    silver = silver_ev + ["silver.sessions", "silver.attempts"]
    gold = ["gold.installs", "gold.player_days", "gold.daily", "gold.levels"]
    n_rows = len(silver)
    fig = plt.figure(figsize=(6.6, 0.36 * n_rows + 1.75))
    ax = fig.add_axes([0, 0, 1, 1])
    top = n_rows + 0.2
    ax.set_xlim(0, 12.3); ax.set_ylim(-1.7, top + 0.75); ax.axis("off")
    w, h = 3.0, 0.62
    pos = {}

    def color(n):
        if not ds.get(n, {}).get("from_sql", True):
            return INK2
        return ORANGE if ds.get(n, {}).get("identifiers") else BLUE

    for name, y in zip(bronze, np.linspace(top - 0.9, top - 0.9 - (len(bronze) - 1) * 1.0, len(bronze))):
        pos[name] = (cols["bronze"], y)
    for name, y in zip(silver, np.arange(len(silver))[::-1] + 0.25):
        pos[name] = (cols["silver"], y)
    gy = {"gold.installs": top - 2.3, "gold.player_days": top - 4.6,
          "gold.daily": top - 6.9, "gold.levels": top - 9.2}
    for name in gold:
        pos[name] = (cols["gold"], gy[name])
    pos["replays.replays"] = (cols["bronze"], -1.15)
    for layer, x in cols.items():
        ax.text(x + w / 2, top + 0.45, layer.capitalize(), ha="center", fontsize=FS + 1,
                fontweight="bold", color=INK)
    for j in g["jobs"]:
        dst = pos[j["writes"]]
        for r in j["reads"]:
            src = pos[r]
            if src[0] == dst[0]:
                # Same layer: an arc around the left side of the column
                # (silver) or the right side (gold), clear of the boxes.
                side = 0 if src[0] == cols["silver"] else w
                rad = 0.35 if side == 0 else -0.35
                ax.add_patch(FancyArrowPatch((src[0] + side, src[1] + h / 2), (dst[0] + side, dst[1] + h / 2),
                                             arrowstyle="-|>", mutation_scale=9, lw=0.8,
                                             color=tint(PURPLE, 0.8), shrinkA=0, shrinkB=0, zorder=1,
                                             connectionstyle=f"arc3,rad={rad if src[1] > dst[1] else -rad}"))
                continue
            arrow(ax, (src[0] + w, src[1] + h / 2), (dst[0], dst[1] + h / 2), color=tint(INK2, 0.55),
                  lw=0.8)
    for name, (x, y) in pos.items():
        c = color(name)
        box(ax, x, y, w, h, name.split(".")[1], c, fill=0.16, fs=FS, dashed=c == INK2)
    ax.text(cols["bronze"] + w + 0.25, -1.15 + h / 2, "written by the simulator;\nno SQL builds it",
            va="center", fontsize=FS - 0.2, color=INK2, linespacing=1.15)
    lx = cols["silver"] + 3.6
    for k, (label, c) in enumerate([("carries player IDs", ORANGE), ("counts only", BLUE)]):
        y = -0.85 - k * 0.55
        ax.add_patch(FancyBboxPatch((lx, y - 0.16), 0.45, 0.32, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc=tint(c, 0.16), ec=c, lw=1.2))
        ax.text(lx + 0.6, y, label, va="center", fontsize=FS, color=INK)
    save(fig, "lineage-graph")


# 4. Deletion, proved.
def deletion_proof():
    d = json.loads((RESULTS / "deletion_lake_identity.json").read_text())
    before, after = d["rows_before"], d["scan_after_rebuild"]
    layers = {}
    for k, v in before.items():
        layer = k.split(".")[0]
        if layer == "requests":
            continue
        layers.setdefault(layer, {"before": 0, "after": 0})
        layers[layer]["before"] += v
    for k, v in after.items():
        layer = k.split(".")[0]
        if layer in layers:
            layers[layer]["after"] += v
    order = [x for x in ("bronze", "silver", "gold", "replays") if x in layers]
    gr = d["graded"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 4.9), gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.75})
    y = np.arange(len(order))[::-1]
    b = [layers[x]["before"] for x in order]
    m = [layers[x]["after"] for x in order]
    a1.barh(y + 0.18, b, height=0.34, color=tint(ORANGE, 0.75), label="before")
    a1.barh(y - 0.18, [max(v, 0) for v in m], height=0.34, color=BLUE, label="after the rebuild")
    for yy, bv, mv in zip(y, b, m):
        a1.text(bv * 1.08, yy + 0.18, f"{bv:,} before", va="center", fontsize=FS, color=INK)
        a1.text((mv if mv else 1) * 1.08, yy - 0.18,
                f"{mv:,} after the rebuild" + (": no SQL builds it" if mv else ""),
                va="center", fontsize=FS, color=BLUE if mv else INK2)
    a1.set_xscale("log"); a1.set_xlim(0.8, max(b) * 40)
    a1.set_yticks(y); a1.set_yticklabels(order, fontsize=FS)
    a1.tick_params(axis="x", labelsize=FS - 0.4)
    a1.set_title("A. Rows carrying the requesters' IDs, by layer", loc="left", fontsize=FS + 0.8,
                 fontweight="bold", color=INK)
    a1.set_xlabel("rows (log scale)", fontsize=FS)

    found, missed = gr["installs_found"], gr["installs_missed"]
    reasons = gr["missed_by_reason"]
    labels = {"reinstall": "reinstalls never tied\nto the player", "second_device": "second devices",
              "storage_reset": "cleared browsers", "first": "first installs"}
    segs = [("found by the identity map", found, AQUA)] + \
        [(labels.get(k, k), v, ORANGE if i == 0 else tint(ORANGE, 0.55)) for i, (k, v) in enumerate(reasons.items())]
    left = 0
    for label, v, c in segs:
        a2.barh([0], [v], left=left, color=c, height=0.5)
        left += v
    a2.set_xlim(0, left * 1.02); a2.set_ylim(-1.05, 0.75); a2.set_yticks([])
    a2.spines["left"].set_visible(False)
    a2.tick_params(axis="x", labelsize=FS - 0.4)
    a2.set_xlabel("installs that belong to the people who asked", fontsize=FS)
    a2.text(found / 2, 0, f"{found:,} found", ha="center", va="center", fontsize=FS, color="white",
            fontweight="bold")
    a2.text(left, 0.42, f"{missed:,} missed", ha="right", va="bottom", fontsize=FS, color=ORANGE,
            fontweight="bold")
    kinds = {"reinstall": "reinstalls the map never tied to the player",
             "first": "first installs, when the player named a later reinstall"}
    for i, (k, v) in enumerate(reasons.items()):
        c = ORANGE if i == 0 else tint(ORANGE, 0.55)
        yy = -0.5 - i * 0.32
        a2.add_patch(Rectangle((left * 0.3, yy - 0.09), left * 0.02, 0.18, fc=c, ec="none", clip_on=False))
        a2.text(left * 0.33, yy, f"{v} {kinds.get(k, k)}", va="center", fontsize=FS, color=INK)
    a2.set_title("B. What the identity map could tie to each request", loc="left", fontsize=FS + 0.8,
                 fontweight="bold", color=INK)
    fig.subplots_adjust(left=0.13, right=0.97, top=0.93, bottom=0.11)
    save(fig, "deletion-proof")


if __name__ == "__main__":
    style()
    privacy_timeline()
    two_sources()
    if (RESULTS / "lineage.json").exists():
        lineage_graph()
    if (RESULTS / "deletion_lake_identity.json").exists():
        deletion_proof()
