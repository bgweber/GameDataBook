"""Chapter 8: Gem Garden's lake, from bronze to silver to gold, in DuckDB.

Bronze is what the collector (or the simulator) wrote: one folder per
event, partitioned by the date each event arrived. This script builds the
other two layers next to it, as Parquet:

    silver/<event>/     one row per event: duplicates removed, the
                        payload flattened into columns, and partitioned
                        by the date the event happened
    silver/sessions/    sessions derived from heartbeat gaps
    silver/attempts/    each level_start joined to its level_end
    gold/daily/         one row per day: installs, DAU, sessions,
                        attempts, wins, payers, revenue
    gold/levels/        one row per level: attempts, players, win rate
    gold/installs/      one row per install: where it came from and what
                        it did

Every layer is rebuilt from the one below it, so running it twice gives
the same tables, and a late or repeated event changes nothing once it has
landed. Run as a script it also measures how late events arrive and
checks gold against the simulator's ground truth:

    python code/ch08/pipeline.py lake
"""
import json
import pathlib
import shutil
import sys
import time

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch08"

SESSION_GAP_MIN = 30


def connect() -> duckdb.DuckDBPyConnection:
    """A DuckDB connection whose dates are UTC dates. DuckDB casts a
    timestamp to a date in the machine's time zone, so without this the
    same lake gives different days on different laptops."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    return con

# Silver for one event: the first copy of each event_id, the payload as
# columns, and when it happened. That's the client's clock, unless the
# event came from the server or the clock can't be right: ahead of the
# server, or more than 30 days behind it.
SILVER_EVENT = """
COPY (
  SELECT
    * EXCLUDE (payload, consent, date, event_ts),
    payload.*,
    consent.analytics AS analytics_consent,
    account_id IS NOT NULL AS signed_in,
    date AS arrival_date,
    event_ts,
    CAST(event_ts AS DATE) AS event_date
  FROM (
    SELECT *,
      CASE WHEN client_ts IS NULL
             OR client_ts > server_ts + INTERVAL 5 MINUTE
             OR client_ts < server_ts - INTERVAL 30 DAY
           THEN server_ts ELSE client_ts END AS event_ts
    FROM read_parquet('{bronze}/*/*.parquet',
                      hive_partitioning = true,
                      union_by_name = true)
  )
  QUALIFY row_number() OVER (
    PARTITION BY event_id ORDER BY server_ts) = 1
) TO '{silver}' (FORMAT parquet, PARTITION_BY (event_date))
"""

# Sessions: a gap of more than 30 minutes between heartbeats starts a new
# one (Chapter 5). A session lasts from its first heartbeat to one
# interval past its last.
SILVER_SESSIONS = """
COPY (
  WITH beats AS (
    SELECT install_id, client_ts, interval_s,
           analytics_consent,
           LAG(client_ts) OVER (
             PARTITION BY install_id ORDER BY client_ts) AS prev_ts
    FROM read_parquet('{silver}/heartbeat/*/*.parquet')
  ),
  numbered AS (
    SELECT *,
           SUM(CASE WHEN prev_ts IS NULL
                      OR client_ts - prev_ts > INTERVAL {gap} MINUTE
                    THEN 1 ELSE 0 END) OVER (
             PARTITION BY install_id ORDER BY client_ts
           ) AS session_number
    FROM beats
  )
  SELECT install_id, session_number,
         min(client_ts) AS start_ts,
         max(client_ts) AS last_beat_ts,
         count(*) AS heartbeats,
         (epoch(max(client_ts)) - epoch(min(client_ts))
           + any_value(interval_s)) / 60.0 AS minutes,
         bool_and(analytics_consent) AS analytics_consent,
         CAST(min(client_ts) AS DATE) AS event_date
  FROM numbered
  GROUP BY install_id, session_number
) TO '{silver}/sessions' (FORMAT parquet, PARTITION_BY (event_date))
"""

# Attempts: every start, with its end if there is one. A start with no
# end is an abandoned attempt, not a missing row.
SILVER_ATTEMPTS = """
COPY (
  SELECT s.install_id, s.attempt_id, s.level_id,
         s.attempt_number, s.client_ts AS start_ts,
         e.client_ts AS end_ts,
         COALESCE(e.result, 'abandoned') AS result,
         e.moves_used, e.moves_remaining, e.score,
         e.hammers_used, s.analytics_consent, s.signed_in,
         s.event_date
  FROM read_parquet('{silver}/level_start/*/*.parquet') s
  LEFT JOIN read_parquet('{silver}/level_end/*/*.parquet') e
    USING (attempt_id)
) TO '{silver}/attempts' (FORMAT parquet, PARTITION_BY (event_date))
"""

GOLD_DAILY = """
COPY (
  WITH installs AS (
    SELECT event_date, count(*) AS installs
    FROM read_parquet('{silver}/install/*/*.parquet')
    GROUP BY ALL),
  play AS (
    SELECT event_date,
           count(DISTINCT install_id) AS dau,
           count(*) AS sessions,
           round(sum(minutes), 2) AS minutes
    FROM read_parquet('{silver}/sessions/*/*.parquet')
    WHERE analytics_consent
    GROUP BY ALL),
  attempts AS (
    SELECT event_date, count(*) AS attempts,
           count(*) FILTER (WHERE result = 'win') AS wins
    FROM read_parquet('{silver}/attempts/*/*.parquet')
    WHERE analytics_consent
    GROUP BY ALL),
  money AS (
    SELECT event_date, count(*) AS purchases,
           count(DISTINCT install_id) AS payers,
           round(sum(price_usd_gross), 2) AS gross_usd
    FROM read_parquet('{silver}/purchase/*/*.parquet')
    GROUP BY ALL)
  SELECT event_date,
         COALESCE(installs, 0) AS installs,
         COALESCE(dau, 0) AS dau,
         COALESCE(sessions, 0) AS sessions,
         COALESCE(minutes, 0) AS minutes,
         COALESCE(attempts, 0) AS attempts,
         COALESCE(wins, 0) AS wins,
         COALESCE(purchases, 0) AS purchases,
         COALESCE(payers, 0) AS payers,
         COALESCE(gross_usd, 0) AS gross_usd
  FROM play
  FULL JOIN installs USING (event_date)
  FULL JOIN attempts USING (event_date)
  FULL JOIN money USING (event_date)
  ORDER BY event_date
) TO '{gold}/daily.parquet' (FORMAT parquet)
"""

GOLD_LEVELS = """
COPY (
  SELECT level_id,
         count(*) AS attempts,
         count(DISTINCT install_id) AS players,
         round(avg((result = 'win')::INT), 4) AS win_rate,
         round(avg((result = 'abandoned')::INT), 4)
           AS abandon_rate,
         round(avg(moves_used) FILTER (WHERE result = 'win'), 2)
           AS moves_to_win
  FROM read_parquet('{silver}/attempts/*/*.parquet')
  WHERE analytics_consent
  GROUP BY level_id
  ORDER BY level_id
) TO '{gold}/levels.parquet' (FORMAT parquet)
"""

GOLD_INSTALLS = """
COPY (
  WITH ids AS (
    -- Every install the client reported, plus any the server saw
    -- buy something without one: a player who declined analytics
    -- sends no install event, but their purchases still count.
    SELECT install_id, event_date AS install_date, platform, country
    FROM read_parquet('{silver}/install/*/*.parquet')
    UNION ALL
    SELECT install_id, NULL, any_value(platform), any_value(country)
    FROM read_parquet('{silver}/purchase/*/*.parquet')
    WHERE install_id NOT IN (
      SELECT install_id FROM read_parquet('{silver}/install/*/*.parquet'))
    GROUP BY install_id),
  att AS (
    SELECT install_id, count(*) AS attempts,
           count(DISTINCT level_id) FILTER (WHERE result = 'win')
             AS levels_cleared
    FROM read_parquet('{silver}/attempts/*/*.parquet')
    GROUP BY ALL),
  ses AS (
    SELECT install_id, count(*) AS sessions,
           count(DISTINCT event_date) AS days_active,
           max(event_date) AS last_active_date
    FROM read_parquet('{silver}/sessions/*/*.parquet')
    GROUP BY ALL),
  pay AS (
    SELECT install_id, count(*) AS purchases,
           round(sum(price_usd_gross), 2) AS gross_usd
    FROM read_parquet('{silver}/purchase/*/*.parquet')
    GROUP BY ALL)
  SELECT i.install_id, i.install_date, i.platform,
         i.country, a.media_source,
         COALESCE(a.is_organic, true) AS is_organic,
         COALESCE(ses.sessions, 0) AS sessions,
         COALESCE(ses.days_active, 0) AS days_active,
         ses.last_active_date,
         COALESCE(att.attempts, 0) AS attempts,
         COALESCE(att.levels_cleared, 0) AS levels_cleared,
         COALESCE(pay.purchases, 0) AS purchases,
         COALESCE(pay.gross_usd, 0) AS gross_usd
  FROM ids i
  LEFT JOIN read_parquet('{silver}/attribution/*/*.parquet') a
    USING (install_id)
  LEFT JOIN att USING (install_id)
  LEFT JOIN ses USING (install_id)
  LEFT JOIN pay USING (install_id)
) TO '{gold}/installs.parquet' (FORMAT parquet)
"""


def build(lake: pathlib.Path) -> dict:
    """Rebuilds silver and gold from bronze. Returns row counts."""
    lake = lake.resolve()
    bronze, silver, gold = lake / "bronze", lake / "silver", lake / "gold"
    for d in (silver, gold):
        shutil.rmtree(d, ignore_errors=True)
    gold.mkdir(parents=True)
    silver.mkdir()
    con = connect()
    counts = {}
    for ev in sorted(p.name for p in bronze.iterdir() if p.is_dir()):
        con.execute(SILVER_EVENT.format(bronze=bronze / ev, silver=silver / ev))
        counts[ev] = {
            "bronze": con.execute(f"SELECT count(*) FROM read_parquet('{bronze / ev}/*/*.parquet')").fetchone()[0],
            "silver": con.execute(f"SELECT count(*) FROM read_parquet('{silver / ev}/*/*.parquet')").fetchone()[0]}
    for sql in (SILVER_SESSIONS, SILVER_ATTEMPTS):
        con.execute(sql.format(silver=silver, gap=SESSION_GAP_MIN))
    for sql in (GOLD_DAILY, GOLD_LEVELS, GOLD_INSTALLS):
        con.execute(sql.format(silver=silver, gold=gold))
    for t in ("sessions", "attempts"):
        counts[t] = {"silver": con.execute(f"SELECT count(*) FROM read_parquet('{silver / t}/*/*.parquet')").fetchone()[0]}
    # The client's own count of sessions: one ID per app start.
    counts["sessions"]["client_session_ids"] = con.execute(
        f"SELECT count(DISTINCT client_session_id) FROM read_parquet('{silver}/heartbeat/*/*.parquet')").fetchone()[0]
    return counts


CLIENT_EVENTS = ("install", "heartbeat", "level_start", "level_end")


def lateness(lake: pathlib.Path) -> dict:
    """How late client events arrive: days between the date an event
    happened and the date it landed, and what a day's DAU looks like if
    the day is closed at midnight, before late events arrive."""
    silver = lake.resolve() / "silver"
    con = connect()
    union = " UNION ALL ".join(
        f"SELECT install_id, event_date, arrival_date FROM read_parquet('{silver / e}/*/*.parquet')"
        for e in CLIENT_EVENTS)
    con.execute(f"CREATE TABLE ev AS {union}")
    total = con.execute("SELECT count(*) FROM ev").fetchone()[0]
    by_days = dict(con.execute("""
        SELECT LEAST(arrival_date - event_date, 7) AS d, count(*)
        FROM ev GROUP BY 1 ORDER BY 1""").fetchall())
    # DAU as first reported (only events that landed by the end of their
    # own day) against the final count, for each day with play.
    days = con.execute("""
        SELECT event_date,
               count(DISTINCT install_id) AS final_dau,
               count(DISTINCT install_id)
                 FILTER (WHERE arrival_date = event_date) AS day0_dau,
               count(DISTINCT install_id)
                 FILTER (WHERE arrival_date <= event_date + 1)
                 AS day1_dau,
               count(DISTINCT install_id)
                 FILTER (WHERE arrival_date <= event_date + 3)
                 AS day3_dau
        FROM ev GROUP BY 1 ORDER BY 1""").df()
    days = days[days.final_dau > 0]
    out = {"client_events": int(total),
           "share_by_days_late": {str(int(k)): v / total for k, v in by_days.items()},
           "share_late": 1 - by_days.get(0, 0) / total}
    for k in ("day0", "day1", "day3"):
        under = 1 - days[f"{k}_dau"] / days.final_dau
        out[f"dau_undercount_{k}"] = {"mean": float(under.mean()), "max": float(under.max())}
    out["daily"] = [{"date": str(r.event_date), "final": int(r.final_dau), "day0": int(r.day0_dau),
                     "day1": int(r.day1_dau), "day3": int(r.day3_dau)} for r in days.itertuples()]
    return out


def check_truth(lake: pathlib.Path, truth: pathlib.Path) -> dict:
    """Gold against what the simulator knows: every install found, and
    attempts, levels cleared, and revenue per install as simulated."""
    con = connect()
    gold = lake.resolve() / "gold" / "installs.parquet"
    r = con.execute(f"""
        SELECT count(*) AS truth_installs,
               count(g.install_id) AS gold_installs,
               sum(t.attempts) AS truth_attempts,
               sum(g.attempts) AS gold_attempts,
               count(*) FILTER (WHERE t.levels_cleared
                                <> g.levels_cleared) AS cleared_mismatch,
               round(sum(t.revenue_usd), 2) AS truth_revenue,
               round(sum(g.gross_usd), 2) AS gold_revenue
        FROM read_parquet('{truth}') t
        LEFT JOIN read_parquet('{gold}') g USING (install_id)""").df()
    return {k: (float(v) if "revenue" in k else int(v)) for k, v in r.iloc[0].items()}


def gold_equal(a: pathlib.Path, b: pathlib.Path) -> dict:
    """Whether two lakes' gold tables hold exactly the same rows."""
    con = connect()
    out = {}
    for t in ("daily", "levels", "installs"):
        pa, pb = a.resolve() / "gold" / f"{t}.parquet", b.resolve() / "gold" / f"{t}.parquet"
        diff = con.execute(f"""
            SELECT count(*) FROM (
              (SELECT * FROM read_parquet('{pa}')
               EXCEPT ALL SELECT * FROM read_parquet('{pb}'))
              UNION ALL
              (SELECT * FROM read_parquet('{pb}')
               EXCEPT ALL SELECT * FROM read_parquet('{pa}')))""").fetchone()[0]
        out[t] = diff == 0
    return out


