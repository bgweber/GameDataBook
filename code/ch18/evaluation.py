"""Chapter 18: rating a level's difficulty from its starting board, before
anyone plays it.

    python code/ch18/evaluation.py                     # the reference run
    python code/ch18/evaluation.py --variants 2 --islands 20 --plays 30 --out evaluation_try.json

A studio that generates hundreds of candidate levels can't playtest them
all. This script builds an evaluation function, a weighted sum of features
read from a level's layout and starting board, and grades it against
simulated play.

The pool of levels is Gem Garden's 50 levels plus variants of them (more or
fewer blockers, stronger or weaker ones, another color, other move limits)
and "island" variants: a block of blockers walled off by holes, so no gem
can ever sit next to it and only power-ups can break it. Storm clouds end a
level on their own clock, so this script sets them aside on every level.

Each level is played by the engine's bot at the median starting skill with
the move limit lifted, which gives the number of moves each play needs. A
level's win rate at its own limit is then the share of plays that finish
within the limit.

The features are added one step at a time:

1. goal work: the hits the goals need;
2. colors and playable cells;
3. valid swaps on the starting board;
4. power-up-only work: hits on stones, which only power-ups break, and on
   blockers with no gem cell next to them (the islands);
5. the bot's best one-move score on the starting board.

At each step the weights are learned by ridge regression of log(average
moves needed), with five folds grouped by base level, so a level is always
scored by weights fit without it or its variants. The evaluation is a
prediction of the moves a level needs, which doesn't depend on its move
limit; to rank levels by their win rate at the limit, the score is the
predicted moves over the limit.

Results go to out/ch18/evaluation.json (or --out) and out/ch18/evaluation_levels.csv.
"""
import argparse
import copy
import json
import math
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch18"
LEVEL_DIR = ROOT / "engine" / "levels"
SEED = 18
SKILL = 0.208                 # the median starting skill (difficulty.py)
NO_LIMIT = 400                # "unlimited" moves: no play here needs this many
BOARD_SEEDS = 5               # starting boards averaged for the board features
COMMON_LIMIT = 20             # a limit below the average, as in the Crazy Cake Swap example

STEPS = [
    ("Goal work", ["log_work"]),
    ("+ Colors and playable cells", ["colors", "playable"]),
    ("+ Valid swaps at the start", ["log_swaps"]),
    ("+ Power-up-only work", ["powerup_only"]),
    ("+ Best one-move score", ["best_move"]),
]


# ---------------------------------------------------------------- the levels

def load_base():
    out = []
    for i in range(1, 51):
        L = json.load(open(LEVEL_DIR / f"level_{i:03d}.json"))
        L["layout"] = [r.replace("S", ".") for r in L["layout"]]
        L.pop("storm_moves", None)
        L.pop("tier", None)
        out.append(L)
    return out


def valid(L):
    try:
        match3.RawGame(json.dumps(L), 1)
        return True
    except Exception:
        return False


LOGS, STONES = "123", "456"


def variant(L, rng):
    """One random variant: a few changes, each applied with some chance."""
    V = copy.deepcopy(L)
    lay = [list(r) for r in V["layout"]]
    cells = [(r, c) for r in range(V["rows"]) for c in range(V["cols"])]
    if rng.random() < 0.5:                                    # strengthen or weaken blockers
        d = int(rng.choice([-1, 1]))
        for r, c in cells:
            ch = lay[r][c]
            for fam in (LOGS, STONES):
                if ch in fam and rng.random() < 0.6:
                    lay[r][c] = fam[min(2, max(0, fam.index(ch) + d))]
    if rng.random() < 0.5:                                    # add a few blockers on plain cells
        empty = [(r, c) for r, c in cells if lay[r][c] == "." and r >= 2]
        for j in rng.permutation(len(empty))[: int(rng.integers(2, 7))]:
            r, c = empty[j]
            lay[r][c] = str(rng.choice(list("1124")))
    if rng.random() < 0.4:                                    # remove a few
        bl = [(r, c) for r, c in cells if lay[r][c] in LOGS + STONES]
        for j in rng.permutation(len(bl))[: int(rng.integers(1, 5))]:
            r, c = bl[j]
            lay[r][c] = "."
    if rng.random() < 0.4 and not V.get("spawn_weights"):     # one more or one fewer color
        V["colors"] = int(min(6, max(3, V["colors"] + rng.choice([-1, 1]))))
    V["moves"] = int(max(10, round(V["moves"] * rng.uniform(0.75, 1.3))))
    for g in V["goals"]:
        if g["type"] == "collect_color":
            g["color"] = min(g["color"], V["colors"] - 1)
            g["count"] = int(max(5, round(g["count"] * rng.uniform(0.75, 1.3))))
    V["layout"] = ["".join(r) for r in lay]
    return V


