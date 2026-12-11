"""Placeholder figures for chapter 1 (illustrative data, to be replaced with
simulator output once the difficulty and LTV chapters are built):
  - level-12-attempts: the analytics loop's level 12 example
  - ltv-vs-cpi: two campaigns' cumulative LTV against their CPI
"""
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"


def finish(fig, name):
    fig.text(0.99, 0.01, "Illustrative data", ha="right", va="bottom",
             fontsize=8.5, color=INK2, style="italic")
    fig.savefig(OUT / f"{name}.png")
    fig.savefig(OUT / f"{name}.svg")


# Level 12: average attempts to pass, levels 1 to 20 -------------------------
rng = np.random.default_rng(12)
levels = np.arange(1, 21)
attempts = 1.15 + 0.09 * (levels - 1) + rng.normal(0, 0.18, levels.size)
attempts[11] = 6.4                      # level 12, before the change
after = 2.3                             # level 12 with two more moves

fig, ax = plt.subplots(figsize=(6.6, 3.3), dpi=200)
cols = [ORANGE if lv == 12 else BLUE for lv in levels]
ax.bar(levels, attempts, color=cols, width=0.72)
ax.plot([11.64, 12.36], [after, after], color=INK, lw=2.2)
ax.annotate("After adding two moves:\n2.3 attempts", xy=(12.36, after), xytext=(14.2, 4.6),
            fontsize=9.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.text(12, attempts[11] + 0.15, "Level 12: 6.4", ha="center", va="bottom", fontsize=10, color=INK)
ax.set_xticks(levels); ax.tick_params(axis="x", length=0, labelsize=9.5)
ax.set_xlim(0.3, 20.7); ax.set_ylim(0, 7.4)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.set_xlabel("Level"); ax.set_ylabel("Average attempts to pass")
ax.set_title("Level 12 takes far more attempts than the levels around it",
             loc="left", color=INK, fontsize=12, pad=10)
fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.17)
finish(fig, "level-12-attempts")

# LTV against CPI --------------------------------------------------------------
d = np.arange(0, 366)
cpi = 3.00
camp_a = 4.6 * (1 - np.exp(-d / 70)) + 0.0011 * d       # pays back
camp_b = 2.5 * (1 - np.exp(-d / 60))                    # never does
pay_a = int(d[np.argmax(camp_a >= cpi)])

fig, ax = plt.subplots(figsize=(6.6, 3.5), dpi=200)
ax.axhline(cpi, color=INK2, lw=1.4, ls="--")
ax.text(362, cpi + 0.08, f"Cost per install (CPI): ${cpi:.2f}", color=INK, fontsize=10, va="bottom", ha="right")
ax.plot(d, camp_a, color=BLUE, lw=2.2)
ax.plot(d, camp_b, color=ORANGE, lw=2.2)
ax.text(368, camp_a[-1], f"Campaign A\nLTV ${camp_a[-1]:.2f}", color=INK, fontsize=10, va="center")
ax.text(368, camp_b[-1], f"Campaign B\nLTV ${camp_b[-1]:.2f}", color=INK, fontsize=10, va="center")
ax.plot([pay_a], [cpi], "o", ms=7, color=BLUE, mec="white", mew=1.5, zorder=5)
ax.annotate(f"A pays back on day {pay_a}", xy=(pay_a, cpi), xytext=(12, 4.35),
            fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.annotate("B never pays back:\nevery install loses money", xy=(250, camp_b[250]), xytext=(195, 0.55),
            fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_xlim(0, 365); ax.set_ylim(0, 5.4)
ax.set_xticks([0, 30, 90, 180, 365])
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:.0f}"))
ax.set_xlabel("Days since install"); ax.set_ylabel("Cumulative revenue per install")
ax.set_title("A campaign pays for itself when LTV passes CPI",
             loc="left", color=INK, fontsize=12, pad=10)
fig.subplots_adjust(left=0.11, right=0.8, top=0.88, bottom=0.16)
finish(fig, "ltv-vs-cpi")
print("payback A:", pay_a, "LTV A:", round(camp_a[-1], 2), "LTV B:", round(camp_b[-1], 2),
      "ROAS A:", round(camp_a[-1] / cpi, 2), "ROAS B:", round(camp_b[-1] / cpi, 2))
