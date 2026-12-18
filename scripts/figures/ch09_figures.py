"""Figures for Chapter 9, Core Metrics and the Dashboard.

Writes five figures to assets/, as PNG (and SVG for the drawn ones):

- golden-metrics: the golden metric at Zynga, Twitch, and EA, and Gem
  Garden's
- metric-paths: one set of definitions feeding every analytics report,
  and the separate operational monitoring path
- user-walk: how one day's DAU became the next, and DAU by kind of player
  over the simulation (from code/ch09/metrics.py on the reference lake)
- golden-candidates: candidate golden metrics, graded against the
  simulator's truth (same source)
- dashboard: a screenshot of out/ch09/dashboard.html (needs Playwright
  and Chrome; skipped without them)

    python code/ch09/metrics.py lake && python code/ch09/dashboard.py lake
    python scripts/figures/ch09_figures.py
"""
import json
import pathlib

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RESULTS = ROOT / "out" / "ch09"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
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


class Box:
    def __init__(self, ax, x, y, w, h, title, body="", color=INK2, fill=0.12,
                 title_fs=FS + 0.6, body_fs=FS - 0.2, lw=1.4, dashed=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.1",
                                    fc=tint(color, fill), ec=color, lw=lw, zorder=2,
                                    ls=(0, (4, 2.5)) if dashed else "-"))
        if body:
            ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=title_fs,
                    fontweight="bold", color=INK, zorder=3)
            ax.text(x + w / 2, y + h - 0.55, body, ha="center", va="top", fontsize=body_fs,
                    color=INK, linespacing=1.25, zorder=3)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_fs,
                    fontweight="bold", color=INK, zorder=3, linespacing=1.2)

    @property
    def left(self):
        return (self.x, self.y + self.h / 2)

    @property
    def right(self):
        return (self.x + self.w, self.y + self.h / 2)


def arrow(ax, a, b, color=INK2, lw=1.4, dashed=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, lw=lw, color=color,
                                 ls=(0, (3, 2)) if dashed else "-", shrinkA=0, shrinkB=0, zorder=1))


# 1. The golden metric at three companies, and Gem Garden's.
def golden_metrics():
    fig = plt.figure(figsize=(6.6, 4.95))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14.2); ax.set_ylim(0, 10.65); ax.axis("off")
    rows = [
        ("Zynga", BLUE, "one action\nper game",
         "hands played in Zynga Poker,\nmoves made in Words With Friends",
         "the yardstick for A/B tests\nin EOS, across the portfolio"),
        ("Twitch", AQUA, "a view\nthat lasted",
         "watching content for\nmore than five minutes",
         "the measure of a successful\nvisit, logged in or not"),
        ("EA", ORANGE, "days,\nnot hours",
         "session days: days a player\nopened and played the game",
         "how EA measured FIFA play;\nshown to players in FUT rewards"),
        ("Gem Garden", INK2, "one action,\nlike Zynga",
         "level attempts per active\nplayer, per day",
         "the dashboard's golden metric;\nsession days alongside it"),
    ]
    ax.text(0.2, 10.3, "Company", fontsize=FS, color=INK2, fontweight="bold", va="center")
    ax.text(3.55, 10.3, "What it counts", fontsize=FS, color=INK2, fontweight="bold", va="center")
    ax.text(9.35, 10.3, "What it was for", fontsize=FS, color=INK2, fontweight="bold", va="center")
    h, gap, top = 2.1, 0.35, 9.95
    for k, (name, color, idea, counts, use) in enumerate(rows):
        y = top - (k + 1) * h - k * gap
        dashed = name == "Gem Garden"
        a = Box(ax, 0.2, y, 2.85, h, name, idea, color, fill=0.22, dashed=dashed)
        b = Box(ax, 3.55, y, 5.3, h, "", "", color, fill=0.06, dashed=dashed)
        ax.text(b.x + b.w / 2, y + h / 2, counts, ha="center", va="center", fontsize=FS + 0.2,
                color=INK, linespacing=1.3, zorder=3)
        c = Box(ax, 9.35, y, 4.65, h, "", "", color, fill=0.06, dashed=dashed)
        ax.text(c.x + c.w / 2, y + h / 2, use, ha="center", va="center", fontsize=FS + 0.2,
                color=INK, linespacing=1.3, zorder=3)
        arrow(ax, a.right, b.left, color=color)
        arrow(ax, b.right, c.left, color=color)
    save(fig, "golden-metrics")


