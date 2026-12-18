"""Figures for Chapter 14, Retention and Churn.

Writes five figures to assets/, as PNG, from out/ch14/retention.json:

- churn-survival: Kaplan-Meier survival by day after install, from the
  "gone after 14 idle days" rule and from the simulator's true quits
- churn-label-window: how the churn label's window trades false churners
  for waiting
- churn-drivers: a Madden-style driver analysis, and what it predicts for
  easier and harder levels against the true change
- churn-offer-reasons: the true effect of two weeks of start boosters, by
  why the player would have quit, and by targeting rule
- churn-deciles: the offer's true effect by decile of churn risk and of
  predicted uplift

    python code/ch14/retention.py
    python scripts/figures/ch14_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = json.loads((ROOT / "out" / "ch14" / "retention.json").read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
NOTE = "Simulated data, 100,000 installs"


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.0,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    plt.close(fig)


def note(ax, text=NOTE, y=-0.2):
    ax.text(1.0, y, text, transform=ax.transAxes, ha="right", va="top", fontsize=8.6, color=INK2)


def survival():
    s = RES["survival"]
    days = range(len(s["true"]))
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.95, bottom=0.2)
    ax.plot(days, [100 * v for v in s["true"]], color=ORANGE, lw=2.2)
    ax.plot(days, [100 * v for v in s["observed"]], color=BLUE, lw=1.8, ls=(0, (4, 2)))
    ax.plot(days, [100 * v for v in s["naive"]], color=INK2, lw=1.6)
    ax.text(20.5, 100 * s["true"][20] + 4, "Truth (solid) and\nKaplan-Meier (dashed)", color=INK,
            fontsize=9.4)
    ax.text(12.5, 11, "Every last session\ncounted as churn", color=INK2, fontsize=9.4, va="top")
    ax.set_xlabel("Days after install")
    ax.set_ylabel("Share of installs (%)")
    ax.set_ylim(0, 100)
    ax.set_xlim(0, 30)
    ax.grid(axis="y", color=GRID)
    note(ax, f"Simulated data, as of day {s['as_of_day']}, {s['installs']:,} installs with 14 days of data",
         y=-0.17)
    save(fig, "churn-survival")


def label_window():
    rows = RES["labels"]
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    fig.subplots_adjust(left=0.14, right=0.97, top=0.92, bottom=0.2)
    x = range(len(rows))
    prec = [100 * r["precision"] for r in rows]
    ax.bar(x, prec, color=BLUE, width=0.55)
    for i, r in enumerate(rows):
        ax.text(i, prec[i] + 2, f"{prec[i]:.0f}%", ha="center", fontsize=9.6, color=INK, fontweight="bold")
        ax.text(i, 8, f"{r['on_a_break']:,} on\na break", ha="center", fontsize=8.8, color="white")
    ax.set_xticks(list(x), [f"{r['days']} days" for r in rows])
    ax.set_xlabel("Idle days, from day 7, before a player is labeled churned")
    ax.set_ylabel("Labeled who had\nreally quit (%)")
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    note(ax, y=-0.2)
    save(fig, "churn-label-window")


def drivers():
    d = RES["drivers"]
    names = {"sessions": "Sessions", "active_days": "Days played", "attempts": "Level attempts",
             "win_rate": "Win rate", "first_try_share": "Wins on the first try",
             "levels": "Levels cleared", "out_of_lives": "Times out of lives",
             "coin_refills": "Refills with coins", "purchases": "Purchases"}
    eff = sorted(d["unique_effects"].items(), key=lambda kv: kv[1]["per_sd"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 6.6), gridspec_kw={"height_ratios": [1.5, 1]})
    fig.subplots_adjust(left=0.3, right=0.96, top=0.94, bottom=0.11, hspace=0.6)
    vals = [v["per_sd"] for _, v in eff]
    a1.barh(range(len(eff)), vals, color=[ORANGE if v < 0 else BLUE for v in vals], height=0.6)
    a1.set_yticks(range(len(eff)), [names[k] for k, _ in eff])
    a1.axvline(0, color=INK2, lw=0.8)
    a1.set_xlabel("Predicted days played (days 7 to 34), change per SD")
    a1.set_title("1. What a model of days played says drives them", loc="left", fontsize=10.4, x=-0.4)
    a1.grid(axis="x", color=GRID)
    a1.set_axisbelow(True)
    arms = d["arms"]
    labels = [f"Easier levels\n(win rate +{100 * arms['easier']['win_rate_change']:.1f} points)",
              f"Harder levels\n(win rate {100 * arms['harder']['win_rate_change']:.1f} points)"]
    model = [arms["easier"]["model_says"], arms["harder"]["model_says"]]
    true = [arms["easier"]["true_change"], arms["harder"]["true_change"]]
    y = [0, 1]
    a2.barh([v + 0.18 for v in y], model, height=0.34, color=INK2)
    a2.barh([v - 0.18 for v in y], true, height=0.34, color=ORANGE)
    for i in y:
        a2.text(model[i] + (0.003 if model[i] >= 0 else -0.003), i + 0.18, f"model {model[i]:+.2f}",
                va="center", ha="left" if model[i] >= 0 else "right", fontsize=9, color=INK2)
        a2.text(true[i] - 0.003, i - 0.18, f"true {true[i]:+.2f}", va="center", ha="right",
                fontsize=9, color=ORANGE)
    a2.set_yticks(y, labels)
    a2.invert_yaxis()
    a2.axvline(0, color=INK2, lw=0.8)
    a2.set_xlim(-0.16, 0.06)
    a2.set_xticks([-0.15, -0.1, -0.05, 0, 0.05])
    a2.set_xlabel("Change in days played (days 7 to 34) per player")
    a2.set_title("2. What the model predicts for a change, and what it does", loc="left",
                 fontsize=10.4, x=-0.4)
    note(a2, y=-0.32)
    save(fig, "churn-drivers")


def offer():
    t = RES["targeting"]
    reasons = [("frustration", "Would quit from frustration"), ("drift", "Would quit for no game reason"),
               ("still playing", "Still playing at day 60"), ("boredom", "Would quit from boredom")]
    rules = [("everyone", "Everyone"), ("random", "A random 10%"),
             ("highest churn risk", "Highest churn risk"),
             ("highest churn risk among players likely to come back",
              "Highest churn risk, among\nplayers likely to come back"),
             ("highest predicted uplift", "Highest predicted uplift")]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 6.4))
    fig.subplots_adjust(left=0.36, right=0.95, top=0.94, bottom=0.13, hspace=0.6)
    v = [t["by_reason"][k]["extra_days"] for k, _ in reasons]
    a1.barh(range(len(v)), v, color=[BLUE if x > 0 else ORANGE for x in v], height=0.6)
    a1.set_yticks(range(len(v)), [f"{lab}\n({t['by_reason'][k]['players']:,} players)" for k, lab in reasons])
    a1.invert_yaxis()
    for i, x in enumerate(v):
        a1.text(x + (0.04 if x > 0 else -0.04), i, f"{x:+.2f}", va="center",
                ha="left" if x > 0 else "right", fontsize=9.4)
    a1.axvline(0, color=INK2, lw=0.8)
    a1.set_xlim(min(v) - 0.5, max(v) + 0.5)
    a1.set_xlabel("Extra days played, days 7 to 34, per player")
    a1.set_title("1. Two weeks of start boosters, by why players quit", loc="left", fontsize=10.4,
                 x=-0.5)
    v = [t["rules"][k]["extra_days_per_player"] for k, _ in rules]
    a2.barh(range(len(v)), v, color=[BLUE if x > 0 else ORANGE for x in v], height=0.6)
    a2.set_yticks(range(len(v)), [lab for _, lab in rules])
    a2.invert_yaxis()
    for i, x in enumerate(v):
        a2.text(x + (0.02 if x > 0 else -0.02), i, f"{x:+.2f}", va="center",
                ha="left" if x > 0 else "right", fontsize=9.4)
    a2.axvline(0, color=INK2, lw=0.8)
    a2.set_xlim(min(v) - 0.25, max(v) + 0.3)
    a2.set_xlabel("Extra days played, days 7 to 34, per player offered")
    a2.set_title("2. The same offer, by who gets it (later installs)", loc="left", fontsize=10.4,
                 x=-0.5)
    note(a2, y=-0.28)
    save(fig, "churn-offer-reasons")


def deciles():
    t = RES["targeting"]
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    fig.subplots_adjust(left=0.15, right=0.97, top=0.93, bottom=0.2)
    xs = list(range(1, 11))
    c = [t["by_churn_decile"][str(i)] for i in xs]
    u = [t["by_uplift_decile"][str(i)] for i in xs]
    ax.plot(xs, c, color=INK2, lw=1.8, marker="o", ms=4)
    ax.plot(xs, u, color=BLUE, lw=2.2, marker="o", ms=4)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.text(4.6, c[4] + 0.08, "By churn risk", color=INK2, fontsize=9.6, ha="center")
    ax.text(7.2, u[6] - 0.17, "By predicted uplift", color=BLUE, fontsize=9.6)
    ax.set_xticks(xs)
    ax.set_xlabel("Decile, lowest (1) to highest (10)")
    ax.set_ylabel("True extra days played\nper player")
    ax.grid(axis="y", color=GRID)
    note(ax, y=-0.17)
    save(fig, "churn-deciles")


if __name__ == "__main__":
    style()
    survival()
    label_window()
    drivers()
    offer()
    deciles()
