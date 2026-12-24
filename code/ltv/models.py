"""Models for chapter 27: a BG/NBD baseline, a single-stage LightGBM model,
a two-stage (spend x amount) LightGBM model, and cohort-curve
extrapolation from D30 to D365."""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from features import FEATURES, WEEK

PARAMS = dict(learning_rate=0.05, num_leaves=31, min_data_in_leaf=100,
              feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1,
              verbose=-1, seed=27)
AMOUNT_CAP = 1000.0


def _fit(params, X, y, Xv, yv, rounds=2000):
    dtrain, dvalid = lgb.Dataset(X, y), lgb.Dataset(Xv, yv)
    return lgb.train(params, dtrain, rounds, valid_sets=[dvalid],
                     callbacks=[lgb.early_stopping(100, verbose=False)])


# --- single stage: predict D30 revenue directly ---------------------------
def fit_single_stage(train, valid, target="rev_d30"):
    params = PARAMS | dict(objective="tweedie",
                           tweedie_variance_power=1.3)
    return _fit(params, train[FEATURES], train[target],
                valid[FEATURES], valid[target])


# --- two stages: P(spend) x E[amount | spend] -------------------------------
def fit_two_stage(train, valid, target="rev_d30"):
    clf = _fit(PARAMS | dict(objective="binary"),
               train[FEATURES], (train[target] > 0).astype(int),
               valid[FEATURES], (valid[target] > 0).astype(int))
    # Amount model: only spenders, amount capped and scaled to [0, 1] and
    # fit with a cross-entropy (sigmoid) loss rather than squared error.
    tr, va = train[train[target] > 0], valid[valid[target] > 0]
    scale = lambda y: np.minimum(y, AMOUNT_CAP) / AMOUNT_CAP
    amt = _fit(PARAMS | dict(objective="cross_entropy",
                             min_data_in_leaf=50),
               tr[FEATURES], scale(tr[target]),
               va[FEATURES], scale(va[target]))
    return clf, amt


def predict_two_stage(clf, amt, X):
    p_spend = clf.predict(X[FEATURES])
    amount = amt.predict(X[FEATURES]) * AMOUNT_CAP
    return p_spend * amount, p_spend, amount


# --- baseline: BG/NBD + Gamma-Gamma on first-week purchases only -------------
def btyd_baseline(train, test, data, horizon=365):
    from lifetimes import BetaGeoFitter, GammaGammaFitter
    pur = data["purchases"]
    pur = pur[pur.day < WEEK]

    def rfm(df):
        p = pur[pur.device_id.isin(df.device_id)]
        g = p.groupby("device_id")
        days = g.day.agg(["min", "max", "nunique"])
        r = pd.DataFrame(index=df.device_id)
        r["frequency"] = (days["nunique"] - 1).reindex(r.index).fillna(0)
        r["recency"] = (days["max"] - days["min"]).reindex(r.index).fillna(0)
        r["T"] = (WEEK - days["min"]).reindex(r.index).fillna(WEEK)
        r["monetary"] = (g.net.sum() / g.day.nunique()).reindex(r.index).fillna(0)
        return r

    tr, te = rfm(train), rfm(test)
    bgf = BetaGeoFitter(penalizer_coef=0.01)
    bgf.fit(tr.frequency, tr.recency, tr["T"])
    rep = tr[tr.frequency > 0]
    ggf = GammaGammaFitter(penalizer_coef=0.01)
    ggf.fit(rep.frequency, rep.monetary)
    n_future = bgf.conditional_expected_number_of_purchases_up_to_time(
        horizon - WEEK, te.frequency, te.recency, te["T"])
    value = ggf.conditional_expected_average_profit(
        te.frequency, te.monetary)
    observed = test.set_index("device_id").spend_7
    return (observed + n_future * value).values


# --- cohort curves for extrapolation -----------------------------------------
CURVES = {
    "power": lambda t, a, b: a * t ** b,
    "log": lambda t, a, b: a + b * np.log(t),
    # rises fast, then levels off at a: for games whose players leave early
    "plateau": lambda t, a, k: a * t / (t + k),
}


def fit_curve(curve: pd.DataFrame, kind: str, max_age: int, min_age: int = WEEK):
    """Fit a cohort curve to ages min_age..max_age. Each age is weighted by
    how many installs have reached it, so thin, old ages count for less."""
    c = curve[(curve.age >= min_age) & (curve.age <= max_age)]
    f = CURVES[kind]
    p0 = [2 * c.rev_per_install.max(), 10.0] if kind == "plateau" else None
    params, _ = curve_fit(f, c.age, c.rev_per_install, p0=p0,
                          sigma=1 / np.sqrt(c.installs),
                          maxfev=10_000)
    return lambda t: f(np.asarray(t, float), *params)


def d365_ratio(curve: pd.DataFrame, kind: str, max_age: int) -> float:
    f = fit_curve(curve, kind, max_age)
    return float(f(365) / f(30))
