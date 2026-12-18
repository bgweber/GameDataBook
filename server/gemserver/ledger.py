"""The ledger: the server is the authority on what each install owns.

Coins, lives, and hammers live here, not in the client. Every change is
written to the wallet and recorded as a server event in the same step
(coins_changed, lives_changed, inventory_changed), so an event can't be
lost unless the change was. The client asks; the ledger decides.

Coins come in two kinds, kept apart: paid coins, bought with money, and
earned coins, from starting grants and first wins. Spending takes earned
coins first. A refund or chargeback takes back the paid coins it bought,
as far as the player still has them.

The rules are the web game's (web/src/economy.ts), with their numbers
from the active config: five lives, one back every 30 minutes, a lost
level costs a life, a first win pays coins by the level's tier and a
hammer, coins refill lives and buy hammers.
"""
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


class Levels:
    """Each level's tier, from the level files, and the level that a level
    past the last one plays like (the game repeats its later levels)."""

    def __init__(self, folder: pathlib.Path = ROOT / "engine" / "levels"):
        self.tier = {}
        for f in sorted(folder.glob("level_*.json")):
            d = json.loads(f.read_text())
            self.tier[int(f.stem.split("_")[1])] = d.get("tier", "normal")
        self.count = max(self.tier)

    def plays_like(self, level: int, later_from: int) -> int:
        if level <= self.count:
            return level
        start = min(later_from, self.count // 2 + 1)
        return start + (level - self.count - 1) % (self.count - start + 1)


# The fake store stands in for each platform's real one.
PROVIDERS = {"ios": "app_store", "android": "google_play", "web": "test"}


class Ledger:
    def __init__(self, server):
        self.s = server
        self.levels = Levels()
        self.anomalies = {"start_without_life": 0, "refill_refused": 0, "locked_level_win": 0,
                          "hammers_overused": 0}
        self.anomaly_installs: dict[str, set] = {k: set() for k in self.anomalies}

    # ------------------------------------------------------------ wallets
    def open(self, install_id: str, now: float, platform: str, country: str, consent: bool,
             account_id: str | None = None) -> bool:
        """Creates the wallet on an install's first contact, with its
        starting grants. Returns True if it was new."""
        st = self.s.state
        if st.one("SELECT 1 FROM wallets WHERE install_id = ?", install_id):
            return False
        eco = self.s.config.active(now)["economy"]
        st.run("INSERT INTO wallets VALUES (?, 0, ?, ?, NULL, ?, ?, ?, ?, ?, ?)", install_id,
               eco["starting_coins"], eco["max_lives"], eco["starting_hammers"], platform, country,
               account_id, int(consent), now)
        self._coins_event(install_id, now, eco["starting_coins"], "starting_grant")
        self._lives_event(install_id, now, eco["max_lives"], "starting_grant")
        self._hammer_event(install_id, now, eco["starting_hammers"], "starting_grant")
        return True

    def wallet(self, install_id: str) -> dict | None:
        r = self.s.state.one("SELECT coins_paid, coins_earned, lives, life_clock, hammers FROM wallets "
                             "WHERE install_id = ?", install_id)
        if r is None:
            return None
        return dict(zip(("coins_paid", "coins_earned", "lives", "life_clock", "hammers"), r))

    # -------------------------------------------------------------- lives
    def regen(self, install_id: str, now: float) -> int:
        """Lives come back with time; applied lazily, whenever the ledger
        looks at an install's lives, as the web game does."""
        w = self.wallet(install_id)
        eco = self.s.config.active(now)["economy"]
        step = eco["life_minutes"] * 60
        if w["lives"] < eco["max_lives"] and w["life_clock"] is not None:
            back = int((now - w["life_clock"]) // step)
            if back > 0:
                gained = min(back, eco["max_lives"] - w["lives"])
                lives = w["lives"] + gained
                clock = None if lives >= eco["max_lives"] else w["life_clock"] + back * step
                self.s.state.run("UPDATE wallets SET lives = ?, life_clock = ? WHERE install_id = ?",
                                 lives, clock, install_id)
                self._lives_event(install_id, now, gained, "regenerated")
                return lives
        return w["lives"]

    def level_started(self, install_id: str, now: float) -> None:
        if self.regen(install_id, now) == 0:
            self._anomaly("start_without_life", install_id)  # the client started a level the ledger says it can't

    def _anomaly(self, kind: str, install_id: str) -> None:
        self.anomalies[kind] += 1
        self.anomaly_installs[kind].add(install_id)

    def level_ended(self, install_id: str, now: float, payload: dict) -> None:
        level, result = payload.get("level_id"), payload.get("result")
        if result == "win":
            top = self.s.state.one("SELECT max(level_id) FROM levels_won WHERE install_id = ?", install_id)[0] or 0
            if level is None or level > top + 1:
                self._anomaly("locked_level_win", install_id)  # a win the player couldn't have reached: no reward
            elif self.s.state.run("INSERT OR IGNORE INTO levels_won VALUES (?, ?)", install_id, level):
                c = self.s.config.active(now)
                tier = self.levels.tier[self.levels.plays_like(level, c["levels"]["later_from"])]
                self._change_coins(install_id, now, c["economy"]["first_win_coins"][tier], "level_reward",
                                   earned=True, level_id=level, ref_id=payload.get("attempt_id"))
                self._change_hammers(install_id, now, c["economy"]["first_win_hammers"], "first_win_reward",
                                     level_id=level, ref_id=payload.get("attempt_id"))
        elif result in ("out_of_moves", "storm", "stuck") or (result == "quit" and payload.get("moves_used", 0) > 0):
            lives = self.regen(install_id, now)
            if lives > 0:
                clock = self.wallet(install_id)["life_clock"]
                self.s.state.run("UPDATE wallets SET lives = ?, life_clock = ? WHERE install_id = ?", lives - 1,
                                 now if clock is None else clock, install_id)
                self._lives_event(install_id, now, -1, "level_lost" if result != "quit" else "level_quit",
                                  level_id=level, ref_id=payload.get("attempt_id"))
        if payload.get("hammers_used"):
            have = self.wallet(install_id)["hammers"]
            used = min(payload["hammers_used"], have)
            if payload["hammers_used"] > have:
                self._anomaly("hammers_overused", install_id)   # the client used hammers it didn't have
            if used:
                self._change_hammers(install_id, now, -used, "used", level_id=level,
                                     ref_id=payload.get("attempt_id"))

    def refill(self, install_id: str, now: float) -> dict:
        eco = self.s.config.active(now)["economy"]
        lives = self.regen(install_id, now)
        w = self.wallet(install_id)
        if lives >= eco["max_lives"] or w["coins_paid"] + w["coins_earned"] < eco["refill_coins"]:
            self._anomaly("refill_refused", install_id)
            return {"ok": False, "wallet": w}
        self._change_coins(install_id, now, -eco["refill_coins"], "lives_refill")
        self.s.state.run("UPDATE wallets SET lives = ?, life_clock = NULL WHERE install_id = ?",
                         eco["max_lives"], install_id)
        self._lives_event(install_id, now, eco["max_lives"] - lives, "refill")
        return {"ok": True, "wallet": self.wallet(install_id)}

    def buy_hammers(self, install_id: str, now: float) -> dict:
        pack = self.s.config.active(now)["economy"]["hammer_pack"]
        w = self.wallet(install_id)
        if w["coins_paid"] + w["coins_earned"] < pack["coins"]:
            return {"ok": False, "wallet": w}
        ref = f"hammers-{install_id[:8]}-{int(now)}"
        self._change_coins(install_id, now, -pack["coins"], "hammer_pack", ref_id=ref)
        self._change_hammers(install_id, now, pack["hammers"], "store_pack", ref_id=ref)
        return {"ok": True, "wallet": self.wallet(install_id)}

    # -------------------------------------------------------------- money
    def purchased(self, install_id: str, now: float, body: dict) -> dict:
        st = self.s.state
        first = st.one("SELECT 1 FROM purchases WHERE install_id = ?", install_id) is None
        platform = st.one("SELECT platform FROM wallets WHERE install_id = ?", install_id)[0]
        st.run("INSERT INTO purchases VALUES (?, ?, ?, ?, ?, ?, NULL)", body["transaction_id"], install_id,
               body["product_id"], body["price_usd"], body["coins"], now)
        self.s.emit("purchase", install_id, now, {
            "transaction_id": body["transaction_id"], "product_id": body["product_id"],
            "price_local": body["price_usd"], "currency_local": "USD", "price_usd_gross": body["price_usd"],
            "coins_granted": body["coins"], "payment_provider": PROVIDERS.get(platform, "test"), "is_first_purchase": first})
        self._change_coins(install_id, now, body["coins"], "purchase", earned=False, ref_id=body["transaction_id"])
        return {"ok": True, "wallet": self.wallet(install_id)}

    def reversed(self, when: float, kind: str, body: dict) -> None:
        """A refund or chargeback arrived: take back the paid coins it
        bought, as far as the player still has them."""
        st = self.s.state
        install_id, tid = body["install_id"], body["transaction_id"]
        st.run("UPDATE purchases SET reversed = ? WHERE transaction_id = ?", kind, tid)
        back = min(body["coins"], self.wallet(install_id)["coins_paid"])
        self.s.emit("purchase_reversed", install_id, when, {
            "transaction_id": tid, "kind": kind, "price_usd_gross": body["price_usd"], "coins_reversed": back,
            "purchase_ts": dt.datetime.fromtimestamp(body["purchase_ts"], dt.timezone.utc)})
        if back:
            self._change_coins(install_id, when, -back, kind, earned=False, ref_id=tid)

    # ------------------------------------------------------------ changes
    def _change_coins(self, install_id, now, delta, reason, earned=None, **extra):
        w = self.wallet(install_id)
        paid, earned_ = w["coins_paid"], w["coins_earned"]
        if delta >= 0:
            if earned is False:
                paid += delta
            else:
                earned_ += delta
        elif earned is False:            # a reversal takes paid coins only
            paid += delta
        else:                            # spending: earned coins first, then paid
            take = min(earned_, -delta)
            earned_ -= take
            paid -= (-delta - take)
        self.s.state.run("UPDATE wallets SET coins_paid = ?, coins_earned = ? WHERE install_id = ?",
                         paid, earned_, install_id)
        self._coins_event(install_id, now, delta, reason, **extra)

    def _change_hammers(self, install_id, now, delta, reason, **extra):
        self.s.state.run("UPDATE wallets SET hammers = max(0, hammers + ?) WHERE install_id = ?", delta, install_id)
        self._hammer_event(install_id, now, delta, reason, **extra)

    def _coins_event(self, install_id, now, delta, reason, **extra):
        w = self.wallet(install_id)
        self.s.emit("coins_changed", install_id, now, {
            "currency": "coins", "delta": delta, "balance_after": w["coins_paid"] + w["coins_earned"],
            "paid_balance_after": w["coins_paid"], "reason": reason, **extra})

    def _lives_event(self, install_id, now, delta, reason, **extra):
        w = self.wallet(install_id)
        eco = self.s.config.active(now)["economy"]
        nxt = None
        if w["life_clock"] is not None:
            nxt = max(0, int(w["life_clock"] + eco["life_minutes"] * 60 - now))
        self.s.emit("lives_changed", install_id, now, {
            "delta": delta, "lives_after": w["lives"], "lives_max": eco["max_lives"], "reason": reason,
            "seconds_to_next_life": nxt, **extra})

    def _hammer_event(self, install_id, now, delta, reason, **extra):
        self.s.emit("inventory_changed", install_id, now, {
            "item": "hammer", "delta": delta, "count_after": self.wallet(install_id)["hammers"],
            "reason": reason, **extra})
