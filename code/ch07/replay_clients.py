"""Chapter 7: the simulator's players, replayed through the game server.

The simulator writes its lake directly. Here, a sample of its players play
again as clients of the real server, over HTTP: each opens the game (the
server creates the wallet and answers with the config), sends its events in
batches as it plays, refills lives and buys coins when the simulator says
it did. The server's collector checks and stamps every event, its ledger
decides every coin and life, and everything lands in a new lake,
lake_server/, written only by the server.

The replay can't change how the players played, so the server's settings
are the simulator's. Halfway through, product publishes config v2, which
adds an experiment on level 12: the server assigns and exposes players,
and the lake records which config every event came from. Measuring the
experiment's effect is Chapter 17's job.

The replay also adds what a real game's network adds: 1% of batches are
sent twice (a phone retrying), and a few players ask to be deleted
partway through. Then it grades the server against the simulator: the
ledger's coins and lives against the simulator's, install by install.

    python code/ch07/replay_clients.py lake            # 1,000 players, all payers included
    python code/ch07/replay_clients.py lake --flood    # then a runaway client

Writes lake_server/ and out/ch07/server.json.
"""
import argparse
import datetime as dt
import http.client
import json
import pathlib
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

import duckdb
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]

OUT = ROOT / "out" / "ch07"
CLIENT_EVENTS = ("install", "heartbeat", "level_start", "level_end")
RETRY_SHARE = 0.01
DELETE_PLAYERS = 5
SEED = 7


def iso(t) -> str:
    t = pd.Timestamp(t)
    return t.tz_convert("UTC").isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Client:
    """One keep-alive HTTP connection to the server; every call says what
    time it is for the player making it."""

    def __init__(self, port: int):
        self.conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        self.calls = 0

    def call(self, method: str, path: str, body, when) -> dict:
        data = body if isinstance(body, str) else json.dumps(body or {}, default=str)
        self.conn.request(method, path, body=data, headers={"Content-Type": "application/json",
                                                            "X-Clock": iso(when)})
        r = self.conn.getresponse()
        self.calls += 1
        out = json.loads(r.read())
        if r.status != 200:
            raise SystemExit(f"{method} {path}: {r.status} {out}")
        return out


def pick(lake: pathlib.Path, n: int) -> list[str]:
    """Every payer, so there are purchases to refund, then others at random."""
    con = duckdb.connect()
    payers = [r[0] for r in con.sql(f"SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/purchase/*/*.parquet') "
                                    "ORDER BY 1").fetchall()]
    others = [r[0] for r in con.sql(f"SELECT install_id FROM read_parquet('{lake}/bronze/install/*/*.parquet') "
                                    "ORDER BY 1").fetchall() if r[0] not in set(payers)]
    rng = random.Random(SEED)
    return payers + rng.sample(others, max(0, n - len(payers)))


