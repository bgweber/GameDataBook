"""Figures for Chapter 7, The Game Server.

Diagrams of who owns what, the collector, experiment assignment, and the
three ways a model reaches the game; and two illustrative charts (a
runaway client against a per-install budget, and revenue revised as
refunds and chargebacks arrive), drawn from a fixed random seed and labeled
illustrative in their captions, since Gem Garden's server isn't built yet.

    python scripts/figures/ch07_figures.py

Arrows and lines touch their boxes (shrinkA=0, shrinkB=0, endpoints on box
edges); multi-stage figures run top to bottom at full width.
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
BLUE, ORANGE, AQUA, PURPLE = "#257de0", "#f47230", "#00b894", "#7b61c9"
RED = "#d64545"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
LIGHT = {BLUE: "#d6e6fa", ORANGE: "#fde0cf", AQUA: "#c8f0e6", PURPLE: "#e3ddf5", RED: "#f7d4d4",
         INK2: "#ececec"}
PAD = 0.04    # FancyBboxPatch pad, outside the box's width and height
FS = 9.5


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": FS,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "axes.linewidth": 0.8,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
        "svg.fonttype": "none"})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


class Box:
    """A rounded box that knows its edges, so arrows can start and end on them."""

    def __init__(self, ax, x, y, w, h, text, col, fill=True, bold=False, dashed=False, fs=FS, weight="normal"):
        self.x, self.y, self.w, self.h = x, y, w, h
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad={PAD},rounding_size=0.25",
                                    fc=LIGHT.get(col, "white") if fill else "white", ec=col,
                                    lw=1.8 if bold else 1.1, ls=(0, (4, 2.5)) if dashed else "-", zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.25, zorder=3,
                weight=weight)

    def left(self, dy=0):
        return (self.x - self.w / 2 - PAD, self.y + dy)

    def right(self, dy=0):
        return (self.x + self.w / 2 + PAD, self.y + dy)

    def top(self, dx=0):
        return (self.x + dx, self.y + self.h / 2 + PAD)

    def bottom(self, dx=0):
        return (self.x + dx, self.y - self.h / 2 - PAD)


def arrow(ax, a, b, col=INK2, lw=1.4, both=False, dashed=False):
    """An arrow that touches both ends: no shrink."""
    ax.annotate("", xy=b, xytext=a, zorder=1,
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=col, lw=lw, shrinkA=0, shrinkB=0,
                                mutation_scale=13, ls=(0, (4, 2.5)) if dashed else "-"))


def label(ax, x, y, text, col=INK2, ha="center", va="center", fs=FS - 0.5, **kw):
    ax.text(x, y, text, ha=ha, va=va, fontsize=fs, color=col, linespacing=1.2, zorder=4, **kw)


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig, ax


def teams():
    """Engineering owns the game, analytics owns the data, and product sits
    between them; three things cross the boundary."""
    fig, ax = canvas(6.6, 4.9, 20, 14.6)
    # team areas: plain rectangles, so their edges are exact
    for x0, col, name in ((0.2, BLUE, "Game engineering"), (11.8, ORANGE, "Analytics")):
        ax.add_patch(Rectangle((x0, 0.2), 8.0, 8.9, fc=LIGHT[col], ec=col, lw=1.2, alpha=0.55, zorder=0))
        label(ax, x0 + 0.3, 8.75, name, col=col, ha="left", va="top", fs=FS + 0.5, weight="bold")
    prod = Box(ax, 10, 12.6, 7.4, 2.6, "Product\nsets priorities, asks questions,\nruns flags and config", AQUA,
               bold=True)
    client = Box(ax, 4.2, 6.1, 6.6, 1.7, "Game client\nplay, moves, sessions", BLUE)
    server = Box(ax, 4.2, 2.3, 6.6, 2.6, "Game server and ledger\ncoins, purchases,\nprogress, accounts", BLUE,
                 bold=True)
    lake = Box(ax, 15.8, 6.1, 6.6, 1.7, "Pipeline and lake", ORANGE)
    models = Box(ax, 15.8, 2.3, 6.6, 2.6, "Models, metrics,\nand analysis", ORANGE, bold=True)
    arrow(ax, client.bottom(), server.top(), col=BLUE)
    arrow(ax, lake.bottom(), models.top(), col=ORANGE)
    # the boundary
    ax.plot([10, 10], [0.2, 9.1], color=INK2, lw=1.0, ls=(0, (2, 3)), zorder=0)
    # three crossings
    arrow(ax, client.right(), lake.left(), col=INK, lw=1.6)
    label(ax, 10, 6.45, "client events", va="bottom", col=INK)
    arrow(ax, server.right(0.6), lake.left(-0.55), col=INK, lw=1.6)
    label(ax, 9.0, 4.85, "server events", col=INK)
    arrow(ax, models.left(-0.7), server.right(-0.7), col=ORANGE, lw=1.6)
    label(ax, 10, 1.35, "scores the\nserver reads", va="top", col=INK)
    # product to the two teams: to the top edges of their areas
    arrow(ax, prod.left(-0.6), (4.2, 9.1), col=AQUA, lw=1.6, both=True)
    label(ax, 3.0, 10.9, "priorities, config,\nflags", col=INK)
    arrow(ax, prod.right(-0.6), (15.8, 9.1), col=AQUA, lw=1.6, both=True)
    label(ax, 17.0, 10.9, "questions,\ndecisions", col=INK)
    save(fig, "server-teams")


def collector():
    """What the collector does to each batch, top to bottom."""
    fig, ax = canvas(6.6, 7.6, 20, 23)
    x, w = 7.2, 9.6
    arrive = Box(ax, x, 21.6, w, 1.6, "Client events arrive in batches", BLUE, bold=True)
    steps = [("1. Check each event against its contract", "set aside, with the reason"),
             ("2. Stamp server time next to the client's", None),
             ("3. Keep the first copy of each event_id", "duplicates dropped"),
             ("4. Hold each install to its event budget", "over budget: counted,\ndropped, and an alert"),
             ("5. Accept only what consent allows", "rejected")]
    prev = arrive
    y = 18.4
    for text, side in steps:
        b = Box(ax, x, y, w, 1.7, text, ORANGE)
        arrow(ax, prev.bottom(), b.top(), col=INK2)
        if side:
            s = Box(ax, 16.9, y, 5.6, 1.7 if "\n" not in side else 2.1, side, RED, fs=FS - 0.5)
            arrow(ax, b.right(), s.left(), col=RED)
        prev = b
        y -= 3.0
    lake = Box(ax, x, 1.9, w, 1.8, "The lake (bronze)", ORANGE, bold=True)
    arrow(ax, prev.bottom(), lake.top(), col=INK2)
    srv = Box(ax, 16.9, 1.9, 5.6, 2.1, "Server's own events,\nwritten with the ledger", BLUE, bold=True)
    arrow(ax, srv.left(), lake.right(), col=BLUE)
    save(fig, "server-collector")


def flood():
    """Illustrative: a runaway client against a per-install budget."""
    rng = np.random.default_rng(7)
    hours = np.arange(0, 72, 0.25)
    base = 40 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi) + rng.normal(0, 2.5, hours.size)
    bad = np.where(hours >= 30, 40 * (1 - np.exp(-(hours - 30) / 3)) * 30, 0)
    arriving = base + bad
    budget = base * 1.35
    accepted = np.minimum(arriving, budget + 0 * bad)
    accepted = np.where(bad > 0, base + np.minimum(bad, 2.0), base)
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.fill_between(hours, accepted, arriving, color=LIGHT[RED], lw=0, label="dropped and counted")
    ax.plot(hours, arriving, color=RED, lw=1.6, label="arriving: one build fires an event every frame")
    ax.plot(hours, accepted, color=BLUE, lw=1.8, label="accepted with a per-install budget")
    ax.axvline(30, color=INK2, lw=0.9, ls=(0, (3, 2)))
    ax.text(30.8, 18, "bad build ships", fontsize=FS - 0.5, color=INK2, va="bottom")
    ax.set_yscale("log")
    ax.set_xlabel("Hours")
    ax.set_ylabel("Events per second\n(thousands, log scale)")
    ax.set_xlim(0, 72)
    ax.set_xticks(range(0, 73, 12))
    ax.legend(frameon=False, fontsize=FS - 0.5, loc="upper center", bbox_to_anchor=(0.45, -0.24), ncol=1)
    fig.tight_layout()
    save(fig, "server-flood")


def assignment():
    """One function assigns experiment groups, wherever it runs."""
    fig, ax = canvas(6.6, 3.9, 20, 11.8)
    srv = Box(ax, 3.2, 10.0, 5.6, 1.5, "Game server", BLUE)
    sim = Box(ax, 3.2, 7.4, 5.6, 1.5, "Simulator", PURPLE)
    fn = Box(ax, 11.0, 8.7, 6.6, 2.6, "assign(install_id,\nexperiment)\nhash to a number\nfrom 0 to 100", AQUA, bold=True,
             fs=FS - 0.3)
    arrow(ax, srv.right(), fn.left(0.6), col=BLUE)
    arrow(ax, sim.right(), fn.left(-0.6), col=PURPLE)
    log = Box(ax, 17.5, 8.7, 4.4, 2.0, "logged as\nexperiment_\nexposure", INK2, fs=FS - 0.5)
    arrow(ax, fn.right(), log.left(), col=INK2)
    # the number line
    y0, x0, x1 = 3.2, 1.0, 19.0
    splits = [(0, 10, ORANGE, "treatment\n10%"), (10, 20, BLUE, "control\n10%"), (20, 100, INK2, "not in this experiment")]
    for a, b, col, text in splits:
        xa, xb = x0 + (x1 - x0) * a / 100, x0 + (x1 - x0) * b / 100
        ax.add_patch(Rectangle((xa, y0 - 0.6), xb - xa, 1.2, fc=LIGHT[col], ec="white", lw=1.5, zorder=1))
        label(ax, (xa + xb) / 2, y0, text, col=INK, fs=FS - 0.8)
    for v in (0, 10, 20, 100):
        label(ax, x0 + (x1 - x0) * v / 100, y0 - 1.15, str(v), va="top", fs=FS - 1)
    # an install's number, pointed to from the function
    v = 7.3
    xv = x0 + (x1 - x0) * v / 100
    ax.plot([xv, xv], [y0 - 0.6, y0 + 0.6], color=ORANGE, lw=2.2, zorder=2)
    arrow(ax, fn.bottom(-1.5), (xv, y0 + 0.6 + 0.02), col=ORANGE, lw=1.4)
    label(ax, 7.6, 5.4, "an install lands at 7.3:\nthe same group, every time", col=INK, ha="left")
    save(fig, "server-assignment")


def revenue():
    """Illustrative: one day's revenue as reported over the following weeks."""
    rng = np.random.default_rng(11)
    days = np.arange(0, 61)
    gross = np.full(days.size, 100.0)
    refunds = 3.0 * (1 - np.exp(-days / 4))
    charge = 4.0 * (1 - np.exp(-np.clip(days - 10, 0, None) / 14))
    net = gross - refunds - charge
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    ax.plot(days, gross, color=INK2, lw=1.5, ls=(0, (4, 2)), label="gross, as first reported")
    ax.plot(days, gross - refunds, color=AQUA, lw=1.6, label="after store refunds")
    ax.plot(days, net, color=ORANGE, lw=2.0, label="net, after chargebacks")
    ax.set_xlabel("Days since the purchase date")
    ax.set_ylabel("Revenue for one purchase date\n(first report = 100)")
    ax.set_xlim(0, 60)
    ax.set_ylim(90, 101.5)
    ax.legend(frameon=False, fontsize=FS - 0.5, loc="lower left")
    fig.tight_layout()
    save(fig, "server-revenue")


