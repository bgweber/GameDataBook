"""Chapter 9: Gem Garden's core metrics, defined once, as code.

Every metric the dashboard, a notebook, or an alert reports comes from the
definitions in METRICS below, computed over one table, gold/player_days,
with one row per install per day it played. Change a definition here and
every report changes with it.

Run as a script, it builds player_days from Chapter 8's silver and gold
tables, then writes the metrics the dashboard reads to out/ch09/:

    daily.parquet        each metric by day, overall and by platform
    retention.parquet    day-N retention by install cohort and platform
    walk.parquet         the user walk: new, returning, reactivated, lapsed
    golden.json          golden-metric candidates, graded against the truth
    metrics.json         headline numbers, and the definitions themselves

    python code/ch09/metrics.py lake

Run Chapter 8's pipeline first (python code/ch08/pipeline.py lake).
"""
import json
import pathlib
import sys

import duckdb
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch09"

# Stores keep part of each purchase. A common rate is 30%, and 15% for
# small developers and subscriptions after a year; the book uses 30% as
# an assumption. Net revenue is what the studio receives.
STORE_FEE = 0.30
# Days whose numbers can still change as late events land (Chapter 8).
PROVISIONAL_DAYS = 3
RETENTION_DAYS = (1, 7, 30)

# One row per install per day played: a day with a heartbeat, or with a
# purchase. Every daily metric is a sum or a count over it, so DAU, ARPDAU, and the golden metric always agree on
# who was active.
PLAYER_DAYS = """
COPY (
  WITH h AS (
    SELECT install_id, event_date,
           sum(interval_s) / 60.0 AS minutes
    FROM read_parquet('{silver}/heartbeat/*/*.parquet')
    WHERE analytics_consent
    GROUP BY ALL),
  s AS (
    SELECT install_id, event_date, count(*) AS sessions
    FROM read_parquet('{silver}/sessions/*/*.parquet')
    WHERE analytics_consent
    GROUP BY ALL),
  a AS (
    SELECT install_id, event_date, count(*) AS attempts,
           count(*) FILTER (WHERE result = 'win') AS wins
    FROM read_parquet('{silver}/attempts/*/*.parquet')
    WHERE analytics_consent
    GROUP BY ALL),
  p AS (
    SELECT install_id, event_date, count(*) AS purchases,
           sum(price_usd_gross) AS gross_usd
    FROM read_parquet('{silver}/purchase/*/*.parquet')
    GROUP BY ALL),
  days AS (
    SELECT install_id, event_date FROM h
    UNION SELECT install_id, event_date FROM p)
  SELECT d.install_id, d.event_date, i.install_date,
         CAST(date_diff('day', i.install_date, d.event_date) AS INTEGER)
           AS day_n,
         i.platform, i.country, i.is_organic,
         COALESCE(s.sessions, 0) AS sessions,
         COALESCE(h.minutes, 0) AS minutes,
         COALESCE(a.attempts, 0) AS attempts,
         COALESCE(a.wins, 0) AS wins,
         COALESCE(p.purchases, 0) AS purchases,
         COALESCE(p.gross_usd, 0) AS gross_usd
  FROM days d
  JOIN read_parquet('{gold}/installs.parquet') i USING (install_id)
  LEFT JOIN h USING (install_id, event_date)
  LEFT JOIN s USING (install_id, event_date)
  LEFT JOIN a USING (install_id, event_date)
  LEFT JOIN p USING (install_id, event_date)
) TO '{gold}/player_days.parquet' (FORMAT parquet)
"""

