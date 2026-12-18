"""Chapter 11: what Gem Garden's lake would weigh at a studio's scale.

Measures, from a simulated lake, how many events and bytes one active
player produces in a day, as Parquet in bronze and as the JSON the client
and server send, and how bursty the traffic is within a day. Then scales
those rates to games with more daily players, and compares what a daily
pipeline run reads when it rebuilds everything with what it reads when it
rebuilds only a window of recent days (Chapter 8).

    python code/ch11/scale.py lake_ref
"""
import json
import pathlib
import sys

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch11"
SAMPLE = 20_000          # rows per event sampled to size the JSON
DAU_SCALES = [100_000, 1_000_000, 10_000_000]
WINDOW_DAYS = 3          # Chapter 8's rebuild window: today plus 3 days back


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute("SET enable_progress_bar = false")
    return con


def partition_bytes(bronze: pathlib.Path) -> dict[str, dict[str, int]]:
    """Bytes on disk per event and arrival date."""
    out: dict[str, dict[str, int]] = {}
    for ev in sorted(p for p in bronze.iterdir() if p.is_dir()):
        for part in sorted(ev.iterdir()):
            day = part.name.split("=", 1)[1]
            size = sum(f.stat().st_size for f in part.glob("*.parquet"))
            out.setdefault(ev.name, {})[day] = size
    return out


def json_bytes(con, bronze: pathlib.Path, ev: str) -> float:
    """Mean size of one event as a JSON message, from a sample."""
    return con.execute(f"""
        SELECT avg(strlen(to_json(t)::VARCHAR))
        FROM (SELECT * EXCLUDE (date)
              FROM read_parquet('{bronze / ev}/*/*.parquet',
                                hive_partitioning = true)
              USING SAMPLE {SAMPLE} ROWS) t""").fetchall()[0][0]


def main(lake: pathlib.Path) -> dict:
    lake = lake.resolve()
    bronze, gold = lake / "bronze", lake / "gold"
    con = connect()
    parts = partition_bytes(bronze)
    days = sorted({d for ev in parts.values() for d in ev})

    events = {}
    for ev in parts:
        rows = con.execute(
            f"SELECT count(*) FROM read_parquet('{bronze / ev}/*/*.parquet')"
        ).fetchall()[0][0]
        events[ev] = {"rows": rows,
                      "parquet_bytes": sum(parts[ev].values()),
                      "json_bytes_per_event": round(json_bytes(con, bronze, ev), 1)}
    total_rows = sum(e["rows"] for e in events.values())
    total_parquet = sum(e["parquet_bytes"] for e in events.values())
    total_json = sum(e["rows"] * e["json_bytes_per_event"] for e in events.values())

    # Active player-days: every install and day with play or a purchase.
    player_days = con.execute(
        f"SELECT count(*) FROM read_parquet('{gold}/player_days.parquet')"
    ).fetchall()[0][0]

    # Burstiness: events per minute on the busiest day, against that
    # day's average minute.
    peak = con.execute(f"""
        WITH m AS (
          SELECT date_trunc('minute', server_ts) AS minute, count(*) AS n
          FROM read_parquet('{bronze}/*/*/*.parquet', union_by_name = true)
          GROUP BY ALL),
        d AS (
          SELECT CAST(minute AS DATE) AS day, sum(n) AS n_day,
                 max(n) AS n_peak
          FROM m GROUP BY ALL)
        SELECT day, n_day, n_peak, n_peak / (n_day / 1440.0) AS ratio
        FROM d ORDER BY n_day DESC LIMIT 1""").fetchall()[0]
    peak_ratio = round(peak[3], 2)

    per_pd = {"events": total_rows / player_days,
              "parquet_bytes": total_parquet / player_days,
              "json_bytes": total_json / player_days}
    scaled = []
    for dau in DAU_SCALES:
        ev_day = per_pd["events"] * dau
        scaled.append({
            "dau": dau,
            "events_per_day": round(ev_day),
            "events_per_second_mean": round(ev_day / 86_400),
            "events_per_second_peak": round(ev_day / 86_400 * peak_ratio),
            "json_gb_per_day": round(per_pd["json_bytes"] * dau / 1e9, 2),
            "parquet_gb_per_day": round(per_pd["parquet_bytes"] * dau / 1e9, 2),
            "parquet_tb_per_year": round(per_pd["parquet_bytes"] * dau * 365 / 1e12, 2)})

    # A daily run on each simulated day: a full rebuild reads every bronze
    # partition so far; a windowed one reads only the last few days.
    by_day = [sum(parts[ev].get(d, 0) for ev in parts) for d in days]
    runs = []
    for i, d in enumerate(days):
        full = sum(by_day[: i + 1])
        window = sum(by_day[max(0, i - WINDOW_DAYS): i + 1])
        runs.append({"day": d, "full_bytes": full, "window_bytes": window})
    total_full = sum(r["full_bytes"] for r in runs)
    total_window = sum(r["window_bytes"] for r in runs)

    result = {
        "lake": lake.name,
        "days": len(days),
        "events": events,
        "total_events": total_rows,
        "total_parquet_bytes": total_parquet,
        "total_json_bytes": round(total_json),
        "json_to_parquet": round(total_json / total_parquet, 1),
        "player_days": player_days,
        "per_player_day": {k: round(v, 1) for k, v in per_pd.items()},
        "busiest_day": str(peak[0]), "busiest_day_events": peak[1],
        "peak_minute_events": peak[2], "peak_to_mean": peak_ratio,
        "scaled": scaled,
        "window_days": WINDOW_DAYS,
        "runs": runs,
        "run_bytes_full": total_full, "run_bytes_window": total_window,
        "full_to_window": round(total_full / total_window, 1),
        "last_day_full_to_window": round(runs[-1]["full_bytes"] / runs[-1]["window_bytes"], 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"scale_{lake.name}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


if __name__ == "__main__":
    r = main(ROOT / (sys.argv[1] if len(sys.argv) > 1 else "lake"))
    print(json.dumps({k: v for k, v in r.items() if k not in ("runs", "events")}, indent=1))