def island(L, rng):
    """A block of blockers walled off by holes: no gem can ever sit next to
    it, so only power-ups break it."""
    V = copy.deepcopy(L)
    if not any(g["type"] == "break_blockers" for g in V["goals"]):
        V["goals"].append({"type": "break_blockers"})
    R, C = V["rows"], V["cols"]
    h, w = 2, int(rng.integers(3, min(6, C - 2) + 1))
    r0 = int(rng.integers(3, R - h))                          # one row of board below it at least
    c0 = int(rng.integers(1, C - w))
    lay = [list(r) for r in V["layout"]]
    fill = str(rng.choice(list("1244")))
    for r in range(r0 - 1, r0 + h + 1):
        for c in range(c0 - 1, c0 + w + 1):
            if not (0 <= r < R and 0 <= c < C):
                continue
            inside = r0 <= r < r0 + h and c0 <= c < c0 + w
            lay[r][c] = fill if inside else "#"
    V["layout"] = ["".join(r) for r in lay]
    return V


# ------------------------------------------------------------- the features

def hits_needed(L):
    """The hits the goals ask for, counted from the layout and the goals."""
    lay = L["layout"]
    goals = {g["type"]: g for g in L["goals"]}
    blk = jelly = vines = 0
    planter = sum(r.count("P") for r in lay)
    for r in lay:
        for ch in r:
            if ch in "123":
                blk += int(ch)
            elif ch in "456":
                blk += int(ch) - 3
            elif ch in "789":
                blk += int(ch) - 6
            elif ch == "F":
                blk += 4
            elif ch == "W":
                blk += 1
            elif ch == "V":
                vines += 1
            elif ch == "J":
                jelly += 1
            elif ch == "K":
                jelly += 2
    work = 0
    if "break_blockers" in goals:
        work += blk + planter + vines
    if "clear_jelly" in goals:
        work += jelly
    if "collect_color" in goals:
        work += goals["collect_color"]["count"] / 3          # a match clears about three
    if "collect_acorns" in goals:
        work += 3 * goals["collect_acorns"]["count"]
    if "catch_hummingbirds" in goals:
        work += 3 * goals["catch_hummingbirds"]["count"]
    return work


