"""Checks events against the contracts in events/contracts/.

Reads events from the lake's bronze layer (one folder per event) and checks
each envelope and payload against _envelope.yaml and the event's contract:
required fields, types, enum values, minimums, and patterns. Fields that
aren't in the contract are reported too. Prints a count of events checked
and every distinct problem with how often it occurred.

    python events/validate.py lake            # a sample of each event
    python events/validate.py lake --all      # every event (slow)
"""
import argparse
import datetime as dt
import pathlib
import re
import uuid
from collections import Counter

import duckdb
import yaml

HERE = pathlib.Path(__file__).resolve().parent
# Whether the game has what an event records: in the game today, planned, or
# only on mobile (so only the simulator's mobile players send it).
FEATURES = ("in_game", "planned", "mobile_only", "simulated")   # simulated: a simulator option only (Ch 16)


def load_contracts() -> tuple[dict, dict]:
    contracts = {}
    for f in sorted((HERE / "contracts").glob("*.yaml")):
        c = yaml.safe_load(f.read_text())
        if c.get("envelope"):
            envelope = c
        else:
            if c.get("feature") not in FEATURES:
                raise SystemExit(f"{f.name}: feature must be one of {', '.join(FEATURES)}")
            contracts[c["event"]] = c
    return envelope, contracts


def check_value(name: str, spec: dict, value, problems: Counter, where: str) -> None:
    if value is None:
        if spec.get("required") and not spec.get("nullable"):
            problems[f"{where}: {name} is required but missing"] += 1
        return
    t = spec["type"]
    ok = {
        "string": lambda v: isinstance(v, str),
        "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "bool": lambda v: isinstance(v, bool),
        "timestamp": lambda v: isinstance(v, (dt.datetime, str)),
        "map": lambda v: isinstance(v, dict),
        "list": lambda v: isinstance(v, list),
        "object": lambda v: isinstance(v, dict),
        "enum": lambda v: isinstance(v, str),
        "uuid": lambda v: isinstance(v, str),
    }[t](value)
    if not ok:
        problems[f"{where}: {name} should be {t}, got {type(value).__name__}"] += 1
        return
    if t == "uuid":
        try:
            uuid.UUID(value)
        except ValueError:
            problems[f"{where}: {name} is not a UUID"] += 1
    if t == "enum" and value not in spec["values"]:
        problems[f"{where}: {name} has value {value!r}, not in the contract"] += 1
    if "min" in spec and isinstance(value, (int, float)) and value < spec["min"]:
        problems[f"{where}: {name} is below its minimum {spec['min']}"] += 1
    if "pattern" in spec and isinstance(value, str) and not re.match(spec["pattern"], value):
        problems[f"{where}: {name} doesn't match {spec['pattern']}"] += 1
    if t == "map" and spec.get("values") in ("int", "float", "string"):
        for k, v in value.items():
            if v is not None:
                check_value(f"{name}[{k}]", {"type": spec["values"]}, v, problems, where)
    if t == "object" and "fields" in spec:
        check_fields(spec["fields"], value, problems, f"{where}.{name}")


def check_fields(fields: dict, record: dict, problems: Counter, where: str) -> None:
    for name, spec in fields.items():
        check_value(name, spec, record.get(name), problems, where)
    for name, value in record.items():
        if name not in fields and value is not None:
            problems[f"{where}: {name} isn't in the contract"] += 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lake", type=pathlib.Path)
    ap.add_argument("--all", action="store_true", help="check every event, not a sample")
    ap.add_argument("--sample", type=int, default=20_000, help="events per event type (default 20,000)")
    a = ap.parse_args()
    envelope, contracts = load_contracts()
    con = duckdb.connect()
    con.sql("SET TimeZone = 'UTC'")
    problems, checked = Counter(), Counter()
    for folder in sorted((a.lake / "bronze").iterdir()):
        name = folder.name
        if name not in contracts:
            problems[f"{name}: no contract for this event"] += 1
            continue
        limit = "" if a.all else f"USING SAMPLE {a.sample} ROWS"
        rows = con.sql(f"SELECT * EXCLUDE (date) FROM read_parquet('{folder}/**/*.parquet', "
                       f"hive_partitioning=true) {limit}").fetchall()
        cols = con.sql(f"SELECT * EXCLUDE (date) FROM read_parquet('{folder}/**/*.parquet', "
                       f"hive_partitioning=true) LIMIT 0").columns
        c = contracts[name]
        for row in rows:
            e = dict(zip(cols, row))
            check_fields(envelope["fields"], {k: v for k, v in e.items() if k != "payload"} | {"payload": {}},
                         problems, name)
            if e["schema_version"] != c["version"]:
                problems[f"{name}: schema_version {e['schema_version']} isn't the contract's {c['version']}"] += 1
            if c["source"] == "client" and e.get("client_ts") is None:
                problems[f"{name}: client event without client_ts"] += 1
            if c["source"] == "server" and e.get("client_ts") is not None:
                problems[f"{name}: server event with client_ts"] += 1
            if c["source"] == "client" and e.get("seq") is None:
                problems[f"{name}: client event without seq"] += 1
            if c["source"] == "server" and e.get("seq") is not None:
                problems[f"{name}: server event with seq"] += 1
            check_fields(c["fields"], e["payload"] or {}, problems, f"{name}.payload")
            checked[name] += 1
    total = sum(checked.values())
    kinds = f"{len(checked)} kind" + ("" if len(checked) == 1 else "s")
    print(f"Checked {total:,} events of {kinds} against {len(contracts)} contracts.")
    for name, n in sorted(checked.items()):
        print(f"  {name:16s} {n:>9,}")
    if not problems:
        print("No problems found.")
    for p, n in problems.most_common():
        print(f"{n:>9,}  {p}")


if __name__ == "__main__":
    main()