def timeline(lake: pathlib.Path, installs: list[str]) -> list[tuple]:
    """Every call the sample's players make, in time order: hello at each
    session's start, batches of events, refills, and purchases. Events are
    sent as the client would send them: without the fields only the server
    sets (server time, country, config version)."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.register("pick", pd.DataFrame({"install_id": installs}))
    union = " UNION ALL ".join(
        f"""SELECT install_id, seq, server_ts, client_session_id, client_ts,
              event_name, to_json(struct_pack(event_id, event_name, schema_version,
                client_ts := strftime(client_ts, '%Y-%m-%dT%H:%M:%S.%gZ'), seq, install_id, account_id,
                client_session_id, app_version, rules_version, platform, consent, payload)) AS j
            FROM read_parquet('{lake}/bronze/{name}/*/*.parquet') JOIN pick USING (install_id)"""
        for name in CLIENT_EVENTS)
    ev = con.execute(f"SELECT * FROM ({union}) ORDER BY install_id, seq").fetchall()
    acts = {}
    for i, t, prod in con.execute(f"SELECT install_id, server_ts, payload.product_id FROM "
                                  f"read_parquet('{lake}/bronze/purchase/*/*.parquet') JOIN pick USING (install_id)").fetchall():
        acts.setdefault(i, []).append((t, 0, "purchase", prod))
    for i, t in con.execute(f"SELECT install_id, server_ts FROM read_parquet('{lake}/bronze/coins_changed/*/*.parquet') "
                            "JOIN pick USING (install_id) WHERE payload.reason = 'lives_refill'").fetchall():
        # A purchase and the refill it paid for happen together, but the
        # simulator stamps each with its own network lag; keep the refill after.
        paid = [a[0] for a in acts.get(i, []) if a[2] == "purchase" and abs((a[0] - t).total_seconds()) < 3]
        acts.setdefault(i, []).append((max([t] + [p + pd.Timedelta(milliseconds=1) for p in paid]), 1, "refill", None))
    # The MMP's postbacks: it calls the server, not the client.
    if (lake / "bronze" / "attribution").exists():
        for i, t, j in con.execute(
                f"""SELECT install_id, server_ts, to_json(struct_pack(mmp := payload.mmp,
                      mmp_device_id := payload.mmp_device_id, is_organic := payload.is_organic,
                      media_source := payload.media_source, campaign_id := payload.campaign_id,
                      campaign_name := payload.campaign_name, touch_type := payload.touch_type,
                      mmp_install_ts := strftime(payload.mmp_install_ts, '%Y-%m-%dT%H:%M:%S.%gZ')))
                    FROM read_parquet('{lake}/bronze/attribution/*/*.parquet') JOIN pick USING (install_id)""").fetchall():
            acts.setdefault(i, []).append((t, 2, "postback", j))
    info = {r[0]: {"platform": r[1], "country": r[2], "consent": r[3]} for r in con.execute(
        f"SELECT install_id, platform, country, consent FROM read_parquet('{lake}/bronze/install/*/*.parquet') "
        "JOIN pick USING (install_id)").fetchall()}
    calls = []
    by_install = {}
    for row in ev:
        by_install.setdefault(row[0], []).append(row)
    for install, rows in by_install.items():
        mine = sorted(acts.get(install, []), key=lambda a: (a[0], a[1]))
        a_i, batch, session, mine_calls = 0, [], None, []

        def send():
            if batch:
                mine_calls.append((batch[-1][2], install, "events", "[" + ",".join(r[6] for r in batch) + "]"))
                batch.clear()
        # The server stamps an action with its own clock, a network lag after
        # the player tapped. Each refill or purchase goes back to the moment it
        # happened: just before the level it paid for, after the loss that
        # emptied the lives.
        starts = [k for k, r in enumerate(rows) if r[5] == "level_start"]
        before = {}
        for j, act in enumerate(mine):
            near = [k for k in starts if pd.Timedelta(0) < act[0] - rows[k][4] <= pd.Timedelta(seconds=10)]
            if near:
                before[j] = near[-1]
        for k, row in enumerate(rows):
            # An action comes after every event that happened before it: a
            # client reports a lost level before it asks to refill the life.
            while a_i < len(mine) and (before.get(a_i) == k or
                                       (a_i not in before and mine[a_i][0] < row[4])):
                send()
                when = row[4] if before.get(a_i) == k else mine[a_i][0]
                mine_calls.append((when, install, mine[a_i][2], mine[a_i][3]))
                a_i += 1
            if row[3] != session:                                 # a new session opens with hello
                send()
                session = row[3]
                mine_calls.append((row[4], install, "hello", info.get(install, {})))
            batch.append(row)
        send()
        for t, _, kind, prod in mine[a_i:]:
            mine_calls.append((t, install, kind, prod))
        last = None
        for c in mine_calls:                                      # one player's calls never go back in time
            t = c[0] if last is None else max(c[0], last)
            calls.append((t, len(calls)) + c[1:])
            last = t
    calls.sort(key=lambda c: (c[0], c[1]))
    calls = [(c[0],) + c[2:] for c in calls]
    return calls


# The server's database for the replay: a scratch file inside the container,
# not in the mounted repo folder, where SQLite is slow on Windows.
STATE = pathlib.Path(tempfile.gettempdir()) / "gemserver_replay.sqlite"


def start_server(port: int, fresh: bool) -> subprocess.Popen:
    """The server runs as its own process, as it would in production."""
    out_lake = ROOT / "lake_server"
    if fresh:
        shutil.rmtree(out_lake, ignore_errors=True)
        for f in STATE.parent.glob(STATE.name + "*"):
            f.unlink()
    p = subprocess.Popen([sys.executable, "-m", "server.gemserver", "--lake", str(out_lake), "--port", str(port),
                          "--state", str(STATE)], cwd=ROOT, stdout=subprocess.DEVNULL)
    for _ in range(100):
        try:
            probe = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            probe.request("GET", "/v1/health")
            probe.getresponse().read()
            probe.close()
            return p
        except OSError:
            time.sleep(0.1)
    raise SystemExit("the server didn't start")


def replay(lake: pathlib.Path, n: int, port: int) -> dict:
    srv = start_server(port, fresh=True)
    c = Client(port)
    installs = pick(lake, n)
    t0 = time.time()
    calls = timeline(lake, installs)
    rng = random.Random(SEED)
    deleters = set(rng.sample(installs, DELETE_PLAYERS))
    asked, sent, retried = set(), 0, 0
    last = None
    for when, install, kind, arg in calls:
        last = when
        if kind == "hello":
            c.call("POST", "/v1/hello", {"install_id": install, **arg}, when)
            if install in deleters and install not in asked and rng.random() < 0.08:
                c.call("POST", "/v1/privacy", {"kind": "delete", "id_type": "install_id", "id_value": install}, when)
                asked.add(install)
        elif kind == "events":
            body = '{"events": ' + arg + '}'
            c.call("POST", "/v1/events", body, when)
            sent += arg.count('"event_id"')
            if rng.random() < RETRY_SHARE:            # the phone didn't hear back, and sends it again
                c.call("POST", "/v1/events", body, pd.Timestamp(when) + pd.Timedelta(seconds=20))
                retried += arg.count('"event_id"')
        elif kind == "postback":
            c.call("POST", "/mmp/postback", '{"install_id": "%s", "payload": %s}' % (install, arg), when)
        elif kind == "refill":
            c.call("POST", "/v1/lives/refill", {"install_id": install}, when)
        elif kind == "purchase":
            receipt = c.call("POST", "/store/checkout", {"install_id": install, "product_id": arg}, when)
            c.call("POST", "/v1/purchase", {"install_id": install, "receipt": receipt}, when)
    end = pd.Timestamp(last)
    provisional = c.call("GET", "/v1/admin/stats", None, end)["revenue"]
    later = end + pd.Timedelta(days=60)
    c.call("POST", "/v1/admin/settle", {}, later)            # every route settles first; this one only waits
    flushed = c.call("POST", "/v1/admin/flush", {}, later)
    stats = c.call("GET", "/v1/admin/stats", None, later)
    seconds = time.time() - t0
    srv.terminate()
    srv.wait()
    return {"players": len(installs), "payers": sum(1 for _ in pick_payers(lake)), "calls": c.calls,
            "events_sent": sent, "events_resent": retried, "deletion_requests": len(asked),
            "seconds": round(seconds, 1), "revenue_at_end": provisional,
            "reversals_after_end": stats["revenue"]["reversed"] - provisional["reversed"],
            "written": flushed["written"], "stats": stats, "sim_end": iso(end)}


def pick_payers(lake):
    con = duckdb.connect()
    return con.sql(f"SELECT DISTINCT install_id FROM read_parquet('{lake}/bronze/purchase/*/*.parquet')").fetchall()


def tangled(lake: pathlib.Path) -> set:
    """Installs whose play the simulator tangled, so that no server could
    match its books. Its day loop can schedule a new day's sessions before
    the last day's late ones, and a session can start a level before the
    last session's level ends. Either way, levels interleave: by time, the
    way a server sees them, a level number goes backward or an attempt
    starts while another is still open."""
    con = duckdb.connect()
    return {r[0] for r in con.execute(f"""
        WITH s AS (SELECT install_id, payload.attempt_id AS a, payload.level_id AS lv, client_ts AS t0
                   FROM read_parquet('{lake}/bronze/level_start/*/*.parquet')),
             e AS (SELECT payload.attempt_id AS a, client_ts AS t1
                   FROM read_parquet('{lake}/bronze/level_end/*/*.parquet')),
             x AS (SELECT install_id, lv, t0, coalesce(t1, t0) AS t1 FROM s LEFT JOIN e USING (a)),
             w AS (SELECT install_id,
                     t0 < max(t1) OVER p AS overlap, lv < max(lv) OVER p AS back
                   FROM x WINDOW p AS (PARTITION BY install_id ORDER BY t0
                                       ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING))
        SELECT DISTINCT install_id FROM w WHERE overlap OR back""").fetchall()}


def grade(lake: pathlib.Path, deleted: set) -> dict:
    """The server's ledger against the simulator's, install by install.
    Deleted installs stop counting when they ask; tangled installs are the
    simulator's quirk. Both are reported, not graded."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    srv = ROOT / "lake_server" / "bronze"
    ids = con.sql(f"SELECT DISTINCT install_id FROM read_parquet('{srv}/coins_changed/*/*.parquet')").df()
    con.register("ids", ids)
    q = """SELECT install_id, payload.reason AS reason, sum(payload.delta) AS v
           FROM read_parquet('{f}/coins_changed/*/*.parquet') JOIN ids USING (install_id)
           WHERE payload.reason IN ('starting_grant', 'level_reward', 'lives_refill', 'purchase')
           GROUP BY ALL"""
    lq = """SELECT install_id, payload.reason AS reason, count(*) AS v
            FROM read_parquet('{f}/lives_changed/*/*.parquet') JOIN ids USING (install_id)
            WHERE payload.reason IN ('level_lost', 'refill') GROUP BY ALL"""

    def compare(sql):
        a = con.sql(sql.format(f=lake / "bronze")).df().set_index(["install_id", "reason"]).v
        b = con.sql(sql.format(f=srv)).df().set_index(["install_id", "reason"]).v
        both = pd.concat([a.rename("sim"), b.rename("server")], axis=1).fillna(0)
        return both, {i for i, d in both.groupby(level=0) if not (d.sim == d.server).all()}

    coins, coins_bad = compare(q)
    _, lives_bad = compare(lq)
    tangle = tangled(lake)
    every = set(ids.install_id)
    graded = every - deleted - tangle
    clean = coins.loc[[i for i in coins.index.get_level_values(0).unique() if i in graded]]
    by_reason = clean.groupby(level=1).sum()
    return {"installs": len(every), "deleted": len(every & deleted), "tangled": len(every & tangle - deleted),
            "graded": len(graded), "coins_match": len(graded - coins_bad), "lives_match": len(graded - lives_bad),
            "coins_mismatch": sorted(graded & coins_bad), "lives_mismatch": sorted(graded & lives_bad),
            "coins_by_reason": {k: {"sim": int(v.sim), "server": int(v.server)} for k, v in by_reason.iterrows()}}


