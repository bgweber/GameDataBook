"""The server itself: a tiny JSON router over Python's http.server, and the
Server object that ties the parts together.

A real game server would use a web framework such as FastAPI; Gem Garden's
needs a handful of routes, so a dictionary of them is enough, and the tools
image needs nothing new.

The clock: every request may carry an X-Clock header, an ISO time. The
simulator's players live in January 2026, so when they're replayed through
the server, the header tells it what time it is for them. Without the
header, the server uses the real time.
"""
import datetime as dt
import json
import os
import pathlib
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .bronze import Bronze, iso
from .collector import Collector
from .config import Config
from .ledger import Ledger
from .state import State
from .store import FakeStore

ROOT = pathlib.Path(__file__).resolve().parents[2]
APP_VERSION, RULES_VERSION = "1.0.0", 10


def ts(now: float) -> str:
    return iso(dt.datetime.fromtimestamp(now, dt.timezone.utc))


PLATFORMS = {"ios", "android", "web"}


def state_path(lake: pathlib.Path) -> pathlib.Path:
    """Where the server keeps its database. By default it sits beside the
    lake, but GEMSERVER_STATE_DIR moves it: SQLite is slow on a folder that
    Docker Desktop shares from Windows, so in Docker it lives in a volume."""
    folder = os.environ.get("GEMSERVER_STATE_DIR")
    return pathlib.Path(folder) / f"{lake.resolve().name}.sqlite" if folder else lake / "server" / "state.sqlite"


