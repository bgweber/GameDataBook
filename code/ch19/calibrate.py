"""Chapter 19: fitting the simulator's players to a population's telemetry,
and grading the fit against traits we hid.

    python code/ch19/calibrate.py                                   # the reference run
    python code/ch19/calibrate.py --installs 20000 --fit-installs 2000 --design 24 --out calibrate_try.json

Gem Garden has no real players, so this script makes some. A "real"
population is drawn with trait settings that differ from the simulator's
defaults (REAL below), and only its telemetry is used for fitting: the
statistics a studio could compute from its own events. The settings stay
hidden until the end, when the fit is graded against them.

The fit is the method of simulated moments with an emulator. A design of
trait settings is simulated, a quadratic model of each statistic in the
settings is fit to those runs, and the settings that bring the emulated
statistics closest to the real ones are found by least squares, weighted by
each statistic's sampling error. A second, smaller design around that
answer refines it, and a large run at the answer checks it. The emulator's
slopes give approximate standard errors for each setting and show which
settings the telemetry can tell apart.

Then three tests that a studio would care about:

1. Calibration curves: a payer model (p_spend), trained on each simulated
   population's first-day behavior and applied to the real players,
   bucketed into 20 groups by prediction, predicted against actual.
2. A population shift: a new campaign with a mismatched creative brings in
   installs that pay less, and the model trained before it arrives is
   off for those installs.
3. Predicting an experiment before it runs: Chapter 17's start booster,
   predicted by the default and the calibrated simulators, against the
   effect on the real players; and once more with the calibrated settings
   but boredom tolerance at its real value, to see how much of the miss
   comes from the one setting the fit couldn't pin down.

Results go to out/ch19/calibrate.json (or --out) and small tables for
scripts/figures/ch19_figures.py.
"""
import argparse
import json
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from scipy import optimize

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import CAMPAIGNS, TRAITS, make_players  # noqa: E402

OUT = ROOT / "out" / "ch19"
DAYS, INSTALL_DAYS, HORIZON = 60, 30, 30     # every player is followed for 30 days after install
SEED_REAL, SEED_FIT = 19, 1919
SKILL_K = TRAITS["skill_a"] + TRAITS["skill_b"]  # skill's Beta concentration, held fixed

# The settings fit, with the default, the range the design covers, and
# the hidden "real" value.
PARAMS = [
    # name, default, low, high, real
    ("skill_mean", TRAITS["skill_a"] / SKILL_K, 0.14, 0.32, 0.19),
    ("patience_median", 4.0, 2.0, 7.0, 3.2),
    ("boredom_median", 6.0, 3.0, 11.0, 8.0),
    ("play_days_shift", 0.0, -0.20, 0.15, -0.06),
    ("spend_shift", 0.0, -0.5, 0.8, 0.30),
    ("first_quit_shift", 0.0, -0.15, 0.20, 0.05),
]
NAMES = [p[0] for p in PARAMS]
DEFAULT = np.array([p[1] for p in PARAMS])
LO, HI = np.array([p[2] for p in PARAMS]), np.array([p[3] for p in PARAMS])
REAL = np.array([p[4] for p in PARAMS])

OFFER = {"days": (7, 21), "start_powerups": True}      # Chapter 14 and 17's start booster
SHIFT = ("net_c_creative", None, 0.30, -0.70)          # the mismatched creative: 30% of new installs
NTILES = 20

_LEVELS = None


def levels():
    global _LEVELS
    if _LEVELS is None:
        _LEVELS = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    return _LEVELS


def traits(theta):
    t = dict(zip(NAMES, theta))
    m = t.pop("skill_mean")
    return dict(t, skill_a=m * SKILL_K, skill_b=(1 - m) * SKILL_K)


