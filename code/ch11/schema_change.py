"""Chapter 11: what two schema changes do to the pipeline.

Copies a lake's bronze (as hard links) and then rewrites `level_end` the
way a new client release would, for half of the installs (a staged
rollout, by install ID):

1. An additive change, from ADD_DAY on: the client starts sending the
   optional `hints_shown` field its contract already allows. Safe by the
   contract's rules, and the same `schema_version`.
2. A breaking change, from BREAK_DAY on: the client renames the result
   `win` to `won` and bumps `schema_version` to 2, as the rules require.

Then it measures what each does: whether silver keeps the new field when
bronze is read the way Chapter 8 first read it (with the first
file's schema) and the way it reads now (by name); how the daily
win rate moves when silver ignores the version; what the contract's
accepted-values test finds; and whether reading by version restores the
win rate exactly. These are simulated changes, not events the simulator
produces.

    python code/ch11/schema_change.py lake_messy
"""
import json
import os
import pathlib
import shutil
import sys

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "code" / "ch08")]
import pipeline  # noqa: E402

OUT = ROOT / "out" / "ch11"
ADD_DAY, BREAK_DAY = 35, 45   # arrival-day indexes, from the first day
ROLLOUT = 0.5                 # share of installs on the new client


def connect():
    con = pipeline.connect()
    con.execute("SET enable_progress_bar = false")
    return con


def link_copy(src: pathlib.Path, dst: pathlib.Path) -> None:
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src / "bronze", dst / "bronze", copy_function=os.link)


def rewrite(con, lake: pathlib.Path) -> dict:
    """Rewrites level_end partitions from ADD_DAY on, for the rollout."""
    folder = lake / "bronze" / "level_end"
    parts = sorted(folder.iterdir())
    new = f"(hash(install_id) % 1000) < {int(ROLLOUT * 1000)}"
    counts = {"hints_rows": 0, "v2_rows": 0, "v2_wins": 0}
    for i, part in enumerate(parts):
        if i < ADD_DAY:
            continue
        files = sorted(part.glob("*.parquet"))
        breaking = i >= BREAK_DAY
        result = (f"CASE WHEN {new} AND payload.result = 'win' THEN 'won' "
                  "ELSE payload.result END") if breaking else "payload.result"
        version = f"CASE WHEN {new} THEN 2 ELSE schema_version END" if breaking \
            else "schema_version"
        sql = f"""
          SELECT * REPLACE (
            {version} AS schema_version,
            struct_insert(
              struct_update(payload, result := {result}),
              hints_shown := CASE WHEN {new}
                THEN CAST(hash(event_id) % 4 AS INTEGER) END) AS payload)
          FROM read_parquet({[str(f) for f in files]})"""
        tmp = part / "rewritten.tmp"
        con.execute(f"COPY ({sql}) TO '{tmp}' (FORMAT parquet)")
        for f in files:
            f.unlink()          # a hard link: unlinking leaves the original intact
        tmp.rename(part / "part-0.parquet")
        c = con.execute(f"""SELECT count(*) FILTER (WHERE payload.hints_shown IS NOT NULL),
                                   count(*) FILTER (WHERE schema_version = 2),
                                   count(*) FILTER (WHERE payload.result = 'won')
                            FROM read_parquet('{part}/part-0.parquet')""").fetchall()[0]
        counts["hints_rows"] += c[0]
        counts["v2_rows"] += c[1]
        counts["v2_wins"] += c[2]
    counts["add_day"] = parts[ADD_DAY].name.split("=")[1]
    counts["break_day"] = parts[BREAK_DAY].name.split("=")[1]
    return counts


