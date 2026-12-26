"""Chapter 23: the automated design loop. Generate levels 51 to 70, test
them, predict them, and grade them on the players the fit never saw.

    python code/ch23/design_loop.py                   # the reference run, about 40 minutes
    python code/ch23/design_loop.py --levels 51-55 --installs 20000 --out design_loop_try.json

Gem Garden ships 50 levels; past level 50 the simulator replays earlier
ones. This script writes 20 new levels two ways and puts each set after
level 50.

The button method is the web game's "Generate level" (engine
generate_hard): hard random settings, and a move limit at which the
engine's best-move bot wins about 60%.

The design loop aims each level at a target, in four stages, the funnel
the Applied AI team at Zynga used for its levels:

1. Search: an evolutionary search over the generator's settings, 40
   settings a generation for 6 generations. Each candidate is scored by
   Chapter 18's evaluation function, a prediction of the moves the level
   needs from its layout alone, against the moves a level with this
   target should need.
2. Rules: candidates must be mirrored, keep at least half their cells
   playable, ask for at most three goals, and differ from every shipped
   level in at least a quarter of their cells.
3. Bots: the best six that pass the rules are played by the engine's
   best-move bot with no move limit. A level the bot doesn't finish in 15
   of 16 games is dropped.
4. Simulator: each survivor is played at every skill on the bot's skill
   grid, and Chapter 19's calibrated players predict its win rate at each
   move limit from 20 to 30 (Chapter 20's method). The quality check from
   Chapter 20 keeps a level only if some limit brings the prediction within
   3 points of the target; the closest one ships. If none passes, the
   search runs again with new seeds, up to three rounds.

The targets continue levels 1 to 50: the calibrated players' win rate on
each shipped level, fit with a line in the level number and a step for
super-hard levels, extended to 51 to 70, with every fifth level super
hard.

Both sets are then measured exactly (100 games a skill at their limits)
and played by Chapter 19's hidden "real" players, 100,000 installs over
70 days, on the same seeds. Players play levels 1 to 50 exactly the same
way in every run, so the players who reach level 51 are the same in both,
and every difference after that comes from the new levels.

Results go to out/ch23/design_loop.json (or --out), and the levels to
out/ch23/levels_loop/ and out/ch23/levels_button/ (with --out's suffix,
such as levels_loop_try/, for other runs).
"""
import argparse
import copy
import json
import math
import multiprocessing as mp
import pathlib
import pickle
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in ("sim", "code/ch18", "code/ch19", "code/ch20"):
    sys.path.insert(0, str(ROOT / p))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, goal_amount, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
from gemsim import populations as C  # noqa: E402  (Chapter 19's hidden players)
import evaluation as E  # noqa: E402
import tuning as T  # noqa: E402

OUT = ROOT / "out" / "ch23"
SEED = 23
DAYS, INSTALL_DAYS = T.DAYS, T.INSTALL_DAYS
SUPER_NEW = {55, 60, 65, 70}             # every fifth new level is super hard
LIMITS = list(range(20, 31))             # the shipped levels' range of move limits
TOL = 0.03                               # the quality check: within 3 points of the target
POP, GENS, ELITE = 40, 6, 4              # the evolutionary search
SHORTLIST = 6                            # best candidates passing the rules go to the bots
BOT_GAMES = 16                           # best-move bot games with no limit (the button's check)
CURVE_GAMES = 40                         # games a skill for the simulator's prediction
FINAL_GAMES = 100                        # games a skill for the shipped levels' tables
ROUNDS = 3                               # searches before a level is given up
NOVEL = 0.25                             # share of cells a level must differ from every shipped one

# The generator's settings the search can change, with their ranges.
GENES = [("rows", 8, 11, int), ("holes", 0.0, 1.0, float), ("top", 2, 4, int),
         ("walls", 0.2, 0.9, float), ("stone", 0.0, 0.5, float), ("pods", 0.0, 0.3, float),
         ("hits", 1, 3, int), ("moss", 0.0, 0.5, float), ("thick_moss", 0.0, 1.0, float),
         ("vines", 0.0, 0.3, float), ("acorns", 0, 2, int), ("acorn_drops", 0, 3, int),
         ("birds", 0, 3, int), ("colors", 4, 5, int)]


