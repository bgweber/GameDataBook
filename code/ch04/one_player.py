"""Chapter 4: one simulated player, as the events show them and as the truth knows them.

Picks a player who paid and later quit out of frustration (the first by
install time, so the pick is repeatable), then tells their story twice: from
the raw events in lake/bronze, which is all a real team would have, and from
lake/truth, which only the simulator knows.

    python code/ch04/one_player.py lake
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
    con.sql("SET TimeZone = 'UTC'")
    truth = f"read_parquet('{LAKE}/truth/players.parquet')"
    p = con.sql(f"""
        SELECT * FROM {truth}
        WHERE quit_reason = 'frustration' AND revenue_usd > 0 AND levels_cleared BETWEEN 15 AND 45
        ORDER BY install_ts LIMIT 1""").df().iloc[0]
    iid = p.install_id
    inst = con.sql(f"SELECT client_ts, platform, country FROM {bronze('install')} WHERE install_id = '{iid}'").fetchall()[0]
    attr = con.sql(f"SELECT payload.media_source, payload.is_organic FROM {bronze('attribution')} WHERE install_id = '{iid}'").fetchall()[0]
    ends = con.sql(f"""
        SELECT client_ts, payload.level_id AS level, payload.result AS result, payload.moves_used AS used
        FROM {bronze('level_end')} WHERE install_id = '{iid}' ORDER BY client_ts""").df()
    beats = con.sql(f"""
        SELECT date_diff('second', TIMESTAMPTZ '{inst[0]}', client_ts) / 86400.0 AS day
        FROM {bronze('heartbeat')} WHERE install_id = '{iid}' ORDER BY client_ts""").df()
    buys = con.sql(f"""
        SELECT date_diff('second', TIMESTAMPTZ '{inst[0]}', server_ts) / 86400.0 AS day,
               payload.product_id AS product, payload.price_usd_gross AS usd
        FROM {bronze('purchase')} WHERE install_id = '{iid}' ORDER BY server_ts""").df()
    days_played = sorted({int(d) for d in beats.day})
    wins = ends[ends.result == "win"]
    hardest = ends[ends.result != "win"].level.value_counts()
    last_level = int(ends.level.iloc[-1])
    tail = ends[ends.level == last_level]
    install_ts = inst[0]
    story = {
        "install_id": iid,
        "events": {
            "installed": str(install_ts), "platform": inst[1], "country": inst[2],
            "media_source": attr[0], "organic": bool(attr[1]),
            "attempts": len(ends), "wins": len(wins), "levels_cleared": int(wins.level.nunique()),
            "days_played": days_played, "n_days_played": len(days_played),
            "last_heartbeat_day": round(float(beats.day.max()), 2),
            "most_losses_level": int(hardest.index[0]), "most_losses": int(hardest.iloc[0]),
            "last_level": last_level, "last_level_attempts": len(tail),
            "last_level_losses": int((tail.result != "win").sum()),
            "purchases": [{"day": round(float(b.day), 2),
                           "product": b["product"], "usd": float(b.usd)} for _, b in buys.iterrows()],
            "revenue_usd": round(float(buys.usd.sum()), 2),
        },
        "truth": {
            "source": p.source, "skill": round(float(p.skill), 3), "learning": round(float(p.learning), 4),
            "patience": round(float(p.patience), 2), "boredom_tolerance": round(float(p.boredom_tolerance), 2),
            "spend": round(float(p.spend), 2), "sessions_per_day": round(float(p.sessions_per_day), 2),
            "quit_day": round((p.quit_ts - p.install_ts).total_seconds() / 86400, 2),
            "quit_reason": p.quit_reason, "levels_cleared": int(p.levels_cleared),
            "attempts": int(p.attempts), "revenue_usd": round(float(p.revenue_usd), 2),
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "one_player.json").write_text(json.dumps(story, indent=1) + "\n")
    print(json.dumps(story, indent=1))


if __name__ == "__main__":
    main()