# The metric definitions. Each is a SQL expression over player_days for
# one day (or one day and one group), with a label and a unit. The
# dashboard, notebooks, and alerts all read these, never their own copy.
METRICS = {
    "dau": {
        "label": "DAU",
        "sql": "count(DISTINCT install_id)",
        "unit": "players",
        "doc": "Installs that played that day (UTC): a heartbeat or a purchase.",
    },
    "new_installs": {
        "label": "New installs",
        "sql": "count(*) FILTER (WHERE day_n = 0)",
        "unit": "installs",
        "doc": "Installs whose first day it was.",
    },
    "gross_usd": {
        "label": "Gross revenue",
        "sql": "sum(gross_usd)",
        "unit": "USD",
        "doc": "What players paid, before store fees and refunds.",
    },
    "net_usd": {
        "label": "Net revenue",
        "sql": f"sum(gross_usd) * {1 - STORE_FEE}",
        "unit": "USD",
        "doc": f"Gross revenue less a {STORE_FEE:.0%} store fee.",
    },
    "arpdau": {
        "label": "ARPDAU",
        "sql": f"sum(gross_usd) * {1 - STORE_FEE}"
               " / count(DISTINCT install_id)",
        "unit": "USD",
        "doc": "Net revenue per daily active player.",
    },
    "payers": {
        "label": "Payers",
        "sql": "count(DISTINCT install_id) FILTER (WHERE purchases > 0)",
        "unit": "players",
        "doc": "Active players who bought something that day.",
    },
    "conversion": {
        "label": "Payer conversion",
        "sql": "count(DISTINCT install_id) FILTER (WHERE purchases > 0)"
               " / count(DISTINCT install_id)",
        "unit": "share",
        "doc": "Payers as a share of DAU.",
    },
    "arppu": {
        "label": "ARPPU",
        "sql": f"sum(gross_usd) * {1 - STORE_FEE} / NULLIF("
               "count(DISTINCT install_id) FILTER (WHERE purchases > 0), 0)",
        "unit": "USD",
        "doc": "Net revenue per paying player that day.",
    },
    "attempts_per_dau": {
        "label": "Level attempts per DAU",
        "sql": "sum(attempts) / count(DISTINCT install_id)",
        "unit": "attempts",
        "doc": "Gem Garden's golden metric: level attempts per active player.",
    },
    "minutes_per_dau": {
        "label": "Minutes per DAU",
        "sql": "sum(minutes) / count(DISTINCT install_id)",
        "unit": "minutes",
        "doc": "Minutes played per active player.",
    },
}


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    return con


def metric_query(names, by: str | None = None) -> str:
    """The one query every report uses: the named metrics by day, and by
    a column of player_days if `by` is given."""
    keys = "event_date" + (f", {by}" if by else "")
    cols = ",\n  ".join(f"{METRICS[n]['sql']} AS {n}" for n in names)
    return (f"SELECT {keys},\n  {cols}\nFROM player_days\n"
            f"GROUP BY {keys}\nORDER BY {keys}")


