"""Figures for Chapter 30, Red Alerts, from out/ch30/redalerts.json:

- redalerts-outage: iOS sessions by hour around the outage, against the
  calendar's forecast and the same players in a quiet quarter
- redalerts-tracking: Android revenue by day in the data lake against the
  store's receipts, around the tracking bug
- redalerts-ltv: the LTV model's prediction for new installs, retrained
  every day on the lake, with and without quarantining the broken days,
  against the same model on correct data

    python code/ch30/redalerts.py
    python scripts/figures/ch30_figures.py
"""
import json
import pathlib
import sys

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch30" / "redalerts.json"
R = json.loads(SRC.read_text())
BLUE, ORANGE, AQUA, PURPLE, RED = "#257de0", "#f47230", "#00b894", "#7b61c9", "#d64545"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
NOTE = "Simulated Gem Garden players; assumptions in code/ch30/redalerts.py"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.0, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.text(0.99, 0.005, NOTE, ha="right", va="bottom", fontsize=8.6, color=INK2, style="italic")
    fig.savefig(OUT / f"{name}.png", dpi=200)
    fig.savefig(OUT / f"{name}.svg")
    plt.close(fig)


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def outage():
    W = R["outage_window"]
    A = R["assumptions"]
    h0 = W["from_hour"]
    t = (h0 + np.arange(len(W["ios_sessions"]))) / 24
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    a, b = A["outage_day"] + A["outage_hours"][0] / 24, A["outage_day"] + A["outage_hours"][1] / 24
    ax.axvspan(a, b, color=RED, alpha=0.12, lw=0)
    ax.plot(t, W["quiet"], color=INK2, lw=1.0, label="Same players, quiet quarter")
    ax.plot(t, W["forecast"], color=BLUE, lw=1.2, ls="--", label="Forecast")
    ax.plot(t, W["ios_sessions"], color=ORANGE, lw=1.6, label="iOS sessions")
    ax.set_xlim(t[0], t[-1])
    ax.set_ylim(0, None)
    ax.set_xticks(np.arange(int(t[0]), int(t[-1]) + 1))
    ax.set_xlabel("Day of the calendar (UTC)")
    ax.set_ylabel("Sessions started that hour")
    ax.legend(frameon=False, fontsize=8.6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
    grid(ax)
    fig.subplots_adjust(left=0.12, right=0.98, top=0.9, bottom=0.2)
    save(fig, "redalerts-outage")


def tracking():
    A = R["assumptions"]
    lake = np.array(R["hourly"]["lake_revenue"][1]).reshape(-1, 24).sum(1)
    rec = np.array(R["hourly"]["revenue"][1]).reshape(-1, 24).sum(1)
    d = np.arange(len(lake))
    lo, hi = A["track_days"][0] - 14, A["track_days"][1] + 14
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    ax.axvspan(A["track_days"][0] - 0.5, A["track_days"][1] - 0.5, color=RED, alpha=0.12, lw=0)
    ax.plot(d[lo:hi], rec[lo:hi], color=INK2, lw=1.4, label="Store receipts")
    ax.plot(d[lo:hi], lake[lo:hi], color=ORANGE, lw=1.6, label="Revenue in the data lake")
    ax.set_xlim(lo, hi - 1)
    ax.set_ylim(0, None)
    ax.set_xlabel("Day of the calendar")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
    ax.set_ylabel("Android revenue that day")
    ax.legend(frameon=False, fontsize=8.6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    grid(ax)
    fig.subplots_adjust(left=0.12, right=0.98, top=0.9, bottom=0.2)
    save(fig, "redalerts-tracking")


def ltv():
    A, L = R["assumptions"], R["ltv"]
    days = np.array(L["days"])
    truth = np.array(L["truth"])
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.axvspan(A["track_days"][0] - 0.5, A["track_days"][1] - 0.5, color=RED, alpha=0.12, lw=0)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.plot(days, np.array(L["broken"]) / truth - 1, color=ORANGE, lw=1.6, label="Retrained on the lake")
    ax.plot(days, np.array(L["quarantined"]) / truth - 1, color=AQUA, lw=1.6,
            label=f"Broken days quarantined from day {A['quarantine_day']}")
    ax.set_xlim(days[0], days[-1])
    ax.set_xlabel("Day of the calendar")
    ax.set_ylabel("Predicted first-week revenue,\nagainst correct data")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.legend(frameon=False, fontsize=8.6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    grid(ax)
    fig.subplots_adjust(left=0.15, right=0.98, top=0.9, bottom=0.2)
    save(fig, "redalerts-ltv")


if __name__ == "__main__":
    outage()
    tracking()
    ltv()
    print("Figures in assets/: redalerts-outage, redalerts-tracking, redalerts-ltv")
