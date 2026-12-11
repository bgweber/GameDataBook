"""Figures for chapter 13 (mixed methods).

  - research-methods-map: where common games research methods sit, after
    the Nielsen Norman Group's landscape of user research methods
  - death-heatmap: an illustrative heatmap of player deaths on a level
  - survey-bias: an in-game survey on stand-in data (to be replaced with the
    simulator's players), showing nonresponse bias and a correction that
    links answers to telemetry
  - segment-profile: segments found by clustering stand-in telemetry, with
    linked survey motivations, as a heatmap of z-scores
"""
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"


def save(fig, name, note="Illustrative"):
    if note:
        fig.text(0.99, 0.01, note, ha="right", va="bottom", fontsize=8.5,
                 color=INK2, style="italic")
    fig.savefig(OUT / f"{name}.png")
    fig.savefig(OUT / f"{name}.svg")


# 1. Research methods map ------------------------------------------------------
methods = [  # (name, x: 0 qualitative .. 1 quantitative, y: 0 attitudinal .. 1 behavioral, telemetry?)
    ("Telemetry and\ndashboards", 0.88, 0.90, True),
    ("A/B tests", 0.80, 0.70, True),
    ("Playtests with\nobservation", 0.18, 0.85, False),
    ("Think-aloud\nsessions", 0.20, 0.62, False),
    ("Eye tracking and\nbiometrics", 0.52, 0.80, False),
    ("Lab playtests\nwith telemetry", 0.52, 0.58, True),
    ("Interviews", 0.12, 0.18, False),
    ("Focus groups", 0.30, 0.08, False),
    ("Diary studies", 0.34, 0.32, False),
    ("In-game surveys", 0.80, 0.20, False),
    ("Reviews and\nsupport tickets", 0.64, 0.36, False),
]
fig, ax = plt.subplots(figsize=(6.6, 5.2), dpi=200)
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.axhline(0.5, color=GRID, lw=1.2); ax.axvline(0.5, color=GRID, lw=1.2)
for name, x, y, tel in methods:
    col = BLUE if tel else ORANGE
    ax.plot(x, y, "o", ms=8, color=col, mec="white", mew=1.2, zorder=3)
    ax.text(x, y - 0.035, name, ha="center", va="top", fontsize=9, color=INK, zorder=4)
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
ax.text(0.0, -0.04, "Qualitative: why, and how to fix it", ha="left", va="top", fontsize=10, color=INK2, transform=ax.transAxes)
ax.text(1.0, -0.04, "Quantitative: how many, how much", ha="right", va="top", fontsize=10, color=INK2, transform=ax.transAxes)
ax.text(-0.03, 1.0, "Behavioral: what players do", ha="right", va="top", fontsize=10, color=INK2, rotation=90, transform=ax.transAxes)
ax.text(-0.03, 0.0, "Attitudinal: what players say", ha="right", va="bottom", fontsize=10, color=INK2, rotation=90, transform=ax.transAxes)
ax.plot([], [], "o", color=BLUE, label="Data science's usual tools")
ax.plot([], [], "o", color=ORANGE, label="User research's usual tools")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.1), ncol=2, frameon=False, fontsize=9.5)
fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.08)
fig.text(0.99, 0.995, "After Rohrer, Nielsen Norman Group", ha="right", va="top", fontsize=8.5, color=INK2, style="italic")
save(fig, "research-methods-map", note=None)

# 2. Death heatmap (illustrative) ----------------------------------------------
rng = np.random.default_rng(13)
W, H = 120, 60
walls = np.ones((H, W), bool)
def room(x0, y0, x1, y1):
    walls[y0:y1, x0:x1] = False
# Three rooms of the same size, joined by corridors, then a small exit.
room(4, 16, 28, 44); room(28, 27, 36, 33); room(36, 16, 60, 44)
room(60, 27, 68, 33); room(68, 16, 92, 44); room(92, 27, 102, 33)
room(102, 24, 114, 36)
deaths = []
def drop(n, cx, cy, sx, sy):
    pts = rng.normal([cx, cy], [sx, sy], size=(n, 2))
    deaths.extend([p for p in pts if 0 <= p[0] < W and 0 <= p[1] < H and not walls[int(p[1]), int(p[0])]])
