"""Figures for Chapter 4, from the simulator's outputs.

    cd sim && python -m gemsim --installs 100000 --days 60 --out ../lake
    python code/ch04/churn.py lake      # writes out/ch04/results.json
    python code/ch04/sweep.py           # writes out/ch04/sweep.csv
    python code/ch04/grid_check.py lake # writes out/ch04/grid_check.json
    python code/ch04/one_player.py lake # then trace_player.py lake
    python scripts/figures/ch04_figures.py

The diagrams (sim-architecture, sim-session-flow) are drawn here too; the
other figures read the lake, the win-rate table, and out/ch04.
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = ROOT / "out" / "ch04"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9.5,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "axes.linewidth": 0.8,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
        "svg.fonttype": "none"})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


def tint(hex_color, amount):
    """Mix a color with white; amount 0 is white, 1 the color."""
    rgb = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)])
    mixed = 255 - (255 - rgb) * amount
    return "#" + "".join(f"{int(round(v)):02x}" for v in mixed)


def box(ax, x, y, w, h, title, body, color, dashed=False, size=10.5):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
        fc=tint(color, 0.12), ec=color, lw=1.4, ls=(0, (4, 2.5)) if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="top",
            fontsize=size, fontweight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.55, body, ha="center", va="top",
            fontsize=8.6, color=INK, linespacing=1.3)


def arrow(ax, start, end, label=None, color=INK2, dashed=False,
          label_xy=None, ha="center", rad=0.0, label_color=None):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=10, lw=1.2,
        color=color, ls=(0, (3, 2)) if dashed else "-",
        connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        lx, ly = label_xy or ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.12)
        ax.text(lx, ly, label, ha=ha, va="bottom", fontsize=8.6,
                color=label_color or INK2, linespacing=1.2)


def architecture():
    """The simulator's two layers: levels played move by move, and players
    simulated attempt by attempt, joined by the win-rate table and a sample
    of attempts played on the real engine."""
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(6.6, 4.15))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.1, 13.4); ax.set_ylim(-0.1, 8.3); ax.axis("off")
    # The two layers, as bands, with a gap between them for what crosses.
    for y0, h, color, label in ((4.85, 3.35, BLUE, "Layer 1: levels, move by move"),
                                (0.0, 3.95, ORANGE, "Layer 2: players, attempt by attempt")):
        ax.add_patch(Rectangle((0.0, y0), 13.3, h, fc=tint(color, 0.05), ec=tint(color, 0.35), lw=1.0))
        ax.text(0.2, y0 + h - 0.15, label, ha="left", va="top", fontsize=9.6, fontweight="bold", color=color)
    box(ax, 0.3, 5.1, 2.8, 2.15, "Levels", "50 level files,\nthe engine at\nrules v10", AQUA)
    box(ax, 4.1, 5.1, 3.6, 2.15, "Skill bot", "in the engine; looks\none move ahead with\nprobability = skill", BLUE)
    box(ax, 9.3, 5.1, 3.7, 2.15, "Win-rate table", "every level at nine\nskills, 100 games\neach; stamped", BLUE)
    box(ax, 0.3, 0.35, 2.8, 2.75, "Players", "traits drawn at\ninstall, by\ncampaign", ORANGE)
    box(ax, 4.1, 0.35, 3.6, 2.75, "Player simulator", "sessions, attempts,\nlives, purchases,\nand quitting", ORANGE)
    for y, title, txt, color, dashed in ((2.25, "Replays", "played move by move", BLUE, True),
                                          (1.3, "Bronze events", "what the game sends", INK2, False),
                                          (0.35, "Truth", "why and when they quit", ORANGE, True)):
        ax.add_patch(FancyBboxPatch((9.3, y), 3.7, 0.85, boxstyle="round,pad=0,rounding_size=0.12",
                                    fc=tint(color, 0.12), ec=color, lw=1.4, ls=(0, (4, 2.5)) if dashed else "-"))
        ax.text(11.15, y + 0.6, title, ha="center", va="center", fontsize=9.4, fontweight="bold", color=INK)
        ax.text(11.15, y + 0.25, txt, ha="center", va="center", fontsize=8.0, color=INK)
    arrow(ax, (3.1, 6.15), (4.1, 6.15), "plays", label_xy=(3.6, 6.25))
    arrow(ax, (7.7, 6.15), (9.3, 6.15), "measures\nonce", label_xy=(8.5, 6.25))
    arrow(ax, (3.1, 1.7), (4.1, 1.7))
    # Between the layers.
    arrow(ax, (9.9, 5.1), (7.7, 3.1), color=BLUE)
    ax.text(9.35, 4.4, "99%: drawn from the table", ha="left", va="center", fontsize=8.6, color=BLUE)
    arrow(ax, (6.6, 3.1), (6.6, 5.1), color=ORANGE)
    ax.text(6.45, 4.4, "1%: played by the bot", ha="right", va="center", fontsize=8.6,
            color=ORANGE)
    arrow(ax, (7.7, 2.2), (9.3, 2.65))
    arrow(ax, (7.7, 1.7), (9.3, 1.72))
    arrow(ax, (7.7, 1.2), (9.3, 0.8))
    arrow(ax, (12.7, 3.1), (12.7, 5.1), color=AQUA, dashed=True)
    ax.text(12.55, 3.55, "check", ha="right", va="center", fontsize=8.6, color=AQUA)
    save(fig, "sim-architecture")


def retention(r):
    d = pd.DataFrame(r["retention"])
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    ax.plot(d.day, d.not_quit * 100, color=ORANGE, lw=2)
    ax.plot(d.day, d.observed * 100, color=BLUE, lw=2)
    ax.text(16, d.not_quit.iloc[16] * 100 + 5, "Hasn't quit (the truth)", color=INK, fontsize=9)
    ax.text(16, d.observed.iloc[16] * 100 - 7.5, "Played that day (what a team sees)", color=INK, fontsize=9)
    for day in (1, 7, 30):
        for col in ("not_quit", "observed"):
            v = d[col].iloc[day] * 100
            ax.plot(day, v, "o", ms=4.5, color=ORANGE if col == "not_quit" else BLUE, mec="white", mew=0.8)
            ax.annotate(f"{v:.0f}%", (day, v), textcoords="offset points", xytext=(5, 4) if day < 30 else (6, -3),
                        fontsize=8.5, color=INK)
    ax.set_xlim(0, 30); ax.set_ylim(0, 102)
    ax.set_xticks([0, 1, 7, 14, 21, 30])
    ax.set_xlabel("Days since install"); ax.set_ylabel("Share of installs (%)")
    fig.subplots_adjust(left=0.09, right=0.93, top=0.96, bottom=0.15)
    save(fig, "sim-retention-truth")


def sweet_spot(s):
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.0))
    x = s.win_rate * 100
    a.plot(x, s.d30 * 100, color=BLUE, lw=2, marker="o", ms=4.5, mec="white", mew=0.8)
    best = s.d30.idxmax()
    a.annotate(f"As designed:\n{s.d30[best] * 100:.1f}% at a\n{s.win_rate[best] * 100:.0f}% win rate",
               (x[best], s.d30[best] * 100), xytext=(x[best] + 2, 1.0), fontsize=8.3, ha="center",
               color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    a.set_xlabel("Share of attempts won (%)"); a.set_ylabel("D30 retention (%)")
    a.set_title("A  Retention", loc="left", fontsize=10, fontweight="bold", color=INK)
    a.set_ylim(0, 7); a.invert_xaxis()
    b.plot(x, s.quit_frustration * 100, color=ORANGE, lw=2, marker="o", ms=4.5, mec="white", mew=0.8)
    b.plot(x, s.quit_boredom * 100, color=AQUA, lw=2, marker="o", ms=4.5, mec="white", mew=0.8)
    b.text(50, 36, "Frustration", color=INK, fontsize=8.8, ha="right")
    b.text(80, 36, "Boredom", color=INK, fontsize=8.8, ha="left")
    b.set_xlabel("Share of attempts won (%)"); b.set_ylabel("Installs that quit by day 30 (%)")
    b.set_title("B  Why they quit", loc="left", fontsize=10, fontweight="bold", color=INK)
    b.set_ylim(0, 45); b.invert_xaxis()
    for ax in (a, b):
        ax.text(0.99, -0.27, "Harder →", transform=ax.transAxes, ha="right", fontsize=8, color=INK2)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.22, wspace=0.32)
    save(fig, "sim-sweet-spot")


def model(r):
    d = pd.DataFrame(r["deciles"])
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    ax.plot(d.decile, d.pred * 100, color=INK2, lw=1.4, ls="--")
    ax.plot(d.decile, d.observed * 100, color=BLUE, lw=2, marker="o", ms=4.5, mec="white", mew=0.8)
    ax.plot(d.decile, d.truth * 100, color=ORANGE, lw=2, marker="o", ms=4.5, mec="white", mew=0.8)
    ax.text(10.25, d.pred.iloc[-1] * 100 + 3.5, "Predicted", color=INK2, fontsize=8.8, va="center")
    ax.text(10.25, d.observed.iloc[-1] * 100 - 1.5, "Not active on day 7", color=INK, fontsize=8.8, va="center")
    ax.text(10.25, d.truth.iloc[-1] * 100, "Quit by day 7 (truth)", color=INK, fontsize=8.8, va="center")
    ax.set_xticks(range(1, 11)); ax.set_xlim(0.7, 10.2); ax.set_ylim(30, 100)
    ax.set_xlabel("Decile of predicted risk (1 = lowest)"); ax.set_ylabel("Share of installs (%)")
    fig.subplots_adjust(left=0.09, right=0.73, top=0.96, bottom=0.16)
    save(fig, "sim-churn-model")


def two_speeds(g):
    """How far the table's prediction falls below the attempts the bot played
    move by move, by skill, with the coarse skill grid and the full one."""
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    edges = [0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 1.0]
    labels = [f"{a:.1f}-{b:.1f}" for a, b in zip(edges, edges[1:])]
    for name, color, ls in [("coarse", INK2, "--"), ("full", BLUE, "-")]:
        d = pd.DataFrame(g["grids"][name]["by_skill"])
        gap = (d.played - d.table) * 100
        ax.plot(range(len(d)), gap, color=color, ls=ls, lw=2 if name == "full" else 1.5,
                marker="o", ms=5, mec="white", mew=0.8)
    ax.text(2.5, 2.12, "Skills every 0.2", fontsize=8.8, color=INK2, ha="center")
    ax.text(1.5, 0.62, "Skills every 0.1 up to 0.6", fontsize=8.8, color=INK, ha="center")
    ax.set_ylim(-0.3, 2.4)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_xlabel("Player's skill when the attempt was played")
    ax.set_ylabel("Played minus table\n(win rate, points)")
    fig.subplots_adjust(left=0.13, right=0.97, top=0.95, bottom=0.17)
    save(fig, "sim-two-speeds")


def win_heatmap():
    """The win-rate table: every level at every measured skill."""
    rates = pd.read_csv(ROOT / "sim" / "data" / "skill_rates.csv")
    rates["win"] = rates.wins / rates.games
    grid = rates.pivot(index="skill", columns="level", values="win").sort_index()
    skills = grid.index.values
    edges = np.concatenate([[0], (skills[1:] + skills[:-1]) / 2, [1]])
    lv = np.arange(0.5, grid.shape[1] + 1)
    cmap = LinearSegmentedColormap.from_list("win", [tint(BLUE, 0.06), BLUE, "#0b3a73"])
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    ax.grid(False)
    m = ax.pcolormesh(lv, edges, grid.values * 100, cmap=cmap, vmin=0, vmax=100, shading="flat",
                      edgecolors="white", linewidth=0.3)
    # Where each level crosses two wins in three.
    cross = []
    for col in grid.columns:
        w = grid[col].values
        i = np.argmax(w >= 2 / 3) if (w >= 2 / 3).any() else None
        if i is None or i == 0:
            cross.append(np.nan if i is None else skills[0])
        else:
            cross.append(skills[i - 1] + (2 / 3 - w[i - 1]) / (w[i] - w[i - 1]) * (skills[i] - skills[i - 1]))
    ax.step(np.arange(1, grid.shape[1] + 1), cross, where="mid", color=ORANGE, lw=2)
    ax.text(50.6, cross[-1], "two wins\nin three", color=ORANGE, fontsize=8.6, va="center", ha="left")
    ax.set_xlim(0.5, 50.5); ax.set_ylim(0, 1)
    ax.set_xticks([1, 10, 20, 30, 40, 50])
    ax.set_xlabel("Level"); ax.set_ylabel("Bot's skill")
    fig.subplots_adjust(left=0.09, right=0.80, top=0.96, bottom=0.16)
    cax = fig.add_axes([0.905, 0.16, 0.018, 0.80])
    cb = fig.colorbar(m, cax=cax)
    cb.set_label("Win rate (%)", color=INK); cb.outline.set_visible(False)
    save(fig, "sim-win-heatmap")


def population():
    """Who installs: skill, patience by source, and who's still a player on day 7."""
    import duckdb
    t = duckdb.sql(f"SELECT * FROM read_parquet('{ROOT}/lake/truth/players.parquet')").df()
    t["paid"] = t.source != "organic"
    t["d7"] = t.quit_ts.isna() | (t.quit_ts > t.install_ts + pd.Timedelta(days=7))
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(6.6, 2.7), gridspec_kw={"width_ratios": [1, 1, 1.1]})
    a.hist(t.skill, bins=np.linspace(0, 1, 26), color=BLUE, edgecolor="white", linewidth=0.6)
    med = t.skill.median()
    a.axvline(med, color=INK, lw=1, ls="--")
    a.text(med + 0.03, a.get_ylim()[1] * 0.9, f"median\n{med:.2f}", fontsize=8.3, color=INK, va="top")
    a.set_xlabel("Skill"); a.set_ylabel("Installs"); a.set_title("A  Skill", loc="left", fontsize=9.5, color=INK)
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
    bins = np.linspace(0, 12, 31)
    for paid, color, name in ((False, AQUA, "Organic"), (True, ORANGE, "Paid")):
        x = t[t.paid == paid].patience
        b.hist(x, bins=bins, density=True, histtype="step", color=color, lw=1.8)
        b.text(6.2, 0, name, color=color, fontsize=8.6, ha="left", gid=name)
    top = b.get_ylim()[1]
    for txt in b.texts:
        txt.set_y(top * (0.62 if txt.get_text() == "Organic" else 0.75))
    b.set_xlabel("Patience (losses)"); b.set_yticks([]); b.set_title("B  Patience", loc="left", fontsize=9.5, color=INK)
    src = t.groupby("source").d7.mean().sort_values()
    names = {"organic": "Organic", "net_a_ios_t1": "A, iOS", "net_a_android_t2": "A, Android",
             "net_b_android_t1": "B, Android"}
    colors = [AQUA if s == "organic" else ORANGE for s in src.index]
    c.barh([names.get(s, s) for s in src.index], src.values * 100, color=colors, height=0.6)
    for i, v in enumerate(src.values):
        c.text(v * 100 + 1, i, f"{v * 100:.0f}%", va="center", fontsize=8.3, color=INK)
    c.set_xlim(0, 50); c.grid(axis="y", visible=False)
    c.set_xlabel("Haven't quit by day 7 (%)"); c.set_title("C  By source (network)", loc="left", fontsize=9.5, color=INK)
    c.tick_params(axis="y", labelsize=8.3)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.88, bottom=0.18, wspace=0.42)
    save(fig, "sim-population")


