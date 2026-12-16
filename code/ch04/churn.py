"""Chapter 4's first model: predict from a player's first day whether they'll
be gone on day 7, and grade it against the simulator's truth.

    python -m gemsim --installs 100000 --days 60 --out lake   # in sim/
    python code/ch04/churn.py lake                            # this script

Features come only from the raw events in lake/bronze, the way a real team
would build them. The label a real team can see is "not active on day 7".
The truth, in lake/truth, says whether the player had actually quit by then.
"""
import json
import pathlib
import sys

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = pathlib.Path(__file__).resolve().parents[2] / "out" / "ch04"


def bronze(name: str) -> str:
    return f"read_parquet('{LAKE}/bronze/{name}/*/*.parquet', hive_partitioning = true)"


FEATURES_SQL = f"""
WITH installs AS (
    SELECT install_id, client_ts AS install_ts, platform, country
    FROM {bronze('install')}
),
beats AS (  -- day-1 heartbeats, with a new session after a 30-minute gap
    SELECT h.install_id, h.client_ts,
           CASE WHEN lag(h.client_ts) OVER w IS NULL
                  OR h.client_ts - lag(h.client_ts) OVER w > INTERVAL 30 MINUTE
                THEN 1 ELSE 0 END AS new_session
    FROM {bronze('heartbeat')} h JOIN installs i USING (install_id)
    WHERE h.client_ts < i.install_ts + INTERVAL 1 DAY
    WINDOW w AS (PARTITION BY h.install_id ORDER BY h.client_ts)
),
day1_play AS (
    SELECT install_id, sum(new_session) AS sessions, count(*) AS minutes
    FROM beats GROUP BY install_id
),
day1_levels AS (
    SELECT e.install_id,
           count(*) AS attempts,
           count(*) FILTER (WHERE e.payload.result = 'win') AS wins,
           count(*) FILTER (WHERE e.payload.result <> 'win') AS losses,
           max(e.payload.level_id) AS max_level,
           avg(e.payload.moves_remaining) FILTER (WHERE e.payload.result = 'win') AS spare_moves
    FROM {bronze('level_end')} e JOIN installs i USING (install_id)
    WHERE e.client_ts < i.install_ts + INTERVAL 1 DAY
    GROUP BY e.install_id
),
day1_lives AS (
    SELECT l.install_id, count(*) FILTER (WHERE l.payload.lives_after = 0) AS out_of_lives
    FROM {bronze('lives_changed')} l JOIN installs i USING (install_id)
    WHERE l.server_ts < i.install_ts + INTERVAL 1 DAY
    GROUP BY l.install_id
),
day1_spend AS (
    SELECT p.install_id, sum(p.payload.price_usd_gross) AS spend
    FROM {bronze('purchase')} p JOIN installs i USING (install_id)
    WHERE p.server_ts < i.install_ts + INTERVAL 1 DAY
    GROUP BY p.install_id
),
day7 AS (  -- the label a team can see: any heartbeat on day 7 after install
    SELECT DISTINCT h.install_id
    FROM {bronze('heartbeat')} h JOIN installs i USING (install_id)
    WHERE h.client_ts >= i.install_ts + INTERVAL 7 DAY
      AND h.client_ts <  i.install_ts + INTERVAL 8 DAY
)
SELECT i.install_id, i.install_ts, i.platform, i.country,
       coalesce(p.sessions, 0) AS sessions, coalesce(p.minutes, 0) AS minutes,
       coalesce(l.attempts, 0) AS attempts, coalesce(l.wins, 0) AS wins,
       coalesce(l.losses, 0) AS losses, coalesce(l.max_level, 0) AS max_level,
       coalesce(l.spare_moves, 0) AS spare_moves,
       coalesce(v.out_of_lives, 0) AS out_of_lives, coalesce(s.spend, 0) AS spend,
       d.install_id IS NULL AS gone_day7
FROM installs i
LEFT JOIN day1_play p USING (install_id)
LEFT JOIN day1_levels l USING (install_id)
LEFT JOIN day1_lives v USING (install_id)
LEFT JOIN day1_spend s USING (install_id)
LEFT JOIN day7 d USING (install_id)
"""

NUMERIC = ["sessions", "minutes", "attempts", "wins", "losses", "max_level", "spare_moves", "out_of_lives", "spend"]


