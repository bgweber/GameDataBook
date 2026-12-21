"""Figures for Chapter 15, Segmentation and Anomaly Detection.

Writes three figures to assets/, as PNG, from out/ch15/:

- segment-k: the silhouette score for 2 to 8 personas

- segment-report: the four personas a studio would read, as a profile in
  standard deviations from all players, with each persona's share of
  players and of revenue
- anomaly-checks: which check catches which kind of bad actor: the
  autoencoder, the ledger check, the speed check, and the engine replay

    python code/ch15/players.py
    python scripts/figures/ch15_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = json.loads((ROOT / "out" / "ch15" / "players.json").read_text())

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
NOTE = "Simulated data, 100,000 installs"
# Names a studio might give the personas, from their profiles (see the chapter).
NAMES = {0: "Regulars", 1: "Quick leavers,\nwinning", 2: "Spenders", 3: "Quick leavers,\nstuck"}
COLS = {"active_days": "Days\nplayed", "sessions_per_day": "Sessions\na day", "attempts_per_session":
        "Attempts\na session", "levels": "Levels\ncleared", "win_rate": "Win\nrate", "spend": "Spend"}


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


def segment_report():
    s = RES["segments"]
    order = sorted(s["share"], key=lambda k: -s["share"][k])
    z = np.array([[s["profile_z"][k][c] for c in COLS] for k in order])
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    fig.subplots_adjust(left=0.27, right=0.80, top=0.82, bottom=0.08)
    im = ax.imshow(np.clip(z, -2, 2), cmap="RdBu_r", vmin=-2, vmax=2, aspect="auto")
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            ax.text(j, i, f"{z[i, j]:+.1f}", ha="center", va="center", fontsize=8.6,
                    color="white" if abs(z[i, j]) > 1.2 else INK)
    ax.set_xticks(range(len(COLS)), list(COLS.values()), fontsize=8.0)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(order)), [NAMES[int(k)].replace("\n", " ") for k in order], fontsize=9)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    for i, k in enumerate(order):
        ax.text(len(COLS) - 0.35, i, f"{100 * s['share'][k]:.0f}% of players\n{100 * s['revenue_share'][k]:.0f}% of revenue",
                ha="left", va="center", fontsize=8.4, color=INK2)
    save(fig, "segment-report")


def anomaly_checks():
    kinds = ["bot", "double_grant", "tampered"]
    label = {"bot": "Bots", "double_grant": "Double grants", "tampered": "Tampered clients"}
    n = RES["cheaters"]
    rows = {
        "Autoencoder (worst 1%)": [RES["autoencoder"]["recall_by_kind"][k] for k in kinds],
        "Ledger: coins per first win": [RES["ledger_check"]["by_kind"][k] / n[k] for k in kinds],
        "Speed: seconds per move": [RES["speed_check"]["by_kind"][k] / n[k] for k in kinds],
        "Replay on the engine": [0.0, 0.0, 1 - RES["replay_check"]["tampered"]["replay_says_won"]
                                 / RES["replay_check"]["tampered"]["replayed"]],
    }
    fig, ax = plt.subplots(figsize=(6.6, 3.1))
    fig.subplots_adjust(left=0.33, right=0.98, top=0.86, bottom=0.08)
    m = np.array(list(rows.values()))
    ax.imshow(m, cmap="Blues", vmin=0, vmax=1.2, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            ax.text(j, i, f"{100 * m[i, j]:.0f}%", ha="center", va="center", fontsize=9.5,
                    color="white" if m[i, j] > 0.7 else INK)
    ax.set_xticks(range(3), [label[k] for k in kinds])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)), list(rows))
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    save(fig, "anomaly-checks")


def segment_k():
    sil = RES["segments"]["silhouette"]
    ks = [int(k) for k in sil]
    v = [sil[str(k)] for k in ks]
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.2)
    ax.plot(ks, v, color=BLUE, lw=2, marker="o", ms=5, zorder=2)
    ax.scatter([4], [sil["4"]], s=110, facecolor="none", edgecolor=ORANGE, lw=2, zorder=3)
    ax.set_xlabel("Number of personas")
    ax.set_ylabel("Silhouette score")
    ax.set_xticks(ks)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "segment-k")


if __name__ == "__main__":
    style()
    segment_k()
    segment_report()
    anomaly_checks()