def build(lake: pathlib.Path) -> dict:
    lake = lake.resolve()
    silver, gold = lake / "silver", lake / "gold"
    con = connect()
    con.execute(PLAYER_DAYS.format(silver=silver, gold=gold))
    con.execute(f"CREATE VIEW player_days AS SELECT * FROM '{gold}/player_days.parquet'")
    last = con.execute("SELECT max(event_date) FROM player_days").fetchone()[0]
    OUT.mkdir(parents=True, exist_ok=True)

    # Daily metrics, overall and by platform, with MAU (a rolling 30-day
    # count, which isn't a sum over one day, so it's computed apart).
    names = list(METRICS)
    daily = con.execute(metric_query(names)).df()
    daily["platform"] = "all"
    by_platform = con.execute(metric_query(names, by="platform")).df()
    mau = con.execute("""
        SELECT d.event_date, count(DISTINCT p.install_id) AS mau
        FROM (SELECT DISTINCT event_date FROM player_days) d
        JOIN player_days p
          ON p.event_date BETWEEN d.event_date - 29 AND d.event_date
        GROUP BY 1""").df()
    daily = daily.merge(mau, on="event_date")
    daily["stickiness"] = daily.dau / daily.mau
    out = pd.concat([daily, by_platform], ignore_index=True)
    out["provisional"] = out.event_date > pd.Timestamp(last) - pd.Timedelta(days=PROVISIONAL_DAYS)
    out.to_parquet(OUT / "daily.parquet", index=False)

    # Day-N retention by install cohort: the share of a day's installs
    # active exactly N days later. Only cohorts old enough to have day N.
    ret = con.execute(f"""
        WITH cohort AS (
          SELECT install_date, platform, count(*) AS installs
          FROM '{gold}/installs.parquet' GROUP BY ALL),
        active AS (
          SELECT install_date, platform, day_n,
                 count(DISTINCT install_id) AS active
          FROM player_days WHERE day_n <= 30 GROUP BY ALL)
        SELECT c.install_date, c.platform, a.day_n, c.installs,
               a.active, a.active / c.installs AS retention
        FROM cohort c JOIN active a USING (install_date, platform)
        WHERE c.install_date + a.day_n <= DATE '{last}'
        ORDER BY 1, 2, 3""").df()
    ret.to_parquet(OUT / "retention.parquet", index=False)
    curve = con.execute(f"""
        WITH c AS (SELECT platform, install_date, count(*) AS n
                   FROM '{gold}/installs.parquet' GROUP BY ALL),
        k AS (SELECT platform, day_n, count(DISTINCT install_id) AS active
              FROM player_days
              WHERE install_date + 30 <= DATE '{last}' AND day_n <= 30
              GROUP BY ALL)
        SELECT k.platform, k.day_n,
               k.active / (SELECT sum(n) FROM c
                           WHERE c.platform = k.platform
                             AND install_date + 30 <= DATE '{last}')
                 AS retention
        FROM k ORDER BY 1, 2""").df()
    curve.to_parquet(OUT / "retention_curve.parquet", index=False)

    # The user walk: how yesterday's DAU became today's.
    walk = con.execute("""
        WITH d AS (SELECT DISTINCT install_id, event_date, day_n
                   FROM player_days),
        today AS (
          SELECT t.event_date,
                 count(*) FILTER (WHERE t.day_n = 0) AS new,
                 count(*) FILTER (WHERE t.day_n > 0 AND y.install_id
                                  IS NOT NULL) AS returning,
                 count(*) FILTER (WHERE t.day_n > 0 AND y.install_id
                                  IS NULL) AS reactivated
          FROM d t LEFT JOIN d y
            ON y.install_id = t.install_id
           AND y.event_date = t.event_date - 1
          GROUP BY 1),
        lapsed AS (
          SELECT y.event_date + 1 AS event_date, count(*) AS lapsed
          FROM d y LEFT JOIN d t
            ON t.install_id = y.install_id
           AND t.event_date = y.event_date + 1
          WHERE t.install_id IS NULL GROUP BY 1)
        SELECT today.*, COALESCE(lapsed.lapsed, 0) AS lapsed
        FROM today LEFT JOIN lapsed USING (event_date)
        ORDER BY 1""").df()
    walk.to_parquet(OUT / "walk.parquet", index=False)

    result = {"lake": str(lake), "last_day": str(last),
              "store_fee": STORE_FEE, "provisional_days": PROVISIONAL_DAYS,
              "definitions": {k: {kk: v[kk] for kk in ("label", "unit", "doc", "sql")}
                              for k, v in METRICS.items()}}
    result["checks"] = checks(con, gold, lake)
    result["golden"] = golden(con, lake)
    full = daily[daily.event_date <= daily.event_date.max() - pd.Timedelta(days=PROVISIONAL_DAYS)]
    peak = daily.loc[daily.dau.idxmax()]
    day30 = daily[daily.event_date == daily.event_date.min() + pd.Timedelta(days=29)].iloc[0]
    result["headline"] = {
        "peak_dau": int(peak.dau), "peak_dau_date": str(peak.event_date),
        "day30": {k: float(day30[k]) for k in
                  ("dau", "mau", "stickiness", "arpdau", "conversion", "arppu", "attempts_per_dau",
                   "minutes_per_dau", "net_usd")},
        "mean_arpdau": float((full.net_usd.sum()) / full.dau.sum()),
        "retention": {p: {f"d{n}": float(curve[(curve.platform == p) & (curve.day_n == n)].retention.iloc[0])
                          for n in RETENTION_DAYS}
                      for p in sorted(curve.platform.unique())},
    }
    walk_day = walk[walk.event_date == day30.event_date].iloc[0]
    prev = daily[daily.event_date == day30.event_date - pd.Timedelta(days=1)].iloc[0]
    result["headline"]["walk_day30"] = {
        "date": str(walk_day.event_date.date()), "dau_before": int(prev.dau),
        "lapsed": int(walk_day.lapsed), "new": int(walk_day.new),
        "reactivated": int(walk_day.reactivated), "returning": int(walk_day.returning),
        "dau_after": int(day30.dau)}
    (OUT / "metrics.json").write_text(json.dumps(result, indent=1, default=str))
    return result


def checks(con, gold, lake) -> dict:
    """The walk must add up, and revenue and installs must match the
    lake and the simulator's truth."""
    walk_ok = con.execute("""
        WITH d AS (SELECT event_date, count(DISTINCT install_id) AS dau
                   FROM player_days GROUP BY 1)
        SELECT count(*) FROM d t JOIN d y ON y.event_date = t.event_date - 1
        JOIN (SELECT * FROM '""" + str(OUT / "walk.parquet") + """') w
          ON w.event_date = t.event_date
        WHERE y.dau - w.lapsed + w.new + w.reactivated <> t.dau""").fetchone()[0] == 0
    out = {"walk_adds_up": bool(walk_ok)}
    truth = lake / "truth" / "players.parquet"
    if truth.exists():
        r = con.execute(f"""
            SELECT (SELECT round(sum(gross_usd), 2) FROM player_days),
                   (SELECT round(sum(revenue_usd), 2) FROM '{truth}'),
                   (SELECT count(*) FROM player_days WHERE day_n = 0),
                   (SELECT count(*) FROM '{truth}')""").fetchone()
        out.update({"gross_usd": float(r[0]), "truth_revenue": float(r[1]),
                    "installs_active_day0": int(r[2]), "truth_installs": int(r[3])})
    return out


def auc(score: np.ndarray, label: np.ndarray) -> float:
    """Area under the ROC curve, from ranks (ties share a rank)."""
    ranks = pd.Series(score).rank().to_numpy()
    pos = label.astype(bool)
    n1, n0 = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def golden(con, lake: pathlib.Path) -> dict:
    """Candidate golden metrics, each measured over an install's first
    week, graded by how well it picks out the players the simulator says
    were still playing 30 days after installing."""
    truth = lake / "truth" / "players.parquet"
    if not truth.exists():
        return {}
    df = con.execute(f"""
        SELECT t.install_id,
               COALESCE((epoch(t.quit_ts) - epoch(t.install_ts)) / 86400.0
                        >= 30, true) AS still_playing,
               COALESCE(sum(p.attempts), 0) AS attempts,
               COALESCE(sum(p.wins), 0) AS levels_cleared,
               COALESCE(sum(p.minutes), 0) AS minutes,
               COALESCE(sum(p.sessions), 0) AS sessions,
               count(p.install_id) AS session_days,
               COALESCE(sum(p.gross_usd), 0) AS revenue
        FROM '{truth}' t
        LEFT JOIN player_days p
          ON p.install_id = t.install_id AND p.day_n BETWEEN 0 AND 6
        WHERE CAST(t.install_ts AS DATE) + 30 <= (SELECT max(event_date) FROM player_days)
        GROUP BY ALL""").df()
    y = df.still_playing.to_numpy()
    cands = {"session_days": "Session days", "attempts": "Level attempts",
             "levels_cleared": "Levels cleared", "minutes": "Minutes played",
             "sessions": "Sessions", "revenue": "Revenue"}
    res = {"installs": int(len(df)), "still_playing_share": float(y.mean()),
           "auc": {k: auc(df[k].to_numpy(), y) for k in cands}, "labels": cands}
    return res


def main(argv: list[str]) -> None:
    lake = pathlib.Path(argv[0] if argv else "lake")
    r = build(lake)
    h = r["headline"]
    print(f"Metrics for {lake} through {r['last_day']} (the last {PROVISIONAL_DAYS} days provisional).")
    d = h["day30"]
    print(f"  day 30: DAU {d['dau']:,.0f}, MAU {d['mau']:,.0f} (DAU/MAU {d['stickiness']:.2f}), "
          f"ARPDAU ${d['arpdau']:.3f}, conversion {d['conversion']:.2%}, ARPPU ${d['arppu']:.2f}")
    print(f"  golden metric: {d['attempts_per_dau']:.1f} level attempts per DAU")
    for p, v in h["retention"].items():
        print(f"  retention {p:8s} D1 {v['d1']:.1%}  D7 {v['d7']:.1%}  D30 {v['d30']:.1%}")
    w = h["walk_day30"]
    print(f"  user walk into {w['date']}: {w['dau_before']:,} - {w['lapsed']:,} lapsed + {w['new']:,} new "
          f"+ {w['reactivated']:,} reactivated = {w['dau_after']:,}")
    c = r["checks"]
    print(f"  checks: walk adds up {c['walk_adds_up']}; revenue ${c.get('gross_usd', 0):,.2f} "
          f"against ${c.get('truth_revenue', 0):,.2f} in the truth")
    if r["golden"]:
        g = r["golden"]
        print(f"  golden-metric candidates, first week against still playing at day 30 "
              f"({g['installs']:,} installs):")
        for k, v in sorted(g["auc"].items(), key=lambda kv: -kv[1]):
            print(f"    {g['labels'][k]:16s} AUC {v:.3f}")


if __name__ == "__main__":
    main(sys.argv[1:])
