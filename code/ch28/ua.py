"""Chapter 28: user acquisition and attribution, graded against the truth.

Reads Chapter 27's simulated installs (code/ch27/simdata.py, 200,000
installs over 150 days from 12 paid campaigns and organic, each played for
a year) and adds what a UA team sees on top of them:

1. iOS measurement. A share of iOS players opt in to tracking (device-level
   data, as on Android); every paid iOS install also sends a privacy-limited
   postback with a 6-bit conversion value set in its first two days. Three
   ways to set it are compared: two-day revenue in $1 steps, two-day revenue
   on a fixed exponential scale, and a predicted LTV on that scale. Each is
   decoded to a campaign value and graded against true LTV.
2. Incrementality. Each network's attributed installs include players who
   would have installed anyway (an assumed share per network). A geo
   holdout test estimates the share.
3. Yield curves. Each network's return falls as its weekly spend rises
   (an assumed curve per network). A UA team sees half a year of weekly
   spend and ROAS, fits a line to 1/ROAS, and splits a budget across
   networks; the split is graded on the true curves.

Everything marked ASSUMPTION is made up for the chapter; the text names
each one.

    python code/ch27/simdata.py           # Chapter 27's installs (cached)
    python code/ch27/ltv.py               # Chapter 27's models (out/ch27/ltv.json)
    python code/ch28/ua.py                # writes out/ch28/ua.json
    python code/ch27/ltv.py --installs 20000 --out ltv_try.json   # try 28
    python code/ch28/ua.py --installs 20000 --ltv ltv_try.json --out ua_try.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import spearmanr

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch27"))
import features as F  # noqa: E402
import models as M  # noqa: E402
import simdata  # noqa: E402

SEED = 28
TODAY = 150                       # the day the models are trained (Chapter 27)
TRAIN, VALID = (0, 80), (80, 90)  # install days for the two-day model
SCORE = (90, 144)                 # installs a UA team is judging
OPT_IN = 0.30                     # ASSUMPTION: iOS players who allow tracking (Chapter 6's setting)
WINDOW = 2                        # days in the first postback window

# The fixed exponential scale: CV 0 = $0, CV 1 = up to $0.05, CV 2 to 63
# geometric from $0.05 to $500.
MIN_VAL, MAX_VAL = 0.05, 500.0
R = (MAX_VAL / MIN_VAL) ** (1 / 61)
THRESH = np.array([0.0, 0.0001] + [MIN_VAL * R ** (i - 2) for i in range(2, 64)])

# ASSUMPTION: crowd anonymity. A campaign's postbacks for a day carry the
# fine value with at least FINE installs that day, the coarse value (low,
# medium, high) with at least COARSE, and no value below that. Apple
# doesn't publish its thresholds.
FINE, COARSE = 50, 10

# ASSUMPTION: share of each network's attributed installs that the ads
# caused; the rest would have installed anyway.
INCREMENTAL = {"net_a": 0.90, "net_b": 0.85, "net_c": 0.80, "net_d": 0.95,
               "net_e": 0.55, "social": 0.70}
GEOS, PRE_WEEKS, GEO_SD = 50, 4, 0.02   # ASSUMPTION: geo shocks of 2% a period
DESIGNS = {"short": (0.2, 4), "long": (0.5, 8)}  # share of geos held out, weeks

# ASSUMPTION: each network's ROAS falls as weekly spend s rises,
# ROAS(s) = ROAS0 * (s / s0) ** -ELASTICITY, and its cost per install
# rises as (s / s0) ** 0.25. s0 is the network's spend in the simulation.
ELASTICITY = {"net_a": 0.45, "net_b": 0.35, "net_c": 0.30, "net_d": 0.25,
              "net_e": 0.55, "social": 0.40}
CPI_SLOPE = 0.25
WEEKS, SPEND_SD = 26, 0.4


LTV_OUT = ROOT / "out" / "ch27" / "ltv"   # Chapter 27's tables, beside its results (--ltv)


def encode_exp(v):
    """The fixed exponential scale: the highest CV whose lower bound is at or below v."""
    v = np.asarray(v, float)
    cv = np.searchsorted(THRESH, v, side="right") - 1
    return np.where(v <= 0, 0, np.maximum(cv, 1))


def decode_exp(cv):
    """A CV back to dollars: the geometric middle of its range."""
    cv = np.asarray(cv)
    lo = THRESH[cv]
    hi = np.where(cv < 63, THRESH[np.minimum(cv + 1, 63)], MAX_VAL * R)
    mid = np.sqrt(np.maximum(lo, 1e-4) * hi)
    return np.where(cv == 0, 0.0, np.where(cv == 1, 0.025, mid))


def encode_linear(v, step=1.0):
    return np.minimum(63, np.floor(np.asarray(v) / step)).astype(int)


def decode_linear(cv, step=1.0):
    cv = np.asarray(cv)
    return np.where(cv == 0, 0.0, (cv + 0.5) * step)


def two_day_model(data, inst):
    """Chapter 27's two-stage model, on features from the first two days,
    trained on devices a studio can see: Android and opted-in iOS."""
    old = F.WEEK
    F.WEEK = WINDOW
    try:
        d = dict(data)
        d["sessions"] = data["sessions"][data["sessions"].day < WINDOW]
        t = F.build_table(d, TODAY)
    finally:
        F.WEEK = old
    t["opted_in"] = t.opted_in.astype(bool)
    seen = (t.platform == "android") | t.opted_in
    tr = t[seen & t.install_day.between(*TRAIN, inclusive="left")]
    va = t[seen & t.install_day.between(*VALID, inclusive="left")]
    clf, amt = M.fit_two_stage(tr, va)
    t["pred30_2d"] = M.predict_two_stage(clf, amt, t)[0]
    return t


def ratio_from(data, devices, hi, lo):
    """Day-hi to day-lo revenue ratio from the pooled cohort curve of these devices."""
    sub = {"installs": data["installs"][data["installs"].device_id.isin(devices)],
           "purchases": data["purchases"][data["purchases"].device_id.isin(devices)]}
    c = F.cohort_curve(sub, TODAY).set_index("age").rev_per_install
    return float(c.loc[hi] / c.loc[lo])


def skan(ios, value, scheme, thin=1.0, rng=None):
    """Postbacks for iOS paid installs: a CV per install, then crowd
    anonymity by campaign and day. Returns per-campaign decoded value per
    install and the share of postbacks that carried each tier."""
    x = ios.copy()
    if thin < 1:
        x = x[rng.random(len(x)) < thin]
    v = x[value].values
    cv = encode_linear(v) if scheme == "linear" else encode_exp(v)
    x["fine"] = decode_linear(cv) if scheme == "linear" else decode_exp(cv)
    # coarse tiers on the same quantity: nothing, a little, a lot
    x["tier"] = np.select([v <= 0, v < 5.0], ["low", "medium"], "high")
    n = x.groupby(["campaign", "install_day"]).device_id.transform("size")
    x["level"] = np.select([n >= FINE, n >= COARSE], ["fine", "coarse"], "none")
    # decode coarse tiers with each tier's mean value among fine postbacks
    tier_mean = x[x.level == "fine"].groupby("tier").fine.mean()
    x["decoded"] = np.where(x.level == "fine", x.fine,
                            x.tier.map(tier_mean).fillna(x.fine.mean()))
    known = x[x.level != "none"]
    est = known.groupby("campaign").decoded.mean()
    share = x.level.value_counts(normalize=True).to_dict()
    return est, share


def grade(est, truth, cpi):
    e = est.reindex(truth.index)
    err = (e / truth - 1)
    calls = int(((e / cpi >= 1) == (truth / cpi >= 1)).sum())
    return {"est": e.round(4).to_dict(), "err": err.round(4).to_dict(),
            "mean_abs_err": round(float(err.abs().mean()), 4),
            "max_abs_err": round(float(err.abs().max()), 4),
            "spearman": round(float(spearmanr(e, truth)[0]), 3), "calls_right": calls}


def measurement(data, rng):
    inst = data["installs"].copy()
    inst["opted_in"] = (inst.platform == "ios") & (rng.random(len(inst)) < OPT_IN)
    data = dict(data, installs=inst)
    t = two_day_model(data, inst)
    pur = data["purchases"]
    rev2 = pur[pur.day < WINDOW].groupby("device_id").net.sum()
    t["rev2"] = rev2.reindex(t.device_id).fillna(0).values

    seen_ids = inst.device_id[(inst.platform == "android") | inst.opted_in]
    old = inst.install_day < SCORE[0]
    seen_old = inst.device_id[old & inst.device_id.isin(seen_ids)]
    r30_2 = ratio_from(data, seen_old, 30, WINDOW)
    c27 = json.loads(LTV_OUT.with_suffix(".json").read_text())
    r365_30 = c27["ratios"]["plateau_90"]
    t["pltv"] = t.pred30_2d * r365_30

    win = t[t.install_day.between(*SCORE, inclusive="left")]
    ios = win[(win.platform == "ios") & (win.campaign != "organic")].copy()
    truth = ios.groupby("campaign").true_ltv_d365.mean()
    cpi = ios.groupby("campaign").cpi.first()

    out = {"opt_in": OPT_IN, "window_days": WINDOW, "ratio_d30_d2": round(r30_2, 3),
           "ratio_d365_d30": r365_30, "ios_installs": int(len(ios)),
           "truth": truth.round(4).to_dict(), "cpi": cpi.to_dict(),
           "share_payers_by_d2": round(float((ios.rev2 > 0).mean()), 4),
           "share_true_spenders_by_d2": round(float(
               ((ios.rev2 > 0) & ios.spender).sum() / max(1, ios.spender.sum())), 4),
           "true_calls_profitable": int((truth / cpi >= 1).sum())}

    # 1. opted-in devices only: Chapter 27's seven-day model on 30% of installs
    scored = pd.read_parquet(LTV_OUT / "scored.parquet")[["device_id", "pred365_two"]]
    opt = ios.merge(inst[["device_id", "opted_in"]].rename(columns={"opted_in": "oi"}), on="device_id")
    opt = opt[opt.oi].merge(scored, on="device_id")
    out["opted_in_only"] = grade(opt.groupby("campaign").pred365_two.mean(), truth, cpi)
    out["opted_in_only"]["n_per_campaign"] = int(opt.groupby("campaign").size().median())

    # 2-4. postbacks
    mult = r30_2 * r365_30
    # calibration: on opted-in players, the seven-day prediction over the
    # two-day value, per campaign (the MMP knows both for these players)
    cal_p = opt.groupby("campaign").pred365_two.mean() / opt.groupby("campaign").pltv.mean()
    cal_r = opt.groupby("campaign").pred365_two.mean() / (opt.groupby("campaign").rev2.mean() * mult)
    for name, value, scheme, k in (("rev_linear", "rev2", "linear", mult),
                                   ("rev_exp", "rev2", "exp", mult),
                                   ("pltv_exp", "pltv", "exp", 1.0)):
        est, share = skan(ios, value, scheme)
        g = grade(est * k, truth, cpi)
        g["levels"] = {a: round(b, 4) for a, b in share.items()}
        out[name] = g
        if name != "rev_linear":
            cal = cal_p if value == "pltv" else cal_r
            out[name + "_cal"] = grade(est * k * cal.reindex(est.index), truth, cpi)
    out["opt_in_payers_by_d2"] = int((opt.rev2 > 0).sum())
    # a studio with a tenth of the installs
    small = {}
    for name, value, scheme, k in (("rev_exp", "rev2", "exp", mult), ("pltv_exp", "pltv", "exp", 1.0)):
        est, share = skan(ios, value, scheme, thin=0.1, rng=np.random.default_rng([SEED, 2]))
        g = grade(est * k, truth, cpi)
        g["levels"] = {a: round(b, 4) for a, b in share.items()}
        small[name] = g
    out["small_studio"] = small
    out["rounding_max_rel_err"] = round(float(np.sqrt(R) - 1), 4)
    out["step"] = round(float(R - 1), 4)
    return out, inst


def incrementality(inst, rng):
    """A geo holdout per network: its ads off in a random share of geos.
    Installs in the held-out and other geos, before and during the test,
    give the lift. Two designs: a short, small test and a longer, larger one."""
    paid = inst[inst.campaign != "organic"]
    days = inst.install_day.max() + 1
    total_per_day = len(inst) / days
    w = rng.dirichlet(np.full(GEOS, 10.0))         # geo sizes, similar by design
    out = {"designs": {k: {"holdout": h, "weeks": wk} for k, (h, wk) in DESIGNS.items()}}
    for net, share in INCREMENTAL.items():
        attributed = (paid.network == net).sum() / days
        incr = share * attributed
        sub = paid[paid.network == net]
        val, cost = sub.true_ltv_d365.sum(), sub.cpi.sum()
        row = {"attributed_per_day": round(attributed, 1), "true_share": share,
               "roas_attributed": round(float(val / cost), 3),
               "roas_incremental": round(float(share * val / cost), 3)}
        for name, (h, weeks) in DESIGNS.items():
            held = np.zeros(GEOS, bool)
            held[rng.choice(GEOS, int(GEOS * h), replace=False)] = True
            # geo-level shocks that differ between the two periods
            shock = np.exp(rng.normal(0, GEO_SD, (2, GEOS)))
            lam = w * total_per_day
            pre = rng.poisson(lam * shock[0] * 7 * PRE_WEEKS)
            during = rng.poisson((lam - np.where(held, w * incr, 0)) * shock[1] * 7 * weeks)

            def est(hi, co):
                rh = during[hi].sum() / pre[hi].sum()
                rc = during[co].sum() / pre[co].sum()
                drop = 1 - rh / rc                          # share of held-out installs lost
                return drop * total_per_day / attributed
            hi_idx, co_idx = np.flatnonzero(held), np.flatnonzero(~held)
            e = est(hi_idx, co_idx)
            boots = [est(rng.choice(hi_idx, len(hi_idx)), rng.choice(co_idx, len(co_idx)))
                     for _ in range(1000)]
            lo, hi = np.percentile(boots, [2.5, 97.5])
            row[name] = {"estimate": round(float(e), 3), "ci": [round(float(lo), 3), round(float(hi), 3)]}
        out[net] = row
    return out


def yield_curves(data, inst, rng):
    """Weekly spend and ROAS per network, a line fit to 1/ROAS, and a
    budget split, graded on the true curves."""
    pur = data["purchases"]
    real = pur.groupby("device_id").net.sum().reindex(inst.device_id).fillna(0).values
    inst = inst.assign(realized=real)
    paid = inst[inst.campaign != "organic"]
    weeks_sim = (inst.install_day.max() + 1) / 7
    nets = {}
    for net, g in paid.groupby("network"):
        s0 = float(g.cpi.sum() / weeks_sim)                      # weekly spend now
        cpi0 = float(g.cpi.mean())
        # incremental value only: installs that would have come anyway add nothing
        roas0 = INCREMENTAL[net] * float(g.true_ltv_d365.sum() / g.cpi.sum())
        e = ELASTICITY[net]
        v_c = float(g.realized.mean())
        pool = g.realized.values
        pts = []
        for wk in range(WEEKS):
            s = s0 * np.exp(rng.normal(0, SPEND_SD))
            cpi = cpi0 * (s / s0) ** CPI_SLOPE
            n = max(1, int(round(s / cpi)))
            v = roas0 * (s / s0) ** -e * cpi                         # expected value per install
            rev = rng.choice(pool, n).sum() * v / v_c   # realized revenue, scaled to the curve
            pts.append((s, rev / s))
        pts = np.array(pts)
        b, a = np.polyfit(pts[:, 0], 1 / pts[:, 1], 1)
        # the same weeks read as attributed ROAS, before the incrementality test
        ba, aa = np.polyfit(pts[:, 0], INCREMENTAL[net] / pts[:, 1], 1)
        nets[net] = {"s0": s0, "roas0": roas0, "e": e, "a": float(a), "b": float(b),
                     "viable": bool(0 < a < 1 and b > 0), "a_attr": float(aa), "b_attr": float(ba),
                     "viable_attr": bool(0 < aa < 1 and ba > 0), "points": pts.round(4).tolist()}

    def true_rev(n, s):
        d = nets[n]
        return d["roas0"] * d["s0"] ** d["e"] * s ** (1 - d["e"])

    def true_marg(n, s):
        d = nets[n]
        return (1 - d["e"]) * d["roas0"] * (s / d["s0"]) ** -d["e"]

    def profit(split):
        return float(sum(true_rev(n, s) - s for n, s in split.items() if s > 0))

    current = {n: d["s0"] for n, d in nets.items()}
    # A rule many teams use: keep networks whose average ROAS is at least 1.
    roas_rule = {n: (d["s0"] if d["roas0"] >= 1 else 0.0) for n, d in nets.items()}
    # The fitted curves: spend until the next dollar returns a dollar.
    # A curve that isn't viable says even the first dollar loses: spend 0.
    fitted = {n: (max(0.0, (np.sqrt(d["a"]) - d["a"]) / d["b"]) if d["viable"] else 0.0)
              for n, d in nets.items()}
    fitted_attr = {n: (max(0.0, (np.sqrt(d["a_attr"]) - d["a_attr"]) / d["b_attr"]) if d["viable_attr"] else 0.0)
                   for n, d in nets.items()}
    # The truth: the same rule on the true curves.
    best = {n: d["s0"] * (1 - d["e"]) ** (1 / d["e"]) * d["roas0"] ** (1 / d["e"]) for n, d in nets.items()}

    def rnd(d):
        return {k: round(float(v), 2) for k, v in d.items()}
    plans = {"current": current, "roas_rule": roas_rule, "fitted": fitted, "best": best,
             "fitted_attributed": fitted_attr}
    return {"weeks": WEEKS, "spend_sd": SPEND_SD,
            "nets": {n: {k: (round(v, 6) if isinstance(v, float) else v) for k, v in d.items()}
                     for n, d in nets.items()},
            "viable": int(sum(d["viable"] for d in nets.values())),
            "spend": {k: rnd(v) for k, v in plans.items()},
            "total": {k: round(float(sum(v.values())), 2) for k, v in plans.items()},
            "profit": {k: round(profit(v), 2) for k, v in plans.items()},
            "marginal_at_fitted": rnd({n: true_marg(n, s) for n, s in fitted.items() if s > 0})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=200_000)
    ap.add_argument("--out", default="ua.json")
    ap.add_argument("--ltv", default="ltv.json", help="Chapter 27's results in out/ch27/")
    a = ap.parse_args()
    global LTV_OUT
    LTV_OUT = LTV_OUT.parent / pathlib.Path(a.ltv).stem
    t0 = time.time()
    data = simdata.generate(a.installs)
    rng = np.random.default_rng(SEED)
    res = {"installs": a.installs}
    res["measurement"], inst = measurement(data, rng)
    res["incrementality"] = incrementality(inst, np.random.default_rng([SEED, 3]))
    res["yield"] = yield_curves(data, inst, np.random.default_rng([SEED, 4]))
    res["seconds"] = round(time.time() - t0)
    out = ROOT / "out" / "ch28"
    out.mkdir(parents=True, exist_ok=True)
    (out / a.out).write_text(json.dumps(res, indent=2))
    m = res["measurement"]
    for k in ("opted_in_only", "rev_linear", "rev_exp", "pltv_exp", "rev_exp_cal", "pltv_exp_cal"):
        print(k, m[k]["mean_abs_err"], m[k]["spearman"], m[k]["calls_right"], m[k].get("levels"))
    print("small", {k: (v["mean_abs_err"], v["levels"]) for k, v in m["small_studio"].items()})
    print(json.dumps(res["incrementality"], indent=1))
    y = res["yield"]
    print("viable", y["viable"], "profit", y["profit"], "total", y["total"])
    print("spend", y["spend"])
    print(f"{res['seconds']} s")


if __name__ == "__main__":
    main()
