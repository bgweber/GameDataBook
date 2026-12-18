"""Chapter 10: carry deletion requests through every layer of the lake,
and prove they're done.

The game server (Chapter 7) receives requests. Each names one ID: an
account, or an install ID copied from a support screen. This script plays
the server's part for the simulated players, then does the lake's part:

1. Resolve. The identity map from Chapter 6, rebuilt from the events,
   turns the one named ID into every install, account, and MMP device ID
   that belongs to the same player.
2. Delete. Bronze is never edited, except here: each bronze file is
   rewritten without the player's rows. Lineage from the pipeline's SQL
   says everything else is built from bronze, so silver and gold are
   rebuilt rather than edited.
3. Scan. Every table in the lake is searched for the player's IDs. The
   first scan finds the replay store, which no SQL builds and lineage
   from SQL can't see; it's cleaned and scanned again.
4. Log. One row per request, with counts and no player IDs, kept as the
   proof. The request queue itself, which names the player, is dropped.

The simulator's truth then grades the result: the installs the map
couldn't tie to the requester are still in the lake.

    python code/ch10/deletion.py lake_identity --queue   # the requests only
    python code/ch10/deletion.py lake_identity

Writes the cleaned lake to <lake>_deleted/, the request queue to
<lake>/requests/ (made once, from the simulator's people), and a summary
to out/ch10/deletion_<lake>.json.
"""
import datetime as dt
import json
import pathlib
import shutil
import sys
import time

import duckdb
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "code" / x) for x in ("ch06", "ch08", "ch09", "ch10")]
import identity_metrics  # noqa: E402  (Chapter 6's identity map)
import lineage           # noqa: E402
import metrics           # noqa: E402  (Chapter 9's player_days)
import pipeline          # noqa: E402  (Chapter 8)

OUT = ROOT / "out" / "ch10"
SEED = 10
DELETE_SHARE = 0.01     # of people, ask to delete their data
WITHDRAW_SHARE = 0.01   # of people, withdraw analytics consent
NAME_ACCOUNT = 0.8      # a signed-in player names their account this often


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute("SET enable_progress_bar = false")
    return con


# ------------------------------------------------------------- requests

def simulate_requests(lake: pathlib.Path) -> pd.DataFrame:
    """The server's request queue, made from the simulator's people. Each
    request names one ID the person could see: their account if they
    signed in (most of the time), or the install on the device they used."""
    tid = pd.read_parquet(lake / "truth" / "identity.parquet")
    ses = pd.read_parquet(lake / "truth" / "sessions.parquet")
    rng = np.random.default_rng(SEED)
    persons = tid.person_install_id.unique()
    pick = rng.permutation(persons)
    n_del, n_wd = int(len(persons) * DELETE_SHARE), int(len(persons) * WITHDRAW_SHARE)
    kinds = {p: "delete" for p in pick[:n_del]} | {p: "withdraw" for p in pick[n_del:n_del + n_wd]}
    span = ses.groupby("person_install_id").agg(first=("start_ts", "min"), last=("end_ts", "max"))
    end = ses.end_ts.max()
    rows = []
    for i, (person, kind) in enumerate(kinds.items()):
        mine = tid[tid.person_install_id == person]
        lo = span.loc[person, "first"] if person in span.index else mine.first_ts.min()
        hi = min(span.loc[person, "last"] + pd.Timedelta(days=14), end) if person in span.index else end
        t = lo + (hi - lo) * rng.random()
        acct = mine[mine.account_id.notna() & (mine.linked_ts <= t)]
        if len(acct) and rng.random() < NAME_ACCOUNT:
            id_type, value = "account_id", acct.account_id.iloc[0]
        else:
            on = mine[mine.first_ts <= t].sort_values("first_ts")
            id_type, value = "install_id", (on if len(on) else mine).install_id.iloc[-1]
        rows.append({"request_id": f"req-{i:05d}", "kind": kind, "received_ts": t,
                     "id_type": id_type, "id_value": value})
    return pd.DataFrame(rows).sort_values("received_ts", ignore_index=True)


