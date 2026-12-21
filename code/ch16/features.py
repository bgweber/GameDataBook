"""Chapter 16: features written by the contracts, not by hand.

    python code/ch16/features.py                     # builds lake_ch16 first if it's missing
    python code/ch16/features.py --lake lake_ch16

The lake is the simulator's, with one difference: on day 20 the game ships a
daily reward (gemsim --daily-reward-day 20), a new server event that didn't
exist when anyone wrote a model. Nothing in this script names it.

1. Generate. Every feature is SQL generated from the event contracts in
   events/contracts/: a count of each event, and for each payload field, a
   sum and mean (numbers), a count per value (enums), or a count of true
   (booleans), over the 14 days before a snapshot date. An event with no
   data yet makes no features; one that appears does.
2. Store. Each feature definition is kept in a small feature store with the
   date it was first generated, and every snapshot joins features computed
   only from events that had arrived by its date (point in time).
3. Train. Two of AutoModel's propensities, a first purchase and churn (no
   session in the next 14 days), with the kinds of model BigQuery ML offers
   (logistic regression and boosted trees). A champion and a challenger are
   compared on the next snapshot, and the champion's scores are published to
   Chapter 7's game server.
4. The leak. The same models trained with features computed from all the
   events, including those after the snapshot, which is what skipping
   point-in-time correctness does.

Results go to out/ch16/features.json.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import time

import duckdb
import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch16"
WINDOW = 14                     # features look back 14 days
HORIZON = 14                    # labels look ahead 14 days
RELEASE_DAY = 20                # the daily reward ships on simulation day 20
SNAPSHOTS = [17, 31, 45]        # snapshot days: one before the release, two after
SKIP = {"install", "attribution", "account_linked", "experiment_exposure", "purchase_reversed"}
SKIP_FIELDS = {"level_id", "seed", "attempt_id", "level_config_version", "transaction_id", "price_local"}


def contracts():
    out = {}
    for f in sorted((ROOT / "events" / "contracts").glob("*.yaml")):
        c = yaml.safe_load(f.read_text())
        if not c.get("envelope"):
            out[c["event"]] = c
    return out


def definitions(cons, present):
    """Feature definitions, generated from the contracts for every event and
    field that has data. Each is (name, event, SQL aggregate over that
    event's rows). `present` maps each event with data to its payload's
    fields, so an optional field nobody sends yet makes no features."""
    defs = []
    for event, c in sorted(cons.items()):
        if event in SKIP or event not in present:
            continue
        defs.append((f"{event}__count", event, "count(*)"))
        for field, spec in (c.get("fields") or {}).items():
            if field in SKIP_FIELDS or field not in present[event]:
                continue
            col = f"payload.{field}"
            kind = spec.get("type")
            if kind in ("int", "float"):
                defs.append((f"{event}__{field}__sum", event, f"sum({col})"))
                defs.append((f"{event}__{field}__mean", event, f"avg({col})"))
            elif kind == "bool":
                defs.append((f"{event}__{field}__true", event, f"count(*) FILTER (WHERE {col})"))
            elif kind == "enum":
                seen = present[event][field] or set()
                for value in (spec.get("values") or {}):
                    if value not in seen:        # a value nobody has sent yet makes no feature
                        continue
                    defs.append((f"{event}__{field}__{value}", event,
                                 f"count(*) FILTER (WHERE {col} = '{value}')"))
    return defs


def present_events(con, lake, before, cons):
    """Events with at least one row that had arrived before `before`; for
    each, the payload fields in its files, and for enum fields, the values
    seen so far (other fields map to None)."""
    have = {}
    for d in (lake / "bronze").iterdir():
        n = con.execute(f"SELECT count(*) FROM read_parquet('{d}/*/*.parquet') WHERE server_ts < ?",
                        [before]).fetchone()[0]
        if not n:
            continue
        kind = con.execute(f"SELECT typeof(payload) FROM read_parquet('{d}/*/*.parquet') LIMIT 1").fetchone()[0]
        fields = {f.strip().split(" ")[0].strip('"'): None for f in kind[len("STRUCT("):-1].split(", ")}
        for field, spec in ((cons.get(d.name) or {}).get("fields") or {}).items():
            if field in fields and spec.get("type") == "enum":
                fields[field] = {r[0] for r in con.execute(
                    f"SELECT DISTINCT payload.{field} FROM read_parquet('{d}/*/*.parquet') WHERE server_ts < ?",
                    [before]).fetchall()}
        have[d.name] = fields
    return have


def snapshot_sql(lake, defs, start, as_of, point_in_time=True):
    """One query per event, joined on install_id: the feature vector."""
    parts = []
    for event in sorted({d[1] for d in defs}):
        cols = ", ".join(f"{sql} AS \"{name}\"" for name, ev, sql in defs if ev == event)
        cut = f"AND server_ts < TIMESTAMP '{as_of}'" if point_in_time else ""
        parts.append(f"""(SELECT install_id, {cols} FROM read_parquet('{lake}/bronze/{event}/*/*.parquet')
                          WHERE server_ts >= TIMESTAMP '{start}' {cut} GROUP BY install_id) AS "{event}" """)
    sql = "SELECT * FROM " + parts[0]
    for p in parts[1:]:
        sql += f" FULL OUTER JOIN {p} USING (install_id)"
    return sql


def labels(con, lake, as_of, end):
    """Who played in the window before as_of (the population), who comes back
    in the next HORIZON days, and who makes a first purchase in them."""
    q = f"""
    WITH active AS (SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/level_start/*/*.parquet')
                    WHERE client_ts >= TIMESTAMP '{as_of}' - INTERVAL {WINDOW} DAY AND client_ts < TIMESTAMP '{as_of}'),
         later AS (SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/level_start/*/*.parquet')
                   WHERE client_ts >= TIMESTAMP '{as_of}' AND client_ts < TIMESTAMP '{end}'),
         buyers_before AS (SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/purchase/*/*.parquet')
                           WHERE server_ts < TIMESTAMP '{as_of}'),
         buyers AS (SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/purchase/*/*.parquet')
                    WHERE server_ts >= TIMESTAMP '{as_of}' AND server_ts < TIMESTAMP '{end}')
    SELECT a.install_id, (l.install_id IS NULL)::INT AS churn,
           (bb.install_id IS NULL AND b.install_id IS NOT NULL)::INT AS first_purchase,
           (bb.install_id IS NULL)::INT AS never_paid
    FROM active a LEFT JOIN later l USING (install_id) LEFT JOIN buyers b USING (install_id)
    LEFT JOIN buyers_before bb USING (install_id)"""
    return con.execute(q).df()


def frame(con, lake, defs, day, sim_start, point_in_time=True):
    as_of = sim_start + pd.Timedelta(days=day)
    start = as_of - pd.Timedelta(days=WINDOW)
    end = as_of + pd.Timedelta(days=HORIZON)
    y = labels(con, lake, as_of.isoformat(), end.isoformat())
    x = con.execute(snapshot_sql(lake, defs, start.isoformat(), as_of.isoformat(), point_in_time)).df()
    d = y.merge(x, on="install_id", how="left").fillna(0.0)
    # Sorted, and columns in a fixed order, so the models see the same rows
    # in the same order on every run (the queries' order isn't guaranteed).
    keep = ["install_id", "churn", "first_purchase", "never_paid"]
    return d[keep + sorted(c for c in d.columns if c not in keep)].sort_values("install_id").reset_index(drop=True)


MODELS = {
    "logistic_reg": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, C=0.5)),
    "boosted_tree": lambda: HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=16),
}


def fit_score(train, test, feats, target):
    """Train each model on one snapshot, score the next; AUC on the next."""
    tr = train if target == "churn" else train[train.never_paid == 1]
    te = test if target == "churn" else test[test.never_paid == 1]
    out = {}
    for name, make in MODELS.items():
        m = make().fit(tr[feats].values, tr[target].values)
        p = m.predict_proba(te[feats].values)[:, 1]
        out[name] = {"auc": round(float(roc_auc_score(te[target], p)), 3), "model": m, "scores": p, "ids": te.install_id}
    return out


def build_lake(lake):
    subprocess.run([sys.executable, "-m", "gemsim", "--installs", "20000", "--sample", "0",
                    "--daily-reward-day", str(RELEASE_DAY), "--out", str(lake)], cwd=ROOT / "sim", check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lake", type=pathlib.Path, default=ROOT / "lake_ch16")
    a = ap.parse_args()
    t0 = time.time()
    if not (a.lake / "bronze").exists():
        build_lake(a.lake)
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    sim_start = pd.Timestamp("2026-01-05", tz="UTC")
    cons = contracts()

    # 1 and 2: the feature store, one generation per snapshot.
    store, frames, res = [], {}, {"snapshots": {}}
    for day in SNAPSHOTS:
        as_of = (sim_start + pd.Timedelta(days=day)).isoformat()
        defs = definitions(cons, present_events(con, a.lake, as_of, cons))
        known = {s["name"] for s in store}
        for name, ev, sql in defs:
            if name not in known:
                store.append({"name": name, "event": ev, "sql": sql, "first_day": day,
                              "version": hashlib.sha256(f"{ev}|{sql}".encode()).hexdigest()[:8]})
        frames[day] = frame(con, a.lake, defs, day, sim_start)
        new = [n for n, ev, _ in defs if n not in known] if known else []
        res["snapshots"][day] = {"date": as_of[:10], "events_with_data": len({d[1] for d in defs}),
                                 "features": len(defs), "new_features": new,
                                 "players": len(frames[day]), "churn_rate": round(float(frames[day].churn.mean()), 3),
                                 "first_purchase_rate": round(float(
                                     frames[day][frames[day].never_paid == 1].first_purchase.mean()), 4)}
    pd.DataFrame(store).to_parquet(OUT / "feature_store.parquet")
    res["feature_store"] = {"definitions": len(store),
                            "by_first_day": pd.Series([s["first_day"] for s in store]).value_counts().sort_index()
                            .astype(int).to_dict()}

    # 3: champion and challenger, before and after the release.
    def feats_of(day):
        return [c for c in frames[day].columns if "__" in c]
    res["models"] = {}
    pairs = [(17, 31), (31, 45)]           # train on one snapshot, test 14 days later (labels don't overlap)
    for tr_day, te_day in pairs:
        cols = feats_of(tr_day)
        te = frames[te_day].reindex(columns=frames[te_day].columns.union(cols), fill_value=0.0)
        for target in ("first_purchase", "churn"):
            r = fit_score(frames[tr_day], te, cols, target)
            res["models"][f"{target}_{tr_day}_to_{te_day}"] = {k: v["auc"] for k, v in r.items()}
    # The new event's features: trained after the release, with and without them.
    cols = feats_of(31)
    newf = [c for c in cols if "daily_reward" in c]     # the new event's features and the new coins reason
    old = [c for c in cols if c not in newf]
    te = frames[45]
    for target in ("churn", "first_purchase"):
        with_new = fit_score(frames[31], te, cols, target)["boosted_tree"]["auc"]
        without = fit_score(frames[31], te, old, target)["boosted_tree"]["auc"]
        res["models"][f"{target}_31_to_45_new_event"] = {"with": with_new, "without": without, "new_features": newf}

    # What the generator writes: the SQL for one event, kept for the chapter.
    ex = [d for d in definitions(cons, present_events(con, a.lake, (sim_start + pd.Timedelta(days=31)).isoformat(), cons))
          if d[1] == "level_end"]
    (OUT / "level_end_features.sql").write_text(
        snapshot_sql(a.lake, ex, "2026-01-22T00:00:00+00:00", "2026-02-05T00:00:00+00:00") + "\n")
    res["example_sql_features"] = [d[0] for d in ex]

    # Which features the churn model leans on (permutation importance on the
    # next snapshot), and a hand-built set for comparison.
    from sklearn.inspection import permutation_importance
    cols = feats_of(31)
    m = MODELS["boosted_tree"]().fit(frames[31][cols].values, frames[31].churn.values)
    te = frames[45]
    pi = permutation_importance(m, te[cols].values, te.churn.values, scoring="roc_auc", n_repeats=3,
                                random_state=16)
    imp = pd.Series(pi.importances_mean, index=cols).sort_values(ascending=False)
    res["importance_churn"] = {k: round(float(v), 4) for k, v in imp.head(10).items()}
    hand = ["heartbeat__count", "level_start__count", "level_end__result__win", "level_end__count",
            "purchase__count", "coins_changed__count", "lives_changed__reason__refill"]
    hand = [c for c in hand if c in cols]
    res["hand_built"] = {"features": hand,
                         "churn_auc": fit_score(frames[31], te, hand, "churn")["boosted_tree"]["auc"],
                         "first_purchase_auc": fit_score(frames[31], te, hand, "first_purchase")["boosted_tree"]["auc"]}

    # 4: the leak.
    defs = definitions(cons, present_events(con, a.lake, (sim_start + pd.Timedelta(days=31)).isoformat(), cons))
    leaky_tr = frame(con, a.lake, defs, 31, sim_start, point_in_time=False)
    leaky_te = frame(con, a.lake, defs, 45, sim_start, point_in_time=False)
    half = leaky_tr.install_id.map(lambda i: int(i[:2], 16) % 2 == 0)   # a holdout by install, as a team would split
    honest = frames[31]
    h_half = honest.install_id.map(lambda i: int(i[:2], 16) % 2 == 0)
    target = "churn"
    res["leak"] = {
        "target": target,
        "leaky_holdout_auc": fit_score(leaky_tr[half], leaky_tr[~half], feats_of(31), target)["boosted_tree"]["auc"],
        "honest_holdout_auc": fit_score(honest[h_half], honest[~h_half], feats_of(31), target)["boosted_tree"]["auc"],
        "leaky_model_live_auc": fit_score(leaky_tr, frames[45], feats_of(31), target)["boosted_tree"]["auc"],
        "honest_model_live_auc": fit_score(honest, frames[45], feats_of(31), target)["boosted_tree"]["auc"]}

    # Publish the champion's first-purchase scores to Chapter 7's game server.
    sys.path.insert(0, str(ROOT))
    from server.gemserver.app import Server
    import tempfile
    r = fit_score(frames[31], frames[45], feats_of(31), "first_purchase")
    champ = max(r, key=lambda k: r[k]["auc"])
    rows = [{"install_id": i, "score": round(float(s), 4)} for i, s in zip(r[champ]["ids"], r[champ]["scores"])]
    srv = Server(pathlib.Path(tempfile.mkdtemp()) / "lake")
    now = (sim_start + pd.Timedelta(days=45)).timestamp()
    code, body = srv.handle("POST", "/v1/admin/scores", {}, {"model": "first_purchase",
                                                            "model_version": f"{champ}-day45", "rows": rows}, now)
    low = sorted(rows, key=lambda x: x["score"])[0]
    _, look = srv.handle("GET", "/v1/scores", {"install_id": [low["install_id"]], "model": ["first_purchase"]}, {}, now)
    res["published"] = {"champion": champ, "rows": body.get("loaded"), "example_lookup": look,
                        "share_below_1pct": round(float(np.mean([x["score"] < 0.01 for x in rows])), 3)}
    res["seconds"] = round(time.time() - t0, 1)
    (OUT / "features.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
