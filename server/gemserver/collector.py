"""The collector: what happens to each batch of client events.

1. Check each event against its contract. One that fails is set aside
   with the reason, never written to the lake.
2. Stamp server time, the country, and the config version. The client's
   clock is kept, but it isn't trusted on its own.
3. Keep the first copy of each event_id. Phones retry.
4. Hold each install to a budget of events per minute, per event type.
   Anything over is counted and dropped, and the count is an alert.
5. Accept only what consent allows: nothing from an install whose player
   declined analytics, opted out, or asked to be deleted.

Then the server acts on what it accepted: a level's end goes to the
ledger, and a level's start may expose the player to an experiment.
"""
import sys
from collections import Counter

from .bronze import iso, parse_ts

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "events"))
import validate  # noqa: E402  (the same contract checks as events/validate.py)

SET_BY_SERVER = ("server_ts", "country", "config_version")


class Collector:
    def __init__(self, server):
        self.s = server
        self.envelope, self.contracts = validate.load_contracts()
        self.counts = Counter()          # accepted, duplicate, over_budget, rejected, ...
        self.rejected = Counter()        # reason -> count
        self.over_budget = Counter()     # install_id -> count
        self.alerts = []
        self.window = {}                 # (install, event) -> (minute, count)

    def receive(self, events: list[dict], now: float) -> dict:
        out = Counter()
        st = self.s.state
        cfg = self.s.config.active(now)
        ids = [e.get("event_id") for e in events]
        seen = {r[0] for r in st.all(f"SELECT event_id FROM seen WHERE event_id IN ({','.join('?' * len(ids))})",
                                     *ids)} if ids else set()
        country = {}
        stamp = iso_ts(now)
        for e in events:
            reason = self.check(e)
            if reason:
                self.rejected[reason] += 1
                out["rejected"] += 1
                continue
            install = e["install_id"]
            if install in self.s.blocked or not (e.get("consent") or {}).get("analytics"):
                out["no_consent"] += 1
                continue
            if e["event_id"] in seen:
                out["duplicate"] += 1
                continue
            if not self.within_budget(install, e["event_name"], e["client_ts"], cfg):
                out["over_budget"] += 1
                self.over_budget[install] += 1
                if self.over_budget[install] == 1:
                    self.alerts.append({"ts": stamp, "install_id": install, "event": e["event_name"],
                                        "alert": "over its event budget"})
                continue
            seen.add(e["event_id"])
            st.run("INSERT INTO seen VALUES (?)", e["event_id"])
            if install not in country:
                w = st.one("SELECT country FROM wallets WHERE install_id = ?", install)
                country[install] = w[0] if w else None
            e = {**e, "server_ts": stamp, "country": country[install], "config_version": cfg["version"]}
            self.s.bronze.add(e)
            out["accepted"] += 1
            self.act(e, now)
        self.counts.update(out)
        return dict(out)

    def check(self, e: dict) -> str | None:
        """The first problem with an event, or None. The same checks as
        events/validate.py, plus the rules for what only the server sets."""
        name = e.get("event_name")
        c = self.contracts.get(name)
        if c is None:
            return f"{name}: no contract for this event"
        if c["source"] != "client":
            return f"{name}: a server event sent by a client"
        for k in SET_BY_SERVER:
            if e.get(k) is not None:
                return f"{name}: {k} is set by the server, not the client"
        if e.get("schema_version") != c["version"]:
            return f"{name}: schema_version {e.get('schema_version')} isn't the contract's {c['version']}"
        if e.get("seq") is None or e.get("client_ts") is None:
            return f"{name}: client event without seq or client_ts"
        problems = Counter()
        env = {k: v for k, v in e.items() if k != "payload"} | {"payload": {}, "server_ts": "set"}
        validate.check_fields(self.envelope["fields"], env, problems, name)
        validate.check_fields(c["fields"], e.get("payload") or {}, problems, f"{name}.payload")
        return next(iter(problems), None)

    def check_payload(self, name: str, payload: dict) -> str | None:
        """The payload checks alone, for events the server writes itself."""
        problems = Counter()
        validate.check_fields(self.contracts[name]["fields"], payload or {}, problems, f"{name}.payload")
        return next(iter(problems), None)

    def within_budget(self, install: str, name: str, client_ts: str, cfg: dict) -> bool:
        """At most N events per install, per event type, per minute of play,
        by the client's clock: a phone that was offline sends hours of events
        at once, and that's fine, but no honest client logs sixty heartbeats
        in one minute. Counts live in memory."""
        limits = cfg["collector"]["budget_per_minute"]
        limit = limits.get(name, limits["default"])
        minute = client_ts[:16]
        m, n = self.window.get((install, name), (minute, 0))
        n = n + 1 if m == minute else 1
        self.window[(install, name)] = (minute, n)
        return n <= limit

    def act(self, e: dict, now: float) -> None:
        """The ledger dates what happened in a level by when it happened: the
        client's clock, as long as it's believable (not ahead of the server,
        not more than 30 days behind), the same rule the pipeline uses for
        event time in Chapter 8. A phone that sends a session's events at its
        end still starts the life clock when the level was lost."""
        name, install, p = e["event_name"], e["install_id"], e.get("payload") or {}
        if self.s.ledger.wallet(install) is None:
            return
        t = parse_ts(e["client_ts"]).timestamp()
        if not (now - 30 * 86400 <= t <= now + 300):
            t = now
        now = min(t, now)
        if name == "level_start":
            self.s.ledger.level_started(install, now)
            self.s.expose(install, now, p.get("level_id"))
        elif name == "level_end":
            self.s.ledger.level_ended(install, now, p)


def iso_ts(now: float) -> str:
    import datetime as dt
    return iso(dt.datetime.fromtimestamp(now, dt.timezone.utc))
