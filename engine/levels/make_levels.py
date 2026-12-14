"""Builds Gem Garden's levels.

    python engine/levels/make_levels.py              the 50 mechanics levels (needs Rust)
    python engine/levels/make_levels.py --showcase   the 10 hand-built test levels,
                                                     into showcase/
    python engine/levels/make_levels.py --curve      the tuned 200-level curve,
                                                     into curve/ (needs Rust)

The default set (Dec 12, 2026) is 50 generated levels for testing the
mechanics, all hard to really hard. Each mixes 2 to 5 of the eleven board
mechanics (moss and the ten obstacles and pieces), more on later levels, and
the mix rotates so every mechanic appears often. Boards are mirrored left to
right. Each move limit is set from a target random-bot win rate that falls
from about 45% to about 12%, dipping every 5th and 10th level; a level that
can't be won near its target gets less on its board and is measured again.
Whatever a level puts on the board to clear is one of its goals. Writes
level_001.json ... level_050.json and difficulty.csv next to this file.
Layout letters are in engine/RULES.md.

The 10 showcase levels (Dec 12) are each built around one or two mechanics,
with generous move limits.

The rest of this note describes the 200-level curve (--curve):

Levels 1-20 are hand-made: their layouts and goals are kept, and only their
move limits are retuned. Levels 21-200 are generated from a fixed seed per
level, so the same script always writes the same levels.

Every level is 9x9. `.` is playable, `#` a hole (gems fall through it), `J`
jelly, `K` double jelly. Each level also gets a `tier` (normal, hard or
super_hard) that the game shows; the engine ignores it.

Difficulty is set by a target random-bot win rate, which falls slowly over
the 200 levels, with a hard level every 5 and a bigger spike every 10, and a
breather right after each spike. A real player wins far more often than the
random bot; the bot just gives a consistent yardstick. The move limit is the
number of moves the bot needs to win that share of its games (measured with
`cargo run --release --example level_stats`). Later levels layer more of the
mechanics the engine has: holes, jelly, double jelly, more goals at once, and
a fifth color. No level has a score goal (Ben's call, Dec 2026); goals are
clearing jelly and collecting colors. When the blockers in engine/MECHANICS.md exist, add them to
`design()`.

Writes level_001.json ... level_200.json and difficulty.csv (the curve) next
to this file.
"""
import csv, json, math, pathlib, random, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent / "curve"
ENGINE = HERE.parent.parent
N = 200
HAND_MADE = 20
GAMES = 200                 # bot games per level when measuring
MIN_MOVES, MAX_MOVES = 12, 40
SIZE = 9


# ------------------------------------------------------------ difficulty

def tier(n):
    if n % 10 == 0:
        return "super_hard"
    if n % 5 == 0:
        return "hard"
    return "normal"


def target_win(n):
    """The random bot's target win rate for level n."""
    base = 0.88 - 0.26 * (n - 1) / (N - 1)
    t = tier(n)
    if t == "super_hard":
        base -= 0.33
    elif t == "hard":
        base -= 0.18
    elif n % 10 == 1 and n > 1:
        base += 0.05          # a breather after each spike
    return round(max(0.2, min(0.95, base)), 3)


# ------------------------------------------------------------ layouts

def empty(rows=SIZE, cols=SIZE):
    return [["." for _ in range(cols)] for _ in range(rows)]


def dims(g):
    return len(g), len(g[0])


def mirror2(g, r, c, ch):
    """Set (r, c) and its left-right mirror."""
    _, w = dims(g)
    g[r][c] = g[r][w - 1 - c] = ch


def mirror4(g, r, c, ch):
    h, w = dims(g)
    for rr, cc in {(r, c), (r, w - 1 - c), (h - 1 - r, c), (h - 1 - r, w - 1 - c)}:
        g[rr][cc] = ch


def holes_corners(g, rng):
    k = rng.choice([1, 2, 2, 3])
    for r in range(k):
        for c in range(k - r):
            mirror4(g, r, c, "#")


def holes_pond(g, rng):
    h, w = dims(g)
    s = rng.choice([1, 3, 3])
    top = (h - s) // 2
    lo = (w - s) // 2
    for r in range(top, top + s):
        for c in range(lo, lo + s):
            g[r][c] = "#"


def holes_divider(g, rng):
    h, w = dims(g)
    col = w // 2
    rows = range(h) if rng.random() < 0.5 else range(2, h - 2)
    for r in rows:
        g[r][col] = "#"