# ------------------------------------------------------------ setup

def surrogate():
    """Chapter 18's evaluation function: ridge regression of log moves needed
    on its five steps of features, refit on all of Chapter 18's levels."""
    for name in ("evaluation_levels.csv", "evaluation_try_levels.csv"):
        path = ROOT / "out" / "ch18" / name
        if path.exists():
            break
    d = pd.read_csv(path)
    cols = [c for _, add in E.STEPS for c in add]
    X, y = d[cols].values.astype(float), np.log(d.mean_moves.values)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.linalg.solve(Z.T @ Z + np.eye(len(cols)), Z.T @ (y - y.mean()))
    return {"cols": cols, "mu": mu, "sd": sd, "w": w, "ybar": float(y.mean()), "source": path.name,
            "levels": int(len(d))}


def predict_log_moves(S, L):
    f = E.features(L)
    x = np.array([f[c] for c in S["cols"]], dtype=float)
    return float(S["ybar"] + ((x - S["mu"]) / S["sd"]) @ S["w"])


def shipped_levels():
    out = {}
    for i in range(1, 51):
        L = json.loads((ROOT / "engine" / "levels" / f"level_{i:03d}.json").read_text())
        L["layout"] = [r.replace("S", ".") for r in L["layout"]]   # storms aside, as in Chapter 18
        out[i] = L
    return out


def targets(level_win, tiers, new_levels):
    """Fit the calibrated win rate on levels 1 to 50 with a line in the level
    number and a step for super-hard levels; extend it to the new levels."""
    lv = np.arange(1, 51)
    sup = np.array([tiers[l] == "super_hard" for l in lv], dtype=float)
    X = np.column_stack([np.ones(50), lv, sup])
    y = np.array([level_win[l] for l in lv])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    out = {l: float(coef[0] + coef[1] * l + coef[2] * (l in SUPER_NEW)) for l in new_levels}
    resid = y - X @ coef
    return out, {"intercept": float(coef[0]), "per_level": float(coef[1]), "super_hard": float(coef[2]),
                 "resid_sd": float(resid.std())}


def attempt_skills(r, levels):
    """Each attempt's skill on each level, as the simulator sets it (Chapter
    20's predict_rates)."""
    a = r["a"].sort_values(["k", "start"])
    a["total"] = a.groupby("k").cumcount() + 1
    p = r["players"]
    skill = np.array([p[k].skill for k in a.k.values])
    learn = np.array([p[k].learning for k in a.k.values])
    a["skill"] = np.clip(np.minimum(1.0, skill + learn * np.log1p(a.total.values)), 0, 1)
    return {l: a.skill[a["level"] == l].values for l in levels}


# ------------------------------------------------------------ the search

def decode(g):
    p = {}
    for (name, lo, hi, kind), x in zip(GENES, g):
        v = lo + float(np.clip(x, 0, 1)) * (hi - lo)
        p[name] = int(round(v)) if kind is int else v
    p["moves"] = 30
    return p


def mirrored(L):
    return all(r == r[::-1] for r in (row.replace("A", ".").replace("H", ".") for row in L["layout"]))


def rules(L, shipped):
    """The basic rules, before anything plays the level. Returns the first
    rule it breaks, or None."""
    lay = L["layout"]
    cells = L["rows"] * L["cols"]
    if not mirrored(L):
        return "not mirrored"
    if sum(ch in ".JKVAH" for r in lay for ch in r) < 0.5 * cells:
        return "under half playable"
    if len(L["goals"]) > 3:
        return "more than three goals"
    for S in shipped.values():
        if S["rows"] == L["rows"]:
            same = sum(a == b for ra, rb in zip(lay, S["layout"]) for a, b in zip(ra, rb))
            if 1 - same / cells < NOVEL:
                return "too close to a shipped level"
    return None


