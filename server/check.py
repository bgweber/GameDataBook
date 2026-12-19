"""Checks the game server's routes that the replay doesn't exercise:
hammers, forged and reused receipts, account linking, deletion by
account, model scores, and MMP postbacks. Runs in-process, no network.

    python server/check.py
"""
import pathlib
import shutil
import sys
import tempfile

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.gemserver.app import Server  # noqa: E402

A, B, C = (f"00000000-0000-4000-8000-00000000000{i}" for i in (1, 2, 3))


def main() -> None:
    tmp = pathlib.Path(tempfile.mkdtemp())
    s = Server(tmp / "lake")
    t = pd.Timestamp("2026-02-01T12:00:00Z").timestamp()

    def call(method, path, body=None, query=None, dt=0.0):
        code, out = s.handle(method, path, query or {}, body or {}, t + dt)
        assert code == 200, (path, out)
        return out

    for i in (A, B, C):
        call("POST", "/v1/hello", {"install_id": i, "platform": "ios", "country": "US",
                                   "consent": {"analytics": True}})
    w = call("POST", "/v1/hammers/buy", {"install_id": A})
    assert not w["ok"], "200 starting coins can't buy a 600-coin hammer pack"

    receipt = call("POST", "/store/checkout", {"install_id": A, "product_id": "coins_1000"}, dt=1)
    assert call("POST", "/v1/purchase", {"install_id": A, "receipt": receipt}, dt=2)["ok"]
    again = call("POST", "/v1/purchase", {"install_id": A, "receipt": receipt}, dt=3)
    assert again == {"ok": False, "error": "receipt already used"}
    stolen = call("POST", "/v1/purchase", {"install_id": B, "receipt": receipt}, dt=3)
    assert stolen["error"] == "receipt belongs to another install"
    forged = dict(receipt, body=dict(receipt["body"], coins=99999))
    assert call("POST", "/v1/purchase", {"install_id": A, "receipt": forged}, dt=3)["error"] \
        == "receipt not signed by the store"

    w = call("POST", "/v1/hammers/buy", {"install_id": A}, dt=4)
    assert w["ok"] and w["wallet"]["hammers"] == 6, w
    assert w["wallet"]["coins_earned"] == 0 and w["wallet"]["coins_paid"] == 600, w  # earned coins go first

    assert call("POST", "/mmp/postback", {"install_id": A, "payload": {
        "mmp": "simmmp", "mmp_device_id": "d-1", "is_organic": True,
        "touch_type": None, "mmp_install_ts": "2026-02-01T12:00:00Z"}}, dt=5)["ok"]
    assert not call("POST", "/mmp/postback", {"install_id": A, "payload": {"mmp": "simmmp"}}, dt=5)["ok"]

    assert call("POST", "/v1/account/link", {"install_id": A, "account_id": "acct-1"}, dt=6)["ok"]
    assert call("POST", "/v1/account/link", {"install_id": B, "account_id": "acct-1"},
                dt=7)["installs_on_account"] == 2

    call("POST", "/v1/admin/scores", {"model": "churn", "model_version": "m1",
                                      "rows": [{"install_id": C, "score": 0.8}]}, dt=8)
    assert call("GET", "/v1/scores", query={"install_id": [C], "model": ["churn"]}, dt=8)["score"] == 0.8
    assert call("GET", "/v1/scores", query={"install_id": [A], "model": ["churn"]},
                dt=8)["model_version"] == "default"

    gone = call("POST", "/v1/privacy", {"kind": "delete", "id_type": "account_id", "id_value": "acct-1"}, dt=9)
    assert gone["installs"] == sorted([A, B]), gone
    hb = {"event_id": "11111111-0000-4000-8000-000000000001", "event_name": "heartbeat", "schema_version": 1, "client_ts": "2026-02-01T12:00:10Z",
          "seq": 1, "install_id": A, "account_id": None, "client_session_id": "22222222-0000-4000-8000-000000000001", "app_version": "1.0.1",
          "rules_version": 10, "platform": "ios", "consent": {"analytics": True},
          "payload": {"interval_s": 60, "screen": "level"}}
    call("POST", "/v1/events", {"events": [hb, dict(hb, event_id="11111111-0000-4000-8000-000000000002", install_id=C)]}, dt=10)
    assert s.collector.counts["accepted"] == 1, (s.collector.counts, s.collector.rejected)  # A is blocked, C is not

    call("POST", "/v1/admin/flush", dt=11)
    q = pd.read_parquet(tmp / "lake" / "requests" / "requests.parquet")
    assert list(q.columns) == ["request_id", "kind", "received_ts", "id_type", "id_value"]
    kinds = {p.name for p in (tmp / "lake" / "bronze").iterdir()}
    assert {"account_linked", "attribution", "inventory_changed", "purchase"} <= kinds, kinds
    shutil.rmtree(tmp)
    print("Server checks passed: hammers, receipts, postbacks, linking, scores, deletion, request queue.")


if __name__ == "__main__":
    main()
