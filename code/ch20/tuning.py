"""Chapter 20: tuning Gem Garden's difficulty, graded against the simulator's
truth.

    python code/ch20/tuning.py                     # the reference run, about 25 minutes
    python code/ch20/tuning.py --installs 20000 --out tuning_try.json

Gem Garden's players here are Chapter 19's "real" population, the one whose
traits stayed hidden from the fit. The calibrated simulator is the one
Chapter 19 fit to their telemetry (out/ch19/calibrate.json). Every change
to difficulty is a change to move limits, the designer's lever, at win
rates the engine's bot measured at those limits
(sim/data/skill_rates_moves.csv, from engine/core/examples/skill_rates.rs
with a move offset).

1. The sweet spot, observed: each player's win rate in their first week
   against whether they were still playing in their fifth week, from the
   live game's telemetry.
2. The sweet spot, from an experiment: installs split at random into five
   groups that play every level with 6 fewer, 3 fewer, the designed, 3
   more, or 6 more moves.
3. A worked example: tune levels 1 to 10 to an 80% win rate. The
   calibrated simulator predicts each level's win rate at each move limit
   and picks the limit; the bot then measures the tuned levels exactly, and
   the change is predicted by the calibrated simulator and measured on the
   real players.
   The prediction is made once more with boredom tolerance at its real
   value, the setting Chapter 19's fit left uncertain.
4. A dynamic difficulty rule: three more moves on any level a player has
   lost three times in a row.

Changing difficulty changes no random draws in the simulator, only their
outcomes, so each change is compared on the same players with the same
luck. Results go to out/ch20/tuning.json (or --out).
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "code" / "ch19"))
from gemsim.__main__ import HERE, check_stamp, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
import calibrate as C  # noqa: E402

OUT = ROOT / "out" / "ch20"
DAYS, INSTALL_DAYS, SEED = 70, 30, 20
OFFSETS = [-6, -3, 0, 3, 6]                 # the experiment's groups, moves on every level
TARGET, FIRST = 0.80, list(range(1, 11))   # the worked example: levels 1 to 10 at 80%
DDA = {"after": 3, "extra": 3}             # three more moves after three losses in a row
MIN_CELL = 100                             # fewest players for a skill-and-win-rate cell in the figure
GAMES = 100                                # games per level and skill when measuring the tuned levels


def tables(lv):
    """Win rates and moves used on a win, by base level, at each move offset."""
    path = HERE.parent / "data" / "skill_rates_moves.csv"
    check_stamp(path)
    t = pd.read_csv(path)
    out = {0: ({b: np.array(lv.win[b]) for b in lv.win}, dict(lv.moves_won))}
    for d, g in t.groupby("delta"):
        win, mw = {}, {}
        for b, h in g.groupby("level"):
            h = h.set_index("skill").reindex(lv.skills)
            win[b] = (h.wins / h.games).values
            mw[b] = float(np.nanmean(h.mean_moves_won.values))
        out[int(d)] = (win, mw)
    return out


def setting(tab, extra, dda=None):
    """A difficulty option for the simulator: `extra` maps base levels to a
    move offset with a measured table."""
    win = {b: tab[d][0][b] for b, d in extra.items()}
    mw = {b: tab[d][1][b] for b, d in extra.items()}
    out = {"extra": dict(extra), "win": win, "moves_won": mw}
    if dda is not None:
        out["dda"] = dda
    return out


def run(theta, n, seed, lv, difficulty=None, groups=None, keep=False):
    """Simulate n players; returns one row per player. With `groups`, a list
    of difficulty options, player k plays with groups[k % len(groups)]."""
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(seed), C.traits(theta))
    log = Log()
    for k, p in enumerate(players):
        d = groups[k % len(groups)] if groups else difficulty
        simulate_player(k, p, lv, DAYS, 0.0, np.random.default_rng([seed, k]), log, 0.0, difficulty=d)
    inst = np.array([p.install_ts for p in players])
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a["d"] = ((a.start.values - inst[a.k.values]) // 86400).astype(int)
    a["won"] = a.result == "win"
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s["d"] = ((s.start.values - inst[s.k.values]) // 86400).astype(int)
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    truth = pd.DataFrame(log.truth)
    w1 = a[a.d < 7]
    f = pd.DataFrame({"k": np.arange(n)})
    f["attempts_w1"] = w1.groupby("k").size().reindex(f.k).fillna(0).values
    f["win_w1"] = w1.groupby("k").won.mean().reindex(f.k).values
    f["active30"] = s[s.d < 30].groupby("k").d.nunique().reindex(f.k).fillna(0).values
    f["week5"] = np.isin(f.k, s.k[(s.d >= 28) & (s.d < 35)].unique())
    f["rev30"] = (pu.assign(d=(pu.ts.values - inst[pu.k.values]) // 86400).query("d < 30").groupby("k").usd.sum()
                  .reindex(f.k).fillna(0).values) if len(pu) else 0.0
    f["cleared30"] = a[a.won & (a.d < 30)].groupby("k")["level"].max().reindex(f.k).fillna(0).values
    f["skill"] = [p.skill for p in players]
    f["reason"] = truth.quit_reason.values
    f["quit30"] = ((truth.quit_ts - inst) < 30 * 86400).fillna(False).values
    lvl = a[a.d < 30].groupby("level").won.agg(["mean", "size"])
    out = {"f": f, "level_win": lvl}
    if keep:
        out.update(a=a, players=players)
    return out


def summary(f):
    q = f.reason.where(f.quit30)
    return {"players": int(len(f)), "week1_win_rate": round(float(np.nansum(f.win_w1 * f.attempts_w1) /
                                                                  f.attempts_w1.sum()), 4),
            "week5": round(float(f.week5.mean()), 4), "active_days_30": round(float(f.active30.mean()), 3),
            "revenue_30": round(float(f.rev30.mean()), 4), "levels_cleared_30": round(float(f.cleared30.mean()), 2),
            "quit_frustration": round(float((q == "frustration").mean()), 4),
            "quit_boredom": round(float((q == "boredom").mean()), 4),
            "quit_drift": round(float((q == "drift").mean()), 4)}


def observed(f):
    """Week-5 retention by first-week win rate, overall and within skill
    terciles (skill is truth; telemetry doesn't have it)."""
    g = f[f.attempts_w1 >= 10].copy()
    g["bin"] = pd.cut(g.win_w1, [0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0001], right=False)
    g["tercile"] = pd.qcut(g.skill, 3, labels=["low skill", "middle", "high skill"])
    overall = g.groupby("bin", observed=True).agg(players=("k", "size"), week5=("week5", "mean"),
                                                  active=("active30", "mean"), skill=("skill", "mean"),
                                                  win=("win_w1", "mean"))
    cells = g.groupby(["tercile", "bin"], observed=True).week5.agg(["mean", "size"])
    within = cells["mean"].where(cells["size"] >= MIN_CELL).unstack(0)
    corr = float(np.corrcoef(g.skill, g.win_w1)[0, 1])
    return {"players": int(len(g)), "skill_win_corr": round(corr, 3),
            "bins": [{"bin": f"{iv.left:.0%} to {min(iv.right, 1):.0%}", "players": int(r.players),
                      "week5": round(float(r.week5), 4), "active_days": round(float(r.active), 2),
                      "mean_win": round(float(r.win), 4),
                      "mean_skill": round(float(r.skill), 3)} for iv, r in overall.iterrows()],
            "within_skill": {str(c): {f"{iv.left:.0%}": (None if pd.isna(v) else round(float(v), 4))
                                      for iv, v in within[c].items()} for c in within.columns}}


def level_rates(r, levels):
    lw = r["level_win"]
    return {int(l): round(float(lw.loc[l, "mean"]), 4) for l in levels if l in lw.index}


def predict_rates(r, lv, tab, levels):
    """Each level's win rate at each measured offset, predicted for these
    players: their attempts on the level, with each attempt's skill
    recomputed as the simulator sets it, through each offset's table."""
    a = r["a"].sort_values(["k", "start"])
    a["total"] = a.groupby("k").cumcount() + 1
    p = r["players"]
    skill = np.array([p[k].skill for k in a.k.values])
    learn = np.array([p[k].learning for k in a.k.values])
    a["skill"] = np.clip(np.minimum(1.0, skill + learn * np.log1p(a.total.values)), 0, 1)
    out = {}
    for l in levels:
        s = a.skill[a["level"] == l].values
        b = lv.base(l)
        out[l] = {d: float(np.interp(s, lv.skills, tab[d][0][b]).mean()) for d in sorted(tab)}
    return out, a


def choose(pred, target):
    """The move offset whose predicted win rate is closest to the target,
    interpolating linearly between the measured offsets and rounding to a
    whole move."""
    out = {}
    for l, rates in pred.items():
        ds = np.array(sorted(rates))
        ws = np.array([rates[d] for d in ds])
        grid = np.arange(ds.min(), ds.max() + 1)
        wi = np.interp(grid, ds, ws)
        out[l] = int(grid[np.argmin(np.abs(wi - target))])
    return out


def measure(lv, extra, games=GAMES):
    """Measure the tuned levels exactly with the engine's bot: win rates and
    moves used on a win at the new limits, 100 games a skill."""
    import match3
    win, mw = {}, {}
    for b, d in extra.items():
        lvl = json.loads(lv.text[b])
        lvl["moves"] = max(5, lvl["moves"] + d)
        text = json.dumps(lvl)
        rates, used = [], []
        for s in lv.skills:
            res = [match3.bot_play(text, 1000 + g, float(s), bot_seed=1000 + g) for g in range(games)]
            won = [x for x in res if x["status"] == "won"]
            rates.append(len(won) / games)
            used.extend(x["moves_used"] for x in won)
        win[b], mw[b] = np.array(rates), float(np.mean(used)) if used else float(lv.moves_won[b])
    return {"extra": dict(extra), "win": win, "moves_won": mw}


def paired(base, new):
    """The change from a difficulty setting on the same players."""
    b, n = summary(base["f"]), summary(new["f"])
    out = {k: round(n[k] - b[k], 4) for k in b if k != "players"}
    for k, col in (("week5", "week5"), ("active_days_30", "active30"), ("revenue_30", "rev30")):
        d = new["f"][col].astype(float).values - base["f"][col].astype(float).values
        out[k + "_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 4)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="tuning.json")
    ap.add_argument("--target", type=float, default=TARGET, help="win rate to tune levels 1 to 10 to")
    ap.add_argument("--games", type=int, default=GAMES, help="bot games a skill when measuring the tuned levels")
    ap.add_argument("--calibrated", default=str(ROOT / "out" / "ch19" / "calibrate.json"),
                    help="Chapter 19's fit (python code/ch19/calibrate.py writes it)")
    a = ap.parse_args()
    t0 = time.time()
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    tab = tables(lv)
    cal = json.loads(pathlib.Path(a.calibrated).read_text())
    fit = np.array([p["fit"] for p in cal["params"]])
    real = C.REAL
    n = a.installs
    tables_summary = {int(d): {"mean": round(float(np.mean([w.mean() for w in tab[d][0].values()])), 4),
                               "skill_0.2": round(float(np.mean([w[list(lv.skills).index(0.2)]
                                                                 for w in tab[d][0].values()])), 4)}
                      for d in sorted(tab)}
    res = {"tables": tables_summary, "installs": n, "seed": SEED, "offsets": OFFSETS, "target": a.target,
           "calibrated": {p["name"]: round(p["fit"], 3) for p in cal["params"]},
           "real": {p["name"]: p["real"] for p in cal["params"]}}

    # 1. The live game as designed, and what its telemetry says.
    live = run(real, n, SEED, lv, keep=True)
    res["live"] = summary(live["f"])
    res["observed"] = observed(live["f"])
    print(f"live game, {time.time() - t0:.0f} s", flush=True)

    # 2. The randomized difficulty experiment, every level at five limits.
    bases = sorted(lv.win)
    groups = [setting(tab, {b: d for b in bases}) if d else None for d in OFFSETS]
    exp = run(real, n, SEED + 1, lv, groups=groups)
    f = exp["f"]
    res["experiment"] = []
    for i, d in enumerate(OFFSETS):
        g = f[f.k % len(OFFSETS) == i]
        se = {k + "_se": round(float(g[c].astype(float).std(ddof=1) / np.sqrt(len(g))), 4)
              for k, c in (("week5", "week5"), ("active_days_30", "active30"), ("revenue_30", "rev30"))}
        res["experiment"].append(dict(offset=d, **summary(g), **se))
    print(f"experiment, {time.time() - t0:.0f} s", flush=True)

    # 3. Tune levels 1 to 10 to 80% with the calibrated simulator.
    cal_base = run(fit, n, SEED + 2, lv, keep=True)
    pred, _ = predict_rates(cal_base, lv, tab, FIRST)
    pred_real, _ = predict_rates(live, lv, tab, FIRST)
    for r in (live, cal_base):
        del r["a"], r["players"]
    extra = choose(pred, a.target)
    tuned = measure(lv, {lv.base(l): d for l, d in extra.items() if d != 0}, a.games)
    cal_tuned = run(fit, n, SEED + 2, lv, difficulty=tuned)
    real_tuned = run(real, n, SEED, lv, difficulty=tuned)
    # Once more with the calibrated settings but boredom tolerance at its
    # real value, the one setting Chapter 19's fit couldn't pin down.
    rb = fit.copy()
    rb[C.NAMES.index("boredom_median")] = real[C.NAMES.index("boredom_median")]
    rb_base = run(rb, n, SEED + 2, lv)
    rb_tuned = run(rb, n, SEED + 2, lv, difficulty=tuned)
    res["tuning"] = {
        "extra": {int(l): d for l, d in extra.items()},
        "moves": {int(l): int(lv.moves[lv.base(l)]) for l in FIRST},
        "predicted_by_offset": {int(l): {int(d): round(v, 4) for d, v in r.items()} for l, r in pred.items()},
        "real_by_offset": {int(l): {int(d): round(v, 4) for d, v in r.items()} for l, r in pred_real.items()},
        "before_calibrated": level_rates(cal_base, FIRST), "after_calibrated": level_rates(cal_tuned, FIRST),
        "before_real": level_rates(live, FIRST), "after_real": level_rates(real_tuned, FIRST),
        "predicted_change": paired(cal_base, cal_tuned), "real_change": paired(live, real_tuned),
        "predicted_change_real_boredom": paired(rb_base, rb_tuned),
    }
    print(f"tuning, {time.time() - t0:.0f} s", flush=True)

    # 4. A dynamic difficulty rule on the live game's levels.
    dda = {"extra": {}, "win": {}, "moves_won": {},
           "dda": dict(after=DDA["after"], **setting(tab, {b: DDA["extra"] for b in bases}))}
    real_dda = run(real, n, SEED, lv, difficulty=dda, keep=True)
    at = real_dda["a"]
    at = at[at.d < 30]
    base_moves = np.array([lv.moves[lv.base(int(l))] for l in at["level"].values])
    helped = at.allowed.values > base_moves
    res["dda"] = {"rule": DDA, "change": paired(live, real_dda), "with": summary(real_dda["f"]),
                  "attempts_helped": round(float(helped.mean()), 4),
                  "players_helped": round(float(at.k[helped].nunique() / n), 4),
                  "win_helped": round(float(at.won.values[helped].mean()), 4)}
    res["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("live", "experiment", "tuning", "dda")}, indent=1, default=float))
    print(f"{res['seconds']} s")


if __name__ == "__main__":
    main()
