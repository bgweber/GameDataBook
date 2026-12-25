"""Chapter 27: predicting LTV, on the simulator, graded against the
simulator's truth.

    python code/ch27/simdata.py --part 0 &   # optional: simulate in halves (about 8 minutes on two cores)
    python code/ch27/simdata.py --part 1
    python code/ch27/ltv.py                  # the reference run
    python code/ch27/ltv.py --installs 20000 --out ltv_try.json   # try 27
    python scripts/figures/ch27_figures.py   # redraws the chapter's figures

The data comes from Gem Garden's simulator (simdata.py): Chapter 19's
hidden players install over 150 days from 12 paid campaigns and organic,
and each plays a full year. The studio's view is the first seven days of
each install; the truth is each install's expected net revenue by day 30
and day 365. The modules:

- simdata.py: the simulated installs, with costs per install and campaign
  shares as assumptions, cached in out/ch27/sim_<installs>_<seed>/.
- features.py: one row per install from the first seven days, labels that
  respect what has been observed by "today," and the pooled cohort curve.
- models.py: the BG/NBD and Gamma-Gamma baseline, single-stage LightGBM
  (Tweedie), two-stage LightGBM (spend probability times a capped, scaled
  amount), and cohort-curve extrapolation from day 30 to day 365.
- ltv.py (this file): the time-based split, training, scoring, grading
  against the truth, SHAP values, the bootstrap of cohort size, and the
  campaign ROAS table.

Results go to out/ch27/ltv.json (or --out), and the tables the figures and
Chapter 28 read go to a folder of the same name (out/ch27/ltv/). Every
number quoted in the chapter comes from ltv.json with the default seed
(27), through scripts/chapter_text/fill27.py.
"""
from __future__ import annotations

import argparse
import json
import pathlib

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import models as m
from features import build_table, cohort_curve
import simdata

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch27"
TODAY = 150                # the day the models are trained
TRAIN = (0, 80)            # install days used for training
VALID = (80, 90)           # early stopping
TEST = (90, 120)           # D30 labels matured by TODAY
RECENT = (120, TODAY - 7)  # a week of data, no labels yet


def split(t, lo, hi):
    return t[(t.install_day >= lo) & (t.install_day < hi)].copy()