drop(14, 16, 30, 6, 6); drop(20, 48, 30, 6, 6); drop(6, 64, 30, 2, 1.5)
drop(12, 80, 30, 7, 7)                    # light background in the arena
drop(165, 79, 38, 1.3, 1.3)               # three tight clusters in one
drop(120, 86, 39, 1.3, 1.3)               # part of the arena, where the
drop(125, 83, 32, 1.3, 1.3)               # encounter's enemies catch players
drop(8, 106, 30, 3, 2)
deaths = np.array(deaths)
dens, xe, ye = np.histogram2d(deaths[:, 1], deaths[:, 0], bins=[H, W], range=[[0, H], [0, W]])
from scipy.ndimage import gaussian_filter
dens = gaussian_filter(dens, 1.6)
dens = np.ma.masked_where(walls | (dens < dens.max() * 0.012), dens)
fig, ax = plt.subplots(figsize=(6.6, 3.6), dpi=200)
floor = np.where(walls, 1.0, 0.0)
ax.imshow(floor, cmap=matplotlib.colors.ListedColormap(["#ffffff", "#cfd5dd"]), origin="lower", interpolation="nearest")
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("heat", ["#fde3cf", ORANGE, "#b2310b"])
ax.imshow(dens, cmap=cmap, origin="lower", interpolation="bilinear", alpha=0.95)
labels = [(16, 45, "Start"), (48, 45, "Courtyard"), (80, 45, "Arena encounter"), (108, 37, "Exit")]
for x, y, t in labels:
    ax.text(x, y, t, ha="center", va="bottom", fontsize=9.5, color=INK)
arena = ((deaths[:, 0] >= 68) & (deaths[:, 0] < 92)).mean()
ax.annotate(f"{arena:.0%} of all deaths", xy=(80, 16), xytext=(80, 6), fontsize=10, color=INK,
            ha="center", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
ax.set_xlim(0, W); ax.set_ylim(4, 52)
ax.set_title("Where players died on one level", loc="left", fontsize=12, color=INK, pad=6)
fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.04)
save(fig, "death-heatmap", note="Illustrative, not from a real game")
print("arena share", round(arena, 3))

# 3. Survey nonresponse bias ---------------------------------------------------
rng = np.random.default_rng(7)
N = 20000
sat = rng.normal(0, 1, N)                                    # true satisfaction
days = np.clip(np.round(3.5 + 1.4 * sat + rng.normal(0, 1.6, N)), 0, 7)   # days played last week
spend = rng.random(N) < 1 / (1 + np.exp(-(-3.2 + 0.6 * sat)))             # paid this month
rating = np.clip(np.round(3.1 + 0.9 * sat + rng.normal(0, 0.6, N)), 1, 5)  # 1 to 5 stars
# Players see the survey only when they play, and engaged players answer more.
p_resp = 1 / (1 + np.exp(-(-4.0 + 0.45 * days + 0.25 * sat)))
resp = rng.random(N) < p_resp
true_mean, raw_mean = rating.mean(), rating[resp].mean()
# Correction: model response from telemetry, then weight answers by 1 / p.
from sklearn.linear_model import LogisticRegression
X = np.column_stack([days, spend])
model = LogisticRegression().fit(X, resp)
w = 1 / model.predict_proba(X[resp])[:, 1]
corr_mean = np.average(rating[resp], weights=w)
print(dict(true=round(true_mean, 2), raw=round(raw_mean, 2), corrected=round(corr_mean, 2),
           response_rate=round(resp.mean(), 3)))

fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.3), dpi=200, gridspec_kw={"width_ratios": [1.1, 1], "wspace": 0.45})
dd = np.arange(0, 8)
rate = [resp[days == d].mean() * 100 for d in dd]
a.bar(dd, rate, color=BLUE, width=0.7)
a.set_xticks(dd); a.set_xlabel("Days played last week"); a.set_ylabel("Answered the survey (%)")
a.grid(axis="y", color=GRID); a.set_axisbelow(True)
a.set_title("A  Who answers", loc="left", fontsize=11.5, fontweight="bold", color=INK)
vals = [("Everyone\n(truth)", true_mean, INK2), ("Survey\nanswers", raw_mean, ORANGE), ("Weighted by\ntelemetry", corr_mean, AQUA)]
b.axhline(true_mean, color=INK2, lw=1, ls="--")
for i, (lab, v, c) in enumerate(vals):
    b.plot(i, v, "o", ms=11, color=c, mec="white", mew=1.5, zorder=3)
    b.text(i, v + 0.06, f"{v:.2f}", ha="center", va="bottom", fontsize=10, color=INK)
b.set_xticks(range(3), [v[0] for v in vals], fontsize=9.5); b.tick_params(axis="x", length=0)
b.set_xlim(-0.6, 2.6); b.set_ylim(2.8, 3.9); b.set_ylabel("Average rating (1 to 5)")
b.grid(axis="y", color=GRID); b.set_axisbelow(True)
b.set_title("B  What they say", loc="left", fontsize=11.5, fontweight="bold", color=INK)
fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.2)
save(fig, "survey-bias", note="Stand-in data")