def curve(L, skills, games, seed):
    """Wins and moves used at each skill with the limit at 30: a level's win
    rate at any limit up to 30 is the share of games won within it (the bot
    doesn't look at the moves left)."""
    U = dict(L, moves=max(LIMITS))
    s = json.dumps(U)
    out = []
    for i, sk in enumerate(skills):
        used = []
        for g in range(games):
            r = json.loads(match3.bot_play_json(s, seed + 1000 * i + g, float(sk), seed + 7_000_000 + 1000 * i + g,
                                                0.0, 0.0))
            used.append(r["moves_used"] if r["status"] == "won" else 10**6)
        out.append(np.array(used))
    return out


def predict_at_limits(cv, skills, att):
    """The calibrated players' predicted win rate at each limit: each
    attempt's skill, through the bot's win rate at that skill."""
    out = {}
    for lim in LIMITS:
        w = np.array([(u <= lim).mean() for u in cv])
        out[lim] = float(np.interp(att, skills, w).mean())
    return out


def search_level(job):
    """The four stages for one level. Returns the shipped level, its
    prediction, and the funnel's counts."""
    level, target, logm_star, att, skills, S, shipped = job
    rng = np.random.default_rng([SEED, level])
    funnel = {"generated": 0, "broke_rules": 0, "rules": {}, "to_bots": 0, "bots_failed": 0,
              "to_simulator": 0, "failed_quality": 0, "rounds": 0}
    tested = []
    best = None
    for rnd in range(ROUNDS):
        funnel["rounds"] = rnd + 1
        pop = [(rng.random(len(GENES)), int(rng.integers(1, 2**31))) for _ in range(POP)]
        scored = {}
        for gen in range(GENS):
            fit = []
            for g, seed in pop:
                L = match3.generate_level(seed, **decode(g))
                funnel["generated"] += 1
                broke = rules(L, shipped)
                if broke:
                    funnel["broke_rules"] += 1
                    funnel["rules"][broke] = funnel["rules"].get(broke, 0) + 1
                    fit.append(math.inf)
                    continue
                lm = predict_log_moves(S, L)
                f = abs(lm - logm_star)
                fit.append(f)
                key = json.dumps(L["layout"])
                if key not in scored or f < scored[key][0]:
                    scored[key] = (f, L, lm, decode(g), seed)
            order = np.argsort(fit)
            nxt = [pop[i] for i in order[:ELITE]]
            while len(nxt) < POP:
                a, b = (pop[min(rng.choice(POP, 3), key=lambda i: fit[i])] for _ in range(2))
                mask = rng.random(len(GENES)) < 0.5
                child = np.where(mask, a[0], b[0])
                child = child + (rng.random(len(GENES)) < 0.3) * rng.normal(0, 0.15, len(GENES))
                seed = a[1] if rng.random() < 0.5 else int(rng.integers(1, 2**31))
                nxt.append((np.clip(child, 0, 1), seed))
            pop = nxt
        short = sorted(scored.values(), key=lambda t: t[0])[:SHORTLIST]
        for f, L, lm, params, seed in short:
            funnel["to_bots"] += 1
            free = json.dumps(dict(L, moves=E.NO_LIMIT))
            done = sum(json.loads(match3.bot_play_json(free, 50_000 + k, 1.0, 60_000 + k, 0.0, 0.0))["status"] == "won"
                       for k in range(BOT_GAMES))
            if done < BOT_GAMES - 1:
                funnel["bots_failed"] += 1
                continue
            funnel["to_simulator"] += 1
            cv = curve(L, skills, CURVE_GAMES, 100_000 * level + 10 * funnel["to_simulator"])
            pred = predict_at_limits(cv, skills, att)
            lim = min(LIMITS, key=lambda m: abs(pred[m] - target))
            err = pred[lim] - target
            tested.append({"surrogate_log_moves": lm, "target_log_moves": logm_star,
                           "pred_at_25": pred[25], "limit": lim, "pred": pred[lim], "err": err})
            if abs(err) > TOL:
                funnel["failed_quality"] += 1
            cand = {"level": dict(L, id=level, moves=lim, tier="super_hard" if level in SUPER_NEW else "hard"),
                    "limit": lim, "predicted": pred[lim], "err": err, "settings": params, "seed": seed,
                    "passed": abs(err) <= TOL}
            if best is None or (cand["passed"], -abs(err)) > (best["passed"], -abs(best["err"])):
                best = cand
        if best is not None and best["passed"]:
            break
    return {"level": level, "target": target, "best": best, "funnel": funnel, "tested": tested}


