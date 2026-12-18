"""Writes accepted events to the lake's bronze layer, in the same layout the
simulator uses: lake/bronze/<event>/date=<server day>/part-*.parquet, one
row per event, the envelope as columns and the payload as a struct. So the
Chapter 8 pipeline reads the server's lake the same way it reads the
simulator's.

Events are buffered in memory and written in batches; `flush` writes
whatever is left. Like a real collector's files, bronze is append-only.
"""
import datetime as dt
import pathlib
import threading
import uuid

import pyarrow as pa
import pyarrow.parquet as pq

ENVELOPE = pa.schema([
    ("event_id", pa.string()), ("event_name", pa.string()), ("schema_version", pa.int32()),
    ("client_ts", pa.timestamp("ms", tz="UTC")), ("server_ts", pa.timestamp("ms", tz="UTC")),
    ("seq", pa.int64()), ("install_id", pa.string()), ("account_id", pa.string()),
    ("client_session_id", pa.string()), ("app_version", pa.string()), ("rules_version", pa.int32()),
    ("platform", pa.string()), ("consent", pa.struct([("analytics", pa.bool_())])),
    ("country", pa.string()), ("config_version", pa.string()),
])


SCALAR = {"string": pa.string(), "enum": pa.string(), "uuid": pa.string(), "int": pa.int64(),
          "float": pa.float64(), "bool": pa.bool_(), "timestamp": pa.timestamp("ms", tz="UTC")}


def payload_type(contract: dict) -> pa.StructType:
    """The payload's Parquet type, from the event's contract: every field the
    contract lists, in order, so every file for an event has the same schema
    and the Chapter 8 pipeline can read them together."""
    fields = []
    for name, spec in contract["fields"].items():
        t = spec["type"]
        if t == "map":
            ty = pa.map_(pa.string(), SCALAR[spec.get("values", "string")])
        elif t == "list":
            ty = pa.list_(SCALAR[spec.get("items", "string")])
        else:
            ty = SCALAR[t]
        fields.append((name, ty))
    return pa.struct(fields)


def parse_ts(v):
    if v is None or isinstance(v, dt.datetime):
        return v
    return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Bronze:
    def __init__(self, lake: pathlib.Path, contracts: dict, batch: int = 20_000):
        self.root = lake / "bronze"
        self.types = {name: payload_type(c) for name, c in contracts.items()}
        self.batch = batch
        self.rows: dict[str, list] = {}
        self.lock = threading.Lock()
        self.written: dict[str, int] = {}

    def add(self, event: dict) -> None:
        with self.lock:
            rows = self.rows.setdefault(event["event_name"], [])
            rows.append(event)
            if len(rows) >= self.batch:
                self._write(event["event_name"])

    def flush(self) -> dict:
        with self.lock:
            for name in list(self.rows):
                self._write(name)
            return dict(self.written)

    def _write(self, name: str) -> None:
        rows = self.rows.pop(name, [])
        if not rows:
            return
        cols = {f.name: [r.get(f.name) for r in rows] for f in ENVELOPE}
        for k in ("client_ts", "server_ts"):
            cols[k] = [parse_ts(v) for v in cols[k]]
        arrays = [pa.array(cols[f.name], type=f.type) for f in ENVELOPE]
        ptype = self.types[name]
        payload = pa.array([self._payload(r.get("payload") or {}, ptype) for r in rows], type=ptype)
        table = pa.Table.from_arrays(arrays + [payload], names=[f.name for f in ENVELOPE] + ["payload"])
        days = [t.strftime("%Y-%m-%d") for t in cols["server_ts"]]
        for day in sorted(set(days)):
            mask = pa.array([d == day for d in days])
            folder = self.root / name / f"date={day}"
            folder.mkdir(parents=True, exist_ok=True)
            pq.write_table(table.filter(mask), folder / f"part-{uuid.uuid4().hex[:12]}.parquet")
        self.written[name] = self.written.get(name, 0) + len(rows)

    @staticmethod
    def _payload(p: dict, ptype: pa.StructType) -> dict:
        out = {}
        for f in ptype:
            v = p.get(f.name)
            if v is not None and pa.types.is_timestamp(f.type):
                v = parse_ts(v)
            elif v is not None and pa.types.is_map(f.type):
                v = list(v.items())
            out[f.name] = v
        return out
