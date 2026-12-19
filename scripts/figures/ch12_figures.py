"""Chapter 12 figures, from out/ch12/ftue.json (code/ch12/ftue.py).

    python scripts/figures/ch12_figures.py

- ftue-funnel: the first-week funnel for every install, step by step.
- ftue-split: the level 3 step by build and phone, where the bug shows.
- ftue-learning: what playtest telemetry says about combining power-ups,
  against who truly learned.
- ftue-paths: three playtest players' first 30 attempts.
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
R = json.loads((ROOT / "out" / "ch12" / "ftue.json").read_text())

BLUE, ORANGE, AQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})
W = 6.6


def save(fig, name):
    fig.savefig(ASSETS / f"{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(ASSETS / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)


def note(ax, text):
    ax.text(1.0, 1.02, text, transform=ax.transAxes, ha="right", va="bottom", fontsize=8.6, color=INK2)


def funnel():
    steps = R["funnel"]["reached"]
    names = list(steps)
    vals = [steps[n] for n in names]
    fig, ax = plt.subplots(figsize=(W, 3.6))
    y = range(len(names))[::-1]
    ax.barh(list(y), vals, color=BLUE, height=0.62)
    for yy, v, n in zip(y, vals, names):
        ax.text(v + 0.012, yy, f"{v:.0%}", va="center", fontsize=9.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels([n[0].upper() + n[1:] for n in names])
    ax.set_xlim(0, 1.1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.set_xlabel("Share of installs reaching the step in their first week")
    note(ax, f"Simulated data, {R['installs']:,} installs")
    save(fig, "ftue-funnel")


def split():
    groups = R["split"]
    order = [g for g in groups if g.startswith("1.0.0")] + [g for g in groups if g.startswith("1.1.0")]
    vals = [groups[g]["finished level 3 of started"] for g in order]
    labels = [g.replace("1.0.0", "Build 1.0.0,").replace("1.1.0", "Build 1.1.0,").replace("ios", "iPhone")
              for g in order]
    fig, ax = plt.subplots(figsize=(W, 3.9))
    y = list(range(len(order)))[::-1]
    colors = [ORANGE if "1.1.0" in g and "phone C" in g else BLUE for g in order]
    ax.barh(y, vals, color=colors, height=0.62)
    for yy, v in zip(y, vals):
        ax.text(v + 0.012, yy, f"{v:.0%}", va="center", fontsize=9.5)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 1.12)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.set_xlabel("Players who won level 3, of those who started it")
    bad = groups["1.1.0 phone C"]
    ax.text(bad["finished level 3 of started"] + 0.09, y[order.index("1.1.0 phone C")],
            f"the bug: {bad['n']:,} players", fontsize=8.6, color=ORANGE, va="center")
    note(ax, "Simulated data; phone models made up")
    save(fig, "ftue-split")


def learning():
    p = R["playtest"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, 6.2))
    rows = p["by attempt"]
    x = [r["attempt"] for r in rows]
    a1.plot(x, [r["combined"] for r in rows], color=BLUE, lw=2, marker="o", ms=4)
    a1.plot(x, [r["learned (truth)"] for r in rows], color=ORANGE, lw=2, marker="o", ms=4)
    a1.text(x[-1], rows[-1]["combined"] - 0.07, "Has combined two power-ups at least once\n(playtest telemetry)",
            ha="right", va="top", fontsize=9, color=BLUE)
    a1.text(x[-1], rows[-1]["learned (truth)"] + 0.05, "Has learned to plan combos (truth)",
            ha="right", va="bottom", fontsize=9, color=ORANGE)
    a1.set_ylim(0, 1.05)
    a1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    a1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    a1.set_xlabel("Attempt number")
    a1.set_title("1. A threshold: has the player combined at all?", loc="left", fontsize=10.5)
    a1.grid(color=GRID)
    curve = p["combos per attempt by 10 attempts"]
    xs = [c["window"] for c in curve]
    labels = [f"{w}-{w + 9}" for w in xs]
    a2.plot(range(len(xs)), [c["learned"] for c in curve], color=ORANGE, lw=2, marker="o", ms=4)
    a2.plot(range(len(xs)), [c["didn't learn"] for c in curve], color=BLUE, lw=2, marker="o", ms=4)
    a2.text(0.0, 1.5, "Learned during the playtest", ha="left", fontsize=9, color=ORANGE)
    a2.text(len(xs) - 1, curve[-1]["didn't learn"] - 0.1, "Didn't learn", ha="right", va="top",
            fontsize=9, color=BLUE)
    a2.set_xticks(range(len(xs)))
    a2.set_xticklabels(labels)
    a2.set_ylim(0, 2.0)
    a2.set_xlabel("Attempts")
    a2.set_ylabel("Combos per attempt")
    a2.set_title("2. A rate: how often does the player combine?", loc="left", fontsize=10.5)
    a2.grid(color=GRID)
    fig.tight_layout(h_pad=2.0)
    fig.text(0.99, -0.01, f"Simulated playtest, {p['players']} players, every attempt played on the engine",
             ha="right", va="top", fontsize=8.6, color=INK2)
    save(fig, "ftue-learning")


def paths():
    picks = R["paths"]
    fig, ax = plt.subplots(figsize=(W, 3.4))
    names = list(picks)
    for row, name in enumerate(names[::-1]):
        d = picks[name]
        for a in d["attempts"]:
            c = a["combos"]
            face = INK if a["won"] else "white"
            ax.scatter(a["n"], row, s=28 + 40 * c, facecolor=face, edgecolor=INK, lw=0.9, zorder=3)
        if d["learned at"]:
            ax.plot([d["learned at"] - 0.5] * 2, [row - 0.32, row + 0.32], color=ORANGE, lw=2, zorder=2)
            ax.text(d["learned at"] - 0.3, row + 0.36, "learns to combine", fontsize=8.6, color=ORANGE,
                    va="bottom")
        last = d["attempts"][-1]
        ax.text(31.2, row, f"level {last['level']}", va="center", fontsize=9, color=INK2)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([n[0].upper() + n[1:] for n in names[::-1]])
    ax.set_xlim(0.3, 33.5)
    ax.set_ylim(-0.6, len(names) - 0.25)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30])
    ax.set_xlabel("Attempt number (filled: won; bigger: more combos in the attempt)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    note(ax, "Simulated playtest; level reached after 30 attempts at right")
    save(fig, "ftue-paths")


if __name__ == "__main__":
    funnel()
    split()
    learning()
    paths()
    print("ch12 figures done")