class Server:
    def __init__(self, lake: pathlib.Path, config_dir: pathlib.Path = ROOT / "server" / "config",
                 state: pathlib.Path | None = None):
        self.lake = lake
        lake.mkdir(parents=True, exist_ok=True)
        self.state = State(state or state_path(lake))
        self.config = Config(config_dir)
        self.collector = Collector(self)
        self.bronze = Bronze(lake, self.collector.contracts)
        self.ledger = Ledger(self)
        self.store = FakeStore()
        self.reversals_done: set = set()
        self.blocked = {r[0] for r in self.state.all("SELECT install_id FROM blocked")}
        self.lock = threading.RLock()
        self.routes = {
            ("GET", "/v1/health"): lambda q, b, now: {"ok": True, "time": ts(now)},
            ("POST", "/v1/hello"): self.hello,
            ("POST", "/v1/events"): lambda q, b, now: self.collector.receive(b.get("events", []), now),
            ("POST", "/v1/lives/refill"): lambda q, b, now: self.ledger.refill(b["install_id"], now),
            ("POST", "/v1/hammers/buy"): lambda q, b, now: self.ledger.buy_hammers(b["install_id"], now),
            ("POST", "/v1/purchase"): self.purchase,
            ("POST", "/store/checkout"): self.checkout,
            ("POST", "/v1/account/link"): self.link,
            ("POST", "/v1/privacy"): self.privacy,
            ("POST", "/mmp/postback"): self.postback,
            ("GET", "/v1/scores"): self.score,
            ("POST", "/v1/admin/scores"): self.load_scores,
            ("POST", "/v1/admin/settle"): lambda q, b, now: {"reversals": self.settle(now)},
            ("POST", "/v1/admin/flush"): self.flush,
            ("GET", "/v1/admin/stats"): self.stats,
        }

    # -------------------------------------------------------------- requests
    def handle(self, method: str, path: str, query: dict, body: dict, now: float) -> tuple[int, dict]:
        route = self.routes.get((method, path))
        if route is None:
            return 404, {"error": f"no route {method} {path}"}
        if not isinstance(body, dict):
            return 400, {"error": "bad request: the body must be a JSON object"}
        with self.lock, self.state.lock:
            # One transaction per request: all of its changes, or none of them.
            self.state.db.execute("BEGIN")
            try:
                self.settle(now)
                out = 200, route(query, body, now)
                self.state.db.execute("COMMIT")
                return out
            except (KeyError, ValueError, TypeError, AttributeError) as err:
                self.state.db.execute("ROLLBACK")
                return 400, {"error": f"bad request: {type(err).__name__} {err}"}
            except BaseException:
                self.state.db.execute("ROLLBACK")
                raise

    def settle(self, now: float) -> int:
        """Applies the store's refunds and chargebacks that have arrived."""
        due = self.store.due(now, self.reversals_done)
        for when, kind, body in due:
            self.reversals_done.add(body["transaction_id"])
            self.ledger.reversed(when, kind, body)
        return len(due)

    # ------------------------------------------------------------ the parts
    def emit(self, name: str, install_id: str, now: float, payload: dict) -> None:
        """Records a server event: created here, in the same step as the
        change it describes, so it carries no client time and no seq."""
        r = self.state.one("SELECT platform, country, account_id, consent FROM wallets WHERE install_id = ?",
                           install_id)
        platform, country, account, consent = r if r else (None, None, None, 1)
        problem = self.collector.check_payload(name, payload)
        if problem:                       # the server holds itself to the contracts too
            raise ValueError(problem)
        self.bronze.add({
            "event_id": str(uuid.uuid4()), "event_name": name,
            "schema_version": self.collector.contracts[name]["version"], "client_ts": None,
            "server_ts": ts(now), "seq": None, "install_id": install_id, "account_id": account,
            "client_session_id": None, "app_version": APP_VERSION, "rules_version": RULES_VERSION,
            "platform": platform, "consent": {"analytics": bool(consent)}, "country": country,
            "config_version": self.config.active(now)["version"], "payload": payload})

    def hello(self, q, b, now):
        """A client's first call when it opens: the server creates the
        wallet if the install is new, and answers with the config and the
        install's variants. Country stands in for what a real server would
        look up from the request's address."""
        install = b["install_id"]
        uuid.UUID(install)                                    # ValueError: a 400, not a wallet
        if b.get("platform") not in PLATFORMS:
            raise ValueError(f"platform must be one of {sorted(PLATFORMS)}")
        self.ledger.open(install, now, b.get("platform"), b.get("country"),
                         bool((b.get("consent") or {}).get("analytics", True)), b.get("account_id"))
        self.ledger.regen(install, now)                       # the client shows the lives it has now
        cfg = self.config.for_install(install, now)
        for exp, v in cfg["experiments"].items():
            self.state.run("INSERT OR IGNORE INTO exposures VALUES (?, ?, ?, ?, NULL)", install, exp,
                           v["variant"], now)
        return {"config": cfg, "wallet": self.ledger.wallet(install)}

    def expose(self, install_id: str, now: float, level_id) -> None:
        """An experiment's variant changes what the player sees only when
        they reach its surface: the first time is the exposure."""
        for e in self.config.active(now)["experiments"]:
            if e.get("level_id") != level_id:
                continue
            r = self.state.one("SELECT variant, assigned_ts, exposed_ts FROM exposures "
                               "WHERE install_id = ? AND experiment_id = ?", install_id, e["id"])
            if r and r[2] is None:
                self.state.run("UPDATE exposures SET exposed_ts = ? WHERE install_id = ? AND experiment_id = ?",
                               now, install_id, e["id"])
                self.emit("experiment_exposure", install_id, now, {
                    "experiment_id": e["id"], "variant": r[0], "unit": e["unit"],
                    "assigned_ts": ts(r[1]), "surface": e["surface"]})

    def checkout(self, q, b, now):
        packs = self.config.active(now)["economy"]["coin_packs"]
        return self.store.checkout(b["install_id"], b["product_id"], packs, now)

    def purchase(self, q, b, now):
        body = self.store.verify(b.get("receipt") or {})
        if body is None:
            return {"ok": False, "error": "receipt not signed by the store"}
        if body["install_id"] != b["install_id"]:
            return {"ok": False, "error": "receipt belongs to another install"}
        if self.state.one("SELECT 1 FROM purchases WHERE transaction_id = ?", body["transaction_id"]):
            return {"ok": False, "error": "receipt already used"}
        return self.ledger.purchased(b["install_id"], now, body)

    def postback(self, q, b, now):
        """The attribution partner (MMP) calls the server when it has
        matched a mobile install to an ad click, or decided it was organic.
        A real postback is signed by the MMP; this one is trusted."""
        install = b["install_id"]
        if install in self.blocked:
            return {"ok": False, "error": "install has asked to be left out"}
        problem = self.collector.check_payload("attribution", b["payload"])
        if problem:
            return {"ok": False, "error": problem}
        self.emit("attribution", install, now, b["payload"])
        return {"ok": True}

    def link(self, q, b, now):
        """Signing in ties the install to an account. When both the install
        and the account have progress, the player chose which to keep
        (body "keep": "account" or "device")."""
        install, account = b["install_id"], b["account_id"]
        st = self.state
        if st.one("SELECT 1 FROM links WHERE install_id = ? AND account_id = ? AND valid_to IS NULL",
                  install, account):
            progress = "already_linked"
        else:
            mine = st.one("SELECT count(*) FROM levels_won WHERE install_id = ?", install)[0] > 0
            theirs = st.one("SELECT count(*) FROM levels_won w JOIN links l USING (install_id) "
                            "WHERE l.account_id = ?", account)[0] > 0
            progress = ("kept_device" if b.get("keep") == "device" else "kept_account") if mine and theirs \
                else "carried_over"
        new = st.one("SELECT 1 FROM links WHERE account_id = ?", account) is None
        if progress != "already_linked":
            st.run("UPDATE links SET valid_to = ? WHERE install_id = ? AND valid_to IS NULL", now, install)
            st.run("INSERT INTO links VALUES (?, ?, ?, ?, NULL)", install, account, b.get("provider", "dev"), now)
            st.run("UPDATE wallets SET account_id = ? WHERE install_id = ?", account, install)
        n = st.one("SELECT count(DISTINCT install_id) FROM links WHERE account_id = ?", account)[0]
        self.emit("account_linked", install, now, {
            "account_id": account, "provider": b.get("provider", "dev"), "is_new_account": new,
            "installs_on_account": n, "trigger": b.get("trigger", "title_screen"), "progress": progress})
        return {"ok": True, "installs_on_account": n}

    def privacy(self, q, b, now):
        """An opt-out or deletion request names one ID. The server finds
        every install that belongs to the same player, stops accepting
        their analytics events, and queues the request for the lake's
        deletion job (Chapter 10)."""
        kind, id_type, value = b["kind"], b["id_type"], b["id_value"]
        if kind not in ("delete", "withdraw"):
            raise ValueError("kind must be delete or withdraw")
        st = self.state
        if id_type == "account_id":
            installs = {r[0] for r in st.all("SELECT install_id FROM links WHERE account_id = ?", value)}
        else:
            installs = {value}
            for (acct,) in st.all("SELECT DISTINCT account_id FROM links WHERE install_id = ?", value):
                installs |= {r[0] for r in st.all("SELECT install_id FROM links WHERE account_id = ?", acct)}
        rid = f"req-{st.one('SELECT count(*) FROM requests')[0]:05d}"
        st.run("INSERT INTO requests VALUES (?, ?, ?, ?, ?)", rid, kind, now, id_type, value)
        for i in installs:
            st.run("INSERT OR IGNORE INTO blocked VALUES (?, ?, ?)", i, rid, now)
            self.blocked.add(i)
        return {"request_id": rid, "installs": sorted(installs)}

    def score(self, q, b, now):
        install, model = q["install_id"][0], q["model"][0]
        r = self.state.one("SELECT score, model_version FROM scores WHERE install_id = ? AND model = ?",
                           install, model)
        return {"score": r[0], "model_version": r[1]} if r else {"score": None, "model_version": "default"}

    def load_scores(self, q, b, now):
        rows = [(r["install_id"], b["model"], r["score"], b["model_version"], now) for r in b["rows"]]
        self.state.db.executemany("INSERT OR REPLACE INTO scores VALUES (?, ?, ?, ?, ?)", rows)
        return {"loaded": len(rows)}

    def flush(self, q, b, now):
        """Writes buffered events to bronze, and the request queue where the
        Chapter 10 deletion job reads it."""
        written = self.bronze.flush()
        reqs = self.state.all("SELECT request_id, kind, received_ts, id_type, id_value FROM requests")
        if reqs:
            import pandas as pd
            d = pd.DataFrame(reqs, columns=["request_id", "kind", "received_ts", "id_type", "id_value"])
            d["received_ts"] = pd.to_datetime(d.received_ts, unit="s", utc=True)
            (self.lake / "requests").mkdir(exist_ok=True)
            d.to_parquet(self.lake / "requests" / "requests.parquet", index=False)
        return {"written": written, "requests": len(reqs)}

    def stats(self, q, b, now):
        c = self.collector
        gross = self.state.one("SELECT coalesce(sum(usd), 0), count(*) FROM purchases")
        rev = self.state.one("SELECT coalesce(sum(usd), 0), count(*) FROM purchases WHERE reversed IS NOT NULL")
        return {"revenue": {"gross_usd": round(gross[0], 2), "purchases": gross[1],
                            "reversed_usd": round(rev[0], 2), "reversed": rev[1]},
                "collector": dict(c.counts), "rejected": dict(c.rejected), "alerts": c.alerts[:20],
                "installs_over_budget": len(c.over_budget), "ledger_anomalies": self.ledger.anomalies,
                "anomaly_installs": {k: sorted(v) for k, v in self.ledger.anomaly_installs.items()},
                "config_versions": [v["version"] for v in self.config.versions]}


