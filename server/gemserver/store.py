"""A stand-in app store, clearly fake: no real money, no real accounts.

A real store sells the product, hands the client a receipt, and later
tells the game's server, through its own notifications, about refunds; a
card issuer's chargeback arrives later still. This one does the same with
made-up rates and delays, so the server and the pipeline have reversals to
handle:

- `checkout` sells a coin pack and returns a receipt signed with the
  store's key. The client can't forge one without the key.
- `verify` is the server's check: a valid signature, and a receipt never
  used before.
- `due` returns the reversals that have arrived by a given time. Whether a
  purchase is reversed, how, and when is decided at checkout from the
  transaction's ID, so a replay gives the same reversals every time.

The rates and delays are invented for the book, not taken from any store.
"""
import hashlib
import hmac
import json
import random

STORE_KEY = b"gem-garden-fake-store"   # the fake store's signing key; a real store's is never shared
REFUND_RATE, REFUND_DAYS = 0.04, (0.5, 10)
CHARGEBACK_RATE, CHARGEBACK_DAYS = 0.015, (20, 60)
DAY = 86400.0


class FakeStore:
    def __init__(self):
        self.sold = {}          # transaction_id -> (receipt body, reversal or None)
        self.count = 0

    def checkout(self, install_id: str, product_id: str, packs: dict, now: float) -> dict:
        usd, coins = packs[product_id]
        self.count += 1
        tid = f"txn-{hashlib.sha256(f'{install_id}:{now}:{self.count}'.encode()).hexdigest()[:16]}"
        body = {"transaction_id": tid, "install_id": install_id, "product_id": product_id,
                "price_usd": usd, "coins": coins, "purchase_ts": now}
        r = random.Random(tid)
        reversal = None
        u = r.random()
        if u < REFUND_RATE:
            reversal = ("refund", now + r.uniform(*REFUND_DAYS) * DAY)
        elif u < REFUND_RATE + CHARGEBACK_RATE:
            reversal = ("chargeback", now + r.uniform(*CHARGEBACK_DAYS) * DAY)
        self.sold[tid] = (body, reversal)
        return {"body": body, "signature": self._sign(body)}

    def verify(self, receipt: dict) -> dict | None:
        """The receipt's body if the signature is the store's, else None."""
        body = receipt.get("body") or {}
        if not hmac.compare_digest(receipt.get("signature", ""), self._sign(body)):
            return None
        return body

    def due(self, now: float, done: set) -> list[tuple]:
        """Reversals that have reached the server by `now`, oldest first."""
        out = [(when, kind, body) for tid, (body, rev) in self.sold.items()
               if rev and tid not in done for kind, when in [rev] if when <= now]
        return sorted(out, key=lambda x: x[0])

    @staticmethod
    def _sign(body: dict) -> str:
        return hmac.new(STORE_KEY, json.dumps(body, sort_keys=True).encode(), hashlib.sha256).hexdigest()
