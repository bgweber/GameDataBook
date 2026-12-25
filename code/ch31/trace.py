"""Chapter 31: follow one event from the code that logs it to the metrics that read it.

    python code/ch31/trace.py lake                          # the reference trace
    python code/ch31/trace.py lake my_new_event             # your own hook

For each event, in order: the contract that defines it (Chapter 5), the
code that logs it (the simulator stands in for the game client, and the
game server's collector from Chapter 7), the rows it has in bronze and
silver (Chapter 8), the tables downstream of it in the lineage graph
(Chapter 10), and whether a gold table every metric reads (Chapter 9's
player_days) is among them. A hook isn't finished until the last step
says yes, since a dashboard, an alert, or a model can only see what
reaches a table it reads.

The reference trace is of two events: level_end, which runs end to end,
and daily_reward_claimed, Chapter 16's new feature, which stops at
silver. Writes out/ch31/trace.json.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import time

import duckdb
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "code" / "ch08"), str(ROOT / "code" / "ch09"), str(ROOT / "code" / "ch10")]
import lineage  # noqa: E402  (Chapter 10)
import metrics  # noqa: E402  (Chapter 9)

OUT = ROOT / "out" / "ch31"
CONTRACTS = ROOT / "events" / "contracts"
# Where the game logs events: the simulator (standing in for the client,
# which writes the lake), and the game server's collector.
CODE = [ROOT / "sim" / "gemsim", ROOT / "server" / "gemserver", ROOT / "engine" / "core" / "src", ROOT / "web" / "src"]
EVERY_METRIC = "gold.player_days"
DEFAULT = ["level_end", "daily_reward_claimed"]


def contract(event: str) -> dict | None:
    p = CONTRACTS / f"{event}.yaml"
    if not p.exists():
        return None
    c = yaml.safe_load(p.read_text(encoding="utf-8"))
    return {"path": str(p.relative_to(ROOT)).replace("\\", "/"), "version": c.get("version"),
            "tier": c.get("tier"), "source": c.get("source"), "owner": c.get("owner"),
            "fields": sorted((c.get("fields") or {}).keys())}


def emitters(event: str) -> list[str]:
    """Lines of game code that name the event as a string."""
    pat = re.compile(rf"""["']{re.escape(event)}["']""")
    hits = []
    for base in CODE:
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if f.suffix not in (".py", ".rs", ".ts") or not f.is_file():
                continue
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if pat.search(line):
                    hits.append(f"{str(f.relative_to(ROOT)).replace(chr(92), '/')}:{i}")
    return hits


def rows(con, lake: pathlib.Path, layer: str, table: str) -> int | None:
    d = lake / layer / table
    if not d.exists() or not any(d.rglob("*.parquet")):
        return None
    return int(con.execute(f"SELECT count(*) FROM read_parquet('{d.as_posix()}/**/*.parquet', "
                           "union_by_name=true)").fetchone()[0])


def trace(event: str, lake: pathlib.Path, graph: dict, con) -> dict:
    t0 = time.time()
    down = lineage.downstream(graph, f"bronze.{event}") if f"bronze.{event}" in graph["datasets"] else []
    gold = [d for d in down if d.startswith("gold.")]
    r = {"event": event, "contract": contract(event), "emitters": emitters(event),
         "bronze_rows": rows(con, lake, "bronze", event), "silver_rows": rows(con, lake, "silver", event),
         "downstream": down, "gold": gold, "reaches_metrics": EVERY_METRIC in down,
         "metrics": sorted(metrics.METRICS) if EVERY_METRIC in down else []}
    steps = [("contract", r["contract"] is not None), ("logged in code", bool(r["emitters"])),
             ("in bronze", bool(r["bronze_rows"])), ("in silver", bool(r["silver_rows"])),
             ("in gold", bool(gold)), ("read by the metrics", r["reaches_metrics"])]
    r["steps"] = [{"step": s, "ok": ok} for s, ok in steps]
    r["stops_after"] = next((steps[i - 1][0] for i, (_, ok) in enumerate(steps) if not ok and i), None) \
        if not all(ok for _, ok in steps) else None
    r["first_day"] = first_day(con, lake, event) if r["bronze_rows"] else None
    r["seconds"] = round(time.time() - t0, 2)
    return r


def first_day(con, lake: pathlib.Path, event: str) -> int:
    """The calendar day of the event's first row, counted from the first install."""
    q = "SELECT min(CAST({c} AS DATE)) FROM read_parquet('{d}/**/*.parquet', hive_partitioning=true)"
    a = con.execute(q.format(c="date", d=(lake / "bronze" / event).as_posix())).fetchone()[0]
    b = con.execute(q.format(c="date", d=(lake / "bronze" / "install").as_posix())).fetchone()[0]
    return (a - b).days


def main(argv: list[str]) -> None:
    lake = pathlib.Path(argv[0] if argv else "lake").resolve()
    events = argv[1:] or DEFAULT
    t0 = time.time()
    graph = lineage.build(lake)
    con = duckdb.connect()
    run = json.loads((lake / "run.json").read_text()) if (lake / "run.json").exists() else {}
    res = {"lake": lake.name, "installs": run.get("events", {}).get("install"),
           "events": [trace(e, lake, graph, con) for e in events], "metrics_total": len(metrics.METRICS)}
    res["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    name = "trace.json" if events == DEFAULT else f"trace_{'_'.join(events)}.json"
    (OUT / name).write_text(json.dumps(res, indent=1))
    for r in res["events"]:
        print(f"{r['event']}:")
        c = r["contract"]
        print(f"  contract   {c['path'] + ', v' + str(c['version']) + ', owner ' + str(c['owner']) if c else 'MISSING'}")
        print(f"  logged at  {', '.join(r['emitters']) or 'nowhere in the game code'}")
        print(f"  bronze     {r['bronze_rows']:,} rows" if r["bronze_rows"] else "  bronze     no rows")
        print(f"  silver     {r['silver_rows']:,} rows" if r["silver_rows"] else "  silver     no rows")
        print(f"  gold       {', '.join(r['gold']) or 'none'}")
        print(f"  metrics    {'all ' + str(len(r['metrics'])) + ' (via ' + EVERY_METRIC + ')' if r['reaches_metrics'] else 'none'}")
        print(f"  {'end to end' if not r['stops_after'] else 'stops after: ' + r['stops_after']}")
    print(f"Traced in {res['seconds']:.1f} s; results in {(OUT / name).relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