class Handler(BaseHTTPRequestHandler):
    server_version = "GemGarden/1"
    protocol_version = "HTTP/1.1"      # keep-alive: a client reuses one connection for many calls
    disable_nagle_algorithm = True     # else each kept-alive reply waits ~40 ms for a delayed ACK
    app: Server = None

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass                       # the client hung up; nothing to tell it

    def _now(self) -> float:
        h = self.headers.get("X-Clock")
        return dt.datetime.fromisoformat(h.replace("Z", "+00:00")).timestamp() if h else time.time()

    def _go(self, method: str) -> None:
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""            # read it all first, so the connection stays in step
        try:
            now = self._now()
        except ValueError:
            return self._send(400, {"error": "X-Clock is not an ISO time"})
        u = urlparse(self.path)
        try:
            body = json.loads(raw) if raw else {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._send(400, {"error": "body is not JSON"})
        try:
            self._send(*self.app.handle(method, u.path, parse_qs(u.query), body, now))
        except Exception as err:                                # a bug: say so, keep serving
            self._send(500, {"error": f"server error: {type(err).__name__} {err}"})

    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        self._go("POST")

    def log_message(self, *args):   # quiet: the collector counts what matters
        pass


class HTTPServer(ThreadingHTTPServer):
    # Python's default queue holds 5 waiting connections; past that, new
    # ones are dropped and the client waits to retry. Behind Docker
    # Desktop's port forwarding, 16 clients at once timed out (Dec 18).
    request_queue_size = 128
    daemon_threads = True


def serve(app: Server, host: str = "0.0.0.0", port: int = 8081) -> ThreadingHTTPServer:
    Handler.app = app
    httpd = HTTPServer((host, port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd
