"""Chapter 14: retention curves, churn labels, churn models, retention
drivers, and who to target, graded against the simulator's truth.

    python code/ch14/retention.py                 # 100,000 installs, seed 4
    python code/ch14/retention.py --installs 5000 # the quick version

The chapter needs what no lake has: the same players played again with one
thing changed. So instead of reading the lake, this script runs the
simulator in memory (the same players as the reference lake, seed 4, every
attempt drawn from the win-rate table) four times:

- base: the game as it is;
- easier and harder: every level a little easier or harder, from the first
  day (`shift` of -0.05 and +0.05 in the player's effective skill);
- offer: a start booster for two weeks, days 7 to 20 after install: every
  level the player starts begins with a Garden Hose and a Rainbow on the
  board, with results drawn from the win rates the engine's bot measured
  that way (sim/data/skill_rates_boost.csv), for everyone. Each player's effect of the offer is
  their result with it minus their result without it, so any targeting rule
  can be graded by adding up the effects of the players it picks. Days 0 to 6
  are the same in both; from day 7 on, the runs with and without the offer
  share each player's luck, and the pair is repeated with REPLICATES seeds
  and averaged, so the effects aren't swamped by chance.

Features come from what a game's telemetry records (sessions, attempts,
results, lives, coins, and purchases), counted by calendar day after the
install day. Results go to out/ch14/retention.json, plus small tables for
the figures (scripts/figures/ch14_figures.py).
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

OUT = ROOT / "out" / "ch14"
DAYS, INSTALL_DAYS, SEED = 60, 30, 4
WEEK = 7                     # features come from days 0 to 6 after install
OFFER = {"days": (7, 21), "start_powerups": True}   # two weeks of start boosters, days 7 to 20
PILOT_UNTIL = 14             # installs up to day 14 are the pilot; later ones are targeted
HORIZON = 35                 # outcomes run to day 34
SHIFT = 0.05                 # easier and harder levels
TARGET_SHARE = 0.10          # each targeting rule picks 10% of the players it scores
REPLICATES = 4               # pairs of runs with and without the offer
FEATURES = ["sessions", "active_days", "attempts", "win_rate", "first_try_share",
            "levels", "out_of_lives", "coin_refills", "purchases", "days_since_last",
            "ios", "paid_install", "country_tier"]


def simulate(players, levels, n, shift=0.0, offer=None, replicate=None):
    """One run of every player. With `replicate`, each player's luck from day
    7 on comes from a seed of its own, the same with and without the offer."""
    log = Log()
    for k in range(n):
        reseed = None if replicate is None else (WEEK, [SEED, k, 14, replicate])
        simulate_player(k, players[k], levels, DAYS, shift, np.random.default_rng([SEED, k]),
                        log, 0.0, offer=offer, reseed=reseed)
    return log


def frames(players, log, n):
    """The log as tables, with each row's calendar day after install."""
    first = pd.Series([int(players[k].install_ts // 86400) for k in range(n)])
    def rel(ts, k):
        return (ts // 86400).astype(int) - first.values[k]
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s["day"] = rel(s.start, s.k)
    a = pd.DataFrame([r[:6] for r in log.attempts], columns=["k", "level", "n", "start", "end", "result"])
    a["day"] = rel(a.start, a.k)
    lv = pd.DataFrame(log.lives, columns=["k", "ts", "delta", "after", "reason", "level"])
    lv["day"] = rel(lv.ts, lv.k)
    p = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    p["day"] = rel(p.ts, p.k) if len(p) else pd.Series(dtype=int)
    t = pd.DataFrame(log.truth)
    t["k"] = range(n)
    t["first_day"] = first
    t["quit_day"] = [(q // 86400) - f if q is not None and not pd.isna(q) else np.nan
                     for q, f in zip(t.quit_ts, first)]
    return {"sessions": s, "attempts": a, "lives": lv, "purchases": p, "truth": t}


def features(f, n):
    """What a team could compute on day 7 from days 0 to 6."""
    s, a, lv, p, t = (f[x] for x in ("sessions", "attempts", "lives", "purchases", "truth"))
    s, a, lv = s[s.day < WEEK], a[a.day < WEEK], lv[lv.day < WEEK]
    p = p[p.day < WEEK]
    x = pd.DataFrame(index=range(n))
    x["sessions"] = s.groupby("k").size()
    x["active_days"] = s.groupby("k").day.nunique()
    x["attempts"] = a.groupby("k").size()
    x["wins"] = a[a.result == "win"].groupby("k").size()
    x["first_try_wins"] = a[(a.result == "win") & (a.n == 1)].groupby("k").size()
    x["levels"] = a[a.result == "win"].groupby("k")["level"].max()
    x["out_of_lives"] = lv[(lv.after == 0) & (lv.delta < 0)].groupby("k").size()
    x["coin_refills"] = lv[lv.reason == "refill"].groupby("k").size()
    x["purchases"] = p.groupby("k").size()
    x["last_day"] = s.groupby("k").day.max()
    x = x.fillna(0)
    x["win_rate"] = x.wins / x.attempts.clip(lower=1)
    x["first_try_share"] = x.first_try_wins / x.wins.clip(lower=1)
    x["days_since_last"] = WEEK - 1 - x.last_day
    x["ios"] = (t.platform == "ios").astype(int).values
    x["paid_install"] = (t.source != "organic").astype(int).values
    x["country_tier"] = t.country_tier.values
    return x


def outcomes(f, n):
    """Days played and revenue on days 7 to 34, and still playing in the last week."""
    s, p = f["sessions"], f["purchases"]
    w = s[(s.day >= WEEK) & (s.day < HORIZON)]
    y = pd.DataFrame(index=range(n))
    y["days_played"] = w.groupby("k").day.nunique()
    y["last_week"] = s[(s.day >= HORIZON - 7) & (s.day < HORIZON)].groupby("k").size().gt(0)
    pw = p[(p.day >= WEEK) & (p.day < HORIZON)]
    y["revenue"] = pw.groupby("k").usd.sum()
    y["buys_7_20"] = p[(p.day >= OFFER["days"][0]) & (p.day < OFFER["days"][1])].groupby("k").size().gt(0)
    y["idle_7_20"] = ~s[(s.day >= OFFER["days"][0]) & (s.day < OFFER["days"][1])].groupby("k").size().gt(0).reindex(range(n), fill_value=False)
    return y.fillna({"days_played": 0, "last_week": False, "revenue": 0.0, "buys_7_20": False}).astype(
        {"days_played": int, "last_week": bool, "revenue": float, "buys_7_20": bool})


def survival(f, n, as_of=40, idle=14):
    """Kaplan-Meier curves by day after install, as a team would draw them on
    day `as_of` of the simulation: observed (gone after `idle` idle days,
    censored where the rule can no longer decide), naive (every player gone after their
    last session so far), and true (the simulator's quits, over all 60 days)."""
    s, t = f["sessions"], f["truth"]
    first = t.first_day.values
    seen = s[s.day + first[s.k.values] < as_of]
    last = seen.groupby("k").day.max().reindex(range(n)).values
    known = first < as_of                               # installed by then
    horizon = as_of - first                             # days of data each player has
    # Gone if idle for `idle` days before the data ends. Otherwise censored at
    # the last day the rule could still have called them gone, which depends
    # only on when they installed (censoring at the last session would depend
    # on whether they quit, and bias the curve up).
    decide = horizon - 1 - idle
    obs_event = last <= decide
    obs_time = np.where(obs_event, last, decide)
    true_event = ~np.isnan(t.quit_day.values)
    true_time = np.where(true_event, t.quit_day.values, DAYS - first - 1)

    def km(time_, event, days=31):
        out, surv = [], 1.0
        for d in range(days):
            at_risk = (time_ >= d).sum()
            died = ((time_ == d) & event).sum()
            surv *= 1 - died / at_risk if at_risk else 1
            out.append(surv)
        return out
    k = known & (decide >= 0)                          # at least `idle` days of data
    return {"as_of_day": as_of, "installs": int(k.sum()),
            "observed": km(obs_time[k], obs_event[k]),
            "naive": km(last[k], np.ones(k.sum(), dtype=bool)),
            "true": km(true_time[k], true_event[k])}


def labels(f, active):
    """The churn label 'no session for N days from day 7', against the truth:
    how many of the players it calls churned had really quit by day 7."""
    s, t = f["sessions"], f["truth"].set_index("k")
    rows = []
    for nd in (3, 7, 14, 28):
        played = s[(s.day >= WEEK) & (s.day < WEEK + nd)].groupby("k").size()
        lab = ~pd.Series(active).isin(played.index)
        ids = np.array(active)[lab.values]
        quit = t.loc[ids, "quit_day"]
        rows.append({"days": nd, "labeled": int(lab.sum()), "share_labeled": round(float(lab.mean()), 4),
                     "precision": round(float((quit.notna() & (quit < WEEK)).mean()), 4),
                     "on_a_break": int((~(quit.notna() & (quit < WEEK))).sum())})
    return rows


def lift(y, score, share=0.1):
    top = score >= np.quantile(score, 1 - share)
    return float(y[top].mean() / y.mean())


def churn_models(x, y, truth, active, seed=14):
    """The churn label (no session on days 7 to 20) from week-1 features."""
    X = x.loc[active, FEATURES]
    lab = y.loc[active, "idle_7_20"].astype(int)
    q = truth.set_index("k").loc[active, "quit_day"]
    gone = (q.notna() & (q < OFFER["days"][1])).astype(int)
    tr, te = train_test_split(np.array(active), test_size=0.3, random_state=seed)
    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "boosted trees": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                                        random_state=seed),
    }
    res, scores = {}, {}
    for name, m in models.items():
        m.fit(X.loc[tr], lab.loc[tr])
        p = m.predict_proba(X.loc[te])[:, 1]
        res[name] = {"auc_label": round(roc_auc_score(lab.loc[te], p), 3),
                     "auc_true": round(roc_auc_score(gone.loc[te], p), 3),
                     "top_decile_lift": round(lift(lab.loc[te].values, p), 2)}
        scores[name] = p
    best = models["boosted trees"]
    p = scores["boosted trees"]
    deciles = pd.qcut(p, 10, labels=False, duplicates="drop")
    cal = pd.DataFrame({"d": deciles, "p": p, "label": lab.loc[te].values, "true": gone.loc[te].values}) \
        .groupby("d").mean().round(4)
    res["base_rate_label"] = round(float(lab.mean()), 4)
    res["base_rate_true"] = round(float(gone.mean()), 4)
    return res, best, cal, tr


def drivers(x, y, f_easy, f_hard, x_easy, x_hard, y_easy, y_hard, pop, seed=14):
    """Madden-style unique effects from an observational model of days played,
    against the true effect of making every level easier or harder."""
    X, target = x.loc[pop, FEATURES], y.loc[pop, "days_played"]
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(X, target)
    base = m.predict(X).mean()
    effects = {}
    for c in ["sessions", "active_days", "attempts", "win_rate", "first_try_share", "levels",
              "out_of_lives", "coin_refills", "purchases"]:
        sd = X[c].std()
        Xp = X.copy()
        Xp[c] = Xp[c] + sd
        effects[c] = {"sd": round(float(sd), 4), "per_sd": round(float(m.predict(Xp).mean() - base), 3)}
    out = {"unique_effects": effects, "arms": {}}
    # In-sample fit, as the Madden paper reported correlation.
    out["correlation"] = round(float(np.corrcoef(m.predict(X), target)[0, 1]), 3)
    for name, xa, ya in (("easier", x_easy, y_easy), ("harder", x_hard, y_hard)):
        d_win = float(xa.loc[pop, "win_rate"].mean() - X.win_rate.mean())
        Xp = X.copy()
        Xp["win_rate"] = (Xp.win_rate + d_win).clip(0, 1)
        out["arms"][name] = {
            "win_rate_change": round(d_win, 4),
            "model_says": round(float(m.predict(Xp).mean() - base), 3),
            "true_change": round(float(ya.loc[pop, "days_played"].mean() - target.mean()), 3),
            "true_last_week": round(float(ya.loc[pop, "last_week"].mean() - y.loc[pop, "last_week"].mean()), 4),
        }
    out["base_days_played"] = round(float(target.mean()), 3)
    out["base_win_rate"] = round(float(X.win_rate.mean()), 4)
    return out


def targeting(x, y, runs_y, effects, truth, active, seed=14):
    """Who should get the offer? A pilot on the earlier installs gives half of
    them the offer at random; the later installs are then targeted, 10% at a
    time, by different rules. Each rule's true effect is the average of the
    effects of the players it picks."""
    tr_all = truth.set_index("k")
    first = tr_all.first_day
    pilot = [k for k in active if first[k] <= PILOT_UNTIL]
    later = [k for k in active if first[k] > PILOT_UNTIL]
    X = x.loc[active, FEATURES]
    hgb = dict(max_iter=300, learning_rate=0.05, random_state=seed)

    def classifier(target):
        m = HistGradientBoostingClassifier(**hgb).fit(X.loc[pilot], target.loc[pilot])
        p = pd.Series(m.predict_proba(X.loc[later])[:, 1], index=later)
        return p, round(float(roc_auc_score(target.loc[later], p)), 3)
    churn, churn_auc = classifier(y.loc[active, "idle_7_20"].astype(int))
    back, back_auc = classifier((~y.loc[active, "idle_7_20"]).astype(int))
    # The pilot: half the earlier installs get the offer, chosen at random.
    rng = np.random.default_rng(seed)
    treated = pd.Series(rng.random(len(pilot)) < 0.5, index=pilot)
    seen = np.where(treated, runs_y["offer_1"].loc[pilot, "days_played"],
                    runs_y["base_1"].loc[pilot, "days_played"])
    seen = pd.Series(seen, index=pilot)
    t_ids, c_ids = treated[treated].index, treated[~treated].index
    m1 = HistGradientBoostingRegressor(**hgb).fit(X.loc[t_ids], seen.loc[t_ids])
    m0 = HistGradientBoostingRegressor(**hgb).fit(X.loc[c_ids], seen.loc[c_ids])
    uplift = pd.Series(m1.predict(X.loc[later]) - m0.predict(X.loc[later]), index=later)
    pilot_effect = float(seen.loc[t_ids].mean() - seen.loc[c_ids].mean())

    d_days, d_rev = effects.loc[later, "days_played"], effects.loc[later, "revenue"]
    n = int(round(TARGET_SHARE * len(later)))
    rules = {
        "everyone": pd.Index(later),
        "random": pd.Index(rng.choice(later, n, replace=False)),
        "highest churn risk": churn.nlargest(n).index,
        "highest churn risk among players likely to come back":
            churn.loc[back[back >= 0.5].index].nlargest(n).index,
        "highest predicted uplift": uplift.nlargest(n).index,
    }
    reason = tr_all.loc[later, "quit_reason"].fillna("still playing")
    res = {"pilot_players": len(pilot), "targeted_players": len(later),
           "pilot_effect_days": round(pilot_effect, 3),
           "churn_auc": churn_auc, "comes_back_auc": back_auc, "rules": {}}
    for name, ids in rules.items():
        r = reason.loc[ids]
        res["rules"][name] = {
            "players": int(len(ids)),
            "extra_days_per_player": round(float(d_days.loc[ids].mean()), 3),
            "extra_days_total": round(float(d_days.loc[ids].sum()), 1),
            "revenue_change_per_player": round(float(d_rev.loc[ids].mean()), 3),
            "already_gone": round(float(tr_all.loc[ids, "quit_day"].lt(WEEK).mean()), 4),
            "would_quit_from_boredom": round(float((r == "boredom").mean()), 4),
            "would_quit_from_frustration": round(float((r == "frustration").mean()), 4)}
    true_rank = d_days.rank(method="first")
    res["uplift_rank_corr"] = round(float(np.corrcoef(uplift.rank(), true_rank)[0, 1]), 3)
    for name, score in (("churn", churn), ("uplift", uplift)):
        dec = pd.qcut(score.rank(method="first"), 10, labels=False) + 1
        res[f"by_{name}_decile"] = pd.DataFrame({"decile": dec, "days": d_days}).groupby("decile") \
            .days.mean().round(4).to_dict()
    g = pd.DataFrame({"reason": reason.values, "d": d_days.values}).groupby("reason").d
    res["by_reason"] = {k: {"players": int(v), "extra_days": round(float(m), 3)}
                        for (k, v), m in zip(g.size().items(), g.mean().values)}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="retention.json")
    a = ap.parse_args()
    t0 = time.time()
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(a.installs, INSTALL_DAYS, np.random.default_rng(SEED))
    n = a.installs
    arms = [("base", {}), ("easier", {"shift": -SHIFT}), ("harder", {"shift": SHIFT})]
    for r in range(1, REPLICATES + 1):
        arms += [(f"base_{r}", {"replicate": r}), (f"offer_{r}", {"replicate": r, "offer": OFFER})]
    x, y = {}, {}
    for name, kw in arms:
        # Each run is reduced to its features and outcomes right away, so only
        # the base run's full tables stay in memory.
        t = time.time()
        fr = frames(players, simulate(players, levels, n, **kw), n)
        if name in ("base", "easier", "harder", "base_1"):
            x[name] = features(fr, n)
        y[name] = outcomes(fr, n)
        if name == "base":
            f = fr
        del fr
        print(f"  {name}: {time.time() - t:.0f} s", flush=True)
    same_week = int((x["base_1"][FEATURES] != x["base"][FEATURES]).any(axis=1).sum())
    effects = sum((y[f"offer_{r}"][["days_played", "revenue", "last_week"]].astype(float)
                   - y[f"base_{r}"][["days_played", "revenue", "last_week"]].astype(float))
                  for r in range(1, REPLICATES + 1)) / REPLICATES
    truth = f["truth"]
    full = truth.index[truth.first_day <= DAYS - HORIZON].tolist()       # 35 days of data
    s = f["sessions"]
    recent = s[(s.day >= 4) & (s.day < WEEK)].k.unique()
    active = sorted(set(full) & set(recent))

    res = {"installs": n, "players_with_35_days": len(full), "active_days_4_to_6": len(active),
           "survival": survival(f, n), "labels": labels(f, active)}
    res["churn"], model, cal, _ = churn_models(x["base"], y["base"], truth, active)
    res["drivers"] = drivers(x["base"], y["base"], None, None, x["easier"], x["harder"],
                             y["easier"], y["harder"], full)
    res["targeting"] = targeting(x["base"], y["base"], y, effects, truth, active)
    res["targeting"]["week_one_rows_changed_by_replicates"] = same_week
    res["targeting"]["replicates"] = REPLICATES
    res["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1) + "\n")
    cal.to_csv(OUT / a.out.replace(".json", "_calibration.csv"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
