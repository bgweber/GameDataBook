"""Figures for Chapter 29, Measuring Live Ops, from out/ch29/liveops.json:

- liveops-calendar: daily revenue with a sale every weekend, against the
  same players with no sales
- liveops-dst: level attempts by Pacific day and by UTC day around the
  spring-forward date
- liveops-sales: each sale schedule's true change in revenue, split into
  sale days and other days, against what a dashboard credits it with
- liveops-club: the discount club's effect by each estimate and the truth,
  and the true effect by how far members lean in

    python code/ch29/liveops.py
    python scripts/figures/ch29_figures.py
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
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch29" / "liveops.json"
R = json.loads(SRC.read_text())
BLUE, ORANGE, AQUA, PURPLE = "#257de0", "#f47230", "#00b894", "#7b61c9"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 8.8
NOTE = "Simulated Gem Garden players; assumptions in code/ch29/liveops.py"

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


def calendar():
    A = R["assumptions"]
    none, weekly = np.array(R["daily"]["none"]), np.array(R["daily"]["weekly"])
    days = np.arange(len(none))
    lo = A["sale_start"] - 12
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    for d in days[A["sale_start"]:]:
        if (d - A["sale_start"]) % 7 < A["sale_length"]:
            ax.axvspan(d - 0.5, d + 0.5, color=ORANGE, alpha=0.10, lw=0)
    ax.plot(days[lo:], none[lo:], color=INK2, lw=1.4, label="No sales")
    ax.plot(days[lo:], weekly[lo:], color=ORANGE, lw=1.6, label="Double coins every weekend")
    ax.set_xlim(lo, len(none) - 1)
    ax.set_ylim(0, None)
    ax.set_xlabel("Day of the calendar")
    ax.set_ylabel("Revenue that day ($)")
    ax.legend(frameon=False, fontsize=8.6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
    ax.set_ylabel("Revenue that day")
    grid(ax)
    fig.subplots_adjust(left=0.12, right=0.98, top=0.9, bottom=0.2)
    save(fig, "liveops-calendar")


def dst():
    D = R["dst"]
    pac = D["attempts_pacific_days"]
    utc = D["attempts_utc_days"]
    dates = sorted(set(pac) & set(utc))
    p = np.array([pac[d] for d in dates])
    u = np.array([utc[d] for d in dates])
    x = np.arange(len(dates))
    i = dates.index(D["date"])
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    ax.plot(x, u / u.mean(), color=INK2, lw=1.4, marker="o", ms=3.5, label="UTC days")
    ax.plot(x, p / p.mean(), color=BLUE, lw=1.6, marker="o", ms=3.5, label="Pacific days")
    ax.annotate("March 8: the Pacific day\nhas 23 hours", (i, p[i] / p.mean()), xytext=(i - 8.5, 0.946),
                fontsize=FS, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    labels = [d[5:].replace("-", "/").lstrip("0") for d in dates]
    ax.set_xticks(x[::2])
    ax.set_xticklabels(labels[::2])
    ax.set_xlabel("Date (2026)")
    ax.set_ylabel("Level attempts, against average")
    ax.legend(frameon=False, fontsize=8.6, loc="upper left")
    grid(ax)
    fig.subplots_adjust(left=0.12, right=0.98, top=0.96, bottom=0.2)
    save(fig, "liveops-dst")


def sales():
    S = R["sales"]
    names = [("weekly", "Every weekend"), ("weekly_no_wait", "Every weekend,\nno waiting"),
             ("monthly", "One weekend\nin four")]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    x = np.arange(len(names))
    w = 0.26
    on = np.array([S[k]["on_sale_days"] for k, _ in names])
    other = np.array([S[k]["other_days"] for k, _ in names])
    true = on + other
    dash = np.array([S[k]["dashboard_incremental"] for k, _ in names])
    ax.bar(x - w, dash, w, color=ORANGE, alpha=0.45, label="Dashboard: sale days against other days")
    ax.bar(x, on, w, color=AQUA, label="True change on sale days")
    ax.bar(x + w, other, w, color=PURPLE, label="True change on other days")
    ax.scatter(x, true, marker="D", s=26, color=INK, zorder=3, label="True change in all")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([n for _, n in names])
    ax.set_ylabel("Revenue, days 40 to 120 ($)")
    ax.legend(frameon=False, fontsize=8.0, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
              scatterpoints=1)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda y, _: f"-${-y:,.0f}" if y < 0 else f"${y:,.0f}"))
    ax.set_ylabel("Revenue, days 40 to 120")
    grid(ax)
    fig.subplots_adjust(left=0.16, right=0.98, top=0.86, bottom=0.2)
    save(fig, "liveops-sales")


def club():
    C = R["club"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.4), gridspec_kw={"width_ratios": [1.25, 1]})
    rows = [("Members against\nnon-members", C["naive"]), ("Before and after\njoining", C["pre_post"]),
            ("Against an\nLTV baseline", C["ltv"]), ("Truth", C["true_lift"])]
    y = np.arange(len(rows))[::-1]
    for yi, (name, v) in zip(y, rows):
        a1.barh(yi, 100 * v, color=INK if name == "Truth" else BLUE, height=0.6)
        if v >= 0:
            a1.text(100 * v + 3, yi, f"{100 * v:+.0f}%", va="center", ha="left", fontsize=FS)
        else:
            a1.text(100 * v + 3, yi, f"{100 * v:+.0f}%", va="center", ha="left", fontsize=FS, color="white")
    a1.axvline(0, color=INK2, lw=0.8)
    a1.set_yticks(y)
    a1.set_yticklabels([n for n, _ in rows], fontsize=FS)
    lim = max(abs(100 * v) for _, v in rows) * 1.35
    a1.set_xlim(-lim, lim)
    a1.set_xlabel("Change in members' revenue (%)")
    grid(a1, "x")
    sh = sorted(C["lift_by_shift"], key=float)
    a2.plot([float(s) for s in sh], [100 * C["lift_by_shift"][s] for s in sh], color=BLUE, lw=1.6,
            marker="o", ms=4)
    a2.axhline(0, color=INK2, lw=0.8)
    a2.scatter([C["shift"]], [100 * C["true_lift"]], s=40, color=INK, zorder=3)
    a2.set_xlabel("How far members lean in\n(log-odds of buying)")
    a2.set_ylabel("True change (%)")
    grid(a2)
    fig.subplots_adjust(left=0.2, right=0.98, top=0.96, bottom=0.24, wspace=0.45)
    save(fig, "liveops-club")


if __name__ == "__main__":
    calendar()
    dst()
    sales()
    club()