def holes_notches(g, rng):
    h, w = dims(g)
    depth = rng.choice([1, 2])
    for r in (h // 2 - 1, h // 2, h // 2 + 1):
        for c in range(depth):
            g[r][c] = g[r][w - 1 - c] = "#"


def holes_cross(g, rng):
    h, w = dims(g)
    mr, mc = h // 2, w // 2
    arm = rng.choice([1, 2])
    for d in range(-arm, arm + 1):
        g[mr + d][mc] = g[mr][mc + d] = "#"


def holes_pillars(g, rng):
    h, w = dims(g)
    for r, c in [(2, 2), (2, w - 3), (h - 3, 2), (h - 3, w - 3)]:
        g[r][c] = "#"
        if rng.random() < 0.5:
            mirror4(g, r - 1 if r < h // 2 else r, c, "#")


def holes_hourglass(g, rng):
    h, w = dims(g)
    m = h // 2
    for r in (m - 1, m, m + 1):
        depth = 2 if r == m else 1
        for c in range(depth):
            g[r][c] = g[r][w - 1 - c] = "#"


def holes_scatter(g, rng):
    h, w = dims(g)
    for _ in range(rng.choice([2, 3, 4])):
        r, c = rng.randrange(0, h // 2), rng.randrange(0, w // 2)
        mirror4(g, r, c, "#")


# Hole designs for the taller boards of the 50 mechanics levels (Dec 13).
# All mirrored left to right.

def holes_twin_ponds(g, rng):
    """Two small ponds stacked in the middle column, a third of the way down
    and up."""
    h, w = dims(g)
    for r0 in (h // 3 - 1, h - h // 3):
        for r in range(r0, r0 + rng.choice([1, 2])):
            for c in range(w // 2 - 1, w // 2 + 2):
                g[r][c] = "#"


def holes_funnel(g, rng):
    """The top narrows into a funnel: gems pour in through the middle."""
    h, w = dims(g)
    depth = rng.choice([2, 3])
    for r in range(depth):
        for c in range(depth - r):
            mirror2(g, r, c, "#")


def holes_arch(g, rng):
    """A gap under the middle of the board, so it stands on two legs."""
    h, w = dims(g)
    tall = rng.choice([2, 3])
    for r in range(h - tall, h):
        for c in range(w // 2 - 1, w // 2 + 2):
            g[r][c] = "#"


def holes_ledges(g, rng):
    """Ledges sticking out from both sides every few rows."""
    h, w = dims(g)
    step = rng.choice([3, 4])
    for r in range(2, h - 1, step):
        for c in range(rng.choice([1, 2])):
            mirror2(g, r, c, "#")


def holes_columns(g, rng):
    """Two tall columns of holes, splitting the board into three lanes."""
    h, w = dims(g)
    c = rng.choice([2, 3])
    for r in range(2, h - 2):
        if (r - 2) % 4 != 3:
            mirror2(g, r, c, "#")


def holes_keyhole(g, rng):
    """A keyhole near the top: a round gap with a slot below it."""
    h, w = dims(g)
    m = w // 2
    top = rng.choice([1, 2])
    for r, c in [(top, m - 1), (top, m), (top, m + 1), (top + 1, m - 1), (top + 1, m), (top + 1, m + 1)]:
        g[r][c] = "#"
    for r in range(top + 2, top + 2 + rng.choice([1, 2])):
        g[r][m] = "#"


def holes_diamond(g, rng):
    """A diamond-shaped ring of holes around the middle, with gaps to get in."""
    h, w = dims(g)
    mr, mc = h // 2, w // 2
    d = rng.choice([2, 3])
    for r in range(h):
        for c in range(w):
            if abs(r - mr) + abs(c - mc) == d and r != mr and c != mc:
                g[r][c] = "#"


def holes_steps(g, rng):
    """Steps going down from both sides toward the middle."""
    h, w = dims(g)
    start = rng.choice([1, 2])
    for k in range(3):
        r = start + k * 2
        if r < h - 2:
            for c in range(k + 1):
                mirror2(g, r, c, "#")


TALL = [holes_twin_ponds, holes_funnel, holes_arch, holes_ledges, holes_columns,
        holes_keyhole, holes_diamond, holes_steps,
        holes_corners, holes_pond, holes_notches, holes_cross, holes_pillars, holes_hourglass]


EARLY = [holes_corners, holes_pond, holes_notches]
MIDDLE = EARLY + [holes_divider, holes_cross, holes_pillars, holes_hourglass]
LATE = MIDDLE + [holes_scatter, holes_scatter]


def matchable(g, r, c):
    """Can a gem at (r, c) ever be part of a run of 3?"""
    h, w = dims(g)

    def ok(rr, cc):
        return 0 <= rr < h and 0 <= cc < w and g[rr][cc] != "#"
    for dr, dc in ((0, 1), (1, 0)):
        for start in range(-2, 1):
            if all(ok(r + (start + k) * dr, c + (start + k) * dc) for k in range(3)):
                return True
    return False


def clean(g):
    """Turn cells that can never match into holes, until stable."""
    changed = True
    while changed:
        changed = False
        h, w = dims(g)
        for r in range(h):
            for c in range(w):
                if g[r][c] != "#" and not matchable(g, r, c):
                    g[r][c] = "#"
                    changed = True


def neighbors(g, r, c):
    h, w = dims(g)
    return sum(0 <= r + dr < h and 0 <= c + dc < w and g[r + dr][c + dc] != "#"
               for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def choppy(g):
    """Too many holes, or too many pockets (cells with one open neighbor)."""
    cells = playable(g)
    h, w = dims(g)
    pockets = sum(neighbors(g, r, c) <= 1 for r, c in cells)
    return len(cells) < 0.66 * h * w or pockets > 4


def playable(g):
    h, w = dims(g)
    return [(r, c) for r in range(h) for c in range(w) if g[r][c] != "#"]


# ------------------------------------------------------------ jelly

def add_jelly(g, rng, share, double_share):
    # Jelly only goes where gems can reach it easily.
    cells = [(r, c) for r, c in playable(g) if neighbors(g, r, c) >= 2]
    want = max(6, int(len(cells) * share))
    style = rng.choice(["blob", "ring", "rows", "center", "blob"])
    h, w = dims(g)
    mr, mc = h // 2, w // 2
    if style == "ring":
        d = rng.choice([2, 3])
        pick = [(r, c) for r, c in cells if max(abs(r - mr), abs(c - mc)) == d]
    elif style == "rows":
        rows = rng.sample(range(h), 3)
        pick = [(r, c) for r, c in cells if r in rows]
    elif style == "center":
        pick = sorted(cells, key=lambda p: abs(p[0] - mr) + abs(p[1] - mc))[:want]
    else:
        pick = []
        seeds = rng.sample(cells, 3)
        frontier = list(seeds)
        seen = set(seeds)
        while frontier and len(pick) < want:
            r, c = frontier.pop(rng.randrange(len(frontier)))
            pick.append((r, c))
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (r + dr, c + dc)
                if p in cells and p not in seen:
                    seen.add(p)
                    frontier.append(p)
    pick = pick[:want]
    # Mirror left-right so boards look designed.
    sym = set()
    for r, c in pick:
        sym.add((r, c))
        if (r, w - 1 - c) in cells:
            sym.add((r, w - 1 - c))
    for r, c in sym:
        g[r][c] = "K" if rng.random() < double_share else "J"


# ------------------------------------------------------------ design

def design(n, scale):
    """One generated level. `scale` (around 1.0) sizes the goals; the tuner
    shrinks or grows it when the move limit comes out too high or too low."""
    rng = random.Random(1_000_003 * n + 17)
    t = (n - HAND_MADE - 1) / (N - HAND_MADE - 1)   # 0 at level 21, 1 at 200
    hard = tier(n) != "normal"
    pool = EARLY if t < 0.2 else MIDDLE if t < 0.55 else LATE
    for _ in range(30):
        g = empty()
        for f in rng.sample(pool, 1 if t < 0.35 else rng.choice([1, 2])):
            f(g, rng)
        clean(g)
        if not choppy(g):
            break
    else:
        g = empty()
        holes_corners(g, rng)
        clean(g)

    colors = 4
    if rng.random() < max(0.0, (t - 0.45) * 0.9) + (0.15 if hard and t > 0.45 else 0):
        colors = 5

    # How many goals, and which: more of them, combined, as levels go on.
    if t < 0.2:
        count = 1
    elif t < 0.5:
        count = rng.choice([1, 2])
    elif t < 0.8:
        count = rng.choice([2, 2, 3])
    else:
        count = rng.choice([2, 3, 3])
    if hard and count < 3 and t > 0.3 and rng.random() < 0.5:
        count += 1
    kinds = rng.sample(["jelly", "collect", "collect2"], count)
    if "collect2" in kinds and "collect" not in kinds:
        kinds[kinds.index("collect2")] = "collect"

    goals = []
    if "jelly" in kinds:
        add_jelly(g, rng, share=(0.15 + 0.22 * t) * min(1.0, scale), double_share=0.0 if t < 0.2 else min(0.45, 0.1 + 0.4 * t))
        goals.append({"type": "clear_jelly"})
    picked = rng.sample(range(colors), 2)
    per = (18 + 22 * t) * scale * (0.8 if colors == 5 else 1.0)
    if "collect" in kinds:
        goals.append({"type": "collect_color", "color": picked[0], "count": max(8, int(round(per / 5) * 5))})
    if "collect2" in kinds:
        goals.append({"type": "collect_color", "color": picked[1], "count": max(8, int(round(per * 0.8 / 5) * 5))})
    if "jelly" in kinds and scale < 0.999:
        # Thin the jelly when the level needs to be smaller.
        jel = [(r, c) for r in range(SIZE) for c in range(SIZE) if g[r][c] in "JK"]
        drop = int(len(jel) * (1 - scale))
        for r, c in rng.sample(jel, min(drop, max(0, len(jel) - 6))):
            g[r][c] = "."
    return {"colors": colors, "layout": ["".join(row) for row in g], "goals": goals}


def hand_made(n):
    doc = json.loads((HERE / f"level_{n:03d}.json").read_text())
    return {"colors": doc["colors"], "layout": doc["layout"], "goals": doc["goals"]}


# ------------------------------------------------------------ writing

def complete_goals(layout, goals, acorn_drops=0):
    """Ben's rule (Dec 12): whatever is on the board to clear is a goal.
    Moss means a clear-moss goal, any obstacle or vines a break-obstacles
    goal, acorns and hummingbirds a goal for every one placed."""
    cells = "".join(layout)
    goals = [dict(g) for g in goals]
    have = {g["type"]: g for g in goals}
    if any(ch in cells for ch in "JK") and "clear_jelly" not in have:
        goals.append({"type": "clear_jelly"})
    if any(ch in cells for ch in "123456789FPWV") and "break_blockers" not in have:
        goals.append({"type": "break_blockers"})
    for kind, ch in (("collect_acorns", "A"), ("catch_hummingbirds", "H")):
        n = cells.count(ch) + (acorn_drops if ch == "A" else 0)
        if n == 0:
            continue
        if kind in have:
            have[kind]["count"] = max(have[kind]["count"], n)
        else:
            goals.append({"type": kind, "count": n})
    return goals


def write(path, n, spec, moves):
    spec = dict(spec, goals=complete_goals(spec["layout"], spec["goals"]))
    doc = {"id": n, "rows": SIZE, "cols": SIZE, "colors": spec["colors"], "moves": moves,
           "tier": tier(n)}
    head = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in doc.items())
    lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
    text = "{\n" + head + ',\n  "layout": [\n' + lay + '\n  ],\n  "goals": ' + json.dumps(spec["goals"]) + "\n}\n"
    json.loads(text)
    path.write_text(text)


def measure(folder):
    out = subprocess.run(
        ["cargo", "run", "--release", "-q", "-p", "match3-core", "--example", "level_stats", "--", str(folder), str(GAMES)],
        cwd=ENGINE, check=True, capture_output=True, text=True).stdout
    return {json.loads(l)["file"]: json.loads(l)["need"] for l in out.splitlines() if l.strip()}


def limit_for(need, target):
    k = max(1, math.ceil(target * len(need)))
    return need[k - 1]


def main():
    specs = {n: hand_made(n) for n in range(1, HAND_MADE + 1)}
    scale = {n: 1.0 for n in range(HAND_MADE + 1, N + 1)}
    for n in scale:
        specs[n] = design(n, 1.0)
    moves = {}
    todo = set(range(1, N + 1))
    for round_ in range(14):
        tmp = pathlib.Path(tempfile.mkdtemp())
        for n in todo:
            write(tmp / f"level_{n:03d}.json", n, specs[n], 99)
        need = measure(tmp)
        shutil.rmtree(tmp)
        again = set()
        for n in sorted(todo):
            m = limit_for(need[f"level_{n:03d}.json"], target_win(n))
            moves[n] = m
            if n <= HAND_MADE:
                continue          # hand-made: keep the design, take the limit
            if m > MAX_MOVES and scale[n] > 0.15:
                scale[n] *= 0.8
            elif m < MIN_MOVES and scale[n] < 4:
                scale[n] *= 1.25
            else:
                continue
            specs[n] = design(n, scale[n])
            again.add(n)
        print(f"round {round_ + 1}: measured {len(todo)}, resizing {len(again)}", file=sys.stderr)
        if not again:
            break
        todo = again

    rows = []
    for n in range(1, N + 1):
        write(HERE / f"level_{n:03d}.json", n, specs[n], moves[n])
        rows.append({"level": n, "tier": tier(n), "target_bot_win": target_win(n), "moves": moves[n],
                     "colors": specs[n]["colors"], "goals": "+".join(g["type"] for g in specs[n]["goals"])})
    with open(HERE / "difficulty.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {N} levels and difficulty.csv to {HERE}", file=sys.stderr)


# ------------------------------------------------------------ test levels

SHOWCASE = [
    # 1 Woodpile: logs of every strength around moss.
    dict(moves=40, goals=[{"type": "break_blockers"}, {"type": "clear_jelly"}], layout=[
        ".........",
        "..2...2..",
        ".1J1.1J1.",
        "..JJ.JJ..",
        "3J..J..J3",
        "..JJ.JJ..",
        ".1J1.1J1.",
        "..2...2..",
        ".........",
    ]),
    # 2 Rock garden: stones only break to power-ups; logs open the way.
    dict(moves=45, goals=[{"type": "break_blockers"}], layout=[
        ".........",
        "...4.4...",
        "..1...1..",
        ".4.....4.",
        "...151...",
        ".4.....4.",
        "..1...1..",
        "...4.4...",
        ".........",
    ]),
    # 3 Seed beds: seed pods burst open the moss around them.
    dict(moves=40, goals=[{"type": "break_blockers"}, {"type": "clear_jelly"}], layout=[
        ".........",
        ".7.....7.",
        "..JJJJJ..",
        "..J8J8J..",
        "..JJ9JJ..",
        "..J8J8J..",
        "..JJJJJ..",
        ".7.....7.",
        ".........",
    ]),
    # 4 Flower bed: open every petal by matching each color beside a bud.
    dict(moves=40, goals=[{"type": "break_blockers"}, {"type": "clear_jelly"}], layout=[
        "#.......#",
        "..F...F..",
        "...JJJ...",
        ".F.JKJ.F.",
        "...JJJ...",
        "..F...F..",
        "#.......#",
        ".........",
        ".........",
    ]),
    # 5 Planters: two 2x2 boxes and a 2x3 box, with logs.
    dict(moves=40, goals=[{"type": "break_blockers"}], layout=[
        ".........",
        ".PP...PP.",
        ".PP...PP.",
        ".........",
        "...PPP...",
        "...PPP...",
        "..1...1..",
        ".........",
        ".........",
    ]),
    # 6 Thorny path: pinned gems ring moss and stones.
    dict(moves=45, goals=[{"type": "break_blockers"}, {"type": "clear_jelly"}], layout=[
        ".........",
        ".V.V.V.V.",
        "..JJJJJ..",
        "V.J4J4J.V",
        "..JJJJJ..",
        "V.J4J4J.V",
        "..JJJJJ..",
        ".V.V.V.V.",
        ".........",
    ]),
    # 7 Acorn drop: bring four acorns down past logs and vines.
    dict(moves=40, goals=[{"type": "collect_acorns", "count": 4}, {"type": "break_blockers"}], layout=[
        ".........",
        ".A.A.A.A.",
        ".........",
        "..1...1..",
        ".V.2.2.V.",
        "..1...1..",
        ".........",
        ".........",
        ".........",
    ]),
    # 8 Weed patch: weeds spread on every move that doesn't hit one.
    dict(moves=40, goals=[{"type": "break_blockers"}, {"type": "clear_jelly"}], layout=[
        ".........",
        ".W.....W.",
        "..JJJJJ..",
        "..JKKKJ..",
        "..JKWKJ..",
        "..JKKKJ..",
        "..JJJJJ..",
        ".W.....W.",
        ".........",
    ]),
    # 9 Storm front: clear both storm clouds within 15 moves.
    dict(moves=35, storm_moves=15, goals=[{"type": "collect_color", "color": 0, "count": 30}, {"type": "break_blockers"}], layout=[
        ".........",
        "..S...S..",
        ".........",
        ".2.1.1.2.",
        ".........",
        ".2.1.1.2.",
        ".........",
        ".........",
        ".........",
    ]),
    # 10 The whole garden: every mechanic at once.
    dict(moves=55, storm_moves=20, goals=[{"type": "catch_hummingbirds", "count": 2}, {"type": "collect_acorns", "count": 1}, {"type": "break_blockers"}], layout=[
        "H...A...H",
        ".F.....F.",
        "..PP.7...",
        "..PP.4.V.",
        "J1J.S.J1J",
        "JKJ...JKJ",
        ".V..W..V.",
        "..2...2..",
        ".........",
    ]),
]


def showcase():
    out = HERE.parent / "showcase"
    out.mkdir(exist_ok=True)
    for n, spec in enumerate(SHOWCASE, 1):
        assert len(spec["layout"]) == 9 and all(len(r) == 9 for r in spec["layout"]), n
        spec = dict(spec, goals=complete_goals(spec["layout"], spec["goals"]))
        doc = {"id": n, "rows": 9, "cols": 9, "colors": 4, "moves": spec["moves"], "tier": tier(n)}
        if "storm_moves" in spec:
            doc["storm_moves"] = spec["storm_moves"]
        head = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in doc.items())
        lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
        text = "{\n" + head + ',\n  "layout": [\n' + lay + '\n  ],\n  "goals": ' + json.dumps(spec["goals"]) + "\n}\n"
        json.loads(text)
        (out / f"level_{n:03d}.json").write_text(text)
    print(f"wrote {len(SHOWCASE)} test levels to {out}", file=sys.stderr)


# ------------------------------------------------------------ the 50 mechanics levels

FIFTY = 50
COLLECT_MAX = 50  # no "collect 135 yellow" goals
MECHANICS = ["log", "stone", "seed_pod", "flower", "planter", "weed", "vines", "acorn", "storm", "bird", "moss"]


def tier50(n):
    """Hard throughout, really hard every 5th level and for the last ten."""
    return "super_hard" if n % 5 == 0 or n > 40 else "hard"


def target_win50(n):
    """The random bot's win rate, from about 45% down to about 12%, with a
    dip every 5th level and a deeper one every 10th."""
    base = 0.45 - 0.25 * (n - 1) / (FIFTY - 1)
    if n % 10 == 0:
        base -= 0.12
    elif n % 5 == 0:
        base -= 0.07
    return round(max(0.08, base), 3)


def pick_mechanics(rng, n, used):
    """2 to 5 mechanics, more on later levels, favoring the least-used so far."""
    k = 2 + (n > 8) + (n > 22) + (n > 38)
    pool = sorted(MECHANICS, key=lambda m: (used[m], rng.random()))
    chosen = pool[:k]
    for m in chosen:
        used[m] += 1
    return chosen


def mirror_put(g, r, c, ch):
    """Put ch at (r, c) and its left-right mirror, if both are open gem cells."""
    _, w = dims(g)
    for cc in {c, w - 1 - c}:
        if g[r][cc] not in ".":
            return False
    for cc in {c, w - 1 - c}:
        g[r][cc] = ch
    return True


def scatter(g, rng, ch_of, count, rows):
    _, w = dims(g)
    placed = 0
    for _ in range(200):
        if placed >= count:
            break
        r = rng.choice(rows)
        c = rng.randrange(0, (w + 1) // 2)
        if mirror_put(g, r, c, ch_of()):
            placed += 1 if c == w // 2 else 2


def add_planters(g, rng, boxes):
    H, W = dims(g)
    for _ in range(boxes):
        h, w = rng.choice([(2, 2), (2, 3)])
        for _ in range(40):
            r = rng.randrange(3, H - h)
            c = (W - w) // 2 if boxes == 1 or rng.random() < 0.3 else rng.randrange(0, (W - 1) // 2 - w + 1)
            spots = [(r + i, c + j) for i in range(h) for j in range(w)]
            mirrored = spots + [(rr, W - 1 - cc) for rr, cc in spots]
            if all(g[rr][cc] == "." for rr, cc in mirrored) and all(
                    (rr + dr, cc + dc) in mirrored or not (0 <= rr + dr < H and 0 <= cc + dc < W)
                    or g[rr + dr][cc + dc] == "."
                    for rr, cc in mirrored for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                for rr, cc in set(mirrored):
                    g[rr][cc] = "P"
                break


def rows50(n, mechs, rng):
    """Board height, 8 to 11 rows (always 9 wide). Acorns, weeds and storms
    get tall boards (room to work, longer drops); stones and vines get short,
    tight ones; the rest mostly 9 or 10."""
    m = set(mechs)
    if "acorn" in m:
        return rng.choice([9, 10, 11])
    if m & {"stone", "vines"} and not m & {"planter", "weed"}:
        return rng.choice([8, 8, 9])
    if m & {"weed", "storm"}:
        return rng.choice([9, 10, 11])
    return rng.choice([9, 9, 8, 10])


def design50(n, scale):
    """One level of the 50. `scale` (around 1.0) sizes how much is on the
    board; the tuner shrinks it when a level comes out too hard to win."""
    rng = random.Random(7_919 * n + 3)
    used = {m: 0 for m in MECHANICS}
    for k in range(1, n):          # replay earlier picks so the rotation is stable
        pick_mechanics(random.Random(7_919 * k + 3), k, used)
    mechs = pick_mechanics(rng, n, used)
    rows = rows50(n, mechs, rng)
    area = rows / SIZE  # how much more (or less) board than 9 x 9
    for _ in range(60):
        g = empty(rows, SIZE)
        if rng.random() < 0.85:
            rng.choice(TALL)(g, rng)
            clean(g)
            if choppy(g):
                continue
        s = lambda lo, hi: max(1, round(rng.randint(lo, hi) * scale * area))
        mid = list(range(2, rows - 1))
        low = list(range(rows * 4 // 9, rows))
        # Moss first: obstacles then only go on open gem cells.
        if "moss" in mechs:
            add_jelly(g, rng, min(0.6, 0.3 * scale), 0.35 if n > 12 else 0.15)
        if "planter" in mechs:
            add_planters(g, rng, 1 if rng.random() < 0.6 or scale < 0.7 else 2)
        if "log" in mechs:
            scatter(g, rng, lambda: rng.choice("123" if n > 15 else "112"), s(6, 12), mid)
        if "stone" in mechs:
            scatter(g, rng, lambda: rng.choice("445" if n > 20 else "4"), s(4, 8), mid)
        if "seed_pod" in mechs:
            scatter(g, rng, lambda: rng.choice("789" if n > 15 else "78"), s(4, 8), mid)
        if "flower" in mechs:
            scatter(g, rng, lambda: "F", s(2, 4), mid)
        if "weed" in mechs:
            scatter(g, rng, lambda: "W", s(2, 4), low)
        if "vines" in mechs:
            scatter(g, rng, lambda: "V", s(4, 10), list(range(1, rows)))
        if "bird" in mechs:
            scatter(g, rng, lambda: "H", min(3, s(1, 3)), list(range(1, rows - 1)))
        if "storm" in mechs:
            scatter(g, rng, lambda: "S", min(2, s(1, 2)), list(range(2, rows - 1)))
        drops = 0
        if "acorn" in mechs:
            # One or two acorns to start; the rest drop in from the top as
            # gems refill (Ben, Dec 13: goal pieces needn't all be there at
            # the start).
            scatter(g, rng, lambda: "A", 1 if scale < 0.7 else rng.choice([1, 2]), [0, 1])
            drops = max(1, round(rng.choice([2, 3]) * min(1.0, scale)))
        cells = sum(ch in "123456789FPW" for row in g for ch in row)
        if cells > 26 * area * max(scale, 0.6):
            continue
        layout = ["".join(row) for row in g]
        goals = []
        if rng.random() < 0.3 and not {"acorn", "bird"} & set(mechs):
            goals.append({"type": "collect_color", "color": rng.randrange(4), "count": 5 * rng.randint(4, 7)})
        if scale > 1.7 and not goals:
            # Still too quick at the fullest board: add a color to collect.
            goals.append({"type": "collect_color", "color": rng.randrange(4), "count": min(COLLECT_MAX, 5 * round(4 * scale))})
        # 4 colors, 5 on super-hard levels (fewer chance matches, so fewer
        # power-ups made by chain reactions; Ben, Dec 13).
        colors = 5 if tier50(n) == "super_hard" else 4
        spec = {"colors": colors, "layout": layout, "goals": complete_goals(layout, goals, drops), "mechanics": mechs}
        if drops:
            spec["acorn_drops"] = drops
        if "storm" in mechs:
            spec["storm_moves"] = rng.randint(14, 22)
        return spec
    raise RuntimeError(f"level {n}: no layout fit")


def write50(path, n, spec, moves):
    doc = {"id": n, "rows": len(spec["layout"]), "cols": len(spec["layout"][0]), "colors": spec["colors"],
           "moves": moves, "tier": tier50(n)}
    if "storm_moves" in spec:
        doc["storm_moves"] = spec["storm_moves"]
    if spec.get("acorn_drops"):
        doc["acorn_drops"] = spec["acorn_drops"]
    head = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in doc.items())
    lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
    text = "{\n" + head + ',\n  "layout": [\n' + lay + '\n  ],\n  "goals": ' + json.dumps(spec["goals"]) + "\n}\n"
    json.loads(text)
    path.write_text(text)


def fifty():
    out = HERE.parent / "mix"
    out.mkdir(exist_ok=True)
    specs = {n: design50(n, 1.0) for n in range(1, FIFTY + 1)}
    scale = {n: 1.0 for n in specs}
    moves = {}
    todo = set(specs)
    for round_ in range(10):
        tmp = pathlib.Path(tempfile.mkdtemp())
        for n in todo:
            write50(tmp / f"level_{n:03d}.json", n, specs[n], 99)
        need = measure(tmp)
        shutil.rmtree(tmp)
        again = set()
        for n in sorted(todo):
            m = limit_for(need[f"level_{n:03d}.json"], target_win50(n))
            moves[n] = m
            if m > 50 and scale[n] > 0.3:
                scale[n] *= 0.8
            elif m < 18 and scale[n] < 3:
                scale[n] *= 1.25
            else:
                continue
            specs[n] = design50(n, scale[n])
            again.add(n)
        print(f"round {round_ + 1}: measured {len(todo)}, redesigning {len(again)}", file=sys.stderr)
        if not again:
            break
        todo = again
    # Storms must bite: the clouds' timer is about 60% of the move limit, so
    # they have to be dealt with. Re-measure with that timer, a few times,
    # loosening it if a level can't be won near its target any more.
    storms = [n for n in specs if "storm" in specs[n]["mechanics"]]
    share = {n: 0.6 for n in storms}
    for round_ in range(5):
        for n in storms:
            specs[n]["storm_moves"] = max(8, round(max(15, moves[n]) * share[n]))
        tmp = pathlib.Path(tempfile.mkdtemp())
        for n in storms:
            write50(tmp / f"level_{n:03d}.json", n, specs[n], 99)
        need = measure(tmp)
        shutil.rmtree(tmp)
        for n in storms:
            m = limit_for(need[f"level_{n:03d}.json"], target_win50(n))
            if m >= 9999 or m > 60:
                share[n] = min(0.95, share[n] + 0.1)
            else:
                moves[n] = m
        print(f"storm round {round_ + 1}: " + " ".join(f"{n}:{specs[n]['storm_moves']}/{moves[n]}" for n in storms), file=sys.stderr)
    # A final check on every level, as written: measure once more and take
    # that limit. A level the bot still wins in under 15 moves gets a bigger
    # color to collect, and is measured again.
    for round_ in range(4):
        tmp = pathlib.Path(tempfile.mkdtemp())
        for n in specs:
            write50(tmp / f"level_{n:03d}.json", n, specs[n], 99)
        need = measure(tmp)
        shutil.rmtree(tmp)
        quick = []
        for n in specs:
            moves[n] = limit_for(need[f"level_{n:03d}.json"], target_win50(n))
            if moves[n] < 15:
                quick.append(n)
                goals = specs[n]["goals"]
                cc = next((g for g in goals if g["type"] == "collect_color"), None)
                if cc and cc["count"] >= COLLECT_MAX:
                    # The goal is already as big as it gets: a fifth color
                    # makes matches harder to come by instead.
                    specs[n]["colors"] = 5
                elif cc:
                    cc["count"] = min(COLLECT_MAX, 5 * round(cc["count"] * 1.5 / 5))
                else:
                    goals.insert(0, {"type": "collect_color", "color": n % 4, "count": 25})
        print(f"final check {round_ + 1}: too quick {quick}", file=sys.stderr)
        if not quick:
            break
    for old in out.glob("level_*.json"):
        old.unlink()
    rows = []
    for n in range(1, FIFTY + 1):
        moves[n] = max(15, min(60, moves[n]))
        write50(out / f"level_{n:03d}.json", n, specs[n], moves[n])
        rows.append({"level": n, "rows": len(specs[n]["layout"]), "tier": tier50(n),
                     "target_bot_win": target_win50(n), "moves": moves[n],
                     "storm_moves": specs[n].get("storm_moves", ""),
                     "mechanics": "+".join(specs[n]["mechanics"]),
                     "goals": "+".join(g["type"] for g in specs[n]["goals"])})
    with open(out / "difficulty.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {FIFTY} levels and difficulty.csv to {out}", file=sys.stderr)


# ------------------------------------------------------------ the 50 walled levels (Dec 13)
#
# Ben: "more blockers in levels, levels should feel constrained and then open
# up ... goes through and combines most mechanics ... between 20 to 30 moves".
# Each board starts mostly walled: an open band at the top where gems arrive,
# then bands, chambers and pillars of obstacles with small gem pockets among
# them, so there's always something to match beside a wall. Breaking walls
# lets gems fall further and opens the board up. Levels 1-11 each feature one
# mechanic (on a base of logs), 12-25 pair them, 26-40 use 3 or 4, 41-50
# five or six. Move limits run from 30 down to 20; the content is sized so a
# random bot wins a fair share inside that limit, loosely (Ben: tune later).

WALL_KINDS = ["log", "stone", "seed_pod", "flower", "planter", "weed"]
GEM_KINDS = ["moss", "vines", "acorn", "storm", "bird"]
INTRO = ["log", "moss", "stone", "seed_pod", "vines", "planter", "flower", "acorn", "weed", "bird", "storm"]


def walls_mechanics(n):
    """Which mechanics level n uses."""
    rng = random.Random(4_441 * n + 1)
    if n <= len(INTRO):
        feature = INTRO[n - 1]
        return [feature] if feature == "log" else ["log", feature]
    k = 2 if n <= 25 else (rng.choice([3, 4]) if n <= 40 else rng.choice([5, 6]))
    pool = MECHANICS[:]
    rng.shuffle(pool)
    chosen = pool[:k]
    # Walls need something to build with.
    if not set(chosen) & set(WALL_KINDS):
        chosen[0] = rng.choice(["log", "stone", "seed_pod"])
    return chosen


def walls_moves(n):
    """30 at level 1 down to 20 at 50, two fewer on every 5th level."""
    m = round(30 - 10 * (n - 1) / (FIFTY - 1))
    return max(20, m - (2 if n % 5 == 0 else 0))


def walls_tier(n):
    return "super_hard" if n % 10 == 0 or n > 44 else "hard"


def walls_rows(n, mechs, rng):
    m = set(mechs)
    if m & {"acorn", "weed"}:
        return rng.choice([10, 11])
    return rng.choice([9, 9, 10, 10, 11, 8])


def wall_piece(kind, rng, n, scale=1.0):
    """One wall piece. Past what density alone can add (scale above 1.15),
    pieces take more hits; below 0.6 they take fewer."""
    if kind == "log":
        if scale > 1.4:
            return rng.choice("233")
        if scale > 1.15:
            return rng.choice("1233" if n > 6 else "122")
        if scale < 0.6:
            return "1"
        return rng.choice("123" if n > 6 else "12")
    if kind == "stone":
        if scale > 1.3:
            return "5"
        if scale < 0.6:
            return "4"
        return rng.choice("45" if n > 15 else "4")
    if kind == "seed_pod":
        if scale > 1.3:
            return "8"
        if scale < 0.6:
            return "7"
        return rng.choice("78" if n > 12 else "7")
    if kind == "flower":
        return "F"
    if kind == "weed":
        return "W"
    return "1"


def walls_layout(n, mechs, rows, scale, rng):
    """A walled board: open top band, then a field of obstacles with pockets."""
    g = empty(rows, SIZE)
    if rng.random() < 0.35:
        rng.choice([holes_corners, holes_notches, holes_ledges, holes_funnel, holes_steps])(g, rng)
        clean(g)
    top = rng.choice([3, 3, 4])
    walls = [k for k in mechs if k in WALL_KINDS and k not in ("planter", "weed")] or ["log"]
    pattern = rng.choice(["bands", "chambers", "pillars", "checker", "bands"])
    density = min(0.85, (0.45 + 0.15 * rng.random()) * scale)
    field = [(r, c) for r in range(top, rows) for c in range((SIZE + 1) // 2) if g[r][c] == "."]

    def wanted(r, c):
        if pattern == "bands":
            # Full rows of wall with a gem row between, a gap or two in each.
            return (r - top) % 2 == 0 and c not in gaps.get(r, ())
        if pattern == "chambers":
            # Walls around 2x2 gem rooms.
            return (r - top) % 3 == 0 or c % 3 == 0
        if pattern == "pillars":
            return c % 2 == 0 and (r - top) % 4 != 3
        return (r + c) % 2 == 0  # checker

    gaps = {r: {rng.randrange(0, (SIZE + 1) // 2)} for r in range(rows)}
    # A planter box or two first, so the walls build around them.
    if "planter" in mechs:
        add_planters(g, rng, 1 if n < 30 else rng.choice([1, 2]))
        field = [(r, c) for r, c in field if g[r][c] == "."]
    pods = 0
    for r, c in field:
        if wanted(r, c) and rng.random() < density / 0.6:
            kind = rng.choice(walls)
            # A flower takes a match in each of four colors, about four logs'
            # worth, so it goes in a quarter as often.
            if kind == "flower" and len(walls) > 1 and rng.random() < 0.75:
                kind = rng.choice([k for k in walls if k != "flower"])
            elif kind == "flower" and rng.random() < 0.75:
                continue
            # Seed pods stand apart, at most 6: a burst that reaches another
            # pod sets it off, and a wall made of pods goes up in one move.
            if kind == "seed_pod" and (pods >= 6 or any(
                    g[rr][cc] in "789" for rr in range(r - 1, r + 2) for cc in range(c - 1, SIZE - c + 1)
                    if 0 <= rr < rows and 0 <= cc < SIZE and (abs(cc - c) <= 1 or abs(cc - (SIZE - 1 - c)) <= 1))):
                kind = next((k for k in walls if k != "seed_pod"), "log")
            ch = wall_piece(kind, rng, n, scale)
            if ch in "789":
                pods += len({c, SIZE - 1 - c})
            for cc in {c, SIZE - 1 - c}:
                if g[r][cc] == ".":
                    g[r][cc] = ch
    # Weeds start low, a couple only, so they can't overrun the board.
    if "weed" in mechs:
        scatter(g, rng, lambda: "W", min(3, max(1, round(2 * scale))), list(range(rows - 3, rows)))
    # Keep enough gems to play with: if the walls took too much, open some up.
    gems = [(r, c) for r in range(rows) for c in range(SIZE) if g[r][c] == "."]
    floor = int(0.42 * sum(ch != "#" for row in g for ch in row))
    while len(gems) < floor:
        cand = [(r, c) for r in range(top, rows) for c in range(SIZE) if g[r][c] in "123456789F" and c <= SIZE // 2]
        if not cand:
            break
        r, c = rng.choice(cand)
        for cc in {c, SIZE - 1 - c}:
            g[r][cc] = "."
        gems = [(r, c) for r in range(rows) for c in range(SIZE) if g[r][c] == "."]
    # Pieces that sit on gems.
    if "moss" in mechs:
        # Moss only under gems, never over a wall.
        h = [row[:] for row in g]
        add_jelly(h, rng, min(0.8, 0.5 * scale), min(0.9, (0.3 if n > 15 else 0.1) * max(1.0, scale) ** 2))
        for r in range(rows):
            for c in range(SIZE):
                if g[r][c] == "." and h[r][c] in "JK":
                    g[r][c] = h[r][c]
    if "vines" in mechs:
        scatter(g, rng, lambda: "V", max(2, round(5 * scale)), list(range(1, rows)))
    if "bird" in mechs:
        scatter(g, rng, lambda: "H", min(3, max(1, round(2 * scale))), list(range(1, top + 1)))
    if "storm" in mechs:
        scatter(g, rng, lambda: "S", min(2, max(1, round(1.5 * scale))), list(range(1, top)))
    drops = 0
    if "acorn" in mechs:
        scatter(g, rng, lambda: "A", 1, [0])
        drops = max(1, round(rng.choice([2, 3]) * min(1.0, scale)))
    return g, drops


def walls_design(n, scale):
    rng = random.Random(9_173 * n + 7)
    mechs = walls_mechanics(n)
    rows = walls_rows(n, mechs, rng)
    for _ in range(80):
        g, drops = walls_layout(n, mechs, rows, scale, rng)
        layout = ["".join(row) for row in g]
        goals = complete_goals(layout, [], drops)
        if not goals:
            continue
        spec = {"colors": 5 if walls_tier(n) == "super_hard" else 4, "layout": layout,
                "goals": goals, "mechanics": mechs, "tier": walls_tier(n)}
        if drops:
            spec["acorn_drops"] = drops
        if "storm" in mechs:
            spec["storm_moves"] = max(8, round(walls_target_moves(n) * 0.6))
        return spec
    raise RuntimeError(f"walls level {n}: no layout")


def write_walls(path, n, spec, moves):
    doc = {"id": n, "rows": len(spec["layout"]), "cols": SIZE, "colors": spec["colors"], "moves": moves,
           "tier": spec["tier"]}
    for k in ("storm_moves", "acorn_drops"):
        if spec.get(k):
            doc[k] = spec[k]
    head = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in doc.items())
    lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
    text = "{\n" + head + ',\n  "layout": [\n' + lay + '\n  ],\n  "goals": ' + json.dumps(spec["goals"]) + "\n}\n"
    json.loads(text)
    path.write_text(text)


def check(folder):
    out = subprocess.run(
        ["cargo", "run", "--release", "-q", "-p", "match3-core", "--example", "level_check", "--", str(folder)],
        cwd=ENGINE, check=True, capture_output=True, text=True).stdout
    return {json.loads(l)["file"]: json.loads(l)["ok"] for l in out.splitlines() if l.strip()}


# First tuning pass (Ben, Dec 13): 20-30 moves a level, 50-70% of attempts
# won overall. No playtester yet, so a person is modeled as the random bot
# made SKILL times as efficient: a person with L moves does about as well as
# the bot with SKILL * L. SKILL is a guess, to be replaced by one fitted to
# playtests and telemetry; everything below follows from it.
SKILL = 1.6


def walls_target_rate(n):
    """Planned share of attempts won: easier early, a dip on every super-hard
    level, about 0.6 overall."""
    if walls_tier(n) == "super_hard":
        return 0.45
    return round(0.75 - 0.12 * (n - 1) / (FIFTY - 1), 3)


def walls_target_moves(n):
    """Planned move limit: 22 at the start rising to 28, two more on super-hard."""
    return round(22 + 6 * (n - 1) / (FIFTY - 1)) + (2 if walls_tier(n) == "super_hard" else 0)


def person_rate(need, limit):
    """Predicted share of attempts a person wins with `limit` moves."""
    return sum(x <= SKILL * limit for x in need) / len(need)


def person_limit(need, rate):
    """Fewest moves at which a person is predicted to win `rate` of attempts."""
    k = max(1, math.ceil(rate * len(need)))
    return math.ceil(need[k - 1] / SKILL)


def write_measured(path, n, spec):
    """The level as the bot plays it: storms wait SKILL times as long, since
    the bot stands in for a person who needs fewer moves."""
    s = dict(spec)
    if s.get("storm_moves"):
        s["storm_moves"] = round(s["storm_moves"] * SKILL)
    write_walls(path, n, s, 99)


def walls():
    """The 50 walled levels, written next to this file, tuned as above."""
    out = HERE.parent
    scale = {n: 1.0 for n in range(1, FIFTY + 1)}
    specs = {n: walls_design(n, 1.0) for n in scale}
    need = {}
    best = {}  # n -> (moves off plan, spec, scale): redesigns are noisy, keep the closest
    todo = set(specs)
    for round_ in range(14):
        tmp = pathlib.Path(tempfile.mkdtemp())
        for n in todo:
            write_measured(tmp / f"level_{n:03d}.json", n, specs[n])
        ok = check(tmp)
        bad = {n for n in todo if not ok[f"level_{n:03d}.json"]}
        for n in bad:
            (tmp / f"level_{n:03d}.json").unlink()
        got = measure(tmp) if len(bad) < len(todo) else {}
        shutil.rmtree(tmp)
        again = set()
        for n in sorted(todo):
            if n in bad:
                scale[n] *= 0.85
            else:
                need[n] = got[f"level_{n:03d}.json"]
                want = walls_target_moves(n)
                have = person_limit(need[n], walls_target_rate(n))
                if n not in best or abs(have - want) < best[n][0]:
                    best[n] = (abs(have - want), specs[n], scale[n])
                # Within 2 moves of plan, or the size knob is at its end: keep.
                if abs(have - want) <= 2 or not 0.2 < scale[n] < 3.0:
                    continue
                # More obstacles take more moves, roughly in proportion.
                scale[n] = min(3.0, max(0.2, scale[n] * (want / have) ** 0.8))
            specs[n] = walls_design(n, scale[n])
            again.add(n)
        print(f"walls round {round_ + 1}: measured {len(todo)}, {len(bad)} couldn't start, resizing {len(again)}",
              file=sys.stderr)
        if not again:
            break
        todo = again
    for n, (_, spec, s) in best.items():
        specs[n], scale[n] = spec, s
    # Measure the final designs once more, so every limit comes from the level
    # as written (the last round may have resized some).
    tmp = pathlib.Path(tempfile.mkdtemp())
    for n in specs:
        write_measured(tmp / f"level_{n:03d}.json", n, specs[n])
    got = measure(tmp)
    shutil.rmtree(tmp)
    need = {n: got[f"level_{n:03d}.json"] for n in specs}
    for old in out.glob("level_*.json"):
        old.unlink()
    rows = []
    for n in range(1, FIFTY + 1):
        moves = min(30, max(20, person_limit(need[n], walls_target_rate(n))))
        if specs[n].get("storm_moves"):
            specs[n]["storm_moves"] = max(8, round(moves * 0.6))
        write_walls(out / f"level_{n:03d}.json", n, specs[n], moves)
        cells = sum(ch != "#" for r in specs[n]["layout"] for ch in r)
        blocked = sum(ch in "123456789FPW" for r in specs[n]["layout"] for ch in r)
        rows.append({"level": n, "rows": len(specs[n]["layout"]), "tier": specs[n]["tier"], "moves": moves,
                     "planned_win": walls_target_rate(n),
                     "predicted_win": round(person_rate(need[n], moves), 2),
                     "predicted_median_moves": math.ceil(need[n][len(need[n]) // 2] / SKILL)
                     if need[n][len(need[n]) // 2] < 9999 else None,
                     "bot_win_at_limit": round(sum(x <= moves for x in need[n]) / len(need[n]), 2),
                     "scale": round(scale[n], 2), "blocked_share": round(blocked / cells, 2),
                     "mechanics": "+".join(specs[n]["mechanics"]),
                     "goals": "+".join(g["type"] for g in specs[n]["goals"])})
    with open(out / "difficulty.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {FIFTY} walled levels and difficulty.csv to {out}", file=sys.stderr)

if __name__ == "__main__":
    if "--curve" in sys.argv:
        main()
    elif "--showcase" in sys.argv:
        showcase()
    elif "--mix" in sys.argv:
        fifty()
    else:
        walls()