def resolve(lake: pathlib.Path, req: pd.DataFrame) -> pd.DataFrame:
    """Every install the identity map ties to each request's named ID."""
    con = connect()

    def bronze(name, cols):
        return con.execute(f"SELECT {cols} FROM read_parquet('{lake}/bronze/{name}/*/*.parquet')").df()
    links = bronze("account_linked", "install_id, account_id")
    attr = bronze("attribution", "install_id, payload.mmp_device_id AS mmp_device_id")
    seen = pd.concat([bronze(n, "DISTINCT install_id") for n in
                      ("install", "heartbeat", "lives_changed", "coins_changed", "purchase", "account_linked")])
    installs = sorted(set(seen.install_id))
    key = identity_metrics.resolve(installs, links, attr, use_mmp=True)
    by_key = pd.Series(installs).groupby([key[i] for i in installs]).apply(list)
    acct_key = {a: key[i] for i, a in zip(links.install_id, links.account_id)}
    out = []
    for r in req.itertuples():
        k = acct_key.get(r.id_value) if r.id_type == "account_id" else key.get(r.id_value)
        for i in (by_key[k] if k is not None else []):
            out.append({"request_id": r.request_id, "kind": r.kind,
                        "received_ts": r.received_ts, "install_id": i})
    res = pd.DataFrame(out)
    accts = links[links.install_id.isin(res.install_id)][["install_id", "account_id"]].drop_duplicates()
    mmp = attr[attr.install_id.isin(res.install_id)][["install_id", "mmp_device_id"]]
    return res.merge(accts, how="left").merge(mmp, how="left")


# --------------------------------------------------------------- delete

def id_lists(res: pd.DataFrame) -> dict:
    return {c: sorted(set(res[c].dropna())) for c in ("install_id", "account_id", "mmp_device_id")}


def where_not(cols: list[str]) -> str:
    """A filter that drops any row carrying one of the IDs, in any
    identifier column the table has."""
    terms = []
    for c in cols:
        kind = c.split(".")[-1]
        terms.append(f"({c} IS NULL OR {c} NOT IN (SELECT id FROM ids_{kind}))")
    return " AND ".join(terms) or "true"


def register(con, ids: dict) -> None:
    for kind, vals in ids.items():
        con.register(f"ids_{kind}", pd.DataFrame({"id": pd.Series(vals, dtype="string")}))


GAMEPLAY = ("heartbeat", "level_start", "level_end")


def rewrite_bronze(src: pathlib.Path, dst: pathlib.Path, ids: dict, withdrawn: pd.DataFrame) -> dict:
    """Bronze, rewritten partition by partition without the IDs, and
    without gameplay events that arrived after a player withdrew consent,
    which the server should have refused."""
    con = connect()
    register(con, ids)
    con.register("withdrawn", withdrawn[["install_id", "received_ts"]])
    counts = {}
    for ev in sorted(p.name for p in (src / "bronze").iterdir() if p.is_dir()):
        glob = f"{src}/bronze/{ev}/*/*.parquet"
        cols = lineage.carries_ids(con.execute(f"DESCRIBE SELECT * FROM read_parquet('{glob}')").fetchall())
        before = con.execute(f"SELECT count(*) FROM read_parquet('{glob}')").fetchall()[0][0]
        (dst / "bronze" / ev).mkdir(parents=True)
        after_withdrawal = ("" if ev not in GAMEPLAY else
                            " AND NOT EXISTS (SELECT 1 FROM withdrawn w WHERE w.install_id = e.install_id"
                            " AND e.server_ts > w.received_ts)")
        con.execute(f"""COPY (SELECT * FROM read_parquet('{glob}', hive_partitioning = true) e
                              WHERE {where_not(cols)}{after_withdrawal})
                        TO '{dst}/bronze/{ev}' (FORMAT parquet, PARTITION_BY (date))""")
        after = con.execute(f"SELECT count(*) FROM read_parquet('{dst}/bronze/{ev}/*/*.parquet')").fetchall()[0][0]
        counts[f"bronze.{ev}"] = before - after
    return counts


