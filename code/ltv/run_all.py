"""Run chapter 27's LTV pipeline end to end and write results and figures.

    cd code/ltv && python run_all.py

Writes out/ltv/results.json (the numbers quoted in the chapter) and the
figures in assets/. Uses stand-in data until the simulator exists.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import models as m
from features import build_table, cohort_curve
from standin import generate

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ltv"
TODAY = 150                # the day the models are trained
TRAIN = (0, 80)            # install days used for training
VALID = (80, 90)           # early stopping
TEST = (90, 120)           # D30 labels matured by TODAY
RECENT = (120, TODAY - 7)  # a week of data, no labels yet


def split(t, lo, hi):
    return t[(t.install_day >= lo) & (t.install_day < hi)].copy()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = generate()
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
              for k in ("power", "log") for a in (30, 60, 90, curve.age.max())}
    true_ratio = table.true_ltv_d365.mean() / table.true_ltv_d30.mean()
    res["ratios"] = {k: round(v, 2) for k, v in ratios.items()}
    res["true_ratio"] = round(true_ratio, 2)
    res["curve_max_age"] = int(curve.age.max())
    r = ratios["power_90"]          # ages 7 to 90: cohorts with enough installs
    res["ratio_used"] = "power_90"
    scored["pred365_single"] = scored.pred30_single * r
    scored["pred365_two"] = scored.pred30_two * r
    scored["pred365_btyd"] = m.btyd_baseline(train, scored, data)

    # --- grading against the simulator's truth ------------------------------
    t = scored
    models = {"btyd": "pred365_btyd", "single": "pred365_single",
              "two": "pred365_two"}
    res["bias"] = {k: round(t[c].mean() / t.true_ltv_d365.mean() - 1, 3)
                   for k, c in models.items()}
    res["bias_recent"] = {k: round(recent_bias(t, c), 3) for k, c in models.items()}
    camp = t.groupby("campaign", observed=True).agg(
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
    res["roas_decisions_agree"] = int(((camp.roas_true >= 1) == (camp.roas_two >= 1)).sum())
    res["campaigns"] = len(camp)

    # SHAP values for the spend classifier, on a sample of scored installs
    import shap
    sample = scored.sample(5000, random_state=27)
    sv = shap.TreeExplainer(clf).shap_values(sample[m.FEATURES])
    sv = sv[1] if isinstance(sv, list) else sv
    pd.DataFrame(sv, columns=m.FEATURES).to_parquet(OUT / "shap_clf.parquet")
    sample[m.FEATURES].to_parquet(OUT / "shap_sample.parquet")

    ua_report(scored).to_csv(OUT / "ua_report.csv")
    scored.to_parquet(OUT / "scored.parquet")
    curve.to_parquet(OUT / "curve.parquet")
    camp.to_parquet(OUT / "campaigns.parquet")
    single.save_model(OUT / "single.txt")
    clf.save_model(OUT / "clf.txt")
    amt.save_model(OUT / "amt.txt")
    (OUT / "results.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


def ua_report(t, margin=0.15, min_installs=3000):
    """The table a UA team acts on: predicted D365 ROAS by campaign, with a
    flag for close calls and for campaigns too small to trust."""
    camp = t.groupby("campaign", observed=True).agg(
        installs=("device_id", "size"), cpi=("cpi", "first"),
        pred_ltv=("pred365_two", "mean"))
    camp["pred_roas"] = camp.pred_ltv / camp.cpi
    camp["call"] = np.where(camp.pred_roas >= 1, "scale", "cut")
    camp["close_call"] = (camp.pred_roas - 1).abs() < margin
    camp["too_small"] = camp.installs < min_installs
    return camp.round(2)


def recent_bias(t, col):
    r = t[t.install_day >= RECENT[0]]
    return r[col].mean() / r.true_ltv_d365.mean() - 1


if __name__ == "__main__":
    main()
