"""Figures for Chapter 28, User Acquisition and Attribution, from out/ch28/ua.json:

- ua-measurement-paths: how a paid install is credited, as a diagram
- ua-postback-errors: each iOS campaign's value from each kind of
  measurement, against the truth
- ua-incrementality: attributed and incremental ROAS by network, and the
  geo test's estimate of the incremental share
- ua-yield-curves: one network's weeks with its fitted and true curves, and
  each network's weekly spend under four plans

    python code/ch28/ua.py
    python scripts/figures/ch28_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch28" / "ua.json"
R = json.loads(SRC.read_text())
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 8.8
NOTE = "Simulated Gem Garden players; assumptions in code/ch28/ua.py"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.0, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint(color, 0.14), ec=color, lw=1.3, zorder=2))
    ax.text(x + w / 2, y + h - 0.1, title, ha="center", va="top", fontsize=FS + 0.4,
            fontweight="bold", color=INK, zorder=3)
    if body:
        ax.text(x + w / 2, y + h - 0.36, body, ha="center", va="top", fontsize=FS,
                color=INK, zorder=3, linespacing=1.25)


def arrow(ax, a, b, color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.2, color=color,
                                 shrinkA=0, shrinkB=0, zorder=1))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, name, note=True):
    if note:
        fig.text(0.99, 0.005, NOTE, ha="right", va="bottom", fontsize=8.6, color=INK2, style="italic")
    fig.savefig(OUT / f"{name}.png", dpi=200)
    fig.savefig(OUT / f"{name}.svg")
    plt.close(fig)


def paths():
    m = R["measurement"]
    w, h = 6.6, 2.55
    fig, ax = canvas(w, h)
    box(ax, 0.05, 0.85, 1.45, 0.85, "Paid install", "An ad, a click,\nand an install", INK2)
    box(ax, 1.95, 1.5, 2.2, 1.0, "Device-level", f"Android, and the\n{m['opt_in']:.0%} of iOS players\nwho allow tracking", BLUE)
    box(ax, 1.95, 0.05, 2.2, 1.2, "Postback", f"Every paid iOS install.\nA 6-bit value set on the\ndevice in the first\n{m['window_days']} days, sent later", ORANGE)
    box(ax, 4.6, 1.5, 1.95, 1.0, "MMP and server", "Device IDs, campaign,\nand every purchase", BLUE)
    box(ax, 4.6, 0.05, 1.95, 1.2, "Ad network, MMP", "Campaign and the\nvalue, if the campaign\nhad enough installs\nthat day", ORANGE)
    arrow(ax, (1.5, 1.55), (1.95, 2.0))
    arrow(ax, (1.5, 1.0), (1.95, 0.65))
    arrow(ax, (4.15, 2.0), (4.6, 2.0))
    arrow(ax, (4.15, 0.65), (4.6, 0.65))
    save(fig, "ua-measurement-paths", note=False)


def postback_errors():
    m = R["measurement"]
    camps = list(m["truth"].keys())
    views = [("opted_in_only", "Opted-in players only", INK2),
             ("rev_exp", "Two-day revenue", ORANGE),
             ("pltv_exp", "Predicted LTV", BLUE),
             ("pltv_exp_cal", "Predicted LTV, calibrated", AQUA)]
    fig, ax = plt.subplots(figsize=(6.6, 3.7))
    y = np.arange(len(camps))
    for k, (key, label, c) in enumerate(views):
        err = [100 * m[key]["err"][cp] for cp in camps]
        ax.scatter(err, y + (k - 1.5) * 0.17, s=26, color=c, label=label, zorder=3,
                   edgecolor="white", linewidth=0.6)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([cp.replace("_", " ") for cp in camps])
    ax.invert_yaxis()
    ax.set_xlabel("Error in the campaign's value per install (%)")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8.6, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.82, bottom=0.17)
    save(fig, "ua-postback-errors")


def incrementality():
    inc = R["incrementality"]
    nets = [n for n in inc if n != "designs"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.3))
    x = np.arange(len(nets))
    a1.bar(x - 0.2, [inc[n]["roas_attributed"] for n in nets], 0.4, color=ORANGE, label="Attributed")
    a1.bar(x + 0.2, [inc[n]["roas_incremental"] for n in nets], 0.4, color=BLUE, label="Incremental")
    a1.axhline(1, color=INK, lw=1)
    a1.set_xticks(x)
    a1.set_xticklabels([n.replace("_", " ") for n in nets], fontsize=8.6, rotation=30)
    a1.set_ylabel("ROAS, a year")
    a1.set_title("Return on ad spend", loc="left", fontsize=10.5)
    a1.legend(frameon=False, fontsize=8.6, loc="upper left")
    a1.grid(axis="y", color=GRID)
    a1.set_axisbelow(True)
    a1.set_ylim(0, 1.45)
    for k, n in enumerate(nets):
        e, (lo, hi) = inc[n]["long"]["estimate"], inc[n]["long"]["ci"]
        a2.plot([lo, hi], [k, k], color=BLUE, lw=2)
        a2.scatter([e], [k], color=BLUE, s=26, zorder=3)
        a2.scatter([inc[n]["true_share"]], [k], marker="|", s=160, color=INK, zorder=4)
    a2.set_yticks(range(len(nets)))
    a2.set_yticklabels([n.replace("_", " ") for n in nets], fontsize=8.6)
    a2.invert_yaxis()
    a2.set_xlim(0, 1.4)
    a2.set_xlabel("Share of installs the ads caused")
    a2.set_title("Geo test (dots) and truth (bars)", loc="left", fontsize=10.5)
    a2.grid(axis="x", color=GRID)
    a2.set_axisbelow(True)
    fig.subplots_adjust(left=0.11, right=0.98, top=0.88, bottom=0.25, wspace=0.42)
    save(fig, "ua-incrementality")


def yield_curves():
    y = R["yield"]
    n = "net_a"
    d = y["nets"][n]
    pts = np.array(d["points"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.4), gridspec_kw={"width_ratios": [1.05, 1]})
    xs = np.linspace(1, pts[:, 0].max() * 1.15, 200)
    a1.scatter(pts[:, 0], pts[:, 1], s=14, color=INK2, label="Weeks")
    a1.plot(xs, 1 / (d["a"] + d["b"] * xs), color=BLUE, lw=2, label="Fit, 1/ROAS = a + bx")
    a1.plot(xs, d["roas0"] * (xs / d["s0"]) ** -d["e"], color=INK, lw=1.4, ls="--", label="Truth")
    a1.axhline(1, color=INK, lw=0.8)
    a1.set_ylim(0, 2.6)
    a1.set_xlabel("Weekly spend ($)")
    a1.set_ylabel("Incremental ROAS")
    a1.set_title(f"One network ({n.replace('_', ' ')})", loc="left", fontsize=10.5)
    a1.legend(frameon=False, fontsize=8.6)
    a1.grid(color=GRID)
    a1.set_axisbelow(True)
    nets = list(y["nets"])
    plans = [("current", "Now", INK2), ("fitted", "Fitted curves", BLUE), ("best", "True curves", AQUA)]
    x = np.arange(len(nets))
    for k, (p, label, c) in enumerate(plans):
        a2.bar(x + (k - 1) * 0.27, [y["spend"][p][m] for m in nets], 0.27, color=c,
               label=f"{label}: ${y['total'][p]:,.0f}")
    a2.set_xticks(x)
    a2.set_xticklabels([m.replace("_", " ") for m in nets], fontsize=8.6, rotation=30)
    a2.set_ylabel("Weekly spend ($)")
    a2.set_title("Spend by network", loc="left", fontsize=10.5)
    a2.set_ylim(0, 1000)
    a2.legend(frameon=False, fontsize=8.6, loc="upper right")
    a2.grid(axis="y", color=GRID)
    a2.set_axisbelow(True)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.25, wspace=0.32)
    save(fig, "ua-yield-curves")


if __name__ == "__main__":
    paths()
    postback_errors()
    incrementality()
    yield_curves()
