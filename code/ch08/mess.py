"""Chapter 8: copy a lake's bronze layer and add the mess real phones make.

The simulator's events arrive within seconds and exactly once. Real ones
don't, so this writes a second lake with two kinds of mess added to the
client events (install, heartbeat, level_start, level_end):

- Offline sessions. A share of sessions is played offline, and all their
  events reach the server later, in one batch, after a delay drawn from a
  lognormal distribution (capped at two weeks; nothing is lost). Their
  server_ts moves; client_ts doesn't. Bronze is partitioned by arrival
  date, so they land in a later folder.
- Retries. A share of events is sent twice, the second copy a few seconds
  to a few minutes later, with the same event_id.

These are assumptions, not measurements, chosen to be plausible for a
mobile game; change them and rerun to see what the pipeline does. Server
events (purchases, coins, lives) are left as they are. The truth tables
are linked, not copied.

    python code/ch08/mess.py lake lake_messy
"""
import pathlib
import shutil
import sys

import duckdb
import numpy as np
import pandas as pd

OFFLINE_SHARE = 0.04       # of sessions
DELAY_MEDIAN_H = 6.0       # hours, for an offline session's batch
DELAY_SIGMA = 1.2          # lognormal spread: a long tail of days
DELAY_MAX_H = 24 * 14      # a phone sends its queue within two weeks
RETRY_SHARE = 0.01         # of client events, sent twice
SEED = 8

CLIENT_EVENTS = ("install", "heartbeat", "level_start", "level_end")


def mess(src: pathlib.Path, dst: pathlib.Path, seed: int = SEED) -> dict:
    src, dst = src.resolve(), dst.resolve()
    shutil.rmtree(dst, ignore_errors=True)
    (dst / "bronze").mkdir(parents=True)
    for extra in ("truth", "replays", "run.json"):
        if (src / extra).exists():
            (dst / extra).symlink_to(src / extra)
    rng = np.random.default_rng(seed)
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")

    # One delay per offline session, keyed by the client's session ID.
    sessions = con.execute(" UNION ".join(
        f"SELECT DISTINCT client_session_id AS sid FROM read_parquet('{src}/bronze/{e}/*/*.parquet')"
        for e in CLIENT_EVENTS) + " ORDER BY sid").df()
    offline = rng.random(len(sessions)) < OFFLINE_SHARE
    hours = np.exp(np.log(DELAY_MEDIAN_H) + DELAY_SIGMA * rng.standard_normal(len(sessions)))
    hours = np.minimum(hours, DELAY_MAX_H)
    delays = pd.DataFrame({"sid": sessions.sid[offline].values, "delay_s": hours[offline] * 3600.0})
    con.register("delays", delays)
    stats = {"sessions": len(sessions), "offline_sessions": int(offline.sum()),
             "delay_hours_p50": float(np.median(hours[offline])),
             "delay_hours_p99": float(np.quantile(hours[offline], 0.99))}

    for ev in sorted(p.name for p in (src / "bronze").iterdir() if p.is_dir()):
        out = dst / "bronze" / ev
        if ev not in CLIENT_EVENTS:
            shutil.copytree(src / "bronze" / ev, out)
            continue
        # Delays move server_ts and so the arrival folder. Retries are a
        # second copy of the same event a little later. Both use the event's own ID for their random
        # draws, so a rerun gives the same lake.
        con.execute(f"""
            CREATE OR REPLACE TABLE moved AS
            SELECT b.* EXCLUDE (date, server_ts),
                   b.server_ts + to_microseconds(
                     CAST(COALESCE(d.delay_s, 0) * 1e6 AS BIGINT))
                     AS server_ts
            FROM read_parquet('{src}/bronze/{ev}/*/*.parquet',
                              hive_partitioning = true) b
            LEFT JOIN delays d ON d.sid = b.client_session_id""")
        con.execute(f"""
            CREATE OR REPLACE TABLE retried AS
            SELECT * EXCLUDE (server_ts),
                   server_ts + to_microseconds(CAST(
                     1e6 * (2 + (hash(event_id || 'wait') % 300))
                     AS BIGINT)) AS server_ts
            FROM moved
            WHERE hash(event_id || '{seed}') % 10000
                  < {int(RETRY_SHARE * 10000)}""")
        out.mkdir()
        con.execute(f"""
            COPY (
              SELECT *, strftime(server_ts, '%Y-%m-%d') AS date
              FROM (SELECT * FROM moved
                    UNION ALL BY NAME SELECT * FROM retried)
            ) TO '{out}' (FORMAT parquet, PARTITION_BY (date))""")
        n_late = con.execute("""
            SELECT count(*) FROM moved
            WHERE CAST(server_ts AS DATE)
                  > CAST(COALESCE(client_ts, server_ts) AS DATE)""").fetchone()[0]
        n_retry = con.execute("SELECT count(*) FROM retried").fetchone()[0]
        stats[ev] = {"late": int(n_late), "retried": int(n_retry)}
    return stats


def main(argv: list[str]) -> None:
    src = pathlib.Path(argv[0] if argv else "lake")
    dst = pathlib.Path(argv[1] if len(argv) > 1 else f"{src}_messy")
    s = mess(src, dst)
    print(f"Copied {src}/bronze to {dst}/bronze: {s['offline_sessions']:,} of "
          f"{s['sessions']:,} sessions played offline, sent a median of "
          f"{s['delay_hours_p50']:.1f} hours late.")
    for ev in CLIENT_EVENTS:
        print(f"  {ev:12s} {s[ev]['late']:>9,} land after their day, {s[ev]['retried']:>7,} sent twice")


if __name__ == "__main__":
    main(sys.argv[1:])
