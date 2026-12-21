"""Chapter 17: how many players a test needs, and when a t-test's interval
can be trusted, graded against the simulator's truth.

    python code/ch17/planning.py                  # 100,000 installs, seed 4
    python code/ch17/planning.py --installs 20000 # the try version

It plays the reference players twice in memory, without and with Chapter
14's start booster (days 7 to 20 after install), as experiments.py does,
with each player's luck from day 7 on from a seed of its own. Then:

- sample sizes: from the control players' outcomes on days 7 to 34, the
  players each group needs to detect a 5% change in level attempts, active
  days, and revenue, at a 5% significance level with 80% power;
- interval coverage: the booster test rerun many times on random samples
  of 250, 1,000, and 5,000 players a group. Each time, a 95% interval from
  a t-test (Welch's, normal approximation) and from a bootstrap (resampling
  players, percentiles) is checked against the true effect, the average
  over every player of their outcome with the booster minus without it. A
  95% interval should contain the truth in 95% of the reruns.

Results go to out/ch17/planning.json (or --out).
"""
import argparse
import json
import math
import time

import numpy as np
from scipy import stats

from experiments import (DAYS, OFFER, OFFER_UNTIL, SEED, HERE, OUT, habits, load_levels, make_players,
                         simulate, tables)

EFFECT = 0.05                       # the change to detect, a share of the control mean
ALPHA, POWER = 0.05, 0.80
SIZES = (250, 1000, 5000)           # players a group
RERUNS = 400
BOOT = 300


def per_player(t, inst, a, z):
    n = t.shape[0]
    cs = np.concatenate([np.zeros((n, 1)), np.cumsum(t, axis=1)], axis=1)
    return cs[np.arange(n), np.minimum(inst + z, DAYS)] - cs[np.arange(n), inst + a]


def needed(y, effect=EFFECT):
    """Players a group to detect a change of `effect` times the mean, from
    the outcome's standard deviation: 2 (z_alpha/2 + z_power)^2 sd^2 / delta^2."""
    z = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(POWER)
    delta = effect * y.mean()
    return int(math.ceil(2 * z * z * y.var(ddof=1) / delta ** 2))


def coverage(y0, y1, size, rng):
    """Reruns of the test on random samples, and how often each interval
    contains the true effect."""
    true = float((y1 - y0).mean())
    n = len(y0)
    t_hit = b_hit = 0
    t_width = b_width = 0.0
    for _ in range(RERUNS):
        idx = rng.choice(n, 2 * size, replace=False)
        tr, co = y1[idx[:size]], y0[idx[size:]]
        d = tr.mean() - co.mean()
        se = math.sqrt(tr.var(ddof=1) / size + co.var(ddof=1) / size)
        lo, hi = d - 1.96 * se, d + 1.96 * se
        t_hit += lo <= true <= hi
        t_width += hi - lo
        bt = tr[rng.integers(0, size, (BOOT, size))].mean(axis=1)
        bc = co[rng.integers(0, size, (BOOT, size))].mean(axis=1)
        blo, bhi = np.percentile(bt - bc, [2.5, 97.5])
        b_hit += blo <= true <= bhi
        b_width += bhi - blo
    return {"players_a_group": size, "t_coverage": round(t_hit / RERUNS, 3),
            "bootstrap_coverage": round(b_hit / RERUNS, 3),
            "t_width": round(t_width / RERUNS, 4), "bootstrap_width": round(b_width / RERUNS, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="planning.json")
    a = ap.parse_args()
    t0 = time.time()
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    n = a.installs
    players = make_players(n, 30, np.random.default_rng(SEED))
    habit = habits(players)
    b7 = tables(simulate(players, levels, n, reseed=True, habit=habit), players, n)
    o7 = tables(simulate(players, levels, n, reseed=True, offer=OFFER, habit=habit), players, n)
    print(f"  simulated twice in {time.time() - t0:.0f} s", flush=True)
    inst = np.array([int(p.install_ts // 86400) for p in players[:n]])
    ok = inst <= DAYS - OFFER_UNTIL
    out = {"installs": n, "players": int(ok.sum()), "effect": EFFECT, "alpha": ALPHA, "power": POWER,
           "sample_size": {}, "coverage": {}}
    rng = np.random.default_rng([SEED, 17, 5])
    for name, key in (("attempts", "att"), ("active_days", "ses"), ("revenue", "rev")):
        f = (lambda t: (t > 0).astype(float)) if name == "active_days" else (lambda t: t.astype(float))
        y0 = per_player(f(b7[key]), inst, 7, OFFER_UNTIL)[ok]
        y1 = per_player(f(o7[key]), inst, 7, OFFER_UNTIL)[ok]
        out["sample_size"][name] = {"mean": round(float(y0.mean()), 4), "sd": round(float(y0.std(ddof=1)), 4),
                                    "cv": round(float(y0.std(ddof=1) / y0.mean()), 2),
                                    "players_a_group": needed(y0)}
        if name in ("attempts", "revenue"):
            out["coverage"][name] = {"true": round(float((y1 - y0).mean()), 4),
                                     "runs": [coverage(y0, y1, s, rng) for s in SIZES]}
    y0 = per_player(b7["rev"].astype(float), inst, 7, OFFER_UNTIL)[ok]
    out["payer_share"] = round(float((y0 > 0).mean()), 4)
    out["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
