"""Draw the epilogue's timeline: where the book's stories come from.

Writes assets/epilogue-timeline.png and .svg, drawn full page (6.6 in wide,
printed at the 5.375 in text width). Years marked approx=True are estimates
for Ben to confirm; the figure says so until every one is confirmed.
No logos: game and company names are set as text.
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams["font.family"] = "DejaVu Sans"

Y0, Y1 = 2008, 2027  # axis runs top (Y0) to bottom (Y1)

# Roles: name, start, end, kind, approximate start, approximate end.
# Known: EA internship 2010; Windfall Data 2017 to 2018; Zynga from mid-2018;
# ad tech from 2020 (Chartboost at ATT, April 2021). Others are estimates.
ROLES = [
    ("UC Santa Cruz", 2008.0, 2012.5, "AI and games PhD", True, True),
    ("Microsoft Studios", 2012.5, 2014.5, "User research", True, True),
    ("Sony Online Entertainment", 2014.5, 2015.5, "E-commerce analytics", True, True),
    ("Electronic Arts", 2015.5, 2016.6, "Analytics", True, True),
    ("Twitch", 2016.6, 2017.4, "Science team", True, True),
    ("Windfall Data", 2017.4, 2018.4, "Data startup", True, False),
    ("Zynga", 2018.45, 2020.3, "Publishing analytics", False, True),
    ("Chartboost", 2020.3, 2022.5, "Mobile ad tech", True, True),
    ("Aarki", 2022.5, 2024.8, "Mobile ad tech", True, True),
    ("Windfall, again", 2024.8, 2026.95, "Data science", True, False),
]
KIND_COLOR = {"AI and games PhD": AQUA, "User research": BLUE,
              "E-commerce analytics": BLUE, "Analytics": BLUE,
              "Science team": BLUE, "Data startup": INK2,
              "Publishing analytics": BLUE, "Mobile ad tech": ORANGE,
              "Data science": INK2, "": AQUA}

# Stories: year, label, chapters.
STORIES = [
    (2009.3, "EISBot, a StarCraft bot", "1, 22"),
    (2010.2, "Mario AI level generation", "23"),
    (2010.55, "Madden NFL 11, EA internship", "15, 18"),
    (2013.3, "Ascend: Hand of Kul", "24"),
    (2013.8, "Ryse: Son of Rome", "13"),
    (2014.2, "Sunset Overdrive", "12, 20"),
    (2014.8, "EverQuest Landmark", "26"),
    (2015.2, "DC Universe Online churn", "14, 25"),
    (2016.0, "RServer at EA", "8"),
    (2017.0, "Twitch chat test", "17"),
    (2017.7, "Windfall Data pipelines", "11"),
    (2018.1, "Building for the CCPA", "10"),
    (2018.6, "A match-3 simulator", "3, 21"),
    (2019.2, "In-house LTV", "27"),
    (2019.5, "AutoModel", "16"),
    (2020.7, "Champion and challenger", "16, 17"),
    (2021.3, "ATT and the conversion value", "10, 28"),
    (2021.9, "Two-tower bid price predictor", "26"),
    (2022.9, "A bidder at 5 million requests/s", "7, 11"),
    (2023.4, "Spark in our own data centers", "8"),
    (2023.9, "Installed apps as player features", "16"),
    (2024.4, "Contextual signals on iOS", "10"),
    (2025.8, "Windfall's two-tower pipeline", "11"),
]


def y(year):
    return year  # axis is inverted below


def main(out=Path("assets")):
    W, H = 6.6, 9.6
    fig = plt.figure(figsize=(W, H), dpi=200)
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.89])
    ax.set_xlim(0, 10)
    ax.set_ylim(Y1, Y0 - 0.3)
    ax.axis("off")

    fig.text(0.03, 0.975, "Where the stories in this book come from",
             fontsize=13, color=INK, weight="bold", va="top")
    fig.text(0.03, 0.952, "Each role on the left, the stories from it on the "
             "right, with the chapters that tell them.",
             fontsize=9, color=INK2, va="top")

    # Year axis.
    for yr in range(Y0, Y1):
        ax.text(0.55, yr, str(yr), ha="right", va="center", fontsize=8.6,
                color=INK2)
        ax.plot([0.7, 9.9], [yr, yr], color=GRID, lw=0.6, zorder=0)

    # Role bars, all the same width.
    bx0, bx1 = 0.8, 4.6
    for name, s, e, kind, a0, a1 in ROLES:
        col = KIND_COLOR[kind]
        approx = a0 or a1
        ax.add_patch(FancyBboxPatch((bx0, s + 0.03), bx1 - bx0, e - s - 0.06,
                     boxstyle="round,pad=0,rounding_size=0.08",
                     fc=col, ec="none", alpha=0.18))
        # A strip on the bar's left edge carries the color, solid when the
        # years are known and dashed when they're estimates.
        ax.plot([bx0 + 0.03, bx0 + 0.03], [s + 0.06, e - 0.06], color=col,
                lw=4, ls=(0, (2, 1.5)) if approx else "-",
                solid_capstyle="butt")
        mid = (s + e) / 2
        sub = kind
        if e - s >= 0.9:
            ax.text(bx0 + 0.2, mid - 0.16, name, ha="left", va="center",
                    fontsize=10, color=INK, weight="bold")
            ax.text(bx0 + 0.2, mid + 0.2, sub, ha="left", va="center",
                    fontsize=8.6, color=INK2)
        else:
            ax.text(bx0 + 0.2, mid, name, ha="left", va="center",
                    fontsize=9.4, color=INK, weight="bold")

    # Story chips, packed so they don't overlap, with leaders to their year.
    cx, cw, ch, gap = 5.15, 4.75, 0.34, 0.08
    slots, last = [], Y0 - 0.6
    for yr, label, chs in STORIES:
        top = max(yr - ch / 2, last + gap)
        slots.append(top)
        last = top + ch
    for (yr, label, chs), top in zip(STORIES, slots):
        mid = top + ch / 2
        ax.plot([bx1 + 0.05, cx - 0.05], [yr, mid], color=INK2, lw=0.7)
        ax.plot([bx1 + 0.05], [yr], "o", ms=3, color=INK)
        ax.add_patch(FancyBboxPatch((cx, top), cw, ch,
                     boxstyle="round,pad=0,rounding_size=0.06",
                     fc="white", ec=GRID, lw=1))
        ax.text(cx + 0.12, mid, label, ha="left", va="center", fontsize=9,
                color=INK)
        ax.text(cx + cw - 0.12, mid, ("Ch " if "," not in chs else "Chs ") + chs,
                ha="right", va="center", fontsize=8.6, color=INK2)

    fig.text(0.03, 0.03, "Draft: a dashed edge marks years that are estimates to confirm.\n"
             "Game and company names are trademarks of their owners.",
             fontsize=8.6, color=INK2, va="top", linespacing=1.3)
    out.mkdir(exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(out / f"epilogue-timeline.{ext}", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
