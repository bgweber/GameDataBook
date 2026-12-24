"""Figures for Chapter 22, Bots That Play Like People.

Writes three figures to assets/, as PNG, from out/ch22/humanlike.json:

- humanlike-match: how often each bot would have played the person's move
  (top 1, and top 3 for the bots that rank moves)
- humanlike-setup: setup moves a game, the person against the bots, on the
  playtest islands and on levels 1 to 10, counted by the same detector
- humanlike-disagree: one position from the replays where the person and
  the greedy bot split, the person's setup move and the power-up it led to,
  drawn from the engine's view (scripts/figures/boards.py)

While the playtest replays don't exist, the analysis runs on stand-in
replays and both figures say "Stand-in data" on their face.

    python code/ch22/humanlike.py
    python scripts/figures/ch22_figures.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch22"))
sys.path.insert(0, str(ROOT / "scripts" / "figures"))
OUT = ROOT / "assets"
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "ch22" / "humanlike.json"
R = json.loads(SRC.read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
PERSON = "Stand-in player" if R["standin"] else "Person (expert)"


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


def standin_mark(fig):
    if R["standin"]:
        fig.text(0.99, 0.015, "Stand-in data: a stand-in player, not a person",
                 ha="right", va="bottom", fontsize=8.6, color=ORANGE, style="italic")


def match():
    M = R["match"]
    order = [("random", "Random"), ("typical", "Typical player (skill 0.2)"),
             ("greedy", "Greedy"), ("combos", "Greedy + combos"), ("planner", "Greedy + planner"),
             ("both", "Greedy + combos + planner"), ("search", "Search"),
             ("imitation", "Imitation model")]
    order = [(k, n) for k, n in order if k in M]
    fig, ax = plt.subplots(figsize=(6.6, 4.1))
    y = np.arange(len(order))[::-1]
    for yi, (k, name) in zip(y, order):
        t1, t3 = M[k]["top1"], M[k]["top3"]
        if t3 is not None:
            ax.barh(yi, t3, color=BLUE, alpha=0.28, height=0.62)
            ax.text(t3 + 0.012, yi, f"{t3:.0%} in top 3", va="center", fontsize=8.6, color=INK2)
        ax.barh(yi, t1, color=AQUA if k == "imitation" else BLUE, height=0.62)
        ax.text(0.008, yi, f"{t1:.0%}", va="center", fontsize=8.6, color="white", fontweight="bold")
    ax.set_yticks(y, [n for _, n in order], fontsize=9.0)
    ax.set_xlim(0, 1.12)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"], fontsize=8.6)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set_xlabel(f"Share of positions where the bot picks the {PERSON.lower()}'s move\n"
                  f"({R['positions']:,} positions in {R['games']} games)", fontsize=9.0)
    fig.subplots_adjust(left=0.36, right=0.97, top=0.96, bottom=0.24)
    standin_mark(fig)
    save(fig, "humanlike-match")


def setup():
    G = R["groups"]
    who = [("person", PERSON, ORANGE), ("greedy", "Greedy", INK2), ("planner", "Greedy + planner", BLUE),
           ("typical", "Typical player", "#9fb7d9"), ("typical_planner", "Typical + planner", AQUA)]
    groups = [("islands", "Playtest islands"), ("first_ten", "Levels 1 to 10")]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    w = 0.15
    for gi, (g, gname) in enumerate(groups):
        for wi, (k, name, col) in enumerate(who):
            v = G[g][f"{k}_setup"]
            x = gi + (wi - 2) * w
            ax.bar(x, v, width=w * 0.92, color=col)
            ax.text(x, v + 0.04, f"{v:.1f}", ha="center", fontsize=8.6, color=INK)
    ax.set_xticks(range(len(groups)), [n for _, n in groups], fontsize=9.6)
    ax.set_ylabel("Setup moves a game", fontsize=9.6)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    top = max(G[g][f"{k}_setup"] for g, _ in groups for k, _, _ in who)
    ax.set_ylim(0, top * 1.25 + 0.2)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in who]
    ax.legend(handles, [n for _, n, _ in who], fontsize=8.6, frameon=False, ncol=3,
              loc="upper right", bbox_to_anchor=(1.0, 1.0))
    fig.subplots_adjust(left=0.1, right=0.98, top=0.95, bottom=0.17)
    standin_mark(fig)
    save(fig, "humanlike-setup")


def disagree():
    """Four boards: the position with both moves marked, the board after
    greedy's move, the board after the person's setup move with the next
    swap marked, and the power-up that swap made."""
    import match3
    import boards
    import humanlike as H
    ex = R.get("disagreements", {}).get("example")
    if ex is None:
        print("no disagreement example in the results; skipping humanlike-disagree")
        return
    reps = [r for r in H.read_replays(ROOT / "playtest" / "ch22")
            if r["level"] == ex["level"] and r["seed"] == ex["seed"]] if not R["standin"] else []
    rep = reps[0] if reps else next(r for r in H.standin_replays()
                                    if r["level"] == ex["level"] and r["seed"] == ex["seed"])
    g = match3.Game(H.replay_level(rep), rep["seed"])
    for m in rep["moves"][:ex["t"]]:
        g.step(m)
    v0 = g.view()
    gg = g.clone()
    gg.step(ex["greedy_move"])
    v1 = gg.view()
    g.step(ex["person_move"])
    v2 = g.view()
    g.step(ex["next_move"])
    v3 = g.view()
    made = [(r, c) for r, row in enumerate(v3["board"]) for c, cell in enumerate(row)
            if cell["tile"] and cell["tile"]["special"] not in ("none", "acorn")
            and not (v2["board"][r][c]["tile"] and v2["board"][r][c]["tile"]["special"] == cell["tile"]["special"])]
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 7.6))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01, wspace=0.04, hspace=0.12)
    mc = boards.move_cells
    GREEDY_DID = {"plain match": "a plain match", "makes a power-up": "it makes a power-up",
                  "fires a power-up": "it fires a power-up", "combines power-ups": "a combo"}
    panels = [(v0, "1. The person's move (blue), greedy's (orange)", mc(ex["person_move"]), mc(ex["greedy_move"]), ()),
              (v1, f"2. Greedy's move instead: {GREEDY_DID[ex['greedy']]}", (), mc(ex["greedy_move"]), ()),
              (v2, "3. After the person's setup move: next swap", mc(ex["next_move"]), (), ()),
              (v3, "4. The power-up that swap made", (), (), made)]
    for ax, (v, title, marks, marks2, hits) in zip(axes.ravel(), panels):
        boards.board(ax, v, title, marks=marks, marks2=marks2, hits=hits)
    standin_mark(fig)
    save(fig, "humanlike-disagree")


if __name__ == "__main__":
    style()
    match()
    setup()
    disagree()
    print("wrote humanlike-match, humanlike-setup, and humanlike-disagree")
