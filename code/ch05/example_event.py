"""Chapter 5: a real level_end event, from one attempt the simulator played
move by move on the engine.

Picks the first replayed attempt (by attempt_id) that was lost on a level
with a moss goal and fired a combo, reads its level_end from lake/bronze,
and adds the power-up fields by replaying the moves (attempt_summary.py).
As a check on the simulator's seq, it also counts this install's client
events up to and including this one, which should give the same number.

    python code/ch05/example_event.py lake
"""
import json
import pathlib
import sys

import duckdb
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from attempt_summary import summarize  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = ROOT / "out" / "ch05"
CLIENT_EVENTS = ["install", "heartbeat", "level_start", "level_end"]


def bronze(event: str) -> str:
    return f"read_parquet('{LAKE}/bronze/{event}/**/*.parquet', hive_partitioning=true)"


def main() -> None:
    con = duckdb.connect()
    con.sql("SET TimeZone = 'UTC'")
    rp = pd.read_parquet(LAKE / "replays" / "replays.parquet").sort_values("attempt_id")
    moss = {n for n in range(1, 51)
            if any(g["type"] == "clear_jelly" for g in json.loads(
                (ROOT / "engine" / "levels" / f"level_{n:03d}.json").read_text())["goals"])}
    pick = None
    for r in rp[(~rp.won) & rp.plays_like.isin(moss)].itertuples():
        level = (ROOT / "engine" / "levels" / f"level_{r.plays_like:03d}.json").read_text()
        fields, view = summarize(level, int(r.seed), json.loads(r.moves))
        if fields["combos"]:
            pick = (r, fields, view)
            break
    r, fields, view = pick
    row = con.sql(f"""
        SELECT * FROM {bronze('level_end')}
        WHERE install_id = '{r.install_id}' AND payload.attempt_id = '{r.attempt_id}'""").df().iloc[0]
    union = " UNION ALL ".join(f"SELECT client_ts FROM {bronze(e)} WHERE install_id = '{r.install_id}'"
                               for e in CLIENT_EVENTS)
    # Events logged in the same millisecond (a level_end and the next level_start) tie,
    # so count the strictly earlier events and add one for this event.
    counted = con.sql(f"SELECT count(*) FROM ({union}) WHERE client_ts < TIMESTAMPTZ '{row.client_ts}'").fetchall()[0][0] + 1
    payload = {k: (v.item() if hasattr(v, "item") else v) for k, v in row.payload.items()}
    payload["goals_remaining"] = {k: int(v) for k, v in payload["goals_remaining"].items() if v is not None}
    payload.update(fields)
    ts = lambda t: pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"  # noqa: E731
    event = {
        "event_id": row.event_id, "event_name": "level_end", "schema_version": int(row.schema_version),
        "client_ts": ts(row.client_ts), "seq": int(row.seq), "install_id": row.install_id,
        "account_id": None, "client_session_id": row.client_session_id, "app_version": row.app_version,
        "rules_version": int(row.rules_version), "platform": row.platform,
        "consent": {"analytics": True}, "payload": payload,
    }
    check = {"replayed_score": int(view["score"]), "lake_score": int(payload["score"]),
             "replayed_moves": int(view["moves_made"]), "lake_moves": int(payload["moves_used"]),
             "plays_like": int(r.plays_like), "seed": int(r.seed),
             "lake_seq": int(row.seq), "counted_seq": int(counted)}
    assert check["replayed_score"] == check["lake_score"] and check["replayed_moves"] == check["lake_moves"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "level_end_example.json").write_text(json.dumps(event, indent=2) + "\n")
    (OUT / "level_end_example_check.json").write_text(json.dumps(check, indent=1) + "\n")
    print(json.dumps(event, indent=2))
    print(check)


if __name__ == "__main__":
    main()