# 2. Two paths from the game to a dashboard.
def metric_paths():
    fig = plt.figure(figsize=(6.6, 5.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14.2); ax.set_ylim(0.6, 11.35); ax.axis("off")

    ax.text(0.15, 11.0, "1. Analytics: one set of definitions, read by every report",
            fontsize=FS + 1.4, fontweight="bold", color=INK, va="center")
    lake = Box(ax, 0.2, 7.55, 2.7, 2.75, "Lake", "silver and gold\ntables, updated\ndaily (Ch 8)", INK2)
    pdays = Box(ax, 3.45, 7.55, 2.9, 2.75, "player_days", "one row per\ninstall per day\nplayed", BLUE)
    defs = Box(ax, 6.9, 7.55, 3.0, 2.75, "Definitions", "DAU, retention,\nARPDAU, golden\nmetric, as code",
               BLUE, fill=0.22, lw=2.0)
    readers = ["Dashboard", "Notebooks", "Alerts", "Experiments"]
    rboxes = []
    for i, r in enumerate(readers):
        rboxes.append(Box(ax, 10.6, 9.65 - i * 0.7, 3.4, 0.58, r, "", AQUA, title_fs=FS))
    arrow(ax, lake.right, pdays.left)
    arrow(ax, pdays.right, defs.left)
    for b in rboxes:
        arrow(ax, (defs.x + defs.w, b.y + b.h / 2), b.left, color=AQUA)
    ax.text(0.2, 7.05, "Owned by analytics. Daily, final after a few days, and the same number everywhere.",
            fontsize=FS - 0.2, color=INK2, va="center")

    ax.text(0.15, 6.05, "2. Operations: live health of the servers, owned by engineering",
            fontsize=FS + 1.4, fontweight="bold", color=INK, va="center")
    srv = Box(ax, 0.2, 2.6, 2.7, 2.75, "Game servers", "players online,\nrequests, errors,\nlatency", ORANGE)
    agent = Box(ax, 3.45, 2.6, 2.9, 2.75, "Metrics agent", "counters sampled\nevery few\nseconds", ORANGE)
    tsdb = Box(ax, 6.9, 2.6, 3.0, 2.75, "Time-series store", "minutes to\nweeks of\nhistory", ORANGE)
    ops = ["Ops dashboard", "Paging", "Launch room"]
    oboxes = []
    for i, r in enumerate(ops):
        oboxes.append(Box(ax, 10.6, 4.55 - i * 0.85, 3.4, 0.62, r, "", ORANGE, title_fs=FS, fill=0.2))
    arrow(ax, srv.right, agent.left, color=ORANGE)
    arrow(ax, agent.right, tsdb.left, color=ORANGE)
    for b in oboxes:
        arrow(ax, (tsdb.x + tsdb.w, b.y + b.h / 2), b.left, color=ORANGE)
    ax.text(0.2, 2.05, "Open source (Grafana), cloud (Google Cloud Monitoring), or managed (Datadog).",
            fontsize=FS - 0.2, color=INK2, va="center")
    ax.text(0.2, 1.4, "Players online this minute won't match DAU from the lake, and shouldn't: "
            "they count different things.", fontsize=FS - 0.2, color=INK2, va="center")
    save(fig, "metric-paths")


# 3. The user walk.
def user_walk():
    r = json.loads((RESULTS / "metrics.json").read_text())
    w = r["headline"]["walk_day30"]
    walk = pd.read_parquet(RESULTS / "walk.parquet")
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 6.4), gridspec_kw={"height_ratios": [1, 1.05]})
    fig.subplots_adjust(left=0.12, right=0.97, top=0.94, bottom=0.08, hspace=0.5)

    steps = [("DAU the\nday before", w["dau_before"], INK2, "total"),
             ("lapsed", -w["lapsed"], ORANGE, "step"),
             ("new", w["new"], AQUA, "step"),
             ("reactivated", w["reactivated"], BLUE, "step"),
             (f"DAU on\n{pd.Timestamp(w['date']):%b %-d}", w["dau_after"], INK2, "total")]
    level = 0
    for i, (label, v, color, kind) in enumerate(steps):
        if kind == "total":
            a1.bar(i, v, color=tint(color, 0.55), edgecolor=color, width=0.6)
            a1.text(i, v + 400, f"{v:,}", ha="center", va="bottom", fontsize=FS, color=INK)
            level = v
        else:
            lo, hi = sorted([level, level + v])
            a1.bar(i, hi - lo, bottom=lo, color=color, width=0.6)
            a1.text(i, hi + 400, f"{'+' if v > 0 else '−'}{abs(v):,}", ha="center", va="bottom",
                    fontsize=FS, color=INK)
            a1.plot([i - 1 + 0.3, i - 0.3], [level, level], color=INK2, lw=0.8)
            level += v
    a1.plot([len(steps) - 2 + 0.3, len(steps) - 1 - 0.3], [level, level], color=INK2, lw=0.8)
    a1.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=FS)
    a1.set_ylim(0, w["dau_before"] * 1.18)
    a1.set_ylabel("players", fontsize=FS)
    a1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a1.set_title(f"A. How one day's DAU became the next ({w['returning']:,} played both days)",
                 loc="left", fontsize=FS + 1.2, fontweight="bold", color=INK)

    # The simulation's 60 days; a few sessions spill past midnight of day 60.
    walk = walk.sort_values("event_date").head(60)
    x = np.arange(1, len(walk) + 1)
    a2.stackplot(x, walk.returning, walk.reactivated, walk.new,
                 colors=[tint(INK2, 0.55), BLUE, AQUA], labels=["returning", "reactivated", "new"])
    a2.axvline(30, color=INK2, lw=0.8, ls=(0, (3, 2)))
    a2.text(30.5, walk[["returning", "reactivated", "new"]].sum(axis=1).max() * 0.98,
            "last day of\nnew installs", fontsize=FS - 0.4, color=INK2, va="top")
    a2.set_xlim(1, len(walk))
    a2.set_xlabel("day of the simulation", fontsize=FS)
    a2.set_ylabel("DAU", fontsize=FS)
    a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a2.legend(frameon=False, fontsize=FS - 0.2, loc="upper right")
    a2.set_title("B. DAU by kind of player, every day", loc="left", fontsize=FS + 1.2,
                 fontweight="bold", color=INK)
    for a in (a1, a2):
        a.tick_params(labelsize=FS - 0.2)
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
    save(fig, "user-walk")


