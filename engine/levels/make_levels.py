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

def empty():
    return [["." for _ in range(SIZE)] for _ in range(SIZE)]


def mirror4(g, r, c, ch):
    for rr, cc in {(r, c), (r, SIZE - 1 - c), (SIZE - 1 - r, c), (SIZE - 1 - r, SIZE - 1 - c)}:
        g[rr][cc] = ch


def holes_corners(g, rng):
    k = rng.choice([1, 2, 2, 3])
    for r in range(k):
        for c in range(k - r):
            mirror4(g, r, c, "#")


def holes_pond(g, rng):
    s = rng.choice([1, 3, 3])
    lo = (SIZE - s) // 2
    for r in range(lo, lo + s):
        for c in range(lo, lo + s):
            g[r][c] = "#"


def holes_divider(g, rng):
    col = SIZE // 2
    rows = range(SIZE) if rng.random() < 0.5 else range(2, SIZE - 2)
    for r in rows:
        g[r][col] = "#"


def holes_notches(g, rng):
    depth = rng.choice([1, 2])
    for r in (SIZE // 2 - 1, SIZE // 2, SIZE // 2 + 1):
        for c in range(depth):
            g[r][c] = g[r][SIZE - 1 - c] = "#"


def holes_cross(g, rng):
    m = SIZE // 2
    arm = rng.choice([1, 2])
    for d in range(-arm, arm + 1):
        g[m + d][m] = g[m][m + d] = "#"


def holes_pillars(g, rng):
    for r, c in [(2, 2), (2, 6), (6, 2), (6, 6)]:
        g[r][c] = "#"
        if rng.random() < 0.5:
            mirror4(g, r - 1 if r < 4 else r, c, "#")


def holes_hourglass(g, rng):
    for r in (3, 4, 5):
        w = 2 if r == 4 else 1
        for c in range(w):
            g[r][c] = g[r][SIZE - 1 - c] = "#"


def holes_scatter(g, rng):
    for _ in range(rng.choice([2, 3, 4])):
        r, c = rng.randrange(0, 4), rng.randrange(0, 4)
        mirror4(g, r, c, "#")


EARLY = [holes_corners, holes_pond, holes_notches]
MIDDLE = EARLY + [holes_divider, holes_cross, holes_pillars, holes_hourglass]
LATE = MIDDLE + [holes_scatter, holes_scatter]


def matchable(g, r, c):
    """Can a gem at (r, c) ever be part of a run of 3?"""
    def ok(rr, cc):
        return 0 <= rr < SIZE and 0 <= cc < SIZE and g[rr][cc] != "#"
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
        for r in range(SIZE):
            for c in range(SIZE):
                if g[r][c] != "#" and not matchable(g, r, c):
                    g[r][c] = "#"
                    changed = True


def neighbors(g, r, c):
    return sum(0 <= r + dr < SIZE and 0 <= c + dc < SIZE and g[r + dr][c + dc] != "#"
               for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def choppy(g):
    """Too many holes, or too many pockets (cells with one open neighbor)."""
    cells = playable(g)
    pockets = sum(neighbors(g, r, c) <= 1 for r, c in cells)
    return len(cells) < 54 or pockets > 4


def playable(g):
    return [(r, c) for r in range(SIZE) for c in range(SIZE) if g[r][c] != "#"]


# ------------------------------------------------------------ jelly

def add_jelly(g, rng, share, double_share):
    # Jelly only goes where gems can reach it easily.
    cells = [(r, c) for r, c in playable(g) if neighbors(g, r, c) >= 2]
    want = max(6, int(len(cells) * share))
    style = rng.choice(["blob", "ring", "rows", "center", "blob"])
    m = SIZE // 2
    if style == "ring":
        d = rng.choice([2, 3])
        pick = [(r, c) for r, c in cells if max(abs(r - m), abs(c - m)) == d]
    elif style == "rows":
        rows = rng.sample(range(SIZE), 3)
        pick = [(r, c) for r, c in cells if r in rows]
    elif style == "center":
        pick = sorted(cells, key=lambda p: abs(p[0] - m) + abs(p[1] - m))[:want]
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
        if (r, SIZE - 1 - c) in cells:
            sym.add((r, SIZE - 1 - c))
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

def complete_goals(layout, goals):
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
        n = cells.count(ch)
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
    for cc in {c, SIZE - 1 - c}:
        if g[r][cc] not in ".":
            return False
    for cc in {c, SIZE - 1 - c}:
        g[r][cc] = ch
    return True


def scatter(g, rng, ch_of, count, rows):
    placed = 0
    for _ in range(200):
        if placed >= count:
            break
        r = rng.choice(rows)
        c = rng.randrange(0, (SIZE + 1) // 2)
        if mirror_put(g, r, c, ch_of()):
            placed += 1 if c == SIZE // 2 else 2


def add_planters(g, rng, boxes):
    for _ in range(boxes):
        h, w = rng.choice([(2, 2), (2, 3)])
        for _ in range(40):
            r = rng.randrange(3, SIZE - h)
            c = (SIZE - w) // 2 if boxes == 1 or rng.random() < 0.3 else rng.randrange(0, (SIZE - 1) // 2 - w + 1)
            spots = [(r + i, c + j) for i in range(h) for j in range(w)]
            mirrored = spots + [(rr, SIZE - 1 - cc) for rr, cc in spots]
            if all(g[rr][cc] == "." for rr, cc in mirrored) and all(
                    (rr + dr, cc + dc) in mirrored or not (0 <= rr + dr < SIZE and 0 <= cc + dc < SIZE)
                    or g[rr + dr][cc + dc] == "."
                    for rr, cc in mirrored for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                for rr, cc in set(mirrored):
                    g[rr][cc] = "P"
                break


def design50(n, scale):
    """One level of the 50. `scale` (around 1.0) sizes how much is on the
    board; the tuner shrinks it when a level comes out too hard to win."""
    rng = random.Random(7_919 * n + 3)
    used = {m: 0 for m in MECHANICS}
    for k in range(1, n):          # replay earlier picks so the rotation is stable
        pick_mechanics(random.Random(7_919 * k + 3), k, used)
    mechs = pick_mechanics(rng, n, used)
    for _ in range(40):
        g = empty()
        if rng.random() < 0.7:
            rng.choice(LATE)(g, rng)
            clean(g)
            if choppy(g):
                continue
        s = lambda lo, hi: max(1, round(rng.randint(lo, hi) * scale))
        mid = list(range(2, SIZE - 1))
        low = list(range(4, SIZE))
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
            scatter(g, rng, lambda: "V", s(4, 10), list(range(1, SIZE)))
        if "bird" in mechs:
            scatter(g, rng, lambda: "H", min(3, s(1, 3)), list(range(1, SIZE - 1)))
        if "storm" in mechs:
            scatter(g, rng, lambda: "S", min(2, s(1, 2)), list(range(2, SIZE - 1)))
        if "acorn" in mechs:
            scatter(g, rng, lambda: "A", min(4, s(2, 4)), [0, 1])
        cells = sum(ch in "123456789FPW" for row in g for ch in row)
        if cells > 26 * max(scale, 0.6):
            continue
        layout = ["".join(row) for row in g]
        goals = []
        if rng.random() < 0.3 and not {"acorn", "bird"} & set(mechs):
            goals.append({"type": "collect_color", "color": rng.randrange(4), "count": 5 * rng.randint(4, 7)})
        if scale > 1.7 and not goals:
            # Still too quick at the fullest board: add a color to collect.
            goals.append({"type": "collect_color", "color": rng.randrange(4), "count": 5 * round(4 * scale)})
        spec = {"colors": 4, "layout": layout, "goals": complete_goals(layout, goals), "mechanics": mechs}
        if "storm" in mechs:
            spec["storm_moves"] = rng.randint(14, 22)
        return spec
    raise RuntimeError(f"level {n}: no layout fit")


def write50(path, n, spec, moves):
    doc = {"id": n, "rows": SIZE, "cols": SIZE, "colors": spec["colors"], "moves": moves, "tier": tier50(n)}
    if "storm_moves" in spec:
        doc["storm_moves"] = spec["storm_moves"]
    head = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in doc.items())
    lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
    text = "{\n" + head + ',\n  "layout": [\n' + lay + '\n  ],\n  "goals": ' + json.dumps(spec["goals"]) + "\n}\n"
    json.loads(text)
    path.write_text(text)


def fifty():
    out = HERE.parent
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
                if cc:
                    cc["count"] = 5 * round(cc["count"] * 1.5 / 5)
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
        rows.append({"level": n, "tier": tier50(n), "target_bot_win": target_win50(n), "moves": moves[n],
                     "storm_moves": specs[n].get("storm_moves", ""),
                     "mechanics": "+".join(specs[n]["mechanics"]),
                     "goals": "+".join(g["type"] for g in specs[n]["goals"])})
    with open(out / "difficulty.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {FIFTY} levels and difficulty.csv to {out}", file=sys.stderr)


if __name__ == "__main__":
    if "--curve" in sys.argv:
        main()
    elif "--showcase" in sys.argv:
        showcase()
    else:
        fifty()
