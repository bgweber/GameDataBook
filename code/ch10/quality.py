"""Chapter 10: data quality checks between the layers of Gem Garden's lake.

A studio has no truth table, so its checks compare the layers with each
other and with the game's own definition. Each check here is a query
with an expected answer; a build that fails one stops before anyone reads
its tables. The checks:

- bronze to silver: every distinct event lands exactly once
- silver to gold: attempts, revenue, and installs add up across tables
- consent: no gameplay rows from players who declined analytics, and none
  sent after a player withdrew consent
- the level dictionary: every attempt's level is in the dictionary for
  its level_config_version, and the dictionary's move limit matches the
  one the game sent
- two sources: purchases come from the server and gameplay from the
  client, and every payer the client never reported is explained

    python code/ch10/quality.py lake_identity
    python code/ch10/quality.py lake_identity --stale-levels 40

--stale-levels builds the level dictionary from an older game definition
that had fewer hand-made levels, the mistake from the chapter's Madden
story. Writes out/ch10/quality_<lake>.json.
"""
import argparse
import json
import pathlib
import sys

import duckdb
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sim.gemsim.play import LATER_FROM  # noqa: E402

OUT = ROOT / "out" / "ch10"
CLIENT_GAMEPLAY = ("heartbeat", "level_start", "level_end")


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute("SET enable_progress_bar = false")
    return con