def model_paths():
    """Four ways a model reaches a server the data team doesn't own."""
    fig, axes = plt.subplots(4, 1, figsize=(6.6, 9.6))
    titles = ["1. Translate the model into server code (EverQuest Landmark)",
              "2. Ship the model as weights through config (Battlefield 1 matchmaking)",
              "3. Precompute results; the server looks them up (Zynga's guilds and LTV)",
              "4. Serve the model live (Aarki's bidder)"]
    for ax, title in zip(axes, titles):
        ax.set_xlim(0, 20)
        ax.set_ylim(0, 7)
        ax.axis("off")
        ax.set_title(title, fontsize=FS + 0.5, color=INK, loc="left", pad=3)
    ax = axes[0]
    a = Box(ax, 3.0, 4.4, 5.2, 2.2, "Prototype in a\nlibrary (Mahout)", ORANGE)
    b = Box(ax, 10.0, 4.4, 5.2, 2.2, "An engineer\nrewrites it (C++)", BLUE)
    c = Box(ax, 17.0, 4.4, 5.2, 2.2, "Game server\nruns the copy", BLUE, bold=True)
    arrow(ax, a.right(), b.left(), col=INK2)
    arrow(ax, b.right(), c.left(), col=INK2)
    label(ax, 10.0, 1.3, "Two implementations, and nothing checks that they agree", col=RED)
    ax = axes[1]
    a = Box(ax, 3.0, 4.4, 5.2, 2.2, "Data science team\nfits the weights", ORANGE)
    b = Box(ax, 10.0, 4.4, 5.2, 2.2, "Versioned config", PURPLE)
    c = Box(ax, 17.0, 4.4, 5.2, 2.2, "Game server computes\na weighted sum", BLUE, bold=True)
    arrow(ax, a.right(), b.left(), col=ORANGE)
    arrow(ax, c.left(), b.right(), col=BLUE)
    label(ax, 10.0, 1.3, "No code change; the form is fixed, and features must match training", col=INK)
    ax = axes[2]
    a = Box(ax, 3.0, 4.4, 5.2, 2.2, "Batch model scores\nevery player", ORANGE)
    b = Box(ax, 10.0, 4.4, 5.2, 2.2, "Key-value store\n(Couchbase)", PURPLE)
    c = Box(ax, 17.0, 4.4, 5.2, 2.2, "Game server\nlooks up a player", BLUE, bold=True)
    arrow(ax, a.right(), b.left(), col=ORANGE)
    arrow(ax, c.left(), b.right(), col=BLUE)
    label(ax, 10.0, 1.3, "Simple and fast; scores are as fresh as the last batch", col=INK)
    ax = axes[3]
    c = Box(ax, 3.0, 4.4, 5.2, 2.2, "Game server\nasks for a player", BLUE, bold=True)
    b = Box(ax, 10.0, 4.4, 5.2, 2.2, "Model, as a service\nor a file (ONNX)", ORANGE)
    d = Box(ax, 17.0, 4.4, 5.2, 2.2, "The server's default,\nif the answer is late", INK2, dashed=True)
    arrow(ax, c.right(0.45), b.left(0.45), col=BLUE)
    arrow(ax, b.left(-0.45), c.right(-0.45), col=ORANGE)
    arrow(ax, b.right(), d.left(), col=INK2, dashed=True)
    label(ax, 10.0, 1.3, "Fresh and in one place; needs a deadline and a fallback", col=INK)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.01, hspace=0.22)
    save(fig, "server-model-paths")


if __name__ == "__main__":
    style()
    teams()
    collector()
    flood()
    assignment()
    revenue()
    model_paths()
