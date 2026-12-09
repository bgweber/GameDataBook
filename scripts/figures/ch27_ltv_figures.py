"""Placeholder LTV curve-shapes figure for chapter 27 (illustrative data, to be replaced
with simulator output)."""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
import pathlib
OUT = str(pathlib.Path(__file__).resolve().parents[2] / "assets") + "/"

def style(ax):
    ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True)

def note(fig):
    fig.text(0.99, 0.01, "Illustrative data, not from a real game",
             ha="right", va="bottom", fontsize=9, color=INK2, style="italic")

# Figure 1: LTV curve shapes
d = np.arange(0, 366)
curves = [
    ("Front-loaded: most spend in the first weeks", 2.2*(1-np.exp(-d/35)), BLUE),
    ("Long tail: spenders keep spending for months", 0.16*d**0.5, ORANGE),
    ("Ad-driven: small, steady revenue from ads", 0.45*np.log1p(d/8), AQUA),
]
fig, ax = plt.subplots(figsize=(6.6, 4.2), dpi=200)
for name, y, c in curves:
    ax.plot(d, y, color=c, lw=2)
    ax.text(370, y[-1], name.split(":")[0], color=INK, va="center", fontsize=11)
style(ax); ax.set_xlim(0, 365); ax.set_ylim(0, 3.4)
ax.set_xticks([0, 30, 90, 180, 365])
ax.set_xlabel("Days since install")
ax.set_ylabel("Cumulative net revenue per install ($)")
ax.set_title("Three shapes of LTV curve", loc="left", color=INK, fontsize=13, pad=10)
fig.subplots_adjust(right=0.76, bottom=0.16)
note(fig)
fig.savefig(OUT+"ltv-curve-shapes.png"); fig.savefig(OUT+"ltv-curve-shapes.svg")

# Figure 27.2 (extrapolation) is drawn from the walkthrough's data by
# code/ltv/figures.py.