# 4. Golden-metric candidates against the truth.
def golden_candidates():
    g = json.loads((RESULTS / "metrics.json").read_text())["golden"]
    items = sorted(g["auc"].items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    fig.subplots_adjust(left=0.22, right=0.95, top=0.9, bottom=0.16)
    colors = {"session_days": ORANGE, "attempts": BLUE}
    y = np.arange(len(items))
    ax.barh(y, [v - 0.5 for _, v in items], left=0.5,
            color=[colors.get(k, tint(INK2, 0.6)) for k, _ in items], height=0.62)
    for i, (k, v) in enumerate(items):
        ax.text(v + 0.004, i, f"{v:.3f}", va="center", fontsize=FS, color=INK)
    ax.set_yticks(y, [g["labels"][k] for k, _ in items], fontsize=FS)
    ax.set_xlim(0.5, 0.76)
    ax.axvline(0.5, color=INK2, lw=0.8)
    ax.set_xlabel("AUC for picking out players still playing at day 30 (0.5 is chance)", fontsize=FS)
    ax.set_title("Each metric over an install's first week", loc="left", fontsize=FS + 1.2,
                 fontweight="bold", color=INK)
    ax.tick_params(labelsize=FS - 0.2)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "golden-candidates")


# 5. The dashboard itself.
def dashboard():
    page = RESULTS / "dashboard.html"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Skipping the dashboard screenshot: Playwright isn't installed.")
        return
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        width = 860
        pg = b.new_page(viewport={"width": width, "height": 900}, device_scale_factor=3)
        pg.goto(page.as_uri())
        # For print, keep two columns so the text is readable at page
        # width: drop the last two tiles (conversion, golden metric) and
        # the third column of panels (retention, top countries). The
        # golden metric still appears as a trend chart.
        pg.add_style_tag(content="""
            .tiles{grid-template-columns:repeat(4,minmax(0,1fr))!important}
            .tiles .tile:nth-child(n+5){display:none}
            .grid{grid-template-columns:repeat(2,minmax(0,1fr))!important}
            .grid .panel:nth-child(3),.grid .panel:nth-child(6){display:none}
            .tick,svg .note{font-size:13.5px!important}
        """)
        # Tiles and charts only; the definitions table is described in the text.
        box = pg.locator("section.grid").bounding_box()
        pg.screenshot(path=str(OUT / "dashboard.png"),
                      clip={"x": 0, "y": 0, "width": width, "height": box["y"] + box["height"] + 8})
        b.close()


if __name__ == "__main__":
    style()
    golden_metrics()
    metric_paths()
    user_walk()
    golden_candidates()
    dashboard()