def stores(lake: pathlib.Path) -> dict:
    """Every table in the lake, by name, with its files. The truth tables
    are left out: they're the simulator's answer key, not the studio's."""
    out = {}
    for layer in ("bronze", "silver"):
        for d in sorted((lake / layer).iterdir()) if (lake / layer).exists() else []:
            out[f"{layer}.{d.name}"] = f"{d}/*/*.parquet"
    for f in sorted((lake / "gold").glob("*.parquet")):
        out[f"gold.{f.stem}"] = str(f)
    for f in sorted((lake / "replays").glob("*.parquet")):
        out[f"replays.{f.stem}"] = str(f)
    for f in sorted((lake / "requests").glob("*.parquet")):
        out[f"requests.{f.stem}"] = str(f)
    return out


def scan(lake: pathlib.Path, ids: dict) -> dict:
    """Rows in every table that still carry one of the IDs."""
    con = connect()
    register(con, ids)
    found = {}
    for name, glob in stores(lake).items():
        cols = lineage.carries_ids(con.execute(f"DESCRIBE SELECT * FROM read_parquet('{glob}')").fetchall())
        if not cols:
            continue
        hit = " OR ".join(f"{c} IN (SELECT id FROM ids_{c.split('.')[-1]})" for c in cols)
        found[name] = con.execute(f"SELECT count(*) FROM read_parquet('{glob}') WHERE {hit}").fetchall()[0][0]
    return found


def clean_outside_sql(lake: pathlib.Path, ids: dict) -> dict:
    """Tables no pipeline SQL builds, cleaned in place."""
    con = connect()
    register(con, ids)
    counts = {}
    for name, rel in lineage.OUTSIDE_SQL.items():
        f = lake / rel
        cols = lineage.carries_ids(con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall())
        before = con.execute(f"SELECT count(*) FROM read_parquet('{f}')").fetchall()[0][0]
        tmp = f.with_suffix(".tmp.parquet")
        con.execute(f"COPY (SELECT * FROM read_parquet('{f}') WHERE {where_not(cols)}) TO '{tmp}' (FORMAT parquet)")
        tmp.replace(f)
        counts[name] = before - con.execute(f"SELECT count(*) FROM read_parquet('{f}')").fetchall()[0][0]
    return counts


def rebuild(lake: pathlib.Path) -> None:
    """Silver and gold from bronze (Chapter 8), then player_days (Chapter 9)."""
    pipeline.build(lake)
    con = connect()
    con.execute(metrics.PLAYER_DAYS.format(silver=lake / "silver", gold=lake / "gold"))


def withdrawn_after(lake: pathlib.Path, withdrawn: pd.DataFrame) -> int:
    """Gameplay events received after the player withdrew consent."""
    con = connect()
    con.register("withdrawn", withdrawn[["install_id", "received_ts"]])
    return sum(con.execute(f"""SELECT count(*) FROM read_parquet('{lake}/bronze/{ev}/*/*.parquet') e
                               JOIN withdrawn w USING (install_id) WHERE e.server_ts > w.received_ts""")
               .fetchall()[0][0] for ev in GAMEPLAY)


# ---------------------------------------------------------------- grade

def grade(lake: pathlib.Path, after: pathlib.Path, res: pd.DataFrame, req: pd.DataFrame) -> dict:
    """What the map missed: installs the simulator says belong to a
    requester that the map didn't tie to the request."""
    tid = pd.read_parquet(lake / "truth" / "identity.parquet")
    person = dict(zip(tid.install_id, tid.person_install_id))
    asked = {}
    for r in req[req.kind == "delete"].itertuples():
        anchor = r.id_value if r.id_type == "install_id" else \
            tid[tid.account_id == r.id_value].install_id.iloc[0]
        asked[r.request_id] = person[anchor]
    found = res[res.kind == "delete"].groupby("request_id").install_id.apply(set)
    missed = []
    for rid, p in asked.items():
        true = set(tid[tid.person_install_id == p].install_id)
        for i in true - found.get(rid, set()):
            missed.append({"request_id": rid, "install_id": i})
    missed = pd.DataFrame(missed, columns=["request_id", "install_id"])
    left = scan(after, {"install_id": sorted(set(missed.install_id)), "account_id": [], "mmp_device_id": []}) \
        if len(missed) else {}
    true_installs = tid[tid.person_install_id.isin(set(asked.values()))]
    return {"requests": len(asked),
            "true_installs": int(len(true_installs)),
            "installs_found": int(res[res.kind == "delete"].install_id.nunique()),
            "installs_missed": int(len(missed)),
            "requests_incomplete": int(missed.request_id.nunique()) if len(missed) else 0,
            "missed_by_reason": {k: int(v) for k, v in
                                 tid.set_index("install_id").loc[missed.install_id, "reason"].value_counts().items()}
            if len(missed) else {},
            "rows_left_from_missed_installs": {k: int(v) for k, v in left.items() if v}}


