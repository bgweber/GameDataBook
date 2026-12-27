"""Figures for Chapter 6, Identity, drawn from out/ch06/identity.json
(code/ch06/identity_metrics.py, run on the identity lake).

    python scripts/figures/ch06_figures.py
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Sans"      # every figure, whatever fonts this machine has

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RES = ROOT / "out" / "ch06"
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
    fig.savefig(OUT / f"{name}.png", dpi=300, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


ROW = {"first": "Phone, first install", "reinstall": "Phone, after a reinstall",
       "second_device": "Browser", "storage_reset": "Browser, after a reset"}
RULE = {"first": "the first install", "account": "signed in to the account",
        "mmp_device": "same MMP device ID", "none": "no link: a new player"}


def identity_map(d):
    """One person, three install IDs, one player in the identity map."""
    one = d["one_person"]
    ins = one["installs"]
    fig, ax = plt.subplots(figsize=(7.0, 2.6))
    lo = min(min(i["session_days"]) for i in ins)
    hi = max(max(i["session_days"]) for i in ins)
    pad = max(0.6, (hi - lo) * 0.06)
    for r, i in enumerate(ins):
        y = len(ins) - 1 - r
        c = AQUA if i["platform"] == "web" else BLUE
        days = i["session_days"]
        ax.plot([min(days), max(days)], [y, y], color=c, lw=1.2, alpha=0.5, zorder=1)
        ax.scatter(days, [y] * len(days), s=26, color=c, zorder=2, edgecolor="white", linewidth=0.6)
        if i["linked_day"] is not None:
            ax.scatter([i["linked_day"]], [y + 0.28], marker="v", s=46, color=ORANGE, zorder=3)
        ax.text(hi + pad * 1.4, y, f"{i['key'].replace('p', 'player ')}: {RULE[i['rule']]}",
                va="center", fontsize=8.6, color=INK)
    ax.set_yticks(range(len(ins)))
    ax.set_yticklabels([ROW[i["reason"]] for i in reversed(ins)], color=INK)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(-0.6, len(ins) - 0.3)
    ax.set_xlabel("Day of the simulation", color=INK2)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.scatter([], [], s=26, color=BLUE, label="Session on the phone")
    ax.scatter([], [], s=26, color=AQUA, label="Session in a browser")
    ax.scatter([], [], marker="v", s=46, color=ORANGE, label="Signs in")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, fontsize=8.2,
              handletextpad=0.3, columnspacing=1.2)
    fig.subplots_adjust(left=0.24, right=0.63, top=0.86, bottom=0.2)
    save(fig, "identity-map")


def retention_levels(d):
    """Day-N retention counted by install, by resolved player, and by person."""
    c = d["curves"]
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    days = list(range(1, 31))
    series = [("person", "True person", INK, "-"), ("resolved", "Resolved player", BLUE, "-"),
              ("install", "Install ID", ORANGE, "-")]
    ends = []
    for key, label, col, ls in series:
        ys = [100 * v for v in c[key][1:31]]
        ax.plot(days, ys, color=col, lw=2, ls=ls)
        ends.append((ys[-1], f"{label} {ys[-1]:.1f}%", col))
    # Labels, spread evenly around the lines' ends so they never overlap; a
    # short dash in each line's color says which label is whose.
    ends.sort(key=lambda e: e[0])
    gap = 3.4
    mid = sum(v for v, _, _ in ends) / len(ends)
    for j, (v, text, col) in enumerate(ends):
        y = max(0.9, mid + (j - (len(ends) - 1) / 2) * gap)
        ax.plot([30.5, 31.6], [y, y], color=col, lw=2, clip_on=False, solid_capstyle="butt")
        ax.text(32.0, y, text, va="center", fontsize=8.6, color=INK)
    ax.set_xlim(1, 30)
    ax.set_ylim(0, None)
    ax.set_xticks([1, 7, 14, 21, 30])
    ax.set_xlabel("Days since first seen", color=INK2)
    ax.set_ylabel("Active that day (%)", color=INK2)
    fig.subplots_adjust(left=0.1, right=0.69, top=0.95, bottom=0.15)
    save(fig, "identity-retention")


def coverage(d):
    """How much of the truth each kind of data can see."""
    cv = d["coverage"]
    rows = [("People", "persons"), ("Days played", "player_days"), ("Revenue", "revenue")]
    groups = [("Gameplay events, from people\nwho allowed analytics", "client_events", BLUE),
              ("Signed-in accounts", "signed_in", ORANGE)]
    fig, ax = plt.subplots(figsize=(6.6, 2.6))
    h = 0.36
    for g, (label, key, col) in enumerate(groups):
        ys = [r + (g - 0.5) * (h + 0.04) for r in range(len(rows))]
        vals = [100 * cv[key][k] for _, k in rows]
        ax.barh(ys, vals, height=h, color=col, label=label)
        for y, v in zip(ys, vals):
            ax.text(v + 1.2, y, f"{v:.0f}%", va="center", fontsize=8.4, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r for r, _ in rows], color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Share of the simulator's truth (%)", color=INK2)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False, fontsize=8.2)
    fig.subplots_adjust(left=0.16, right=0.97, top=0.8, bottom=0.18)
    save(fig, "identity-coverage")


def id_lifecycles():
    """Illustrative: how install IDs and accounts come and go for different
    kinds of players, and what the identity map makes of each."""
    from matplotlib.patches import FancyBboxPatch, Patch
    from matplotlib.lines import Line2D
    LIGHT = {BLUE: "#c9def7", AQUA: "#bfeee3", INK2: "#d6d6d6"}
    # (label, [(lane, start, end, color, signed_in_from or None, text)], sign-ins, outcome)
    cases = [
        ("Never signs in", [(0, 0, 9.4, BLUE, None, "phone")], [], "1 player, for as long\nas the install lasts"),
        ("Signs in on day one", [(0, 0, 9.4, BLUE, 0.35, "phone")], [(0, 0.35)], "1 player, by account"),
        ("Signs in after weeks", [(0, 0, 9.4, BLUE, 5.2, "phone")], [(0, 5.2)],
         "1 player; earlier events\njoin the account too"),
        ("Reinstalls, never\nsigns in", [(0, 0, 4.2, BLUE, None, "phone"), (0, 5.6, 9.4, BLUE, None, "reinstall")], [],
         "2 players, unless the MMP\nsaw the same device"),
        ("Signs in, reinstalls,\nsigns in again", [(0, 0, 4.2, BLUE, 1.4, "phone"), (0, 5.6, 9.4, BLUE, 5.9, "reinstall")],
         [(0, 1.4), (0, 5.9)], "1 player, by account"),
        ("Phone and a browser", [(0, 0, 9.4, BLUE, 2.6, "phone"), (1, 2.6, 5.3, AQUA, 2.7, "browser"),
                                 (1, 6.6, 9.4, AQUA, 6.7, "storage cleared")],
         [(0, 2.6), (1, 2.7), (1, 6.7)], "1 player: 3 installs,\n1 account"),
        ("Shares a tablet", [(0, 0, 4.6, INK2, 0.3, "account A"), (0, 4.9, 9.4, BLUE, 5.0, "account B")],
         [(0, 0.3), (0, 5.0)], "2 players on 1 install,\nsplit by valid-from and to"),
        ("Declines analytics", [(0, 0, 9.4, None, None, "phone")], [], "No gameplay events;\npurchases still counted"),
    ]
    heights = [1.0 + 0.55 * max(l[0] for l in c[1]) for c in cases]
    total = sum(heights) + 0.3
    fig, ax = plt.subplots(figsize=(7.0, 5.9))
    ax.set_xlim(-3.6, 14.2)
    ax.set_ylim(-0.2, total + 0.55)
    ax.axis("off")
    y = total
    bh = 0.36
    for label, bars, signs, outcome in cases:
        h = heights.pop(0)
        top = y - 0.32
        lanes = max(l[0] for l in bars)
        mid = top - bh / 2 - lanes * 0.55 / 2
        ax.text(-0.35, mid, label, ha="right", va="center", fontsize=8.8, color=INK)
        for lane, x0, x1, col, sfrom, txt in bars:
            yb = top - bh - lane * 0.55
            if col is None:   # declined analytics: no gameplay events, only purchases
                ax.add_patch(FancyBboxPatch((x0, yb), x1 - x0, bh, boxstyle="round,pad=0,rounding_size=0.08",
                                            fc="white", ec=INK2, lw=1.0, ls=(0, (2, 2))))
                for px in (2.2, 5.9, 8.1):
                    ax.scatter([px], [yb + bh / 2], marker="s", s=22, color=INK, zorder=3)
            else:
                split = x1 if sfrom is None else sfrom
                if split > x0:
                    ax.add_patch(FancyBboxPatch((x0, yb), split - x0, bh, boxstyle="round,pad=0,rounding_size=0.08",
                                                fc=LIGHT[col], ec=col, lw=0.9, hatch="////"))
                if split < x1:
                    ax.add_patch(FancyBboxPatch((split, yb), x1 - split, bh, boxstyle="round,pad=0,rounding_size=0.08",
                                                fc=col, ec=col, lw=0.9))
            ax.text(x0 + 0.08, yb - 0.05, txt, ha="left", va="top", fontsize=7.4, color=INK2)
        for lane, sx in signs:
            ax.scatter([sx], [top - lane * 0.55 + 0.1], marker="v", s=40, color=ORANGE, zorder=4)
        ax.text(10.0, mid, outcome, ha="left", va="center", fontsize=8.2, color=INK,
                linespacing=1.25)
        ax.plot([-3.5, 14.1], [y - h + 0.02, y - h + 0.02], color=GRID, lw=0.7)
        y -= h
    ax.annotate("", xy=(9.4, -0.05), xytext=(0, -0.05), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.0))
    ax.text(4.7, -0.12, "Time", ha="center", va="top", fontsize=8.2, color=INK2)
    handles = [Patch(fc=LIGHT[BLUE], ec=BLUE, hatch="////", label="Anonymous"),
               Patch(fc=BLUE, ec=BLUE, label="Signed in"),
               Patch(fc=AQUA, ec=AQUA, label="In a browser"),
               Line2D([], [], marker="v", ls="", color=ORANGE, markersize=7, label="Signs in"),
               Line2D([], [], marker="s", ls="", color=INK, markersize=5, label="Purchase only")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=5, frameon=False, fontsize=8,
              handlelength=1.6, columnspacing=1.1)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.04)
    save(fig, "identity-lifecycles")


def unlinking(d):
    """What a deletion request does to the identity map, top to bottom as a
    full-page figure: the map links one person's install IDs; a request
    names one ID and the map finds the rest; unlinking removes the map's
    entries, and the events still carry the install IDs until deleted."""
    from matplotlib.patches import FancyBboxPatch
    one = d["one_person"]
    acct = one["account"][:13]
    kind = {"first": "Phone", "second_device": "Browser", "reinstall": "Phone, after a reinstall",
            "storage_reset": "Browser, after a reset"}
    rules = {"account": "signed in", "mmp_device": "same MMP device ID"}
    ids = [(f"{kind[i['reason']]}\ninstall {i['install_id'][:8]}", AQUA if i["platform"] == "web" else BLUE,
            rules[i["rule"]]) for i in one["installs"]]
    LIGHT = {BLUE: "#c9def7", AQUA: "#bfeee3", ORANGE: "#fbd5c0"}
    FS = 9.5
    pad = 0.04                   # FancyBboxPatch's pad, which sits outside w and h
    fig, axes = plt.subplots(3, 1, figsize=(6.6, 8.6))
    titles = ["1. The identity map links one person's install IDs to one player",
              "2. A request names one ID, and the map finds every install that belongs to it",
              "3. Unlinked: the map no longer knows the person, but the events remain"]

    def box(ax, x, y, w, h, text, col, fill=True, dashed=False, bold=False):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad={pad},rounding_size=0.3",
                                    fc=(LIGHT.get(col, "white") if fill else "white"), ec=col,
                                    lw=2.0 if bold else 1.1, ls=(0, (4, 2.5)) if dashed else "-"))
        ax.text(x, y, text, ha="center", va="center", fontsize=FS, color=INK if not dashed else INK2,
                linespacing=1.25)

    ex = 0.3                     # events column
    bx, bw, bh = 5.7, 5.4, 2.0   # install boxes
    px, pw, ph = 14.0, 4.2, 2.8  # the player in the map
    ys = [7.9, 5.0, 2.1]
    py = 5.0
    ry, rw, rh = 8.9, 4.6, 1.7   # the request, above the player
    for k, ax in enumerate(axes):
        ax.set_xlim(0, 20)
        ax.set_ylim(0.4, 10.2)
        ax.axis("off")
        ax.set_title(titles[k], fontsize=FS + 1, color=INK, loc="left", pad=4)
        found, gone = k == 1, k == 2
        if gone:
            box(ax, px, py, pw, ph, "no player\nfor these\ninstall IDs", INK2, fill=False, dashed=True)
        else:
            box(ax, px, py, pw, ph, f"Player\n{acct}", ORANGE, bold=found)
        for (label, col, rule), y in zip(ids, ys):
            box(ax, bx, y, bw, bh, label, col, bold=found)
            for j in range(4):   # the install's events in the lake, a 2 x 2 block
                ax.add_patch(plt.Rectangle((ex + (j % 2) * 0.62, y - 0.55 + (j // 2) * 0.62), 0.5, 0.5,
                                           fc=("#8a8a8a" if gone else col), ec="white", lw=0.5))
            if not gone:
                # Lines run edge to edge: they start and end just inside both
                # boxes, drawn underneath, so no gap shows at either end.
                x0, x1 = bx + bw / 2 - 0.15, px - pw / 2 + 0.15
                y1 = py + (y - py) * 0.22
                ax.plot([x0, x1], [y, y1], color=(ORANGE if found else INK2), lw=1.8 if found else 1.2,
                        solid_capstyle="butt", zorder=0)
                if k == 0:
                    ax.text(x0 + 0.5, y + (0.25 if y >= py else -0.25), rule, fontsize=FS - 0.5, color=INK2,
                            ha="left", va=("bottom" if y >= py else "top"))
        if found:
            box(ax, px, ry, rw, rh, f"\"Delete my data\"\nfrom {acct}", ORANGE, fill=False)
            # The arrow touches both boxes: no shrink at either end.
            ax.annotate("", xy=(px, py + ph / 2 + pad), xytext=(px, ry - rh / 2 - pad),
                        arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.6, shrinkA=0, shrinkB=0,
                                        mutation_scale=14))
        if gone:
            ax.text(18.3, py, "The events\nstill carry\nthe install IDs:\nstill personal\ndata until\ndeleted",
                    ha="center", va="center", fontsize=FS - 0.5, color=INK, linespacing=1.2)
        ax.text(ex, ys[-1] - 1.4, "events in the lake", fontsize=FS - 0.5, color=INK2, va="top")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.01, hspace=0.18)
    save(fig, "identity-unlinking")

if __name__ == "__main__":
    id_lifecycles()
    style()
    data = json.loads((RES / "identity.json").read_text())
    identity_map(data)
    retention_levels(data)
    coverage(data)
    unlinking(data)