def lake_summary() -> dict:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    srv = ROOT / "lake_server" / "bronze"
    by_cfg = dict(con.sql(f"SELECT config_version, count(*) FROM read_parquet('{srv}/*/*/*.parquet', union_by_name=true) "
                          "GROUP BY 1 ORDER BY 1").fetchall())
    exp = con.sql(f"SELECT payload.variant, count(*) FROM read_parquet('{srv}/experiment_exposure/*/*.parquet') "
                  "GROUP BY 1 ORDER BY 1").fetchall() if (srv / "experiment_exposure").exists() else []
    rev = con.sql(f"SELECT payload.kind, count(*), round(sum(payload.price_usd_gross), 2) FROM "
                  f"read_parquet('{srv}/purchase_reversed/*/*.parquet') GROUP BY 1 ORDER BY 1").fetchall() \
        if (srv / "purchase_reversed").exists() else []
    paid = con.execute(f"SELECT round(sum(payload.price_usd_gross), 2) FROM read_parquet('{srv}/purchase/*/*.parquet')").fetchall()[0][0]
    return {"events_by_config": by_cfg, "exposures": dict(exp),
            "reversals": {k: {"n": n, "usd": u} for k, n, u in rev}, "gross_usd": paid,
            "net_usd": round(paid - sum(u for _, _, u in rev), 2)}