def main(argv: list[str]) -> None:
    lake = pathlib.Path(argv[0] if argv else "lake")
    t0 = time.time()
    counts = build(lake)
    secs = time.time() - t0
    result = {"lake": str(lake), "seconds": round(secs, 1), "rows": counts,
              "lateness": lateness(lake)}
    truth = lake / "truth" / "players.parquet"
    if truth.exists():
        result["truth"] = check_truth(lake, truth)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"pipeline_{lake.name}.json").write_text(json.dumps(result, indent=1))
    print(f"Built silver and gold for {lake} in {secs:.0f} s.")
    for ev, c in counts.items():
        if "bronze" in c:
            print(f"  {ev:15s} bronze {c['bronze']:>11,}  silver {c['silver']:>11,}")
        else:
            print(f"  {ev:15s} {'':18s} silver {c['silver']:>11,}")
    lt = result["lateness"]
    print(f"Client events landing after their day: {100 * lt['share_late']:.2f}%; "
          f"DAU closed at midnight is short by {100 * lt['dau_undercount_day0']['mean']:.2f}% "
          f"on average, {100 * lt['dau_undercount_day0']['max']:.2f}% at most.")
    if "truth" in result:
        t = result["truth"]
        print(f"Against the truth: {t['gold_installs']:,} of {t['truth_installs']:,} installs, "
              f"{t['gold_attempts']:,} of {t['truth_attempts']:,} attempts, "
              f"{t['cleared_mismatch']} installs with a different count of levels cleared, "
              f"${t['gold_revenue']:,.2f} of ${t['truth_revenue']:,.2f} revenue.")


if __name__ == "__main__":
    main(sys.argv[1:])
