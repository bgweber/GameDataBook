"""Chapter 18: how hard is each level, for whom, graded against the truth.

    python code/ch18/difficulty.py                  # 100,000 installs, seed 4
    python code/ch18/difficulty.py --installs 20000 # the try version

The simulator draws every attempt's result from the win rates the engine's
bot measured at each skill (sim/data/skill_rates.csv), and it knows each
player's skill and how fast they learn. So each level's true difficulty is
known: here, the chance that a typical new player, at the median starting
skill, wins it on an attempt. This script plays the reference players once
(seed 4, 60 days, every attempt from the table) and measures difficulty the
ways a studio can, from attempts alone, next to that truth:

- raw: each level's win rate over all attempts, and attempts per clear;
- irt: a Rasch model, P(win) = sigmoid(skill of the player - difficulty of
  the level), fit to every attempt on levels 1 to 50, so each level is
  judged against the players who actually attempted it;
- irt_learning: the same, with a term for practice, log(1 + attempts so
  far), since players get better as they play.

Then it asks whether hard is bad: for each level, how many players quit
there and why (the simulator records the reason), and how much revenue is
spent there. Results go to out/ch18/difficulty.json (or --out), plus small
tables for the figures (scripts/figures/ch18_figures.py).
"""
import argparse
import json
import math
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

OUT = ROOT / "out" / "ch18"
DAYS, INSTALL_DAYS, SEED = 60, 30, 4
LEVELS = 50                  # the measured levels; later ones repeat them
ITERS = 60                   # Newton sweeps for the Rasch fits
RIDGE = 0.05                 # a little shrinkage, so players with one result don't run off to infinity


def simulate(players, levels, n):
    log = Log()
    for k in range(n):
        simulate_player(k, players[k], levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0)
    return log


def attempts(log, players):
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a = a.sort_values(["k", "start"]).reset_index(drop=True)
    a["won"] = (a.result == "win").astype(int)
    a["practice"] = a.groupby("k").cumcount() + 1                  # attempts so far, this one included
    a["skill"] = np.array([players[k].skill for k in a.k])
    a["learning"] = np.array([players[k].learning for k in a.k])
    return a


def true_p(a, lv):
    """Each attempt's true chance of a win: the bot's rate at the player's
    effective skill then, their starting skill plus practice (play.py)."""
    eff = np.minimum(1.0, a.skill.values + a.learning.values * np.log1p(a.practice.values))
    return np.array([lv.p_win(l, s) for l, s in zip(a.level.values, eff)])


def rasch(k, lvl, won, practice=None):
    """Joint maximum likelihood for P(win) = sigmoid(theta[k] - b[lvl] + g * log(practice)),
    by alternating Newton steps on players, levels, and g, with a small ridge
    on theta and b. Difficulties are centered so their mean is 0."""
    nk, nl = k.max() + 1, lvl.max() + 1
    theta, b, g = np.zeros(nk), np.zeros(nl), 0.0
    x = np.log(practice) if practice is not None else None
    for _ in range(ITERS):
        eta = theta[k] - b[lvl] + (g * x if x is not None else 0.0)
        p = 1 / (1 + np.exp(-eta))
        w = p * (1 - p)
        r = won - p
        theta += (np.bincount(k, r, nk) - RIDGE * theta) / (np.bincount(k, w, nk) + RIDGE)
        eta = theta[k] - b[lvl] + (g * x if x is not None else 0.0)
        p = 1 / (1 + np.exp(-eta))
        w = p * (1 - p)
        r = won - p
        b -= (np.bincount(lvl, r, nl) - RIDGE * b) / (np.bincount(lvl, w, nl) + RIDGE)
        b -= b.mean()
        if x is not None:
            eta = theta[k] - b[lvl] + g * x
            p = 1 / (1 + np.exp(-eta))
            g += float(((won - p) * x).sum() / ((p * (1 - p) * x * x).sum()))
    return theta, b, g