def run(theta, n, seed, offer=None, campaigns=None):
    """Simulate n players with these settings and return per-player tables
    over each player's first 30 days. With `offer`, players' luck from day 7
    after install comes from a seed of their own, so runs with and without
    the offer share their history before it."""
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(seed), traits(theta), campaigns)
    log = Log()
    for k, p in enumerate(players):
        simulate_player(k, p, levels(), DAYS, 0.0, np.random.default_rng([seed, k]), log, 0.0,
                        offer=offer, reseed=(7, [seed, k, 7]) if offer is not None else None)
    inst = np.array([p.install_ts for p in players])
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s["d"] = ((s.start.values - inst[s.k.values]) // 86400).astype(int)
    s = s[s.d < HORIZON]
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a["d"] = ((a.start.values - inst[a.k.values]) // 86400).astype(int)
    a = a[a.d < HORIZON]
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    if len(pu):
        pu["d"] = ((pu.ts.values - inst[pu.k.values]) // 86400).astype(int)
        pu = pu[pu.d < HORIZON]
    played = np.zeros((n, HORIZON), bool)
    played[s.k.values, s.d.values] = True
    win = (a.result == "win").values
    by_level = a.assign(w=win).groupby(pd.cut(a["level"], [0, 10, 20, 30, 50])).w.mean().values
    rev = np.zeros(n)
    if len(pu):
        np.add.at(rev, pu.k.values, pu.usd.values)
    cleared = a[win].groupby("k")["level"].max().reindex(range(n)).fillna(0).values
    d0 = a[a.d == 0]
    f = pd.DataFrame({
        "sessions0": s[s.d == 0].groupby("k").size().reindex(range(n)).fillna(0).values,
        "attempts0": d0.groupby("k").size().reindex(range(n)).fillna(0).values,
        "wins0": d0[d0.result == "win"].groupby("k").size().reindex(range(n)).fillna(0).values,
        "level0": d0[d0.result == "win"].groupby("k")["level"].max().reindex(range(n)).fillna(0).values,
        "paid0": (pu[pu.d == 0].groupby("k").size().reindex(range(n)).fillna(0).values > 0)
        if len(pu) else np.zeros(n, bool),
        "ios": np.array([p.platform == "ios" for p in players]),
        "tier": np.array([p.country_tier for p in players]),
        "source": np.array([p.source for p in players]),
        "payer": rev > 0,
        "active_days": played.sum(1),
        "rev": rev,
    })
    return {"played": played, "by_level": by_level, "rev": rev, "cleared": cleared, "f": f,
            "win_rate": float(win.mean()), "attempts_per_day": float(len(a) / max(1, played.sum()))}


def stats(r):
    """The telemetry statistics the fit matches, each one a studio could
    compute from its own events, with a rough standard error for each."""
    pl, f = r["played"], r["f"]
    n = len(pl)
    one_session = ((f.sessions0 <= 1) & (pl[:, 1:].sum(1) == 0)).values
    vals = {
        "d1": pl[:, 1].mean(), "d7": pl[:, 7].mean(), "d30": pl[:, 29].mean(),
        "active_days": f.active_days.mean(), "one_session": one_session.mean(),
        "attempts_per_day": r["attempts_per_day"],
        "win_1_10": r["by_level"][0], "win_11_20": r["by_level"][1], "win_21_30": r["by_level"][2],
        "cleared": r["cleared"].mean(), "payer": f.payer.mean(), "rev": r["rev"].mean(),
    }
    se = {
        "d1": np.sqrt(vals["d1"] * (1 - vals["d1"]) / n), "d7": np.sqrt(vals["d7"] * (1 - vals["d7"]) / n),
        "d30": np.sqrt(vals["d30"] * (1 - vals["d30"]) / n), "active_days": f.active_days.std() / np.sqrt(n),
        "one_session": np.sqrt(vals["one_session"] * (1 - vals["one_session"]) / n),
        "attempts_per_day": 0.01 * vals["attempts_per_day"],
        "win_1_10": 0.005, "win_11_20": 0.005, "win_21_30": 0.008,
        "cleared": r["cleared"].std() / np.sqrt(n), "payer": np.sqrt(vals["payer"] * (1 - vals["payer"]) / n),
        "rev": r["rev"].std() / np.sqrt(n),
    }
    return {k: float(v) for k, v in vals.items()}, {k: float(v) for k, v in se.items()}


STATS = ["d1", "d7", "d30", "active_days", "one_session", "attempts_per_day",
         "win_1_10", "win_11_20", "win_21_30", "cleared", "payer", "rev"]


def design_point(args):
    theta, n = args
    return stats(run(theta, n, SEED_FIT))[0]


def lhs(m, lo, hi, rng):
    u = (rng.permuted(np.tile(np.arange(m), (len(lo), 1)), axis=1).T + rng.random((m, len(lo)))) / m
    return lo + u * (hi - lo)


def quad(X, lo, hi):
    Z = (X - lo) / (hi - lo) * 2 - 1
    return np.hstack([np.ones((len(Z), 1)), Z, Z ** 2])


def emulate(X, Y, lo, hi):
    A = quad(X, lo, hi)
    B, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return lambda th: quad(np.atleast_2d(th), lo, hi) @ B


def fit(target, se, X, Y, lo, hi, start):
    em = emulate(X, Y, lo, hi)
    w = 1 / np.array([se[k] for k in STATS])
    t = np.array([target[k] for k in STATS])
    res = optimize.least_squares(lambda th: (em(th)[0] - t) * w, start, bounds=(lo, hi))
    return res.x, em


def standard_errors(em, theta, se, lo, hi):
    """Approximate standard errors of the fitted settings from the emulator's
    slopes: (J'WJ)^-1, with W the inverse sampling variance of each target."""
    eps = (hi - lo) * 1e-3
    J = np.column_stack([(em(theta + e)[0] - em(theta - e)[0]) / (2 * e[i])
                         for i, e in enumerate(np.diag(eps))])
    W = np.diag(1 / np.array([se[k] for k in STATS]) ** 2)
    cov = np.linalg.pinv(J.T @ W @ J)
    sd = np.sqrt(np.diag(cov))
    return sd, cov / np.outer(sd, sd)


def pspend(train, test):
    """A first-day payer model, logistic regression on the first day's play,
    trained on one population and scored on another."""
    from sklearn.linear_model import LogisticRegression
    cols = ["sessions0", "attempts0", "wins0", "level0", "paid0", "ios", "tier"]
    X = lambda f: np.column_stack([np.log1p(f[c].astype(float)) for c in cols])
    m = LogisticRegression(max_iter=2000).fit(X(train), train.payer)
    return m.predict_proba(X(test))[:, 1]


def curve(p, y, k=NTILES):
    q = pd.qcut(pd.Series(p).rank(method="first"), k, labels=False)
    g = pd.DataFrame({"p": p, "y": y, "q": q}).groupby("q")
    return {"predicted": g.p.mean().round(5).tolist(), "actual": g.y.mean().round(5).tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000, help="the real population and the check runs")
    ap.add_argument("--fit-installs", type=int, default=5_000, help="players per design run")
    ap.add_argument("--design", type=int, default=48, help="runs in the first design; the second is half")
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count()))
    ap.add_argument("--out", default="calibrate.json")
    a = ap.parse_args()
    t0 = time.time()
    n, nf = a.installs, a.fit_installs
    rng = np.random.default_rng(SEED_FIT)

    real = run(REAL, n, SEED_REAL)
    target, se_real = stats(real)
    se = {k: float(np.hypot(se_real[k], se_real[k] * np.sqrt(n / nf))) for k in STATS}   # real plus design noise
    print(f"  real population: {time.time() - t0:.0f} s", flush=True)

    with mp.Pool(a.workers) as pool:
        X1 = lhs(a.design, LO, HI, rng)
        Y1 = np.array([[s[k] for k in STATS] for s in pool.map(design_point, [(x, nf) for x in X1])])
        th1, _ = fit(target, se, X1, Y1, LO, HI, DEFAULT)
        lo2, hi2 = np.maximum(LO, th1 - (HI - LO) * 0.2), np.minimum(HI, th1 + (HI - LO) * 0.2)
        X2 = lhs(a.design // 2, lo2, hi2, rng)
        Y2 = np.array([[s[k] for k in STATS] for s in pool.map(design_point, [(x, nf) for x in X2])])
    print(f"  {len(X1) + len(X2)} design runs: {time.time() - t0:.0f} s", flush=True)
    X, Y = np.vstack([X1, X2]), np.vstack([Y1, Y2])
    th, em = fit(target, se, X, Y, LO, HI, th1)
    sd, corr = standard_errors(em, th, se, LO, HI)

    default = run(DEFAULT, n, SEED_FIT + 1)
    calib = run(th, n, SEED_FIT + 2)
    s_def, s_cal = stats(default)[0], stats(calib)[0]
    gap = lambda s: {k: (s[k] - target[k]) / target[k] for k in STATS}
    z = lambda s: float(np.sqrt(np.mean([((s[k] - target[k]) / se_real[k]) ** 2 for k in STATS])))
    print(f"  check runs: {time.time() - t0:.0f} s", flush=True)

    # 1. p_spend calibration curves on the real players.
    rf = real["f"]
    p_def, p_cal, p_real = pspend(default["f"], rf), pspend(calib["f"], rf), pspend(rf, rf)
    curves = {"default": curve(p_def, rf.payer.values), "calibrated": curve(p_cal, rf.payer.values),
              "real": curve(p_real, rf.payer.values)}
    share = lambda p: float(p.mean())

    # 2. A new campaign with a mismatched creative, after the model was trained.
    camps = [(s, pf, sh * 0.7, i) for s, pf, sh, i in CAMPAIGNS] + [SHIFT]
    shifted = run(REAL, n // 2, SEED_REAL + 1, campaigns=camps)
    sf = shifted["f"]
    p_shift = pspend(calib["f"], sf)
    new = (sf.source == SHIFT[0]).values
    shift = {"share_new": float(new.mean()),
             "predicted_new": float(p_shift[new].mean()), "actual_new": float(sf.payer[new].mean()),
             "predicted_old": float(p_shift[~new].mean()), "actual_old": float(sf.payer[~new].mean()),
             "curve": curve(p_shift, sf.payer.values),
             "curve_new": curve(p_shift[new], sf.payer.values[new]),
             "curve_old": curve(p_shift[~new], sf.payer.values[~new]),
             "mean_abs_gap_new": None, "mean_abs_gap_old": None,
             "d7_new": float(shifted["played"][new, 7].mean()), "d7_old": float(shifted["played"][~new, 7].mean())}

    gapc = lambda c: float(np.mean(np.abs(np.array(c["predicted"]) - np.array(c["actual"]))))
    shift["mean_abs_gap_new"], shift["mean_abs_gap_old"] = gapc(shift["curve_new"]), gapc(shift["curve_old"])
    curve_gap = {k: gapc(c) for k, c in curves.items()}

    # 3. Predicting Chapter 17's start booster before running it.
    m = n // 5
    eff = {}
    th_b = th.copy()
    th_b[NAMES.index("boredom_median")] = REAL[NAMES.index("boredom_median")]   # the one setting the fit missed
    for name, theta, seed in (("real", REAL, SEED_REAL + 2), ("default", DEFAULT, SEED_FIT + 3),
                              ("calibrated", th, SEED_FIT + 4), ("calibrated_real_boredom", th_b, SEED_FIT + 4)):
        b7, o7 = run(theta, m, seed, offer={"days": (0, 0)}), run(theta, m, seed, offer=OFFER)
        dd = o7["f"].active_days.values - b7["f"].active_days.values       # paired by player
        dr = o7["rev"] - b7["rev"]
        eff[name] = {"active_days": float(dd.mean()), "active_days_se": float(dd.std() / np.sqrt(m)),
                     "rev": float(dr.mean()), "rev_se": float(dr.std() / np.sqrt(m)),
                     "base_active_days": float(b7["f"].active_days.mean())}
    print(f"  booster runs: {time.time() - t0:.0f} s", flush=True)

    out = {
        "installs": n, "fit_installs": nf, "design_runs": int(len(X)), "stats": STATS,
        "params": [{"name": nm, "default": float(d), "real": float(r), "fit": float(f), "se": float(s),
                    "low": float(lo), "high": float(hi)}
                   for nm, d, r, f, s, lo, hi in zip(NAMES, DEFAULT, REAL, th, sd, LO, HI)],
        "corr": np.round(corr, 3).tolist(),
        "target": target, "default_stats": s_def, "calibrated_stats": s_cal,
        "gap_default": gap(s_def), "gap_calibrated": gap(s_cal),
        "z_default": z(s_def), "z_calibrated": z(s_cal),
        "payer_share": {"real": float(rf.payer.mean()), "pred_default": share(p_def),
                        "pred_calibrated": share(p_cal), "pred_real": share(p_real)},
        "curves": curves, "curve_gap": curve_gap, "shift": shift, "booster": eff, "booster_installs": m,
        "retention_curves": {"real": real["played"].mean(0).round(4).tolist(),
                             "default": default["played"].mean(0).round(4).tolist(),
                             "calibrated": calib["played"].mean(0).round(4).tolist()},
        "seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(out, indent=2))
    print(json.dumps({k: out[k] for k in ("params", "z_default", "z_calibrated", "payer_share", "booster",
                                          "seconds")}, indent=1))
    print(json.dumps({k: v for k, v in shift.items() if k != "curve"}, indent=1))


if __name__ == "__main__":
    main()
