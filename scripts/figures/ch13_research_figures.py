"""Chapter 13's survey figure, from simulated players.

survey-bias: who answers Gem Garden's day-7 survey, and what two of its
results look like raw, weighted by a model of who answers, and doubly
robust, beside the truth, from out/ch13/research.json.

    python code/ch13/research.py
    python scripts/figures/ch13_research_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = json.loads((ROOT / "out" / "ch13" / "research.json").read_text())
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})


def survey_bias():
    s = RES["survey"]
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(6.6, 7.4),
                                  gridspec_kw={"height_ratios": [1, 0.9, 0.9], "hspace": 0.75})
    fig.subplots_adjust(left=0.16, right=0.97, top=0.95, bottom=0.08)
    days = sorted(int(k) for k in s["response_by_days"])
    rate = [100 * s["response_by_days"][str(d)] for d in days]
    a.bar(days, rate, color=BLUE, width=0.65)
    for d, r in zip(days, rate):
        a.text(d, r + 0.6, f"{r:.0f}%", ha="center", fontsize=9, color=INK)
    a.set_xticks(days)
    a.set_xlabel("Days played in the first week")
    a.set_ylabel("Answered (%)")
    a.set_ylim(0, max(rate) * 1.25)
    a.set_title("1. Who answers the day-7 survey", loc="left", fontsize=10.6, x=-0.12)
    a.grid(axis="y", color=GRID)
    a.set_axisbelow(True)
    for ax, key, title, fmt, scale in ((b, "rating", "2. Average enjoyment rating, 1 to 5", "{:.2f}", 1),
                                       (c, "too_hard", "3. Share saying the levels are too hard",
                                        "{:.1f}%", 100)):
        v = s[key]
        rows = [("Everyone\n(truth)", v["truth"], INK2), ("Survey\nanswers", v["raw"], ORANGE),
                ("Weighted by\ntelemetry", v["weighted"], AQUA), ("Doubly\nrobust", v["doubly_robust"], BLUE)]
        vals = [r[1] * scale for r in rows]
        ax.axhline(vals[0], color=INK2, lw=1, ls="--")
        for i, (lab, val, col) in enumerate(rows):
            ax.plot(i, val * scale, "o", ms=10, color=col, mec="white", mew=1.4, zorder=3)
            ax.text(i, val * scale + (max(vals) - min(vals)) * 0.18 + 0.01 * scale, fmt.format(val * scale),
                    ha="center", fontsize=9.6, color=INK)
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * 0.6 + 0.02 * scale
        ax.set_ylim(lo - pad, hi + pad * 1.9)
        ax.set_xticks(range(4), [r[0] for r in rows], fontsize=9)
        ax.tick_params(axis="x", length=0)
        ax.set_xlim(-0.6, 3.6)
        ax.set_title(title, loc="left", fontsize=10.6, x=-0.12)
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
    c.text(1.0, -0.42, f"Simulated data, 100,000 installs, {s['shown']:,} shown the survey",
           transform=c.transAxes, ha="right", fontsize=8.6, color=INK2)
    fig.savefig(OUT / "survey-bias.png", dpi=200, facecolor="white")
    fig.savefig(OUT / "survey-bias.svg", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    survey_bias()
