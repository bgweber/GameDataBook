"""Chapter 21: playtesting Gem Garden with bots, and how a bot's verdict on
a level depends on the skills it has.

    python code/ch21/bots.py                       # the reference run, over an hour on two cores (mostly the search bot)
    python code/ch21/bots.py --games 4 --search-games 1 --out bots_try.json

The levels are the 50 shipped levels and Chapter 18's 40 island variants
(a block of obstacles walled off by holes, so only power-ups can break it),
rebuilt with Chapter 18's generator and seed. Every bot plays every level
on the same game seeds, with no move limit, so each game gives the moves
the bot needed; a game counts as a win at the level's limit if it won in
that many moves or fewer.

The bots, each one capability more than the last:

- random: plays any legal move (skill 0)
- greedy: looks one move ahead for the goals (skill 1)
- greedy + combos: also brings power-ups together and combines them
  (Chapter 12's planner, on every move)
- greedy + planner: also builds power-ups where they'll reach what's left,
  and sets one up a move ahead when none can be made now (the power-up
  planner, on every move)
- greedy + both
- search: Monte Carlo search, the "perfect player" ceiling; it tries
  every move with short rollouts on copies that guess the refills
- typical player, and typical player + planner: the simulator's player
  model (skill 0.2, near the players' median) without and with the planner

Results go to out/ch21/bots.json (or --out): each bot's win rate at the
limit and the moves it needed, on shipped levels and islands; how each
bot ranks the levels against the typical player's ranking; and one island
game with the planner, move by move, for the figures.
"""
import argparse
import json
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch18"))
import evaluation as E  # noqa: E402
import match3  # noqa: E402

OUT = ROOT / "out" / "ch21"
NO_LIMIT = 400
TYPICAL = 0.2            # the typical player's skill, as in Chapter 18
ROLLOUTS, DEPTH = 3, 3   # the search bot's rollouts per move and their length
SEARCH_CAP = 5           # the search bot's games stop at 5 times the limit

BOTS = [
    # name, label, skill, combo, setup
    ("random", "Random", 0.0, 0.0, 0.0),
    ("greedy", "Greedy", 1.0, 0.0, 0.0),
    ("combos", "Greedy + combos", 1.0, 1.0, 0.0),
    ("planner", "Greedy + planner", 1.0, 0.0, 1.0),
    ("both", "Greedy + combos + planner", 1.0, 1.0, 1.0),
    ("typical", "Typical player", TYPICAL, 0.0, 0.0),
    ("typical_planner", "Typical player + planner", TYPICAL, 0.0, 1.0),
]


def levels():
    """The 50 shipped levels and Chapter 18's 40 islands, as in its run."""
    rng = np.random.default_rng(E.SEED)
    base = E.load_base()
    for b, L in enumerate(base):       # the variants come first in Chapter 18's stream
        made = 0
        while made < 4:
            V = E.variant(L, rng)
            if E.valid(V):
                made += 1
    out = [("base", b + 1, L) for b, L in enumerate(base)]
    made = 0
    while made < 40:
        b = int(rng.integers(0, 50))
        V = E.island(base[b], rng)
        if E.valid(V):
            out.append(("island", b + 1, V))
            made += 1
    return out


def play(job):
    i, L, bot, games = job
    U = json.dumps(dict(L, moves=NO_LIMIT))
    rows = []
    for g in range(games):
        seed = 21_000_000 + 1000 * i + g
        if bot == "search":
            # The search bot is slow, so its games stop at SEARCH_CAP times
            # the limit; a game that long is far past a win at the limit.
            S = json.dumps(dict(L, moves=min(NO_LIMIT, SEARCH_CAP * L["moves"])))
            r = match3.bot_search(S, seed, seed, ROLLOUTS, DEPTH)
        else:
            _, _, skill, combo, setup = next(b for b in BOTS if b[0] == bot)
            r = match3.bot_play(U, seed, skill, seed, combo=combo, setup=setup)
        rows.append((r["status"] == "won", r["moves_used"], r["power_ups_made"], r.get("setup_moves", 0),
                     r.get("planned_power_ups", 0)))
    return i, bot, rows