# ------------------------------------------------------------ the levels in the simulator

def table(levels, skills, games):
    """Win rate, moves used on a win, and share of goals left on a loss, at
    each skill and each level's own limit (skill_rates.csv's columns)."""
    rows = []
    for l, L in levels.items():
        s = json.dumps(L)
        start = sum(goal_amount(g) for g in match3.Game(s, 1).view()["goals"])
        for sk in skills:
            res = [json.loads(match3.bot_play_json(s, 2000 + g, float(sk), 3000 + g, 0.0, 0.0)) for g in range(games)]
            won = [r for r in res if r["status"] == "won"]
            lost = [r for r in res if r["status"] != "won"]
            rows.append(dict(level=l, skill=float(sk), games=games, wins=len(won),
                             mean_moves_won=np.mean([r["moves_used"] for r in won]) if won else np.nan,
                             mean_left_lost=np.mean([sum(goal_amount(g) for g in r["goals"]) / max(1, start)
                                                     for r in lost]) if lost else np.nan))
    return rows


def table_job(args):
    l, L, skills, games = args
    return table({l: L}, skills, games)


def extend(lv, levels, rows):
    """The simulator's levels with the new ones after level 50."""
    x = copy.copy(lv)
    x.moves, x.tier, x.storm = dict(lv.moves), dict(lv.tier), dict(lv.storm)
    x.win, x.moves_won, x.left_lost, x.text = dict(lv.win), dict(lv.moves_won), dict(lv.left_lost), dict(lv.text)
    x.start_goals = {}
    t = pd.DataFrame(rows)
    for l, g in t.groupby("level"):
        g = g.set_index("skill").reindex(lv.skills)
        x.win[l] = (g.wins / g.games).values
        x.moves_won[l] = float(np.nanmean(g.mean_moves_won.values)) if g.mean_moves_won.notna().any() else levels[l]["moves"]
        x.left_lost[l] = float(np.nanmean(g.mean_left_lost.values)) if g.mean_left_lost.notna().any() else 0.2
        x.moves[l], x.tier[l], x.storm[l] = levels[l]["moves"], levels[l]["tier"], 0
        x.text[l] = json.dumps(levels[l])
    x.count = max(x.win)
    return x


def play(theta, n, seed, lv):
    """Simulate n players; returns attempts, sessions, purchases, truth, and
    players (Chapter 20's run, keeping the sessions)."""
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(seed), C.traits(theta))
    log = Log()
    for k, p in enumerate(players):
        simulate_player(k, p, lv, DAYS, 0.0, np.random.default_rng([seed, k]), log, 0.0)
    inst = np.array([p.install_ts for p in players])
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a["won"] = a.result == "win"
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    return {"a": a, "s": s, "pu": pu, "truth": pd.DataFrame(log.truth), "players": players, "inst": inst, "n": n}