def powerup_only(L):
    """Hits only power-ups can deliver: stones, and blockers with no plain
    playable cell beside them (a log needs a match next to it)."""
    lay, R, C = L["layout"], L["rows"], L["cols"]
    gem = lambda r, c: 0 <= r < R and 0 <= c < C and lay[r][c] in ".JKVAH"
    n = 0
    for r in range(R):
        for c in range(C):
            ch = lay[r][c]
            if ch in "456":
                n += int(ch) - 3
            elif ch in "123789FPW":
                if not any(gem(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    n += {"F": 4, "P": 1, "W": 1}[ch] if ch in "FPW" else (int(ch) - 1) % 3 + 1
    return n


SCORE = {"blocker_hit": 3.0, "jelly_hit": 2.0, "vines_broken": 2.0, "acorn_collected": 6.0,
         "bird_caught": 6.0, "seed_pod_burst": 2.0, "special_created": 2.5, "special_activated": 0.5}


def move_score(events):
    """The engine bot's score for a move's first cascade (bot.rs, bot_score)."""
    s = 0.0
    for e in events:
        t = e["type"]
        if t == "cascade_end":
            break
        s += SCORE.get(t, 0.0)
        if t == "cleared":
            s += 0.1 * len(e.get("tiles", []))
    return s


def board_features(L):
    swaps, best = [], []
    s = json.dumps(L)
    for seed in range(BOARD_SEEDS):
        g = match3.RawGame(s, 10_000 + seed)
        sw = json.loads(g.legal_swaps_json())
        swaps.append(len(sw))
        b = 0.0
        for m in sw:
            h = g.clone_game()
            b = max(b, move_score(json.loads(h.step_json(json.dumps(m)))))
        best.append(b)
    return float(np.mean(swaps)), float(np.mean(best))


def features(L):
    lay = L["layout"]
    playable = sum(ch in ".JKVAH" for r in lay for ch in r)
    swaps, best = board_features(L)
    return {
        "log_work": math.log1p(hits_needed(L)),
        "colors": L["colors"],
        "playable": playable,
        "log_swaps": math.log1p(swaps),
        "powerup_only": math.log1p(powerup_only(L)),
        "best_move": best,
    }


# -------------------------------------------------------------- the plays

def play(args):
    i, L, plays = args
    U = dict(L, moves=NO_LIMIT)
    s = json.dumps(U)
    used = []
    for p in range(plays):
        r = json.loads(match3.bot_play_json(s, 1_000_000 * SEED + 1000 * i + p, SKILL, 7_000_000 + 1000 * i + p))
        used.append(r["moves_used"] if r["status"] == "won" else np.inf)
    return i, used, features(L)


# ------------------------------------------------------------ the model

def ridge_cv(X, y, groups, alpha=1.0, folds=5):
    """Ridge regression on standardized features, five folds grouped by base
    level. Returns out-of-fold predictions and the weights on all levels."""
    pred = np.zeros(len(y))
    g = np.unique(groups)
    fold = {b: j % folds for j, b in enumerate(np.random.default_rng(SEED).permutation(g))}
    f = np.array([fold[b] for b in groups])
    for j in range(folds):
        tr, te = f != j, f == j
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        Z = (X[tr] - mu) / sd
        w = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y[tr] - y[tr].mean()))
        pred[te] = y[tr].mean() + ((X[te] - mu) / sd) @ w
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return pred, w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", type=int, default=4, help="random variants per base level")
    ap.add_argument("--islands", type=int, default=40, help="island variants")
    ap.add_argument("--plays", type=int, default=100, help="bot plays per level")
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count()))
    ap.add_argument("--out", default="evaluation.json")
    a = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(SEED)

    base = load_base()
    pool = [(b + 1, "base", L) for b, L in enumerate(base)]
    for b, L in enumerate(base):
        made = 0
        while made < a.variants:
            V = variant(L, rng)
            if valid(V):
                pool.append((b + 1, "variant", V))
                made += 1
    made = 0
    while made < a.islands:
        b = int(rng.integers(0, 50))
        V = island(base[b], rng)
        if valid(V):
            pool.append((b + 1, "island", V))
            made += 1

    jobs = [(i, L, a.plays) for i, (_, _, L) in enumerate(pool)]
    with mp.Pool(a.workers) as p:
        res = sorted(p.map(play, jobs, chunksize=4))

    rows = []
    for (i, used, f), (b, kind, L) in zip(res, pool):
        u = np.array(used, dtype=float)
        done = np.isfinite(u)
        rows.append(dict(level=i, base=b, kind=kind, limit=L["moves"], finished=done.mean(),
                         mean_moves=u[done].mean() if done.any() else np.nan,
                         sd_moves=u[done].std() if done.any() else np.nan,
                         win_at_limit=(u <= L["moves"]).mean(),
                         win_at_common=(u <= COMMON_LIMIT).mean(), **f))
    d = pd.DataFrame(rows)
    keep = d.finished >= 0.95
    dropped = int((~keep).sum())
    d = d[keep].reset_index(drop=True)
    y = np.log(d.mean_moves.values)

    steps, cols = [], []
    for name, add in STEPS:
        cols = cols + add
        pred, w = ridge_cv(d[cols].values.astype(float), y, d.base.values)
        d[f"eval_{len(steps) + 1}"] = pred
        isl = d.kind == "island"
        steps.append({
            "step": name, "features": list(cols),
            "weights": dict(zip(cols, [round(float(x), 4) for x in w])),
            "spearman_moves": float(stats.spearmanr(pred, d.mean_moves).statistic),
            "spearman_win": float(-stats.spearmanr(pred - np.log(d.limit), d.win_at_limit).statistic),
            "r2_log_moves": float(1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
            "island_ratio": float(np.exp((y[isl] - pred[isl]).mean())),     # actual over predicted moves
            "other_ratio": float(np.exp(np.abs(y[~isl] - pred[~isl]).mean())),
        })

    # Same average, different win rates: among levels that need 25 to 35
    # moves on average, with a limit of 20, below every one of them.
    near = d[(d.mean_moves >= 25) & (d.mean_moves <= 35)].reset_index(drop=True)
    spread = {"n": int(len(near)), "mean_moves_lo": float(near.mean_moves.min()),
              "mean_moves_hi": float(near.mean_moves.max()),
              "win_lo": float(near.win_at_common.min()), "win_hi": float(near.win_at_common.max()),
              "corr_sd_win": float(stats.spearmanr(near.sd_moves, near.win_at_common).statistic)
              if len(near) > 3 else None}
    lo = hi = None
    best = -1.0
    for i in range(len(near)):                      # the pair with the closest averages and the widest gap
        for j in range(i + 1, len(near)):
            if abs(near.mean_moves[i] - near.mean_moves[j]) <= 0.5:
                gap = abs(near.win_at_common[i] - near.win_at_common[j])
                if gap > best:
                    best = gap
                    pair = sorted([i, j], key=lambda x: near.win_at_common[x])
                    lo, hi = int(near.level[pair[0]]), int(near.level[pair[1]])
    pair_info = {str(lv): {"mean_moves": float(d.loc[d.level == lv, "mean_moves"].iloc[0]),
                           "sd_moves": float(d.loc[d.level == lv, "sd_moves"].iloc[0]),
                           "win_at_common": float(d.loc[d.level == lv, "win_at_common"].iloc[0]),
                           "base": int(d.loc[d.level == lv, "base"].iloc[0]),
                           "kind": str(d.loc[d.level == lv, "kind"].iloc[0])} for lv in (lo, hi) if lv is not None}
    cdf = {}
    for lv in (lo, hi):
        if lv is not None:
            u = np.array(res[int(lv)][1], dtype=float)
            u = np.sort(u[np.isfinite(u)])
            cdf[str(int(lv))] = [int(x) for x in u]
    (OUT / a.out.replace(".json", "_moves.json")).write_text(json.dumps(
        {str(int(r[0])): [None if not np.isfinite(x) else int(x) for x in r[1]] for r in res}))

    single = {c: float(stats.spearmanr(d[c], d.mean_moves).statistic)
              for c in ["log_work", "colors", "playable", "log_swaps", "powerup_only", "best_move"]}
    work_by_colors = {int(c): {"n": int(len(g)), "spearman": float(stats.spearmanr(g.log_work, g.mean_moves).statistic)}
                      for c, g in d.groupby("colors") if len(g) >= 20}
    work_by_colors_mean = {int(c): float(np.expm1(g.log_work).mean()) for c, g in d.groupby("colors")}
    b50 = d[d.kind == "base"]
    out = {
        "plays": a.plays, "levels": int(len(d)), "dropped_unfinished": dropped,
        "kinds": d.kind.value_counts().to_dict(), "skill": SKILL, "common_limit": COMMON_LIMIT,
        "mean_moves_range": [float(d.mean_moves.min()), float(d.mean_moves.max())],
        "steps": steps,
        "base_spearman_win": float(-stats.spearmanr(b50[f"eval_{len(STEPS)}"] - np.log(b50.limit), b50.win_at_limit).statistic),
        "mean_moves_vs_win_spearman": float(-stats.spearmanr(d.mean_moves, d.win_at_limit).statistic),
        "spread": spread, "spread_levels": {"lo": lo, "hi": hi}, "spread_pair": pair_info, "cdf": cdf,
        "single_feature_spearman": single, "work_by_colors": work_by_colors,
        "mean_hits_by_colors": work_by_colors_mean,
        "island_mean_moves": float(d[d.kind == "island"].mean_moves.mean()),
        "island_win": float(d[d.kind == "island"].win_at_limit.mean()),
        "seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(out, indent=2, default=float))
    d.to_csv(OUT / a.out.replace(".json", "_levels.csv"), index=False)
    print(json.dumps({k: v for k, v in out.items() if k not in ("cdf",)}, indent=1, default=float))


if __name__ == "__main__":
    main()
