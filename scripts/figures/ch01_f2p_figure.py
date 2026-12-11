"""Figure 1.2: how installs, retention and DAU fit together, and how DAU
becomes revenue. Illustrative simulation, not the book's simulator."""
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, LIGHT = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#d9d9d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"

# ---------------------------------------------------------------- simulate
rng = np.random.default_rng(1)
DAYS, INSTALLS = 90, 1000
N = DAYS * INSTALLS
install_day = np.repeat(np.arange(DAYS), INSTALLS)
age = np.arange(DAYS)[None, :] - install_day[:, None]          # days since install
# Each player has a lifetime (last day they could play), drawn so that the
# share still around on day t falls as a power law, and while around they
# play on 85% of days. Day-t retention is about 0.40 * t ** -0.45.
u = rng.random(N)
lifetime = np.where(u > 0.47, 0, np.floor((0.47 / u) ** (1 / 0.45)))
around = (age >= 0) & (age <= lifetime[:, None])
active = around & ((age == 0) | (rng.random(age.shape) < 0.85))  # player x day
p = age.astype(float)

spender = rng.random(N) < 0.06
buys = active & spender[:, None] & (rng.random(p.shape) < 0.12)
prices = rng.choice([4.99, 9.99, 19.99], size=p.shape, p=[0.6, 0.3, 0.1])
iap = np.where(buys, prices, 0.0)
AD_PER_DAU = 0.03

dau = active.sum(0)
T = 60                                                         # "today" for B to D

# ---------------------------------------------------------------- figure
W, H = 6.6, 9.0
fig = plt.figure(figsize=(W, H), dpi=200)
K = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")

def heading(y, letter, text, sub):
    fig.text(0.03, y, f"{letter}  {text}", fontsize=12.5, fontweight="bold", color=INK, va="top")
    fig.text(0.03, y - 0.025, sub, fontsize=10, color=INK2, va="top")

# A. one day's installs, retained ----------------------------------------
heading(0.99, "A", "Reach and retention: one day's installs",
        "Most new players leave within days. Day-N retention is the share still playing.")
ax = fig.add_axes([0.25, 0.835, 0.72, 0.09])
c = install_day == 0
steps = [("Installs, day 0", INSTALLS), ("Back on day 1", active[c, 1].sum()),
         ("Back on day 7", active[c, 7].sum()), ("Back on day 30", active[c, 30].sum())]
for i, (lab, v) in enumerate(steps):
    ax.barh(i, v, color="#0b3d7a" if i == 0 else BLUE, height=0.68)
    pct = "" if i == 0 else f"   {v / INSTALLS:.0%} day-{lab.split()[-1]} retention"
    ax.text(v + 15, i, f"{v:,}{pct}", va="center", fontsize=10, color=INK)
ax.set_yticks(range(4), [s_[0] for s_ in steps], fontsize=10); ax.invert_yaxis()
ax.set_xlim(0, 1500); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", length=0)

# B. layer cake ------------------------------------------------------------
heading(0.805, "B", "DAU is a stack of every cohort still playing",
        "1,000 installs a day. Each band is one week of installs, thinning as players leave.")
ax = fig.add_axes([0.12, 0.535, 0.85, 0.205])
weeks = install_day // 7
nw = weeks.max() + 1
# Oldest cohorts dark blue, through aqua and gold, to this week in orange.
cmap = LinearSegmentedColormap.from_list("cohorts", ["#0b3d7a", BLUE, AQUA, "#f2c14e", ORANGE])
layers = np.array([active[weeks == w].sum(0) for w in range(nw)])
x = np.arange(DAYS)
ax.stackplot(x, layers, colors=[cmap(w / (nw - 1)) for w in range(nw)],
             edgecolor="white", linewidth=0.6)
ax.set_xlim(0, DAYS - 1); ax.set_ylim(0, dau.max() * 1.15)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.yaxis.set_major_formatter(K)
ax.set_xlabel("Days since launch", fontsize=10)
ax.axvline(T, color=INK2, lw=1, ls="--")
ax.text(T - 1, dau.max() * 1.1, f"Day {T}: DAU {dau[T]:,}", fontsize=9.5, color=INK, ha="right", va="top")
ax.annotate("Week 1's installs", xy=(24, layers[0, 24] * 0.5), xytext=(8, dau.max() * 0.72),
            fontsize=9.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.annotate("This week's installs", xy=(87, dau[87] - 400), xytext=(68, dau.max() * 1.1),
            fontsize=9.5, color=INK, va="top", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))