def after_51(r):
    """What players did once they reached level 51: one row a player."""
    a, s, pu, inst = r["a"], r["s"], r["pu"], r["inst"]
    first = a[a["level"] >= 51].groupby("k").start.min()
    f = pd.DataFrame({"k": first.index, "t51": first.values})
    end = inst[f.k.values] + DAYS * 86400
    s2 = s.merge(f, on="k")
    s2 = s2[s2.start >= s2.t51]
    s2["day"] = (s2.start // 86400).astype(int)
    f["days_after"] = s2.groupby("k").day.nunique().reindex(f.k).fillna(0).values
    a2 = a.merge(f, on="k")
    a2 = a2[(a2.start >= a2.t51) & (a2["level"].between(51, 70))]
    f["attempts_51_70"] = a2.groupby("k").size().reindex(f.k).fillna(0).values
    f["win_51_70"] = a2.groupby("k").won.mean().reindex(f.k).values
    f["cleared_70"] = np.isin(f.k, a2.k[a2.won & (a2["level"] == 70)].unique())
    f["max_level"] = a.groupby("k")["level"].max().reindex(f.k).values
    last_week = s.k[s.start.values >= inst[s.k.values] + (DAYS - 7) * 86400].unique()
    f["last_week"] = np.isin(f.k, last_week)
    pu2 = pu.merge(f, on="k") if len(pu) else pd.DataFrame(columns=["k", "ts", "usd", "t51"])
    pu2 = pu2[pu2.ts >= pu2.t51]
    f["revenue_after"] = pu2.groupby("k").usd.sum().reindex(f.k).fillna(0).values
    t = r["truth"]
    q = t.quit_ts.values[f.k.values]
    reason = t.quit_reason.values[f.k.values]
    quit_after = (q >= f.t51.values) & (q < end)
    f["quit_frustration"] = quit_after & (reason == "frustration")
    f["quit_boredom"] = quit_after & (reason == "boredom")
    f["quit_drift"] = quit_after & (reason == "drift")
    return f


def summarize(f):
    return {"players": int(len(f)), "days_after": round(float(f.days_after.mean()), 3),
            "last_week": round(float(f.last_week.mean()), 4),
            "attempts_51_70": round(float(f.attempts_51_70.mean()), 2),
            "win_51_70": round(float(np.nansum(f.win_51_70 * f.attempts_51_70) / f.attempts_51_70.sum()), 4),
            "cleared_70": round(float(f.cleared_70.mean()), 4),
            "revenue_after": round(float(f.revenue_after.mean()), 4),
            "quit_frustration": round(float(f.quit_frustration.mean()), 4),
            "quit_boredom": round(float(f.quit_boredom.mean()), 4),
            "quit_drift": round(float(f.quit_drift.mean()), 4)}


def paired(base, new):
    out = {}
    for c in ("days_after", "last_week", "revenue_after", "cleared_70", "quit_frustration", "quit_boredom"):
        d = new[c].astype(float).values - base[c].astype(float).values
        out[c] = round(float(d.mean()), 4)
        out[c + "_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 4)
    return out


def level_rates(r, levels):
    lw = r["a"].groupby("level").won.agg(["mean", "size"])
    return {int(l): round(float(lw.loc[l, "mean"]), 4) for l in levels if l in lw.index}


# ------------------------------------------------------------ main

def main():
    global POP, GENS, CURVE_GAMES
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", default="51-70", help="new levels to make, for example 51-55")
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--final-games", type=int, default=FINAL_GAMES)
    ap.add_argument("--pop", type=int, default=POP, help="settings a generation in the search")
    ap.add_argument("--gens", type=int, default=GENS, help="generations in the search")
    ap.add_argument("--curve-games", type=int, default=CURVE_GAMES, help="games a skill for the prediction")
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count()))
    ap.add_argument("--out", default="design_loop.json")
    ap.add_argument("--calibrated", default=str(ROOT / "out" / "ch19" / "calibrate.json"),
                    help="Chapter 19's fit of the simulator to the hidden players")
    a = ap.parse_args()
    POP, GENS, CURVE_GAMES = a.pop, a.gens, a.curve_games
    lo, hi = (int(x) for x in a.levels.split("-"))
    new = list(range(lo, hi + 1))
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)

    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    cal = json.loads(pathlib.Path(a.calibrated).read_text())
    fit = np.array([p["fit"] for p in cal["params"]])
    real = C.REAL
    shipped = shipped_levels()
    S = surrogate()

    # The calibrated players on the shipped game: the targets, and who plays
    # levels past 50 and at what skill.
    base_cal = play(fit, a.installs, SEED + 1, lv)
    win50 = level_rates(base_cal, range(1, 51))
    target, tfit = targets(win50, lv.tier, new)
    att = attempt_skills(base_cal, new)
    del base_cal
    # Chapter 18's prediction against the calibrated win rate on the shipped
    # levels: what a level with a given target and a limit of 25 should need.
    pm = np.array([predict_log_moves(S, shipped[l]) for l in range(1, 51)])
    lim = np.array([shipped[l]["moves"] for l in range(1, 51)])
    wins = np.array([win50[l] for l in range(1, 51)])
    x = pm - np.log(lim)
    beta, alpha = np.polyfit(x, wins, 1)
    link = {"alpha": float(alpha), "beta": float(beta), "r": float(np.corrcoef(x, wins)[0, 1]),
            "spearman": float(stats.spearmanr(x, wins).statistic)}
    logm_star = {l: float(np.log(25) + (target[l] - alpha) / beta) for l in new}
    print(f"setup, {time.time() - t0:.0f} s", flush=True)

    # The design loop, one level per worker, then the button's levels and
    # both sets' tables. These take most of the time, so they are saved to a
    # checkpoint that a rerun with the same --out reuses.
    ckpt = OUT / a.out.replace(".json", "_stages.pkl")
    if ckpt.exists():
        found, button, button_report, loop_rows, button_rows = pickle.loads(ckpt.read_bytes())
        print(f"reusing {ckpt.name}", flush=True)
    else:
        jobs = [(l, target[l], logm_star[l], att[l], lv.skills, S, shipped) for l in new]
        with mp.Pool(a.workers) as p:
            found = sorted(p.map(search_level, jobs, chunksize=1), key=lambda r: r["level"])
        print(f"search, {time.time() - t0:.0f} s", flush=True)
        button, button_report = {}, {}
        for l in new:
            L, rep = match3.generate_hard(SEED * 1000 + l)
            button[l] = dict(L, id=l, tier="super_hard" if l in SUPER_NEW else "hard")
            button_report[l] = rep
        loop = {r["level"]: r["best"]["level"] for r in found}
        # Measure both sets exactly, as skill_rates.csv measures the shipped ones.
        jobs = [(l, L, lv.skills, a.final_games) for L_set in (loop, button) for l, L in L_set.items()]
        with mp.Pool(a.workers) as p:
            rows = p.map(table_job, jobs, chunksize=1)
        loop_rows = [r for rr in rows[:len(new)] for r in rr]
        button_rows = [r for rr in rows[len(new):] for r in rr]
        ckpt.write_bytes(pickle.dumps((found, button, button_report, loop_rows, button_rows)))
        print(f"tables, {time.time() - t0:.0f} s", flush=True)
    loop = {r["level"]: r["best"]["level"] for r in found}
    for name, levels in (("loop", loop), ("button", button)):
        # A try run (--out design_loop_try.json) writes its own folders, so it
        # never replaces the reference run's levels.
        d = OUT / (f"levels_{name}" + a.out.replace("design_loop", "").replace(".json", ""))
        d.mkdir(exist_ok=True)
        for f in d.glob("level_*.json"):
            f.unlink()
        for l, L in levels.items():
            (d / f"level_{l:03d}.json").write_text(json.dumps(L, indent=1))
    lv_loop, lv_button = extend(lv, loop, loop_rows), extend(lv, button, button_rows)

    # The hidden players: the shipped game, then each set of new levels.
    # Each run is reduced to what the chapter needs before the next starts,
    # since six runs of 100,000 players don't fit in memory together.
    rates, reach, after = {}, {}, {}

    def keep(name, r):
        rates[name] = level_rates(r, new)
        reach[name] = np.sort(r["a"].k[r["a"]["level"] >= 51].unique())
        after[name] = after_51(r)

    rb = fit.copy()
    rb[C.NAMES.index("boredom_median")] = real[C.NAMES.index("boredom_median")]
    for name, theta, seed, levels in (("shipped", real, SEED, lv), ("loop", real, SEED, lv_loop),
                                      ("button", real, SEED, lv_button), ("loop_cal", fit, SEED + 1, lv_loop),
                                      ("button_cal", fit, SEED + 1, lv_button),
                                      ("loop_cal_rb", rb, SEED + 1, lv_loop)):
        r = play(theta, a.installs, seed, levels)
        keep(name, r)
        del r
        print(f"{name}, {time.time() - t0:.0f} s", flush=True)

    def same(f, who):
        return f.set_index("k").reindex(who).reset_index()

    who = np.intersect1d(reach["loop"], reach["button"])
    fl, fb, fs = (same(after[k], who) for k in ("loop", "button", "shipped"))
    cw = np.intersect1d(reach["loop_cal"], reach["button_cal"])
    gl, gb = same(after["loop_cal"], cw), same(after["button_cal"], cw)

    real_loop = np.array([rates["loop"][l] for l in new])
    real_button = np.array([rates["button"][l] for l in new])
    tg = np.array([target[l] for l in new])
    predicted = np.array([r["best"]["predicted"] for r in found])
    funnel = {k: int(sum(r["funnel"][k] for r in found)) for k in
              ("generated", "broke_rules", "to_bots", "bots_failed", "to_simulator", "failed_quality")}
    rules_broken = {}
    for r in found:
        for k, v in r["funnel"]["rules"].items():
            rules_broken[k] = rules_broken.get(k, 0) + v
    tested = pd.DataFrame([t for r in found for t in r["tested"]])
    res = {
        "installs": a.installs, "seed": SEED, "levels": new, "days": DAYS,
        "surrogate": {"source": S["source"], "levels": S["levels"]},
        "target_fit": tfit, "targets": {l: round(target[l], 4) for l in new},
        "link": link,
        "funnel": funnel, "rules_broken": rules_broken,
        "rounds": {r["level"]: r["funnel"]["rounds"] for r in found},
        "passed": {r["level"]: bool(r["best"]["passed"]) for r in found},
        "surrogate_vs_simulator_spearman": float(stats.spearmanr(tested.surrogate_log_moves, -tested.pred_at_25).statistic)
        if len(tested) > 3 else None,
        "tested": int(len(tested)),
        "loop": {l: {"limit": r["best"]["limit"], "predicted": round(r["best"]["predicted"], 4),
                     "settings": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r["best"]["settings"].items()},
                     "seed": r["best"]["seed"], "rows": r["best"]["level"]["rows"],
                     "goals": [g["type"] for g in r["best"]["level"]["goals"]]} for l, r in zip(new, found)},
        "button": {l: {"limit": button[l]["moves"], "bot_win": button_report[l]["bot_win"],
                       "rows": button[l]["rows"], "goals": [g["type"] for g in button[l]["goals"]]} for l in new},
        "rates": rates,
        "mae": {"loop_real": round(float(np.abs(real_loop - tg).mean()), 4),
                "button_real": round(float(np.abs(real_button - tg).mean()), 4),
                "loop_predicted_vs_real": round(float(np.abs(predicted - real_loop).mean()), 4),
                "loop_bias": round(float((real_loop - tg).mean()), 4),
                "button_bias": round(float((real_button - tg).mean()), 4),
                "button_range": [round(float(real_button.min()), 4), round(float(real_button.max()), 4)],
                "loop_range": [round(float(real_loop.min()), 4), round(float(real_loop.max()), 4)],
                "within_5_loop": int((np.abs(real_loop - tg) <= 0.05).sum()),
                "within_5_button": int((np.abs(real_button - tg) <= 0.05).sum())},
        "reached_51": {"players": int(len(who)), "share": round(len(who) / a.installs, 4)},
        "after_51": {"shipped": summarize(fs), "loop": summarize(fl), "button": summarize(fb)},
        "loop_vs_button": paired(fb, fl),
        "button_moves": [button[l]["moves"] for l in new],
        "loop_moves": [loop[l]["moves"] for l in new],
    }
    # The calibrated simulator's prediction of the same comparison.
    res["predicted_after_51"] = {"players": int(len(cw)), "loop": summarize(gl), "button": summarize(gb),
                                 "loop_vs_button": paired(gb, gl)}
    res["seconds"] = round(time.time() - t0)
    (OUT / a.out).write_text(json.dumps(res, indent=1, default=float))
    pd.DataFrame(loop_rows + button_rows).assign(
        set=["loop"] * len(loop_rows) + ["button"] * len(button_rows)).to_csv(
        OUT / a.out.replace(".json", "_tables.csv"), index=False)
    print(json.dumps({k: res[k] for k in ("target_fit", "link", "funnel", "rules_broken", "mae",
                                          "reached_51", "after_51", "loop_vs_button", "predicted_after_51")},
                     indent=1, default=float))
    print(f"{res['seconds']} s")


if __name__ == "__main__":
    main()