def island_cells(L):
    """Obstacle cells walled in by holes and other obstacles, which no gem
    can sit next to: only a power-up can reach them."""
    lay = L["layout"]
    rows, cols = len(lay), len(lay[0])

    def walled(ch):
        return ch == "#" or ch.isdigit()

    out = set()
    for r in range(rows):
        for c in range(cols):
            if not lay[r][c].isdigit():
                continue
            nbrs = [(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if all(not (0 <= rr < rows and 0 <= cc < cols) or walled(lay[rr][cc]) for rr, cc in nbrs):
                out.add((r, c))
    return out


def sample_game(L, tries=300):
    """An island game with the planner in which one of its setup moves is
    followed by a swap that makes a power-up, and that power-up is fired
    alone the move after (not combined with another) and hits at least
    three of the island's obstacles. Of those in the first `tries` games,
    the one that hits the most, earliest in its game: the boards before and
    after each of those moves, for the figures."""
    U = json.dumps(dict(L, moves=NO_LIMIT))
    walled = island_cells(L)
    best = None
    for seed in range(tries):
        r = match3.bot_play(U, seed, 1.0, seed, setup=1.0)
        if r["setup_moves"] == 0:
            continue
        g = match3.Game(U, seed)
        views, events = [g.view()], []
        for m in r["moves"]:
            events.append(g.step(m))
            views.append(g.view())
        for k in range(len(r["moves"]) - 2):
            # a setup move, then a swap that makes a power-up, then that power-up fired
            made = [e for e in events[k + 1] if e.get("type") == "special_created" and e.get("cascade") == 1]
            if not made or k not in r["setup_at"]:
                continue
            cell = made[0]["cell"]
            fired = [e for e in events[k + 2] if e.get("type") == "special_activated" and e.get("cell") == cell]
            m = r["moves"][k + 2]
            cells = [c for c in (m.get("a"), m.get("b"), m.get("cell")) if c]
            alone = all(views[k + 2]["board"][c[0]][c[1]]["tile"] is None
                        or views[k + 2]["board"][c[0]][c[1]]["tile"]["special"] == "none"
                        for c in cells if list(c) != list(cell))
            hits = [e for e in events[k + 2] if e.get("type") == "blocker_hit"]
            on_island = [e for e in hits if tuple(e["cell"]) in walled]
            made_before = [e for e in events[k] if e.get("type") == "special_created" and e.get("cascade") == 1]
            if fired and alone and len(on_island) >= 3 and not made_before:
                key = (len(on_island), -k, -seed)
                if best is None or key > best[0]:
                    best = (key, {"seed": seed, "move": k, "moves": r["moves"][k:k + 3], "views": views[k:k + 4],
                                  "created": made[0], "hits": len(hits), "island_hits": len(on_island),
                                  "island_cells": len(walled), "layout": L["layout"], "limit": L["moves"]})
    return best and best[1]


def summarize(res, lv):
    out = {}
    for bot in [b[0] for b in BOTS] + ["search"]:
        if not any(b == bot for _, b in res):
            continue
        per = {}
        for kind in ("base", "island"):
            idx = [i for i, (k, _, _) in enumerate(lv) if k == kind and (i, bot) in res]
            if not idx:
                continue
            win, ratio, made, setups, planned = [], [], [], [], []
            for i in idx:
                lim = lv[i][2]["moves"]
                for w, used, pu, su, pl in res[(i, bot)]:
                    win.append(w and used <= lim)
                    ratio.append(used / lim if w else np.inf)
                    made.append(pu)
                    setups.append(su)
                    planned.append(pl)
            ratio = np.array(ratio)
            per[kind] = {"levels": len(idx), "games": len(win), "win_at_limit": round(float(np.mean(win)), 4),
                         "median_moves_over_limit": round(float(np.median(ratio)), 3),
                         "finished": round(float(np.isfinite(ratio).mean()), 4),
                         "power_ups_made": round(float(np.mean(made)), 2),
                         "setup_moves": round(float(np.mean(setups)), 2),
                         "planned_power_ups": round(float(np.mean(planned)), 2)}
        out[bot] = per
    return out


def level_table(res, lv, bot):
    """Win rate at the limit for each level."""
    w = np.full(len(lv), np.nan)
    for i, (_, _, L) in enumerate(lv):
        if (i, bot) in res:
            w[i] = np.mean([ok and used <= L["moves"] for ok, used, *_ in res[(i, bot)]])
    return w


def level_moves(res, lv, bot):
    """Median moves each level needed, as a share of its limit (a game the
    bot never finished counts as needing more than any that it did)."""
    m = np.full(len(lv), np.nan)
    for i, (_, _, L) in enumerate(lv):
        if (i, bot) in res:
            m[i] = np.median([used / L["moves"] if ok else 99.0 for ok, used, *_ in res[(i, bot)]])
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=20, help="games per level for each bot")
    ap.add_argument("--search-games", type=int, default=5, help="games per level for the search bot")
    ap.add_argument("--no-search", action="store_true", help="leave out the slow search bot")
    ap.add_argument("--sample-tries", type=int, default=300, help="games to search for the sample island game")
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count()))
    ap.add_argument("--out", default="bots.json")
    a = ap.parse_args()
    t0 = time.time()
    lv = levels()
    jobs = [(i, L, b[0], a.games) for b in BOTS for i, (_, _, L) in enumerate(lv)]
    if not a.no_search:
        jobs += [(i, L, "search", a.search_games) for i, (_, _, L) in enumerate(lv)]
    # Games already played are kept in a checkpoint beside the output, so an
    # interrupted run picks up where it stopped.
    ckpt = OUT / (a.out + ".partial")
    res = {}
    if ckpt.exists():
        for line in ckpt.read_text().splitlines():
            i, bot, rows = json.loads(line)
            res[(i, bot)] = [tuple(r) for r in rows]
    todo = [j for j in jobs if (j[0], j[2]) not in res]
    OUT.mkdir(parents=True, exist_ok=True)
    with mp.Pool(a.workers) as p, ckpt.open("a") as f:
        for i, bot, rows in p.imap_unordered(play, todo, chunksize=2):
            res[(i, bot)] = rows
            f.write(json.dumps([i, bot, rows]) + "\n")
            f.flush()
    print(f"played, {time.time() - t0:.0f} s", flush=True)

    summary = summarize(res, lv)
    played = [b[0] for b in BOTS] + (["search"] if "search" in summary else [])
    typical = level_table(res, lv, "typical")
    rank = {}
    for bot in [b for b in played if b != "typical"]:
        w = level_table(res, lv, bot)
        ok = ~np.isnan(w)
        rho = stats.spearmanr(w[ok], typical[ok]).statistic
        isl = np.array([k == "island" for k, _, _ in lv])
        rank[bot] = {"spearman_with_typical": round(float(rho), 3),
                     "island_share_of_hardest_20": round(float(isl[np.argsort(w)[:20]].mean()), 3)}
    # Win rates at the limit saturate for strong bots, so rank the levels by
    # the moves each bot needed too, within each kind of level.
    tm = level_moves(res, lv, "typical")
    kinds = np.array([k for k, _, _ in lv])
    for bot in [b for b in played if b != "typical"]:
        m = level_moves(res, lv, bot)
        for kind in ("base", "island"):
            ok = (kinds == kind) & ~np.isnan(m)
            rank[bot][f"spearman_moves_{kind}"] = round(float(stats.spearmanr(m[ok], tm[ok]).statistic), 3)
    rank["typical"] = {"island_share_of_hardest_20": round(float(
        np.array([k == "island" for k, _, _ in lv])[np.argsort(typical)[:20]].mean()), 3)}

    # The sample island for the figures: the island where the planner helps
    # the typical player most.
    gain = level_table(res, lv, "typical_planner") - typical
    isl_idx = [i for i, (k, _, _) in enumerate(lv) if k == "island"]
    pick = max(isl_idx, key=lambda i: (gain[i], -i))
    sample = sample_game(lv[pick][2], a.sample_tries)
    out = {"levels": {"base": 50, "island": 40}, "games": a.games, "search_games": a.search_games,
           "typical_skill": TYPICAL, "search": {"rollouts": ROLLOUTS, "depth": DEPTH},
           "bots": {b[0]: b[1] for b in BOTS} | ({"search": "Monte Carlo search"} if "search" in summary else {}),
           "summary": summary, "ranking": rank,
           "sample_island": {"index": pick - 50, "base_level": lv[pick][1], "level": lv[pick][2],
                             "typical_win": round(float(typical[pick]), 3),
                             "typical_planner_win": round(float(typical[pick] + gain[pick]), 3),
                             "game": sample},
           "per_level": {b: [None if np.isnan(x) else round(float(x), 3) for x in level_table(res, lv, b)]
                         for b in played},
           "kinds": [k for k, _, _ in lv], "seconds": round(time.time() - t0)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(out, indent=1, default=float))
    ckpt.unlink()
    print(json.dumps({k: out[k] for k in ("summary", "ranking")}, indent=1))
    print(f"sample island: base level {out['sample_island']['base_level']}, typical "
          f"{out['sample_island']['typical_win']} -> {out['sample_island']['typical_planner_win']}; "
          f"game found: {sample is not None}")
    print(f"{out['seconds']} s")


if __name__ == "__main__":
    main()