def session_flow():
    """One session: attempts, lives, and the decision to quit."""
    fig = plt.figure(figsize=(6.6, 3.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.1, 13.4); ax.set_ylim(0.3, 8.0); ax.axis("off")
    box(ax, 0.1, 6.0, 2.7, 1.5, "Session", "near the player's\nusual hour", INK2)
    box(ax, 3.6, 6.0, 2.9, 1.5, "Attempt", "the next level\nnot yet beaten", INK2)
    box(ax, 7.4, 6.0, 2.9, 1.5, "Win", "coins; F × 0.6;\nB + 1 on a first try", BLUE)
    box(ax, 3.6, 3.4, 2.9, 1.5, "Loss", "a life; F + 1;\nB × 0.5", ORANGE)
    box(ax, 7.4, 3.2, 2.9, 1.9, "Out of lives", "refill with 500 coins,\nbuy a coin pack,\nor stop: F + 1.5", ORANGE,
        dashed=True)
    box(ax, 10.9, 4.2, 2.4, 0.75, "Session ends", "", INK2, size=10.0)
    box(ax, 3.6, 0.5, 9.7, 1.2, "Quit?",
        "chance = base rate + 0.15 × (F past patience) + 0.10 × (B past tolerance)", AQUA)
    arrow(ax, (2.8, 6.75), (3.6, 6.75))
    arrow(ax, (6.5, 6.75), (7.4, 6.75))
    arrow(ax, (5.05, 6.0), (5.05, 4.9))
    arrow(ax, (7.4, 7.25), (6.5, 7.25), "next attempt", label_xy=(6.95, 7.6), rad=0.0)
    arrow(ax, (4.4, 4.9), (4.4, 6.0), "lives left", label_xy=(4.3, 5.3), ha="right")
    arrow(ax, (6.5, 4.15), (7.4, 4.15), "none", label_xy=(6.95, 4.25))
    arrow(ax, (8.85, 5.1), (8.85, 6.0), "refill\nor buy", label_xy=(9.0, 5.25), ha="left", color=ORANGE,
          label_color=ORANGE)
    arrow(ax, (10.3, 6.4), (11.6, 4.95), "attempts\nused up", label_xy=(11.15, 6.25), ha="left")
    arrow(ax, (10.3, 3.9), (10.9, 4.5), "stop", label_xy=(10.35, 3.55), ha="left")
    arrow(ax, (12.1, 4.2), (12.1, 1.7))
    arrow(ax, (3.6, 1.1), (1.45, 6.0), "if not, a later\nsession", label_xy=(0.25, 2.6), ha="left", rad=-0.25)
    ax.text(0.25, 1.0, "F: frustration\nB: boredom", fontsize=8.6, color=INK2, va="center")
    save(fig, "sim-session-flow")


def one_player():
    """The player from 'Following One Player', attempt by attempt."""
    d = json.loads((RES / "one_player_trace.json").read_text())
    tr = d["trace"]
    att = [e for e in tr if e["kind"] == "attempt"]
    sess = [e for e in tr if e["kind"] == "session"]
    x = np.arange(1, len(att) + 1)
    t_end = np.array([e["t"] for e in att])
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.6, 3.9), sharex=True, gridspec_kw={"height_ratios": [1.15, 1]})
    colors = {"win": BLUE, "out_of_moves": ORANGE, "storm": AQUA}
    for res, name in (("win", "Win"), ("out_of_moves", "Out of moves"), ("storm", "Storm")):
        idx = [i for i, e in enumerate(att) if e["result"] == res]
        a.plot(x[idx], [att[i]["level"] for i in idx], "o", ms=4.2, color=colors[res], mec="white", mew=0.5,
               label=name)
    a.legend(loc="lower right", fontsize=8.2, frameon=False, handletextpad=0.2, ncol=3, borderaxespad=0.1)
    # Session boundaries, in attempt numbers; a solid line where a new day
    # starts, a dashed one after the session they quit.
    bounds = [int((t_end <= s["t"] + 1e-6).sum()) for s in sess]
    install_day = int(d["install_ts"] // 86400)
    top_level = max(e["level"] for e in att)
    ytop = top_level * 1.12 + 1
    for s, n in zip(sess, bounds):
        for ax in (a, b):
            ax.axvline(n + 0.5, color=GRID if not s["quit"] else INK2, lw=1.0, ls="-" if not s["quit"] else "--")
    days = [int(e["t"] // 86400) - install_day for e in att]
    for i in range(1, len(att)):
        if days[i] != days[i - 1]:
            a.axvline(i + 0.5, color=INK2, lw=1.0)
            a.text(i + 1.0, ytop * 0.97, f"day {days[i] + 1}", fontsize=7.8, color=INK2, ha="left", va="top")
    # Quit chances worth naming: high ones, and the session they left after.
    hi = (d["boredom_tolerance"] + max(e["frustration"] for e in att)) / 2 + 1.5
    for s, n in zip(sess, bounds):
        if s["quit"] or s["q"] >= 0.2:
            b.text(n + (-0.3 if s["quit"] else 0.8), hi,
                   f"quit chance\n{s['q'] * 100:.0f}%" + (", quit" if s["quit"] else ""),
                   ha="right" if s["quit"] else "left", va="top", fontsize=8.0, color=INK)
    for e in tr:
        if e["kind"] == "purchase":
            n = int((t_end <= e["t"]).sum()) + 0.5
            lv = att[int(n)]["level"]
            a.annotate(f"buys coins, ${e['usd']:.2f}", (n, lv), xytext=(n + 2, lv + top_level * 0.25),
                       ha="left", fontsize=8.2, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    a.set_ylabel("Level"); a.set_ylim(0, ytop)
    f = [e["frustration"] for e in att]
    bo = [e["boredom"] for e in att]
    b.plot(x, f, color=ORANGE, lw=1.8)
    b.plot(x, bo, color=BLUE, lw=1.8)
    b.axhline(d["patience"], color=ORANGE, lw=1, ls=":")
    b.axhline(d["boredom_tolerance"], color=BLUE, lw=1, ls=":")
    b.text(x[-1] + 0.8, d["patience"] - 0.3, "patience", color=ORANGE, fontsize=8.2, va="top")
    b.text(x[-1] + 0.8, d["boredom_tolerance"] + 0.3, "boredom\ntolerance", color=BLUE, fontsize=8.2, va="bottom")
    k = int(np.argmax(f)); b.text(x[k], f[k] + 0.4, "Frustration", color=ORANGE, fontsize=8.6, ha="center", va="bottom")
    k = int(np.argmax(bo)); b.text(x[k], bo[k] + 0.4, "Boredom", color=BLUE, fontsize=8.6, ha="center", va="bottom")
    ymax = max(d["boredom_tolerance"], max(f), max(bo)) * 1.15 + 1
    b.set_ylim(0, ymax); b.set_xlim(0.3, x[-1] + 0.7)
    b.set_xlabel("Attempt"); b.set_ylabel("Hidden state")
    fig.subplots_adjust(left=0.09, right=0.88, top=0.97, bottom=0.12, hspace=0.12)
    save(fig, "sim-one-player")


if __name__ == "__main__":
    style()
    r = json.loads((RES / "results.json").read_text())
    retention(r)
    sweet_spot(pd.read_csv(RES / "sweep.csv"))
    model(r)
    two_speeds(json.loads((RES / "grid_check.json").read_text()))
    architecture()
    win_heatmap()
    population()
    session_flow()
    one_player()
