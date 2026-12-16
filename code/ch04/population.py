"""Chapter 4: what the simulated population did, from the lake and its truth.

    python code/ch04/population.py lake

Writes out/ch04/population.json: event counts and the lake's size, the win
rate, how far players got, who paid, why and when they quit, and the check of
the attempts the bot played move by move against its win-rate table.
"""
import json
import pathlib
import sys

import duckdb

LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = pathlib.Path(__file__).resolve().parents[2] / "out" / "ch04"


def bronze(event: str) -> str:
    return f"read_parquet('{LAKE}/bronze/{event}/**/*.parquet', hive_partitioning=true)"


def main() -> None:
    con = duckdb.connect()
    events = {d.name: con.sql(f"SELECT count(*) FROM {bronze(d.name)}").fetchall()[0][0]
              for d in sorted((LAKE / "bronze").iterdir()) if d.is_dir()}
    size = sum(f.stat().st_size for f in (LAKE / "bronze").rglob("*.parquet"))
    truth = f"read_parquet('{LAKE}/truth/players.parquet')"
    t = con.sql(f"""
        SELECT count(*) AS installs,
               avg((revenue_usd > 0)::int) AS payer_share,
               avg(revenue_usd) AS revenue_per_install,
               median(levels_cleared) AS median_levels_cleared,
               avg((levels_cleared >= 50)::int) AS past_50,
               avg((quit_ts IS NOT NULL)::int) AS quit_by_end,
               avg(CASE WHEN quit_ts < install_ts + INTERVAL 1 DAY THEN 1 ELSE 0 END) AS quit_day0,
               median(skill) AS median_skill, avg(skill) AS mean_skill,
               median(patience) AS median_patience
        FROM {truth}""").df().iloc[0].to_dict()
    medians = {k: round(float(v), 4) for k, v in con.sql(f"""
        SELECT median(skill) AS skill, median(learning) AS learning, median(patience) AS patience,
               median(boredom_tolerance) AS boredom_tolerance, median(sessions_per_day) AS sessions_per_day,
               median(session_attempts) AS session_attempts, median(play_days) AS play_days,
               median(spend) AS spend, median(first_quit) AS first_quit, median(base_quit) AS base_quit
        FROM {truth}""").df().iloc[0].items()}
    reasons = dict(con.sql(f"""
        SELECT quit_reason, count(*) / sum(count(*)) OVER () FROM {truth}
        WHERE quit_reason IS NOT NULL GROUP BY 1 ORDER BY 2 DESC""").fetchall())
    by_source = con.sql(f"""
        SELECT source, count(*) AS installs, avg(skill) AS skill, avg((revenue_usd > 0)::int) AS payers,
               avg(revenue_usd) AS revenue_per_install,
               avg(CASE WHEN quit_ts IS NULL OR quit_ts > install_ts + INTERVAL 7 DAY THEN 1 ELSE 0 END) AS not_quit_d7
        FROM {truth} GROUP BY 1 ORDER BY 2 DESC""").df().round(4).to_dict("records")
    wins = con.sql(f"SELECT avg((payload.result = 'win')::int) FROM {bronze('level_end')}").fetchall()[0][0]
    results = dict(con.sql(f"""
        SELECT payload.result, count(*) / sum(count(*)) OVER () FROM {bronze('level_end')} GROUP BY 1""").fetchall())
    out = {
        "events": events, "events_total": sum(events.values()), "bronze_gb": round(size / 1e9, 2),
        "win_rate": round(wins, 4), "results": {k: round(v, 4) for k, v in results.items()},
        **{k: round(float(v), 4) for k, v in t.items()},
        "quit_reasons": {k: round(v, 4) for k, v in reasons.items()},
        "by_source": by_source, "trait_medians": medians,
    }
    rp = LAKE / "replays" / "replays.parquet"
    if rp.exists():
        r = con.sql(f"""
            SELECT count(*) AS played, avg(won::int) AS played_win_rate, avg(table_p_win) AS table_win_rate,
                   count(DISTINCT install_id) AS players, min(bot_skill) AS min_skill, max(bot_skill) AS max_skill
            FROM read_parquet('{rp}')""").df().iloc[0].to_dict()
        out["played"] = {k: round(float(v), 4) for k, v in r.items()}
        out["played"]["share_of_attempts"] = round(r["played"] / events["level_end"], 4)
        cal = LAKE / "replays" / "calibration.json"
        if cal.exists():
            out["played"]["calibration"] = json.loads(cal.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "population.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