def main() -> None:
    con = duckdb.connect()
    df = con.execute(FEATURES_SQL).df()
    truth = pd.read_parquet(LAKE / "truth" / "players.parquet")
    truth = truth.rename(columns={"spend": "spend_trait"})
    traits = ["skill", "patience", "boredom_tolerance", "play_days", "sessions_per_day", "first_quit", "base_quit", "spend_trait"]
    df = df.merge(truth[["install_id", "quit_ts", "quit_reason"] + traits], on="install_id")
    df["install_ts"] = pd.to_datetime(df.install_ts, utc=True)
    df["quit_by_day7"] = df.quit_ts.notna() & (df.quit_ts < df.install_ts + pd.Timedelta(days=7))

    # Only installs whose day 7 has happened, split by install date like a real team.
    last = df.install_ts.max().normalize()
    df = df[df.install_ts < last - pd.Timedelta(days=8)].copy()
    cut = df.install_ts.quantile(0.7)
    train, test = df[df.install_ts <= cut], df[df.install_ts > cut]

    X = lambda d: pd.get_dummies(d[NUMERIC + ["platform"]], columns=["platform"], dtype=float)
    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "boosted trees": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=4),
    }
    results = {"installs": len(df), "train": len(train), "test": len(test),
               "observed_gone_day7": round(float(df.gone_day7.mean()), 4),
               "true_quit_by_day7": round(float(df.quit_by_day7.mean()), 4),
               # players who look gone on day 7 but haven't quit: they come back later
               "gone_but_not_quit": round(float((df.gone_day7 & ~df.quit_by_day7).mean() / df.gone_day7.mean()), 4),
               "models": {}}
    preds = {}
    for name, m in models.items():
        m.fit(X(train), train.gone_day7)
        p = m.predict_proba(X(test))[:, 1]
        preds[name] = p
        results["models"][name] = {
            "auc_observed_label": round(float(roc_auc_score(test.gone_day7, p)), 4),
            "auc_true_quit": round(float(roc_auc_score(test.quit_by_day7, p)), 4),
        }
    # The ceiling: a model that sees each player's hidden traits, which no real
    # team can, shows how much of day-7 quitting can be predicted at all.
    oracle = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=4)
    oracle.fit(train[traits], train.quit_by_day7)
    results["oracle_auc_true_quit"] = round(float(roc_auc_score(test.quit_by_day7, oracle.predict_proba(test[traits])[:, 1])), 4)
    # Deciles of predicted risk, with the observed and the true rate in each.
    t = test.assign(pred=preds["boosted trees"])
    t["decile"] = pd.qcut(t.pred.rank(method="first"), 10, labels=False) + 1
    dec = t.groupby("decile").agg(pred=("pred", "mean"), observed=("gone_day7", "mean"),
                                  truth=("quit_by_day7", "mean"), n=("pred", "size")).reset_index()
    results["deciles"] = dec.round(4).to_dict(orient="records")
    # What separates the riskiest decile: hidden traits by decile.
    results["traits_by_decile"] = t.groupby("decile")[["skill", "patience"]].mean().round(3).reset_index().to_dict(orient="records")
    # Retention as a team sees it (active on day n) and as it is (not quit yet),
    # for installs that have reached day 30.
    # Day n is the nth 24 hours after the install, so day 0 is the install day.
    seen = con.execute(f"""
        SELECT floor((epoch(h.client_ts) - epoch(i.client_ts)) / 86400)::INT AS day,
               count(DISTINCT h.install_id) AS active
        FROM {bronze('heartbeat')} h JOIN {bronze('install')} i USING (install_id)
        WHERE i.client_ts < (SELECT max(client_ts) FROM {bronze('install')}) - INTERVAL 1 DAY
          AND h.client_ts >= i.client_ts
        GROUP BY day ORDER BY day""").df()
    n_inst = con.execute(f"SELECT count(*) FROM {bronze('install')} WHERE client_ts < (SELECT max(client_ts) FROM {bronze('install')}) - INTERVAL 1 DAY").fetchone()[0]
    full = truth[truth.install_ts < truth.install_ts.max() - pd.Timedelta(days=1)]
    alive = [float(((full.quit_ts.isna()) | (full.quit_ts >= full.install_ts + pd.Timedelta(days=d))).mean()) for d in range(31)]
    ret = pd.DataFrame({"day": range(31)}).merge(seen, on="day", how="left").fillna(0)
    ret["observed"] = ret.active / n_inst
    ret["not_quit"] = alive
    results["retention"] = ret[["day", "observed", "not_quit"]].round(4).to_dict(orient="records")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps({k: v for k, v in results.items() if k not in ("deciles", "traits_by_decile", "retention")}, indent=1))


if __name__ == "__main__":
    main()