def silver(con, lake: pathlib.Path, by_name: bool) -> str:
    """Chapter 8's silver for level_end, reading bronze by name (as the
    pipeline does now) or with the first file's schema (as it first did)."""
    sql = pipeline.SILVER_EVENT
    if not by_name:
        sql = sql.replace(",\n                      union_by_name = true", "")
    out = lake / ("silver_by_name" if by_name else "silver_first_file") / "level_end"
    shutil.rmtree(out, ignore_errors=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    con.execute(sql.format(bronze=lake / "bronze" / "level_end", silver=out))
    return f"read_parquet('{out}/*/*.parquet', hive_partitioning = true)"


def win_rate(con, table: str, fix: bool, start: str) -> dict:
    """Daily win rate from silver; with the fix, version 2's 'won' is read
    as version 1's 'win'."""
    res = ("CASE WHEN schema_version >= 2 AND result = 'won' THEN 'win' "
           "ELSE result END") if fix else "result"
    rows = con.execute(f"""
        SELECT event_date >= DATE '{start}' AS after,
               avg((({res}) = 'win')::INT) AS win_rate
        FROM {table} GROUP BY ALL ORDER BY after""").fetchall()
    return {("after" if a else "before"): round(r, 4) for a, r in rows}


def dbt_contract_test(lake: pathlib.Path) -> dict:
    """Builds level_end with dbt and runs the tests generated from its
    contract (Chapter 11's dbt project), returning the ones that fail."""
    import subprocess
    project = ROOT / "code" / "ch11" / "dbt"
    db = OUT / "dbt" / f"{lake.name}.duckdb"
    db.unlink(missing_ok=True)
    env = {**os.environ, "GEM_DBT_DB": str(db)}
    subprocess.run(["dbt", "--no-use-colors", "--quiet", "build", "--select", "level_end", "--indirect-selection", "cautious",
                    "--project-dir", str(project), "--profiles-dir", str(project),
                    "--vars", json.dumps({"lake": str(lake)})],
                   env=env, capture_output=True, text=True)
    results = json.loads((OUT / "dbt" / "target" / "run_results.json").read_text())["results"]
    return {"tests": sum(r["unique_id"].startswith("test.") for r in results),
            "failed": {r["unique_id"].split(".")[2]: r.get("failures")
                       for r in results if r["status"] not in ("success", "pass")}}


def main(src: str) -> dict:
    src_lake = (ROOT / src).resolve()
    lake = src_lake.parent / (src_lake.name + "_schema")
    con = connect()
    link_copy(src_lake, lake)
    counts = rewrite(con, lake)

    pos, name = silver(con, lake, False), silver(con, lake, True)
    cols = lambda t: [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {t}").fetchall()]
    kept = {k: ("hints_shown" in cols(t)) for k, t in (("first_file", pos), ("by_name", name))}
    hints_in_silver = con.execute(
        f"SELECT count(hints_shown) FROM {name}").fetchall()[0][0]

    # The original lake's silver, for the true win rate.
    orig = silver(con, src_lake, True).replace("silver_by_name", "silver_by_name")
    contract = ["win", "out_of_moves", "storm", "stuck", "quit"]
    bad = con.execute(f"""SELECT count(*) FROM {name}
                          WHERE result NOT IN {tuple(contract)}""").fetchall()[0][0]
    dbt_failures = dbt_contract_test(lake)
    result = {
        "lake": lake.name, "rollout": ROLLOUT, **counts, "dbt": dbt_failures,
        "hints_shown_kept": kept, "hints_shown_in_silver": hints_in_silver,
        "contract_violations": bad,
        "win_rate_true": win_rate(con, orig, False, counts["break_day"]),
        "win_rate_ignoring_version": win_rate(con, name, False, counts["break_day"]),
        "win_rate_by_version": win_rate(con, name, True, counts["break_day"]),
    }
    # A backfill rebuilds the days since the break. What that reads at
    # 10 million daily players, from scale.py's estimate of a day's bronze.
    days = len(list((lake / "bronze" / "level_end").iterdir())) - BREAK_DAY
    scale = OUT / "scale_lake_ref.json"
    if scale.exists():
        big = json.loads(scale.read_text())["scaled"][-1]
        result["backfill"] = {
            "days": days, "dau": big["dau"],
            "parquet_gb": round(days * big["parquet_gb_per_day"]),
            "year_parquet_tb": big["parquet_tb_per_year"]}
    shutil.rmtree(src_lake / "silver_by_name", ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"schema_{src_lake.name}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else "lake_messy"), indent=1))