def level_dictionary(hand_made: int | None = None) -> pd.DataFrame:
    """The level dictionary for level_config_version 1, from the game's own
    definition (sim/data/levels.csv). Past the last hand-made level, the
    game replays earlier layouts in a loop, so level 51 plays like level
    26; the dictionary records which. hand_made overrides how many levels
    the definition had, to build a dictionary from an older build."""
    meta = pd.read_csv(ROOT / "sim" / "data" / "levels.csv").set_index("level_id")
    count = hand_made or len(meta)
    start = min(LATER_FROM, count // 2 + 1)
    span = count - start + 1
    ids = pd.Series(range(1, 5001), name="level_id")
    base = ids.where(ids <= count, start + (ids - count - 1) % span)
    return pd.DataFrame({"level_config_version": 1, "level_id": ids,
                         "plays_like": base,
                         "moves": base.map(meta.moves).values,
                         "tier": base.map(meta.tier).values})


def check(name, layers, observed, expected, detail="") -> dict:
    ok = observed == expected if not callable(expected) else expected(observed)
    return {"check": name, "layers": layers, "passed": bool(ok),
            "observed": observed,
            "expected": expected if not callable(expected) else detail,
            "detail": detail}


def run(lake: pathlib.Path, stale_levels: int | None = None) -> dict:
    con = connect()
    b, s, g = (f"{lake}/{x}" for x in ("bronze", "silver", "gold"))
    one = lambda q: con.execute(q).fetchall()[0][0]  # noqa: E731
    events = sorted(p.name for p in (lake / "bronze").iterdir() if p.is_dir())
    checks = []

    # Bronze to silver: each distinct event exactly once.
    for ev in events:
        distinct = one(f"SELECT count(DISTINCT event_id) FROM read_parquet('{b}/{ev}/*/*.parquet')")
        rows = one(f"SELECT count(*) FROM read_parquet('{s}/{ev}/*/*.parquet')")
        checks.append(check(f"{ev}: one row per event", "bronze>silver", rows, distinct))
    starts = one(f"SELECT count(*) FROM read_parquet('{s}/level_start/*/*.parquet')")
    checks.append(check("one attempt per level_start", "silver>silver",
                        one(f"SELECT count(*) FROM read_parquet('{s}/attempts/*/*.parquet')"), starts))

    # Silver to gold: the same totals, however they're cut.
    checks.append(check("attempts add up", "silver>gold",
                        one(f"SELECT sum(attempts) FROM '{g}/daily.parquet'"),
                        one(f"SELECT count(*) FROM read_parquet('{s}/attempts/*/*.parquet') WHERE analytics_consent")))
    revenue = one(f"SELECT round(sum(price_usd_gross), 2) FROM read_parquet('{s}/purchase/*/*.parquet')")
    checks.append(check("revenue adds up, daily", "silver>gold",
                        one(f"SELECT round(sum(gross_usd), 2) FROM '{g}/daily.parquet'"), revenue))
    checks.append(check("revenue adds up, per install", "silver>gold",
                        one(f"SELECT round(sum(gross_usd), 2) FROM '{g}/installs.parquet'"), revenue))
    if (lake / "gold" / "player_days.parquet").exists():
        checks.append(check("revenue adds up, player days", "gold>gold",
                            one(f"SELECT round(sum(gross_usd), 2) FROM '{g}/player_days.parquet'"), revenue))
    checks.append(check("one gold row per install", "silver>gold",
                        one(f"SELECT count(*) FROM '{g}/installs.parquet'"),
                        one(f"""SELECT count(*) FROM (
                              SELECT install_id FROM read_parquet('{s}/install/*/*.parquet')
                              UNION SELECT install_id FROM read_parquet('{s}/purchase/*/*.parquet'))""")))

    # Consent: no gameplay from players who declined.
    declined = sum(one(f"SELECT count(*) FROM read_parquet('{s}/{ev}/*/*.parquet') "
                       "WHERE NOT analytics_consent") for ev in CLIENT_GAMEPLAY)
    checks.append(check("no gameplay rows without consent", "silver", declined, 0))

    # Consent withdrawn: nothing sent after the request.
    req = lake / "requests" / "requests.parquet"
    if req.exists():
        con.execute(f"CREATE VIEW withdrawn AS SELECT install_id, received_ts FROM "
                    f"'{lake}/requests/resolved.parquet' WHERE kind = 'withdraw'")
        after = sum(one(f"SELECT count(*) FROM read_parquet('{s}/{ev}/*/*.parquet') e "
                        "JOIN withdrawn w USING (install_id) WHERE e.server_ts > w.received_ts")
                    for ev in CLIENT_GAMEPLAY)
        checks.append(check("no gameplay after consent is withdrawn", "silver", after, 0,
                            "events the server should have refused"))

    # The level dictionary, synced with the game definition.
    d = level_dictionary(stale_levels)
    con.register("dictionary", d)
    lv = con.execute(f"""
        SELECT count(*) AS attempts,
               count(*) FILTER (WHERE d.level_id IS NULL) AS missing,
               count(*) FILTER (WHERE d.moves <> a.moves_allowed) AS wrong_moves,
               count(DISTINCT a.level_id) FILTER (WHERE d.moves <> a.moves_allowed) AS wrong_levels
        FROM read_parquet('{s}/level_start/*/*.parquet') a
        LEFT JOIN dictionary d USING (level_config_version, level_id)""").df().iloc[0]
    checks.append(check("every level is in the dictionary", "silver+dictionary", int(lv.missing), 0))
    checks.append(check("dictionary moves match the game's", "silver+dictionary", int(lv.wrong_moves), 0,
                        f"{int(lv.wrong_levels)} levels, {lv.wrong_moves / lv.attempts:.1%} of attempts"))

    # Two sources: server purchases against client installs.
    unseen = con.execute(f"""
        SELECT count(DISTINCT p.install_id) AS payers,
               round(sum(p.price_usd_gross), 2) AS revenue,
               count(DISTINCT p.install_id) FILTER (WHERE p.analytics_consent) AS unexplained
        FROM read_parquet('{s}/purchase/*/*.parquet') p
        ANTI JOIN read_parquet('{s}/install/*/*.parquet') i USING (install_id)""").df().iloc[0]
    checks.append(check("every payer the client never reported declined analytics", "silver",
                        int(unseen.unexplained), 0,
                        f"{int(unseen.payers)} payers with no client install, ${unseen.revenue or 0:,.2f}"))

    late = con.execute(f"""
        SELECT avg((arrival_date > event_date + 1)::INT)
        FROM read_parquet('{s}/heartbeat/*/*.parquet')""").fetchall()[0][0]
    return {"lake": lake.name, "stale_levels": stale_levels,
            "passed": sum(c["passed"] for c in checks), "failed": sum(not c["passed"] for c in checks),
            "late_share_heartbeats": float(late),
            "dictionary": {"attempts": int(lv.attempts), "wrong_moves": int(lv.wrong_moves),
                           "wrong_levels": int(lv.wrong_levels)},
            "payers_without_client_install": int(unseen.payers),
            "revenue_without_client_install": float(unseen.revenue or 0),
            "revenue": float(revenue),
            "checks": checks}


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("lake", nargs="?", default="lake_identity")
    ap.add_argument("--stale-levels", type=int, default=None)
    a = ap.parse_args(argv)
    lake = pathlib.Path(a.lake).resolve()
    res = run(lake, a.stale_levels)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = lake.name + (f"_stale{a.stale_levels}" if a.stale_levels else "")
    (OUT / f"quality_{tag}.json").write_text(json.dumps(res, indent=1, default=str))
    for c in res["checks"]:
        print(("PASS " if c["passed"] else "FAIL ") + c["check"], "" if c["passed"] else
              f"(got {c['observed']}, expected {c['expected']}) {c['detail']}")
    print(f"{res['passed']} passed, {res['failed']} failed")


if __name__ == "__main__":
    main(sys.argv[1:])