# C. user walk ---------------------------------------------------------------
yday, today = active[:, T - 1], active[:, T]
new = (install_day == T).sum()
lost = (yday & ~today).sum()
returned = (~yday & today & (install_day < T)).sum()
assert yday.sum() - lost + new + returned == today.sum()
heading(0.475, "C", f"The user walk: from day {T - 1} to day {T}",
        "Every change in DAU is players lost, new installs or lapsed players returning.")
ax = fig.add_axes([0.12, 0.305, 0.85, 0.11])
lv = [yday.sum(), yday.sum() - lost, yday.sum() - lost + new, today.sum()]
bars = [("Yesterday's\nDAU", 0, yday.sum(), INK2),
        ("Didn't come\nback", lv[1], lost, ORANGE),
        ("New\ninstalls", lv[1], new, AQUA),
        ("Lapsed players\nreturned", lv[2], returned, AQUA),
        ("Today's\nDAU", 0, today.sum(), BLUE)]
for i, (lab, b, h, col) in enumerate(bars):
    ax.bar(i, h, bottom=b, color=col, width=0.62)
    sign = "−" if col == ORANGE else ("+" if col == AQUA else "")
    ax.text(i, b + h + 280, f"{sign}{h:,}", ha="center", fontsize=10, color=INK)
for i in range(4):
    ax.plot([i + 0.31, i + 0.69], [lv[i], lv[i]], color=INK2, lw=0.8)
ax.set_xticks(range(5), [b[0] for b in bars], fontsize=9.5)
ax.tick_params(axis="x", length=0)
ax.set_ylim(0, max(lv) * 1.28); ax.yaxis.set_major_formatter(K)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)

# D. revenue from 1,000 daily players -----------------------------------------
ever_paid = (iap[:, :T + 1].sum(1) > 0)
paid_today = buys[:, T]
dau_t = today.sum()
rev_iap = iap[:, T].sum(); rev_ads = AD_PER_DAU * dau_t; rev = rev_iap + rev_ads
conv = (ever_paid & today).sum() / dau_t
k_today = round(paid_today.sum() / dau_t * 1000)
k_before = round((ever_paid & today & ~paid_today).sum() / dau_t * 1000)
heading(0.228, "D", f"Revenue: 1,000 of day {T}'s players",
        "Each square is one player. Most never pay. Ads earn a little from all of them.")
ax = fig.add_axes([0.03, 0.098, 0.94, 0.072])
cols, rows = 100, 10
kinds = [ORANGE] * k_today + [BLUE] * k_before + [LIGHT] * (1000 - k_today - k_before)
for j, col in enumerate(kinds):
    r, q = divmod(j, cols)
    ax.add_patch(Rectangle((q, rows - 1 - r), 0.8, 0.8, color=col, lw=0))
ax.set_xlim(0, cols); ax.set_ylim(0, rows); ax.set_aspect("equal"); ax.axis("off")
legend = [(ORANGE, f"Paid today: {k_today}"), (BLUE, f"Paid before, not today: {k_before}"),
          (LIGHT, f"Never paid: {1000 - k_today - k_before}")]
xs = [0.03, 0.30, 0.68]
for (col, lab), x0 in zip(legend, xs):
    fig.patches.append(Rectangle((x0, 0.066), 0.016, 0.01, color=col, transform=fig.transFigure, figure=fig))
    fig.text(x0 + 0.024, 0.071, lab, fontsize=9.5, va="center", color=INK)
arpdau, arppu = rev / dau_t, rev_iap / paid_today.sum()
fig.text(0.03, 0.040, f"Revenue \\${rev:,.0f}  =  DAU {dau_t:,}  ×  ARPDAU \\${arpdau:.3f}", fontsize=10, color=INK, va="center")
fig.text(0.03, 0.016, f"Conversion {conv:.1%} of DAU have ever paid.   ARPPU \\${arppu:.2f}, in-app revenue per payer today.",
         fontsize=9.5, color=INK, va="center")
fig.text(0.97, 0.995, "Illustrative simulation", ha="right", va="top", fontsize=8.5, color=INK2, style="italic")
fig.savefig(OUT / "f2p-dau-walk.png"); fig.savefig(OUT / "f2p-dau-walk.svg")
print(dict(d1=steps[1][1], d7=steps[2][1], d30=steps[3][1], dau=dau_t, yday=yday.sum(), lost=lost, new=new,
           returned=returned, rev=round(rev), iap=round(rev_iap), ads=round(rev_ads),
           arpdau=round(arpdau, 3), arppu=round(arppu, 2), conv=round(conv, 4),
           payers=int(paid_today.sum()), k_today=k_today, k_before=k_before))