def flood(port: int, when: str = "2026-02-10T12:00:00Z", seconds: int = 300, fps: int = 60) -> dict:
    """One runaway client: a bad build sends a heartbeat every frame, sixty a
    second, for five minutes, and a few events that break their contracts."""
    srv = start_server(port, fresh=False)
    c = Client(port)
    install = "f100d000-0000-4000-8000-000000000001"
    t = pd.Timestamp(when)
    c.call("POST", "/v1/hello", {"install_id": install, "platform": "web", "country": "US",
                                 "consent": {"analytics": True}}, t)
    base = {"event_name": "heartbeat", "schema_version": 1, "install_id": install, "account_id": None,
            "client_session_id": "flood", "app_version": "1.0.1", "rules_version": 10, "platform": "web",
            "consent": {"analytics": True}}
    seq, by_second = 0, []
    for s in range(seconds):
        batch = []
        for f in range(fps):
            seq += 1
            ts = t + pd.Timedelta(seconds=s + f / fps)
            batch.append({**base, "event_id": str(__import__("uuid").uuid4()), "seq": seq, "client_ts": iso(ts),
                          "payload": {"interval_s": 60, "screen": "level"}})
        got = c.call("POST", "/v1/events", {"events": batch}, t + pd.Timedelta(seconds=s + 1))
        by_second.append([iso(t + pd.Timedelta(seconds=s + 1)), len(batch), got.get("accepted", 0),
                         got.get("over_budget", 0)])
    bad = [{**base, "event_id": str(__import__("uuid").uuid4()), "seq": seq + 1, "client_ts": iso(t),
            "payload": {"interval_s": "sixty", "screen": "level"}},
           {**base, "event_name": "achievement_unlocked", "event_id": str(__import__("uuid").uuid4()),
            "seq": seq + 2, "client_ts": iso(t), "payload": {"id": "first_win"}},
           {**base, "event_name": "coins_changed", "event_id": str(__import__("uuid").uuid4()), "seq": seq + 3,
            "client_ts": iso(t), "payload": {"currency": "coins", "delta": 99999, "balance_after": 99999,
                                             "reason": "support_grant"}}]
    c.call("POST", "/v1/events", {"events": bad}, t + pd.Timedelta(seconds=seconds + 1))
    stats = c.call("GET", "/v1/admin/stats", None, t + pd.Timedelta(seconds=seconds + 2))
    c.call("POST", "/v1/admin/flush", {}, t + pd.Timedelta(seconds=seconds + 2))
    srv.terminate()
    srv.wait()
    stats.pop("anomaly_installs", None)
    return {"sent": seq + len(bad), "per_second": fps, "seconds": seconds, "stats": stats,
            "by_second": by_second}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lake", type=pathlib.Path)
    ap.add_argument("--players", type=int, default=1000)
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--flood", action="store_true")
    a = ap.parse_args()
    lake = a.lake if a.lake.is_absolute() else ROOT / a.lake
    OUT.mkdir(parents=True, exist_ok=True)
    r = replay(lake, a.players, a.port)
    deleted = {row[0] for row in sqlite3.connect(STATE)
               .execute("SELECT install_id FROM blocked")}
    r["grade"] = grade(lake, deleted)
    skip = deleted | tangled(lake)
    r["grade"]["anomaly_installs_graded"] = {k: len(set(v) - skip)
                                             for k, v in r["stats"].pop("anomaly_installs").items()}
    r["lake"] = lake_summary()
    if a.flood:
        r["flood"] = flood(a.port + 1)
    (OUT / "server.json").write_text(json.dumps(r, indent=1, default=str))
    if "flood" in r:
        r["flood"] = {k: v for k, v in r["flood"].items() if k != "by_second"}
    print(json.dumps(r, indent=1, default=str))


if __name__ == "__main__":
    main()