def main(n=200_000, out_name="ltv.json"):
    ART = OUT / pathlib.Path(out_name).stem   # tables for the figures and Chapter 28
    ART.mkdir(parents=True, exist_ok=True)
    data = simdata.generate(n)
    table = build_table(data, TODAY)
    train, valid = split(table, *TRAIN), split(table, *VALID)
    test, recent = split(table, *TEST), split(table, *RECENT)
    scored = pd.concat([test, recent])
    res = {"installs": len(table), "train": len(train), "test": len(test),
           "recent": len(recent)}

    # --- D30 models --------------------------------------------------------
    single = m.fit_single_stage(train, valid)
    clf, amt = m.fit_two_stage(train, valid)
    scored["pred30_single"] = single.predict(scored[m.FEATURES])
    scored["pred30_two"], scored["p_spend"], scored["amount"] = \
        m.predict_two_stage(clf, amt, scored)

    # --- D30 -> D365 with a cohort curve -----------------------------------
    curve = cohort_curve(data, TODAY)
    ratios = {f"{k}_{a}": m.d365_ratio(curve, k, a)
              for k in m.CURVES for a in (30, 60, 90, curve.age.max())}
    true_ratio = table.true_ltv_d365.mean() / table.true_ltv_d30.mean()
    res["ratios"] = {k: round(v, 2) for k, v in ratios.items()}
    res["true_ratio"] = round(true_ratio, 2)
    res["curve_max_age"] = int(curve.age.max())
    # ages 7 to 90: cohorts with enough installs. The power curve is the
    # first try; the plateau curve fits a game whose players leave early.
    r, r_power = ratios["plateau_90"], ratios["power_90"]
    res["ratio_used"] = "plateau_90"
    scored["pred365_single"] = scored.pred30_single * r
    scored["pred365_two"] = scored.pred30_two * r
    scored["pred365_power"] = scored.pred30_two * r_power
    # one plateau curve per campaign: committed players stay longer
    camp_ratio = {}
    for c, g in data["installs"].groupby("campaign"):
        sub = {"installs": g, "purchases": data["purchases"][
            data["purchases"].device_id.isin(g.device_id)]}
        camp_ratio[c] = m.d365_ratio(cohort_curve(sub, TODAY), "plateau", 90)
    res["campaign_ratios"] = {k: round(v, 2) for k, v in camp_ratio.items()}
    res["campaign_true_ratios"] = (data["installs"].groupby("campaign").true_ltv_d365.mean()
                                   / data["installs"].groupby("campaign").true_ltv_d30.mean()).round(2).to_dict()
    scored["pred365_pooled"] = scored.pred365_two
    scored["pred365_two"] = scored.pred30_two * scored.campaign.astype(str).map(camp_ratio)
    scored["pred365_btyd"] = m.btyd_baseline(train, scored, data)

    # --- grading against the simulator's truth ------------------------------
    t = scored
    models = {"btyd": "pred365_btyd", "single": "pred365_single",
              "two": "pred365_two", "pooled": "pred365_pooled",
              "power": "pred365_power"}
    res["bias"] = {k: round(t[c].mean() / t.true_ltv_d365.mean() - 1, 3)
                   for k, c in models.items()}
    res["bias_recent"] = {k: round(recent_bias(t, c), 3) for k, c in models.items()}
    paid = t[t.campaign != "organic"]
    camp = paid.groupby("campaign", observed=True).agg(
        true=("true_ltv_d365", "mean"), cpi=("cpi", "first"),
        **{k: (c, "mean") for k, c in models.items()})
    res["campaign_spearman"] = {k: round(spearmanr(camp[k], camp.true)[0], 3)
                                for k in models}
    res["campaign_max_abs_err"] = {k: round((camp[k] / camp.true - 1).abs().max(), 3)
                                   for k in models}
    from sklearn.metrics import roc_auc_score
    lab = t.rev_d30.notna()
    res["bias_d30"] = {k: round(t.loc[lab, c].mean() / t.loc[lab, "true_ltv_d30"].mean() - 1, 3)
                       for k, c in (("single", "pred30_single"), ("two", "pred30_two"))}
    res["clf_auc"] = round(roc_auc_score(
        (scored.loc[scored.install_day < TEST[1], "rev_d30"] > 0),
        scored.loc[scored.install_day < TEST[1], "p_spend"]), 3)
    res["spenders_no_week1"] = round(
        ((t.true_ltv_d365 > 0) & (t.spend_7 == 0)).sum() / (t.true_ltv_d365 > 0).sum(), 3)
    res["spender_share"] = round(float(table.spender.mean()), 4)
    top = t.true_ltv_d365.sort_values(ascending=False)
    res["top1pct_share_true"] = round(top.iloc[: len(top) // 100].sum() / top.sum(), 3)

    # realized D365 revenue: the future, which only a simulator can hand you
    full = data["purchases"].groupby("device_id").net.sum()
    scored["realized_d365"] = full.reindex(scored.device_id).fillna(0).values

    # ROAS decisions: scale (ROAS >= 1) or cut, predicted vs true
    camp["roas_true"] = camp.true / camp.cpi
    camp["roas_two"] = camp.two / camp.cpi
    camp["roas_power"] = camp.power / camp.cpi
    camp["roas_pooled"] = camp.pooled / camp.cpi
    res["roas_decisions_agree_pooled"] = int(((camp.roas_true >= 1) == (camp.roas_pooled >= 1)).sum())
    res["roas_decisions_agree"] = int(((camp.roas_true >= 1) == (camp.roas_two >= 1)).sum())
    res["roas_decisions_agree_power"] = int(((camp.roas_true >= 1) == (camp.roas_power >= 1)).sum())
    res["campaigns_profitable"] = int((camp.roas_true >= 1).sum())
    res["roas_true"] = camp.roas_true.round(2).to_dict()
    res["roas_two"] = camp.roas_two.round(2).to_dict()
    res["true_ltv_d365"] = round(float(table.true_ltv_d365.mean()), 3)
    res["true_ltv_d30"] = round(float(table.true_ltv_d30.mean()), 3)
    res["campaigns"] = len(camp)

    # SHAP values for the spend classifier, on a sample of scored installs
    import shap
    sample = scored.sample(5000, random_state=27)
    sv = shap.TreeExplainer(clf).shap_values(sample[m.FEATURES])
    sv = sv[1] if isinstance(sv, list) else sv
    svd = pd.DataFrame(sv, columns=m.FEATURES)
    svd.to_parquet(ART / "shap_clf.parquet")
    res["shap_rank"] = list(svd.abs().mean().sort_values(ascending=False).index)
    res["shap_mean_abs"] = svd.abs().mean().round(3).to_dict()
    xs = sample.reset_index(drop=True)
    for f in ("win_rate_7", "minutes_7"):
        q = pd.qcut(xs[f].rank(method="first"), 5, labels=False)
        res[f"shap_{f}_quintiles"] = {
            "x": xs.groupby(q)[f].mean().round(3).tolist(),
            "shap": svd[f].groupby(q).mean().round(3).tolist()}
    sample[m.FEATURES].to_parquet(ART / "shap_sample.parquet")

    # --- details the chapter quotes ----------------------------------------
    nonpay = t.spend_7 == 0
    res["share_no_spend_week1"] = round(float(nonpay.mean()), 4)
    res["rev_share_no_spend_week1"] = round(float(
        t.loc[nonpay, "true_ltv_d365"].sum() / t.true_ltv_d365.sum()), 3)
    res["btyd_nonpayer_pred"] = round(float(t.loc[nonpay, "pred365_btyd"].mean()), 3)
    res["btyd_nonpayer_distinct"] = int(t.loc[nonpay, "pred365_btyd"].round(6).nunique())
    res["nonpayer_true"] = round(float(t.loc[nonpay, "true_ltv_d365"].mean()), 3)
    res["btyd_payer_pred"] = round(float(t.loc[~nonpay, "pred365_btyd"].mean()), 2)
    res["payer_true"] = round(float(t.loc[~nonpay, "true_ltv_d365"].mean()), 2)
    q = pd.qcut(t.pred365_two.rank(method="first"), 10, labels=False)
    g = t.groupby(q).agg(p=("pred365_two", "mean"), y=("true_ltv_d365", "mean"),
                         y30=("true_ltv_d30", "mean"))
    res["top_decile_rev_share"] = round(float(
        t.loc[q == 9, "true_ltv_d365"].sum() / t.true_ltv_d365.sum()), 3)
    res["top_decile_err"] = round(float(g.p.iloc[9] / g.y.iloc[9] - 1), 3)
    res["low9_err"] = round(float(g.p.iloc[:9].sum() / g.y.iloc[:9].sum() - 1), 3)
    res["top_decile_true_ratio"] = round(float(g.y.iloc[9] / g.y30.iloc[9]), 2)
    res["low9_true_ratio"] = round(float(g.y.iloc[:9].sum() / g.y30.iloc[:9].sum()), 2)
    # campaign as one feature, against network and platform as two
    def camp_err30(col):
        lab = t[t.rev_d30.notna() & (t.campaign != "organic")]
        g = lab.groupby("campaign", observed=True)
        return round(float((g[col].mean() / g.true_ltv_d30.mean() - 1).abs().max()), 3)
    res["camp_err30_campaign"] = camp_err30("pred30_two")
    feats = list(m.FEATURES)
    try:
        m.FEATURES[:] = [c if c != "campaign" else "network" for c in feats]
        for d in (train, valid, t):
            d["network"] = d["network"].astype("category")
        c2, a2 = m.fit_two_stage(train, valid)
        t["pred30_net"] = m.predict_two_stage(c2, a2, t)[0]
        res["camp_err30_network"] = camp_err30("pred30_net")
    finally:
        m.FEATURES[:] = feats
    per_day = data["installs"].groupby("campaign").size().drop("organic") / simdata.INSTALL_DAYS
    res["installs_per_campaign_day"] = int(round(per_day.median()))
    rep = ua_report(scored)
    res["close_calls"] = int(rep.close_call.sum())
    res["wrong_calls_two"] = list(camp.index[(camp.roas_true >= 1) != (camp.roas_two >= 1)])
    res["wrong_calls_close"] = int(rep.loc[res["wrong_calls_two"], "close_call"].sum())

    ua_report(scored).to_csv(ART / "ua_report.csv")
    scored.to_parquet(ART / "scored.parquet")
    curve.to_parquet(ART / "curve.parquet")
    camp.to_parquet(ART / "campaigns.parquet")
    single.save_model(ART / "single.txt")
    clf.save_model(ART / "clf.txt")
    amt.save_model(ART / "amt.txt")
    # --- the year's true curve, the fits against it, and cohort size --------
    tc = true_curve(data)
    tc.to_parquet(ART / "true_curve.parquet")
    res["fit30_d365"] = {k: round(float(m.fit_curve(curve, k, 30)(365)), 3)
                         for k in ("power", "log", "plateau")}
    res["true_curve"] = {str(a): round(float(tc.rev.iloc[a - 1]), 4) for a in (7, 30, 60, 90, 365)}
    curves = bootstrap(scored)
    res["bootstrap_curves"] = {c: {str(k): round(float(v), 4) for k, v in d.items()}
                               for c, d in curves.items()}
    res["bootstrap_median_err"] = {str(k): round(float(v), 3)
                                   for k, v in curves["pred365_two"].items()}
    res["wrong_calls"] = res["wrong_calls_two"]
    (OUT / out_name).write_text(json.dumps(res, indent=2))
    b, bc = res["bias"], res["bootstrap_median_err"]
    print(f"{res['installs']:,} installs: true LTV ${res['true_ltv_d365']:.3f} by day 365, "
          f"${res['true_ltv_d30']:.3f} by day 30 (ratio {res['true_ratio']})")
    print(f"day-30 bias: single stage {res['bias_d30']['single']:+.1%}, two stage "
          f"{res['bias_d30']['two']:+.1%}; spend AUC {res['clf_auc']}")
    print(f"day-365 bias: BG/NBD {b['btyd']:+.0%}, single {b['single']:+.0%}, two stage with the "
          f"power curve {b['power']:+.0%}, one plateau curve {b['pooled']:+.0%}, "
          f"plateau curves by campaign {b['two']:+.0%}")
    print(f"campaign calls right: {res['roas_decisions_agree']} of {res['campaigns']} "
          f"(missed: {', '.join(res['wrong_calls']) or 'none'})")
    print("bootstrap median error: " + ", ".join(f"{float(v):.0%} at {int(k):,}" for k, v in bc.items()))
    print(f"Results in {(OUT / out_name).relative_to(ROOT)}, tables in {ART.relative_to(ROOT)}/")


def ua_report(t, margin=0.15, min_installs=3000):
    """The table a UA team acts on: predicted D365 ROAS by campaign, with a
    flag for close calls and for campaigns too small to trust."""
    paid = t[t.campaign != "organic"]
    camp = paid.groupby("campaign", observed=True).agg(
        installs=("device_id", "size"), cpi=("cpi", "first"),
        pred_ltv=("pred365_two", "mean"))
    camp["pred_roas"] = camp.pred_ltv / camp.cpi
    camp = camp.set_index(camp.index.astype(str))
    camp["call"] = np.where(camp.pred_roas >= 1, "scale", "cut")
    camp["close_call"] = (camp.pred_roas - 1).abs() < margin
    camp["too_small"] = camp.installs < min_installs
    return camp.round(2)


def true_curve(data):
    """Cumulative net revenue per install over a full year, from every
    install's year in the simulator (the future the studio can't see)."""
    daily = data["purchases"].groupby("day").net.sum().reindex(range(365), fill_value=0)
    return pd.DataFrame({"age": np.arange(1, 366),
                         "rev": daily.cumsum().values / len(data["installs"])})


def bootstrap(t, sizes=(100, 300, 1000, 3000, 10000), reps=400):
    """Median error of a cohort's mean predicted LTV against its realized
    year, for random cohorts of each size."""
    rng = np.random.default_rng(27)
    out = {}
    for col in ("pred365_single", "pred365_two"):
        med = {}
        for k in sizes:
            if k > len(t):
                continue   # a small run has fewer test installs than this cohort
            errs = []
            for _ in range(reps):
                i = rng.choice(len(t), k, replace=False)
                s = t.iloc[i]
                with np.errstate(divide="ignore"):
                    errs.append(abs(s[col].mean() / s.realized_d365.mean() - 1))
            med[k] = float(np.median(errs))
        out[col] = med
    return out


def recent_bias(t, col):
    r = t[t.install_day >= RECENT[0]]
    return r[col].mean() / r.true_ltv_d365.mean() - 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=200_000)
    ap.add_argument("--out", default="ltv.json")
    a = ap.parse_args()
    main(a.installs, a.out)
