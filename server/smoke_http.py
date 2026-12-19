"""An end-to-end test of a running game server, over real HTTP.

With no --url, it starts its own server on a spare port, with a fresh
lake in a temporary folder, and tests that:

    docker compose run --rm python server/smoke_http.py

To test the Docker server service itself, start it in one terminal with a
lake of its own, so the test's players stay out of lake_server/:

    docker compose run --rm --service-ports server --lake lake_smoke

and point the test at it from another (Ctrl+C in the first then flushes):

    docker compose run --rm python server/smoke_http.py --url http://host.docker.internal:8081

Every check prints PASS or FAIL, and the script exits 1 if any failed.
Each run uses new install IDs, so it can run again against the same server.
"""
import argparse
import concurrent.futures as cf
import http.client
import json
import pathlib
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)   # config v2 is live by then
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n      {detail}"), flush=True)


class Api:
    """Like a game client: each thread keeps one connection open and reuses
    it, and opens a new one if the server closed it."""

    def __init__(self, url):
        u = urlparse(url)
        self.host, self.port = u.hostname, u.port or 80
        self.local = threading.local()

    def raw(self, method, path, body=None, clock=None, headers=None):
        h = dict(headers or {})
        if clock is not None:
            h["X-Clock"] = clock.isoformat().replace("+00:00", "Z")
        data = body if isinstance(body, (str, bytes)) or body is None else json.dumps(body)
        for attempt in (1, 2):
            c = getattr(self.local, "conn", None)
            if c is None:
                c = self.local.conn = http.client.HTTPConnection(self.host, self.port, timeout=30)
            try:
                c.request(method, path, body=data, headers=h)
                r = c.getresponse()
                text = r.read()
                break
            except (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                c.close()                                 # the server closed an idle connection: open a new one
                self.local.conn = None
                if attempt == 2:
                    raise
        try:
            return r.status, json.loads(text)
        except json.JSONDecodeError:
            return r.status, {"raw": text[:200]}

    def __call__(self, method, path, body=None, minutes=0.0, **kw):
        return self.raw(method, path, body, BASE + timedelta(minutes=minutes), **kw)


def event(install, name, payload, minutes, session, seq, consent=True, **extra):
    e = {"event_id": str(uuid.uuid4()), "event_name": name, "schema_version": 1,
         "client_ts": (BASE + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z"),
         "seq": seq, "install_id": install, "account_id": None, "client_session_id": session,
         "app_version": "1.0.1", "rules_version": 10, "platform": "ios",
         "consent": {"analytics": consent}, "payload": payload}
    e.update(extra)
    return e


def level(install, session, level_id, result, minutes, seq, hammers=0):
    attempt = str(uuid.uuid4())
    start = event(install, "level_start", {
        "level_id": level_id, "level_config_version": 1, "attempt_id": attempt, "attempt_number": 1,
        "seed": 7, "moves_allowed": 20, "entry_point": "next_level"}, minutes, session, seq)
    end = event(install, "level_end", {
        "level_id": level_id, "level_config_version": 1, "attempt_id": attempt, "result": result,
        "moves_used": 20 if result != "win" else 12, "moves_remaining": 0 if result != "win" else 8,
        "score": 1000, "goals_remaining": {}, "hammers_used": hammers, "extra_moves_bought": 0,
        "duration_ms": 90_000}, minutes + 1.5, session, seq + 1)
    return [start, end]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", help="a running server; without it, the test starts its own")
    url = ap.parse_args().url
    if url is None:
        import socket
        import tempfile
        sys.path.insert(0, str(ROOT))
        from server.gemserver.app import Server, serve
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        lake = pathlib.Path(tempfile.mkdtemp()) / "lake_smoke"
        serve(Server(lake), host="127.0.0.1", port=port)
        url = f"http://127.0.0.1:{port}"
        print(f"Testing a fresh server at {url}, writing to {lake}/\n")
    api = Api(url)

    def hello(install, platform="ios", minutes=0, **kw):
        return api("POST", "/v1/hello", {"install_id": install, "platform": platform, "country": "US", **kw},
                   minutes)

    def wallet(install, minutes):
        return hello(install, minutes=minutes)[1]["wallet"]

    def send(events, minutes):
        return api("POST", "/v1/events", {"events": events}, minutes)

    # ---- the plumbing
    import time
    for _ in range(30):                                   # the server may still be starting
        try:
            code, body = api.raw("GET", "/v1/health")
            break
        except OSError:
            time.sleep(1)
    else:
        sys.exit(f"No server answered at {url}. Is it running?")
    check("health answers 200", code == 200, (code, body))
    code, _ = api("GET", "/v1/nowhere")
    check("an unknown route is a 404", code == 404, code)
    code, _ = api("POST", "/v1/hello", "this is not json")
    check("a body that isn't JSON is a 400", code == 400, code)
    code, _ = api("POST", "/v1/hello", [1, 2, 3])
    check("a JSON body that isn't an object is a 400", code == 400, code)
    code, _ = api.raw("POST", "/v1/hello", {"install_id": str(uuid.uuid4()), "platform": "ios"},
                      headers={"X-Clock": "yesterday"})
    check("a bad X-Clock is a 400", code == 400, code)
    code, body = hello("not-a-uuid")
    check("hello with an install ID that isn't a UUID is a 400", code == 400, (code, body))
    code, body = hello(str(uuid.uuid4()), platform="gameboy")
    check("hello with an unknown platform is a 400", code == 400, (code, body))
    code, body = api("POST", "/v1/hello", {"platform": "ios"})
    check("hello without an install ID is a 400, not a crash", code == 400, (code, body))

    # ---- a new player
    a, sa = str(uuid.uuid4()), str(uuid.uuid4())
    code, body = hello(a)
    w = body.get("wallet", {})
    check("hello opens a wallet: 200 coins, 5 lives, 3 hammers",
          code == 200 and (w.get("coins_paid", 0) + w.get("coins_earned", 0), w.get("lives"), w.get("hammers"))
          == (200, 5, 3), body)
    check("hello serves config v2 after January 19", body.get("config", {}).get("version") == "v2", body.get("config"))
    hello(a, minutes=1)
    w = wallet(a, 2)
    check("a second hello doesn't grant the starting coins again",
          w["coins_paid"] + w["coins_earned"] == 200, w)

    # ---- events and the ledger
    lost = level(a, sa, 1, "out_of_moves", 3, 1)
    code, body = send(lost, 6)
    check("a valid level start and end are accepted", code == 200 and body.get("accepted", 0) == 2, body)
    check("losing a level costs a life", wallet(a, 6)["lives"] == 4, wallet(a, 6))
    code, body = send(lost, 7)
    check("the same batch sent again is dropped as duplicates",
          body.get("accepted", 0) == 0 and body.get("duplicate", 0) == 2, body)
    check("a duplicate doesn't cost a second life", wallet(a, 7)["lives"] == 4, wallet(a, 7))

    bad = level(a, sa, 2, "win", 8, 3)[0]
    del bad["payload"]["seed"]
    code, body = send([bad], 9)
    check("an event missing a required field is rejected with a reason",
          body.get("accepted", 0) == 0 and body.get("rejected"), body)
    forged = event(a, "coins_changed", {"currency": "coins", "delta": 99999, "balance_after": 99999,
                                        "reason": "level_reward"}, 9, sa, 4)
    code, body = send([forged], 9)
    check("a client can't send a server event (coins_changed)", body.get("accepted", 0) == 0, body)
    check("and it gets no coins from trying", wallet(a, 9)["coins_paid"] + wallet(a, 9)["coins_earned"] == 200)
    stamped = event(a, "heartbeat", {"interval_s": 60, "screen": "title"}, 9, sa, 5, server_ts="2026-01-01T00:00:00Z")
    code, body = send([stamped], 9)
    check("a client can't set server_ts", body.get("accepted", 0) == 0, body)
    code, body = send([event(a, "achievement_unlocked", {}, 9, sa, 6)], 9)
    check("an event with no contract is rejected", body.get("accepted", 0) == 0, body)

    tier = json.load(open(ROOT / "engine" / "levels" / "level_001.json"))["tier"]
    reward = {"normal": 50, "hard": 80, "super_hard": 120}[tier]      # server/config/v1.json
    won = level(a, sa, 1, "win", 10, 7)
    send(won, 12)
    w = wallet(a, 12)
    check(f"a first win on level 1 ({tier}) pays {reward} coins and a hammer",
          (w["coins_paid"] + w["coins_earned"], w["hammers"]) == (200 + reward, 4), w)
    send(level(a, sa, 1, "win", 13, 9), 15)
    w = wallet(a, 15)
    check("winning the same level again pays nothing", w["coins_paid"] + w["coins_earned"] == 200 + reward, w)
    send(level(a, sa, 40, "win", 16, 11), 18)
    w = wallet(a, 18)
    check("a win on a level the player can't have reached pays nothing",
          w["coins_paid"] + w["coins_earned"] == 200 + reward, w)
    send(level(a, sa, 2, "win", 19, 13, hammers=9), 21)          # level 2 pays too, then 9 hammers are claimed
    w = wallet(a, 21)
    check("using more hammers than the wallet holds leaves 0, not a negative count", w["hammers"] == 0, w)

    # ---- lives: refills and regeneration
    seq = 15
    for i in range(4):
        send(level(a, sa, 3, "out_of_moves", 22 + 2 * i, seq), 22 + 2 * i + 2)
        seq += 2
    w = wallet(a, 31)
    check("five losses leave no lives", w["lives"] == 0, w)
    code, body = api("POST", "/v1/lives/refill", {"install_id": a}, 31)
    check("a refill with too few coins is refused", body.get("ok") is False, body)
    w = wallet(a, 31 + 30)
    check("a life comes back after 30 minutes", w["lives"] == 1, w)
    w = wallet(a, 31 + 24 * 60)
    check("lives regenerate to 5 and stop there", w["lives"] == 5, w)
    code, body = api("POST", "/v1/lives/refill", {"install_id": a}, 31 + 24 * 60)
    check("a refill with full lives is refused", body.get("ok") is False, body)

    # ---- the store
    t = 2 * 24 * 60
    code, receipt = api("POST", "/store/checkout", {"install_id": a, "product_id": "coins_1000"}, t)
    check("the store signs a receipt", code == 200 and "signature" in receipt, receipt)
    code, body = api("POST", "/v1/purchase", {"install_id": a, "receipt": receipt}, t + 1)
    check("a signed receipt buys 1,000 coins", body.get("ok") and body["wallet"]["coins_paid"] == 1000, body)
    code, body = api("POST", "/v1/purchase", {"install_id": a, "receipt": receipt}, t + 2)
    check("the same receipt can't be used twice", body.get("ok") is False, body)
    b = str(uuid.uuid4())
    hello(b, minutes=t)
    code, body = api("POST", "/v1/purchase", {"install_id": b, "receipt": receipt}, t + 2)
    check("another install can't use the receipt", body.get("ok") is False, body)
    forged = dict(receipt, body=dict(receipt["body"], coins=1_000_000))
    code, body = api("POST", "/v1/purchase", {"install_id": a, "receipt": forged}, t + 2)
    check("a receipt changed after signing is refused", body.get("ok") is False, body)
    code, body = api("POST", "/store/checkout", {"install_id": a, "product_id": "coins_free"}, t + 2)
    check("an unknown product is a 400", code == 400, (code, body))

    # lose all five lives, then refill with coins
    for i in range(5):
        send(level(a, sa, 3, "out_of_moves", t + 3 + 2 * i, seq), t + 5 + 2 * i)
        seq += 2
    before = wallet(a, t + 14)
    code, body = api("POST", "/v1/lives/refill", {"install_id": a}, t + 14)
    after = body.get("wallet", {})
    check("a refill costs 500 coins and restores 5 lives",
          body.get("ok") and after.get("lives") == 5 and
          before["coins_paid"] + before["coins_earned"] - after["coins_paid"] - after["coins_earned"] == 500,
          (before, body))
    check("earned coins are spent before paid ones",
          after.get("coins_earned") == 0 and after.get("coins_paid") == before["coins_paid"] - (500 - before["coins_earned"]),
          (before, after))
    code, body = api("POST", "/v1/hammers/buy", {"install_id": a}, t + 15)
    check("3 hammers cost 600 coins", body.get("ok") and body["wallet"]["hammers"] == after["hammers"] + 3 and
          body["wallet"]["coins_paid"] == after["coins_paid"] - 600, (after, body))
    code, body = api("POST", "/v1/hammers/buy", {"install_id": a}, t + 16)
    check("and can't be bought without the coins", body.get("ok") is False, body)

    # ---- the budget, by the client's clock
    c, sc = str(uuid.uuid4()), str(uuid.uuid4())
    hello(c, minutes=t)
    beats = [event(c, "heartbeat", {"interval_s": 60, "screen": "level"}, t + 100 + i / 100, sc, i + 1)
             for i in range(15)]
    code, body = send(beats, t + 101)
    check("15 heartbeats in one minute: 10 kept, 5 over budget",
          body.get("accepted", 0) == 10 and body.get("over_budget", 0) == 5, body)
    late = [event(c, "heartbeat", {"interval_s": 60, "screen": "level"}, t + 200 + i, sc, 100 + i)
            for i in range(15)]
    code, body = send(late, t + 400)
    check("15 heartbeats over 15 minutes, sent late in one batch, are all kept", body.get("accepted", 0) == 15, body)

    # ---- consent, linking, and deletion
    d, sd = str(uuid.uuid4()), str(uuid.uuid4())
    hello(d, minutes=t)
    code, body = send([event(d, "heartbeat", {"interval_s": 60, "screen": "title"}, t + 1, sd, 1, consent=False)],
                      t + 2)
    check("an event sent without analytics consent isn't kept", body.get("accepted", 0) == 0, body)
    acct = f"acct-{uuid.uuid4().hex[:8]}"
    code, body = api("POST", "/v1/account/link", {"install_id": c, "account_id": acct}, t + 500)
    check("linking an install to a new account", body.get("ok") and body.get("installs_on_account") == 1, body)
    code, body = api("POST", "/v1/account/link", {"install_id": d, "account_id": acct}, t + 501)
    check("a second install on the same account", body.get("installs_on_account") == 2, body)
    code, body = api("POST", "/v1/privacy", {"kind": "delete", "id_type": "account_id", "id_value": acct}, t + 502)
    check("a deletion by account finds both installs", sorted(body.get("installs", [])) == sorted([c, d]), body)
    code, body = send([event(c, "heartbeat", {"interval_s": 60, "screen": "title"}, t + 503, sc, 500)], t + 503)
    check("a deleted install's events aren't kept", body.get("accepted", 0) == 0, body)
    code, body = api("POST", "/v1/privacy", {"kind": "delete", "id_type": "account_id", "id_value": "nobody"},
                     t + 504)
    check("a deletion for an unknown ID is answered, with no installs", code == 200 and not body.get("installs"),
          (code, body))

    # ---- scores
    code, body = api("POST", "/v1/admin/scores", {"model": "churn", "model_version": "smoke",
                                                  "rows": [{"install_id": a, "score": 0.25}]}, t + 600)
    check("analytics loads a batch of scores", body.get("loaded") == 1, body)
    code, body = api("GET", f"/v1/scores?install_id={a}&model=churn", minutes=t + 601)
    check("the server looks a score up", body.get("score") == 0.25, body)
    code, body = api("GET", f"/v1/scores?install_id={b}&model=churn", minutes=t + 601)
    check("a player with no score gets the default", body.get("model_version") == "default", body)

    # ---- many clients at once
    def one_player(i):
        p, s = str(uuid.uuid4()), str(uuid.uuid4())
        try:
            hello(p, minutes=t + 700)
            _, r = send(level(p, s, 1, "win", t + 700 + i / 1000, 1), t + 702)
            return r.get("accepted", 0), wallet(p, t + 703)
        except OSError as err:                            # a dropped or timed-out connection is a failure, not a crash
            return f"{type(err).__name__}: {err}", None
    with cf.ThreadPoolExecutor(16) as pool:
        got = list(pool.map(one_player, range(200)))
    check("200 players at once, on 16 threads: every event kept and every first win paid once",
          all(n == 2 and w["coins_paid"] + w["coins_earned"] == 200 + reward for n, w in got),
          f"{sum(1 for n, _ in got if n != 2)} of 200 failed, for example {[g for g in got if g[0] != 2][:2]}")

    # ---- refunds, chargebacks, and the books
    code, s1 = api("GET", "/v1/admin/stats", minutes=t + 800)
    code, s2 = api("GET", "/v1/admin/stats", minutes=t + 800)
    check("reading the stats twice changes nothing", s1.get("revenue") == s2.get("revenue"), (s1, s2))
    code, s3 = api("GET", "/v1/admin/stats", minutes=t + 90 * 24 * 60)
    r1, r3 = s1.get("revenue", {}), s3.get("revenue", {})
    check("90 days on, gross revenue is unchanged and reversals only grow",
          r3.get("gross_usd") == r1.get("gross_usd") and r3.get("reversed", 0) >= r1.get("reversed", 0), (r1, r3))
    code, body = api("POST", "/v1/admin/flush", {}, t + 90 * 24 * 60)
    check("flush writes the events to the lake", code == 200, (code, body))

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
