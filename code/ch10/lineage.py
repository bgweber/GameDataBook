"""Chapter 10: lineage for Gem Garden's lake, read from the pipeline's SQL.

Nobody draws this graph by hand. The script parses every job's SQL from
Chapters 8 and 9 with sqlglot, takes the tables each job reads
(read_parquet) and the table it writes (COPY ... TO), and records one
OpenLineage run event per job. Given a lake, it adds each table's schema
and flags the tables that carry a player identifier, which is the list a
deletion has to visit.

    python code/ch10/lineage.py lake_identity

Writes out/ch10/lineage.json: the jobs, the datasets, and the edges, plus
out/ch10/openlineage/<job>.json, one run event per job.
"""
import datetime as dt
import json
import pathlib
import sys
import uuid

import duckdb
import sqlglot
from sqlglot import exp

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "code" / "ch08"), str(ROOT / "code" / "ch09")]
import pipeline  # noqa: E402  (Chapter 8)
import metrics   # noqa: E402  (Chapter 9)

OUT = ROOT / "out" / "ch10"
NAMESPACE = "gem-garden-lake"
IDENTIFIERS = ("install_id", "account_id", "mmp_device_id")

# The lake's other stores. The simulator writes them, not the pipeline,
# so no SQL mentions them, and lineage from SQL alone can't see them.
OUTSIDE_SQL = {"replays.replays": "replays/replays.parquet"}


def jobs(events: list[str]) -> list[tuple[str, str]]:
    """(job name, SQL) for every job, with paths filled in."""
    paths = {"silver": "lake/silver", "gold": "lake/gold",
             "gap": pipeline.SESSION_GAP_MIN}
    out = [(f"silver_{ev}", pipeline.SILVER_EVENT.format(
        bronze=f"lake/bronze/{ev}", silver=f"lake/silver/{ev}"))
        for ev in events]
    for name in ("SILVER_SESSIONS", "SILVER_ATTEMPTS", "GOLD_DAILY",
                 "GOLD_LEVELS", "GOLD_INSTALLS"):
        out.append((name.lower(), getattr(pipeline, name).format(**paths)))
    out.append(("gold_player_days", metrics.PLAYER_DAYS.format(**paths)))
    return out


def dataset(path: str) -> str:
    """'lake/silver/sessions/*/*.parquet' -> 'silver.sessions'."""
    parts = [p for p in path.split("/")[1:] if "*" not in p]
    return ".".join([parts[0], parts[1].removesuffix(".parquet")])


def edges(sql: str) -> tuple[list[str], str]:
    """The tables a COPY job reads and the one it writes."""
    tree = sqlglot.parse_one(sql, read="duckdb")
    reads = sorted({dataset(f.expressions[0].name)
                    for f in tree.find_all(exp.ReadParquet)})
    return reads, dataset(tree.args["files"][0].name)


def schema(lake: pathlib.Path, name: str) -> list[tuple[str, str]]:
    layer, table = name.split(".")
    files = OUTSIDE_SQL.get(name)
    path = lake / (files or f"{layer}/{table}")
    glob = str(path) if path.suffix else (
        f"{path}.parquet" if (lake / layer / f"{table}.parquet").exists() else f"{path}/*/*.parquet")
    if not (path.exists() or pathlib.Path(glob).exists()):
        return []
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    rows = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{glob}')").fetchall()
    return [(r[0], r[1]) for r in rows]


def carries_ids(cols: list[tuple[str, str]]) -> list[str]:
    """Identifier columns, including fields inside a struct like payload."""
    found = []
    for name, typ, *_ in cols:
        if name in IDENTIFIERS:
            found.append(name)
        found += [f"{name}.{i}" for i in IDENTIFIERS if f"{i} VARCHAR" in typ]
    return found


def run_event(job: str, reads, writes, schemas, sql: str) -> dict:
    """One OpenLineage RunEvent, with the SQL and each output's schema."""
    def ds(name, out=False):
        d = {"namespace": NAMESPACE, "name": name}
        if out and schemas.get(name):
            d["facets"] = {"schema": {"fields": [
                {"name": c, "type": t} for c, t in schemas[name]]}}
        return d
    return {
        "eventType": "COMPLETE",
        "eventTime": dt.datetime.now(dt.timezone.utc).isoformat(),
        "producer": "https://github.com/bgweber/GameDataBook/code/ch10",
        "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent",
        "run": {"runId": str(uuid.uuid5(uuid.NAMESPACE_URL, job))},
        "job": {"namespace": NAMESPACE, "name": job,
                "facets": {"sql": {"query": " ".join(sql.split())}}},
        "inputs": [ds(r) for r in reads],
        "outputs": [ds(writes, out=True)],
    }


def build(lake: pathlib.Path) -> dict:
    events = sorted(p.name for p in (lake / "bronze").iterdir() if p.is_dir())
    graph = {"jobs": [], "datasets": {}}
    for name, sql in jobs(events):
        reads, writes = edges(sql)
        graph["jobs"].append({"job": name, "reads": reads, "writes": writes})
    names = sorted({d for j in graph["jobs"] for d in j["reads"] + [j["writes"]]} | set(OUTSIDE_SQL))
    schemas = {n: schema(lake, n) for n in names}
    for n in names:
        graph["datasets"][n] = {"layer": n.split(".")[0],
                                "identifiers": carries_ids(schemas[n]),
                                "from_sql": n not in OUTSIDE_SQL}
    (OUT / "openlineage").mkdir(parents=True, exist_ok=True)
    for (name, sql), j in zip(jobs(events), graph["jobs"]):
        ev = run_event(name, j["reads"], j["writes"], schemas, sql)
        (OUT / "openlineage" / f"{name}.json").write_text(json.dumps(ev, indent=1))
    return graph


def downstream(graph: dict, start: str) -> list[str]:
    """Every dataset built, directly or not, from `start`."""
    seen, todo = [], [start]
    while todo:
        d = todo.pop()
        for j in graph["jobs"]:
            if d in j["reads"] and j["writes"] not in seen:
                seen.append(j["writes"])
                todo.append(j["writes"])
    return seen


def main(argv: list[str]) -> None:
    lake = pathlib.Path(argv[0] if argv else "lake_identity").resolve()
    graph = build(lake)
    ds = graph["datasets"]
    summary = {
        "jobs": len(graph["jobs"]),
        "datasets": len(ds),
        "with_identifiers": sorted(n for n, d in ds.items() if d["identifiers"]),
        "without_identifiers": sorted(n for n, d in ds.items() if not d["identifiers"]),
        "outside_sql": sorted(OUTSIDE_SQL),
        "downstream_of_bronze_purchase": downstream(graph, "bronze.purchase"),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lineage.json").write_text(json.dumps({"summary": summary, **graph}, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