# 4. Segment profile (stand-in data) ---------------------------------------------
# Four hidden player types generate telemetry. K-means on standardized
# telemetry finds the segments; survey answers from the players who responded
# are linked by player ID and averaged per segment. Cells are z-scores.
from sklearn.cluster import KMeans
from matplotlib.colors import LinearSegmentedColormap
rng = np.random.default_rng(21)
types = {  # share, then means for: sessions/day, levels/day, win rate,
           # boosters/level, 30-day spend, friend invites, leaderboard views
    "Completionist":     (0.22, [3.2, 14, 0.42, 0.30, 4.0, 0.3, 1.0]),
    "Social player":     (0.18, [2.6, 7, 0.50, 0.10, 1.5, 3.0, 2.0]),
    "Competitor":        (0.12, [3.6, 11, 0.55, 0.45, 9.0, 1.0, 6.0]),
    "Relaxed puzzler":   (0.48, [1.4, 4, 0.48, 0.05, 0.3, 0.2, 0.3]),
}
sd = np.array([0.6, 3, 0.05, 0.08, 2.0, 0.6, 0.8])
names, shares, mus = zip(*[(k, v[0], v[1]) for k, v in types.items()])
n = 20_000
who = rng.choice(len(names), size=n, p=shares)
tel = np.array(mus)[who] + rng.normal(0, 1, (n, 7)) * sd
tel = np.clip(tel, 0, None)
z = (tel - tel.mean(0)) / tel.std(0)
km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(z)
# Name each cluster by the hidden type most of its players belong to.
lab = {c: names[np.bincount(who[km.labels_ == c], minlength=4).argmax()] for c in range(4)}
# Survey motivations (1 to 5), answered by about 1 in 8 players.
mot = {"Completionist": [3.4, 4.6, 2.2, 2.4], "Social player": [2.5, 2.8, 4.4, 2.6],
       "Competitor": [4.5, 3.4, 3.0, 4.6], "Relaxed puzzler": [2.0, 2.6, 2.2, 1.6]}
survey = np.array([mot[names[t]] for t in who]) + rng.normal(0, 0.7, (n, 4))
answered = rng.random(n) < 0.12
sz = (survey - survey[answered].mean(0)) / survey[answered].std(0)
cols_t = ["Sessions a day", "Levels a day", "Win rate", "Boosters a level", "Spend, 30 days", "Friend invites", "Leaderboard views"]
cols_s = ["Challenge", "Completion", "Social", "Competition"]
order = sorted(range(4), key=lambda c: -np.mean(km.labels_ == c))
M, rows = [], []
for c in order:
    m = km.labels_ == c
    M.append(list(z[m].mean(0)) + list(sz[m & answered].mean(0)))
    rows.append(f"{lab[c]}\n{m.mean():.0%} of players")
M = np.array(M)
fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=200)
div = LinearSegmentedColormap.from_list("div", [BLUE, "#eef0f2", ORANGE])
ax.imshow(M, cmap=div, vmin=-2, vmax=2, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=8.5,
                color="white" if abs(v) > 1.3 else INK)
for x in np.arange(-0.5, M.shape[1], 1):
    ax.axvline(x, color="white", lw=2)
for y in np.arange(-0.5, M.shape[0], 1):
    ax.axhline(y, color="white", lw=2)
ax.axvline(len(cols_t) - 0.5, color=INK, lw=1.2)
ax.set_xticks(range(M.shape[1]), cols_t + cols_s, fontsize=8, rotation=35, ha="left", rotation_mode="anchor")
ax.set_yticks(range(4), rows, fontsize=9)
ax.tick_params(length=0)
ax.xaxis.tick_top()
for s in ax.spines.values():
    s.set_visible(False)
ax.text((len(cols_t) - 1) / 2, -2.75, "From telemetry: clusters found here", ha="center", fontsize=9.5, color=INK)
ax.text(len(cols_t) + 1.5, -2.75, "From the survey: motivations", ha="center", fontsize=9.5, color=INK)
fig.subplots_adjust(left=0.2, right=0.93, top=0.63, bottom=0.1)
fig.text(0.2, 0.035, "Cells: segment average minus all players, in standard deviations",
         fontsize=8, color=INK2)
save(fig, "segment-profile", note="Stand-in data")
print("segments", {lab[c]: round(float(np.mean(km.labels_ == c)), 2) for c in order})