def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="difficulty.json")
    a_ = ap.parse_args()
    t0 = time.time()
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    n = a_.installs
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED))
    log = simulate(players, lv, n)
    a = attempts(log, players)
    print(f"  simulated {len(a):,} attempts in {time.time() - t0:.0f} s", flush=True)
    truth = pd.DataFrame(log.truth)
    skill0 = np.array([p.skill for p in players])
    ref = float(np.median(skill0))
    m = a[a.level <= LEVELS].copy()
    m["p_true"] = true_p(m, lv)

    lv_ids = np.arange(1, LEVELS + 1)
    true_win = np.array([lv.p_win(l, ref) for l in lv_ids])          # a typical new player's chance
    meta = pd.read_csv(HERE.parent / "data" / "levels.csv").set_index("level_id")

    g = m.groupby("level")
    raw = pd.DataFrame({"attempts": g.size(), "win_rate": g.won.mean(),
                        "players": g.k.nunique(),
                        "experienced_true": g.p_true.mean(),
                        "mean_practice": g.practice.mean()}).reindex(lv_ids)
    cleared = m[m.won == 1].groupby("level").k.nunique().reindex(lv_ids)
    raw["attempts_per_clear"] = raw.attempts / cleared
    first = m.groupby(["k", "level"]).won.agg(["size", "max"]).reset_index()
    raw["clear_share"] = first.groupby("level")["max"].mean().reindex(lv_ids)

    # Rasch fits on attempts at levels 1 to 50.
    kk = m.k.values
    uk, kk = np.unique(kk, return_inverse=True)
    ll = m.level.values - 1
    won = m.won.values.astype(float)
    th0, b0, _ = rasch(kk, ll, won)
    th1, b1, g1 = rasch(kk, ll, won, m.practice.values.astype(float))

    true_logit = -logit(true_win)
    true_logit -= true_logit.mean()
    raw_logit = -logit(raw.win_rate.values)
    raw_logit -= raw_logit.mean()

    def grade(est):
        return {"spearman": round(float(stats.spearmanr(est, true_logit)[0]), 3),
                "pearson": round(float(np.corrcoef(est, true_logit)[0, 1]), 3),
                "mean_abs_error": round(float(np.abs(est - true_logit).mean()), 3)}
    res = {"installs": n, "attempts": int(len(a)), "attempts_levels_1_50": int(len(m)),
           "reference_skill": round(ref, 3),
           "grade": {"raw_win_rate": grade(raw_logit), "irt": grade(b0), "irt_learning": grade(b1)},
           "learning_coefficient": round(g1, 3)}

    # Who reaches each level: the share of installs that attempt it, and how
    # skilled they are.
    reach = m.groupby("level").k.nunique().reindex(lv_ids) / n
    pl = m.drop_duplicates(["k", "level"])
    raw["mean_skill"] = pl.groupby("level").skill.mean().reindex(lv_ids)
    late = lv_ids >= 31
    res["selection"] = {
        "reach_level_10": round(float(reach.loc[10]), 3), "reach_level_30": round(float(reach.loc[30]), 3),
        "reach_level_50": round(float(reach.loc[50]), 3),
        "skill_all_installs": round(float(skill0.mean()), 3),
        "skill_attempting_level_10": round(float(raw.mean_skill.loc[10]), 3),
        "skill_attempting_level_30": round(float(raw.mean_skill.loc[30]), 3),
        "skill_attempting_level_50": round(float(raw.mean_skill.loc[50]), 3),
        "raw_minus_true_win_late": round(float((raw.win_rate.values - true_win)[late].mean()), 3),
        "raw_minus_true_win_early": round(float((raw.win_rate.values - true_win)[lv_ids <= 10].mean()), 3),
        "raw_minus_experienced_max_abs": round(float(np.abs(raw.win_rate.values - raw.experienced_true.values).max()), 3),
        "mean_practice_level_10": round(float(raw.mean_practice.loc[10]), 1),
        "mean_practice_level_50": round(float(raw.mean_practice.loc[50]), 1)}

    # Is hard bad? Where players quit, and why, and where they pay.
    last = a.groupby("k").tail(1)
    qr = truth.set_index(truth.index)[["quit_reason"]]
    last = last.merge(qr, left_on="k", right_index=True)
    quits = last[last.quit_reason.notna() & (last.level <= LEVELS)]
    q = quits.groupby("level").quit_reason.value_counts().unstack(fill_value=0).reindex(lv_ids, fill_value=0)
    for c in ("drift", "frustration", "boredom"):
        if c not in q:
            q[c] = 0
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    # The level a purchase happens on: the player's last attempt before it.
    pu = pu.sort_values("ts")
    att_sorted = a.sort_values("start")[["k", "start", "level"]]
    pu = pd.merge_asof(pu, att_sorted, left_on="ts", right_on="start", by="k", direction="backward")
    rev = pu[pu.level <= LEVELS].groupby("level").usd.sum().reindex(lv_ids, fill_value=0.0)
    table = pd.DataFrame({
        "level": lv_ids, "tier": meta.loc[lv_ids, "tier"].values, "moves": meta.loc[lv_ids, "moves"].values,
        "true_win_typical": true_win.round(3), "raw_win_rate": raw.win_rate.values.round(3),
        "experienced_true": raw.experienced_true.values.round(3),
        "attempts_per_clear": raw.attempts_per_clear.values.round(2),
        "irt": b0.round(3), "irt_learning": b1.round(3), "true_logit": true_logit.round(3),
        "reach": reach.values.round(4), "mean_skill": raw.mean_skill.values.round(3),
        "quits": q[["drift", "frustration", "boredom"]].sum(axis=1).values,
        "quit_frustration": q.frustration.values, "quit_boredom": q.boredom.values,
        "revenue": rev.values.round(2)})
    table["quit_rate"] = (table.quits / (reach.values * n)).round(4)
    table["revenue_per_player"] = (table.revenue / (reach.values * n)).round(4)
    hard = table.true_win_typical < table.true_win_typical.quantile(0.25)
    easy = table.true_win_typical > table.true_win_typical.quantile(0.75)
    res["hard_vs_easy"] = {
        "hard_levels": [int(x) for x in table.level[hard]], "easy_levels": [int(x) for x in table.level[easy]],
        "quit_rate_hard": round(float(table.quit_rate[hard].mean()), 4),
        "quit_rate_easy": round(float(table.quit_rate[easy].mean()), 4),
        "frustration_share_hard": round(float(table.quit_frustration[hard].sum() / max(1, table.quits[hard].sum())), 3),
        "boredom_share_easy": round(float(table.quit_boredom[easy].sum() / max(1, table.quits[easy].sum())), 3),
        "revenue_per_player_hard": round(float(table.revenue_per_player[hard].mean()), 4),
        "revenue_per_player_easy": round(float(table.revenue_per_player[easy].mean()), 4),
        "revenue_share_hard": round(float(table.revenue[hard].sum() / table.revenue.sum()), 3),
        "level_share_hard": round(float(hard.mean()), 3)}
    # Level labels: the tier in the level file against measured difficulty.
    res["tier_rank"] = {t: round(float(table.true_win_typical[table.tier == t].mean()), 3)
                        for t in sorted(table.tier.unique())}
    res["level_12_rank_easiest"] = int((table.true_win_typical > table.set_index("level").loc[12, "true_win_typical"]).sum() + 1)
    for l in (12,):
        r = table.set_index("level").loc[l]
        res[f"level_{l}"] = {k: (float(v) if not isinstance(v, str) else v) for k, v in r.items()}
    res["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a_.out).write_text(json.dumps(res, indent=1, default=float))
    if a_.out == "difficulty.json":
        table.to_csv(OUT / "levels.csv", index=False)
    print(json.dumps(res, indent=1, default=float)[:2500])


if __name__ == "__main__":
    main()