def main(argv: list[str]) -> None:
    t0 = time.time()
    args = [x for x in argv if not x.startswith("--")]
    lake = pathlib.Path(args[0] if args else "lake_identity").resolve()
    after = lake.parent / f"{lake.name}_deleted"
    qdir = lake / "requests"
    if not (qdir / "requests.parquet").exists():
        qdir.mkdir(exist_ok=True)
        simulate_requests(lake).to_parquet(qdir / "requests.parquet", index=False)
    req = pd.read_parquet(qdir / "requests.parquet")
    res = resolve(lake, req)
    res.to_parquet(qdir / "resolved.parquet", index=False)  # quality.py reads the withdrawals
    if "--queue" in argv:
        print(f"{len(req)} requests in {qdir}: " + ", ".join(f"{v} {k}" for k, v in req.kind.value_counts().items()))
        return
    dele = res[res.kind == "delete"]
    ids = id_lists(dele)

    before = scan(lake, ids)
    shutil.rmtree(after, ignore_errors=True)
    after.mkdir()
    withdrawn = res[res.kind == "withdraw"]
    refused = withdrawn_after(lake, withdrawn)
    deleted = rewrite_bronze(lake, after, ids, withdrawn)
    for keep in ("replays", "truth"):
        shutil.copytree(lake / keep, after / keep)
    shutil.copy(lake / "run.json", after / "run.json")
    rebuild(after)
    # The queue named the players; only the withdrawals are kept, as the
    # consent ledger the server still needs.
    (after / "requests").mkdir()
    res[res.kind == "withdraw"].to_parquet(after / "requests" / "resolved.parquet", index=False)
    req[req.kind == "withdraw"].to_parquet(after / "requests" / "requests.parquet", index=False)
    first = scan(after, ids)
    deleted |= clean_outside_sql(after, ids)
    second = scan(after, ids)

    done = dt.datetime.now(dt.timezone.utc)
    per = dele.groupby("request_id").install_id.nunique()
    log = req[req.kind == "delete"][["request_id", "received_ts"]].copy()
    log["installs_found"] = log.request_id.map(per).fillna(0).astype(int)
    log["processed_ts"] = done
    log["rows_remaining"] = sum(second.values())
    log.to_parquet(after / "requests" / "deletion_log.parquet", index=False)

    summary = {
        "lake": lake.name,
        "requests": {k: int(v) for k, v in req.kind.value_counts().items()},
        "named": {k: int(v) for k, v in req[req.kind == "delete"].id_type.value_counts().items()},
        "resolved_installs": int(dele.install_id.nunique()),
        "installs_per_request": float(per.mean()),
        "requests_more_than_one_install": int((per > 1).sum()),
        "ids": {k: len(v) for k, v in ids.items()},
        "rows_before": {k: int(v) for k, v in before.items() if v},
        "rows_deleted": {k: int(v) for k, v in deleted.items() if v},
        "withdrawn_installs": int(withdrawn.install_id.nunique()),
        "gameplay_after_withdrawal_removed": int(refused),
        "scan_after_rebuild": {k: int(v) for k, v in first.items() if v},
        "scan_final": {k: int(v) for k, v in second.items() if v},
        "graded": grade(lake, after, res, req),
        "seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"deletion_{lake.name}.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
