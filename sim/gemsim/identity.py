"""Who is behind each install: the identity layer of the simulator.

The player model in play.py simulates people. A real game never sees people,
only install IDs, and a person can have several: they delete the app and
reinstall it, play on a second device, or lose a browser's storage. Some sign
in, which links an install to an account; some decline analytics, which keeps
their gameplay events out of the data. This module decides all of that per
person, session by session, and tells the writer which install, account,
platform, and consent each event carries. Chapter 6 measures what it does to
the metrics.

Off by default (`python -m gemsim --identity` turns it on), so the main lake
behind Chapters 4 and 5 keeps one install per person. It draws from its own
random stream, so turning it on doesn't change what the players do, only the
IDs their events carry.

Simplifications, stated in Chapter 6:
- A reinstall keeps the person's progress, lives, and coins, as if restored
  from the platform's cloud save, even without signing in.
- A second device is a web browser, and a person who starts one signs in on
  both, because only an account carries progress between them.
- A browser whose storage is cleared is signed in again or abandoned; the
  simulator doesn't model a person starting over from level 1.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

DAY = 86400.0

# Assumptions, not measurements. Chapter 6 says so, and its Try it turns them up.
PARAMS = {
    "reinstall_gap_days": 3,        # a session after this long a break...
    "reinstall_after_gap": 0.35,    # ...comes from a reinstall this often
    "reinstall_any": 0.002,         # chance any other session comes from one
    "browser_min_sessions": 5,      # people with this many sessions or more...
    "browser_share": 0.12,          # ...take up a browser this often
    "browser_session": 0.35,        # once they have, share of sessions in it
    "storage_gap_days": 7,          # a browser idle this long...
    "storage_reset": 0.5,           # ...loses its storage this often (Safari-like)
    "reset_sign_in": 0.85,          # after a reset, signs in again (else drops the browser)
    "payer_sign_in": 0.5,           # payers sign in at their first purchase this often
    "other_sign_in": 0.12,          # everyone else signs in at some session this often
    "resign_after_reinstall": 0.7,  # signed-in people sign in again after a reinstall
    "att_opt_in": 0.3,              # iOS: allows tracking (IDFA), so the MMP knows the device
    "analytics_opt_in_eu": 0.7,     # EU and UK: agrees to analytics; elsewhere no prompt
}
EU_UK = {"GB", "DE", "PL", "ES"}
BROWSERS = ["Chrome 131", "Safari 18.1", "Edge 131", "Firefox 133"]


@dataclass
class Install:
    install_id: str
    k: int                 # the person, as an index into the writer's players
    platform: str
    reason: str            # first, reinstall, second_device, storage_reset
    first_ts: float        # simulation seconds
    mmp_device_id: str | None   # None, "@first", or the ID once the writer sets it
    linked_ts: float = np.nan


class Identity:
    """Identity for one chunk of players. With enabled=False every person has
    exactly one install, no account, and analytics consent, which is how the
    simulator behaved before Chapter 6."""

    def __init__(self, players, idx: np.ndarray, sessions: np.ndarray, purchases, countries,
                 seed: int, chunk: int, uuid_fn, enabled: bool, params: dict | None = None):
        self.p = {**PARAMS, **(params or {})}
        self.enabled = enabled
        self.rng = np.random.default_rng([seed, 6, chunk])
        self.uuids = lambda n: uuid_fn(self.rng, n)
        self.players = players
        self.installs: list[Install] = []
        self.links: list[dict] = []           # account_linked events
        self.account: dict[int, str] = {}     # person -> account_id
        self.analytics: dict[int, bool] = {}
        self.att: dict[int, bool] = {}
        self.first: dict[int, int] = {}       # person -> their first install's index
        s = pd.DataFrame({"k": sessions[:, 0].astype(int), "start": sessions[:, 1], "end": sessions[:, 2]})
        s["row"] = np.arange(len(s))
        self.sessions = s.sort_values("start", kind="stable")
        self.session_install = np.zeros(len(s), dtype=int)
        first_buy = {}
        for k, t, *_ in purchases:
            first_buy[k] = min(t, first_buy.get(k, np.inf))
        by_person = {k: g for k, g in s.sort_values(["k", "start"], kind="stable").groupby("k")}
        for k in idx:
            p = players[k]
            self.att[k] = bool(p.platform == "ios" and enabled and self.rng.random() < self.p["att_opt_in"]) \
                or p.platform == "android"
            self.analytics[k] = not (enabled and countries[k] in EU_UK
                                     and self.rng.random() >= self.p["analytics_opt_in_eu"])
            first = self._new(k, p.install_id, p.platform, "first", p.install_ts, mmp=None)
            self.first[k] = first
            g = by_person.get(k)
            if g is None:
                continue
            if not enabled:
                self.session_install[g.row.values] = first
                continue
            self._person(k, g, first, first_buy.get(k))

    # ------------------------------------------------------------------ build

    def _new(self, k, install_id, platform, reason, t, mmp) -> int:
        # mmp_device_id is filled in by the writer, from its own random stream,
        # so the lake without identity stays the same. "@first" means the MMP
        # recognized the device and kept the person's first MMP ID.
        self.installs.append(Install(install_id, k, platform, reason, float(t), mmp))
        return len(self.installs) - 1

    def _link(self, k, inst, t, trigger) -> None:
        if not np.isnan(self.installs[inst].linked_ts):
            return
        new = k not in self.account
        if new:
            self.account[k] = "acct-" + self.uuids(1)[0][:13]
        self.installs[inst].linked_ts = float(t)
        n_linked = sum(1 for i in self.installs if i.k == k and not np.isnan(i.linked_ts))
        self.links.append({"k": k, "t": float(t), "inst": inst, "account_id": self.account[k], "new": new,
                           "installs": n_linked, "trigger": trigger, "progress": "carried_over"})

    def _person(self, k, g, first, first_buy) -> None:
        P, rng = self.p, self.rng
        p = self.players[k]
        rows, starts, ends = g.row.values, g.start.values, g.end.values
        n = len(rows)
        phone, browser, browser_end, dropped = first, None, None, False
        browser_from = n
        if n >= P["browser_min_sessions"] and rng.random() < P["browser_share"]:
            browser_from = int(rng.integers(2, n))
        plan_t = None
        if first_buy is not None and rng.random() < P["payer_sign_in"]:
            plan_t = first_buy
        elif rng.random() < P["other_sign_in"]:
            plan_t = float(starts[int(rng.integers(0, n))]) + float(rng.uniform(30, 300))
        for i in range(n):
            start, end = float(starts[i]), float(ends[i])
            use_browser = (i >= browser_from and not dropped
                           and (i == browser_from or rng.random() < P["browser_session"]))
            if use_browser:
                if browser is None:
                    if k not in self.account:      # progress has to go through an account
                        self._link(k, phone, start - 30, "account_chip")
                    browser = self._new(k, self.uuids(1)[0], "web", "second_device", start, None)
                    self._link(k, browser, start + 20, "title_screen")
                elif start - browser_end > P["storage_gap_days"] * DAY and rng.random() < P["storage_reset"]:
                    if rng.random() < P["reset_sign_in"]:
                        browser = self._new(k, self.uuids(1)[0], "web", "storage_reset", start, None)
                        self._link(k, browser, start + 20, "title_screen")
                    else:
                        dropped, use_browser = True, False
            if not use_browser:
                gap = start - float(ends[i - 1]) if i else 0.0
                if i and ((gap > P["reinstall_gap_days"] * DAY and rng.random() < P["reinstall_after_gap"])
                          or rng.random() < P["reinstall_any"]):
                    # The MMP knows it's the same device only through an ad ID.
                    mmp = "@first" if self.att[k] else None
                    phone = self._new(k, self.uuids(1)[0], p.platform, "reinstall", start, mmp)
                    if k in self.account and rng.random() < P["resign_after_reinstall"]:
                        self._link(k, phone, start + 15, "title_screen")
            here = browser if use_browser else phone
            self.session_install[rows[i]] = here
            if use_browser:
                browser_end = end
            if plan_t is not None and plan_t <= end:
                self._link(k, here, max(plan_t, start), "account_chip")
                plan_t = None

    # ----------------------------------------------------------------- lookup

    def locate(self, who, when) -> np.ndarray:
        """The install each event came from: the one its session ran on. An
        event just before a person's first session belongs to that session."""
        who = np.asarray(who, dtype=int)
        when = np.asarray(when, dtype=float)
        if not self.enabled:
            return np.array([self.first[k] for k in who], dtype=int)
        ev = pd.DataFrame({"k": who, "t": when, "i": np.arange(len(who))}).sort_values("t", kind="stable")
        s = self.sessions[["k", "start", "row"]]
        back = pd.merge_asof(ev, s, left_on="t", right_on="start", by="k", direction="backward")
        fwd = pd.merge_asof(ev, s, left_on="t", right_on="start", by="k", direction="forward")
        row = back.row.fillna(fwd.row)
        out = np.empty(len(who), dtype=int)
        has = row.notna().values
        out[ev.i.values[has]] = self.session_install[row.values[has].astype(int)]
        out[ev.i.values[~has]] = [self.first[k] for k in ev.k.values[~has]]
        return out

    def columns(self, who, when, inst) -> dict:
        """The identity part of the envelope for these events."""
        when = np.asarray(when, dtype=float)
        ins = [self.installs[i] for i in inst]
        return {
            "install_id": [x.install_id for x in ins],
            "account_id": [self.account.get(x.k) if x.linked_ts <= t else None for x, t in zip(ins, when)],
            "platform": [x.platform for x in ins],
            "consent": [{"analytics": self.analytics[x.k]} for x in ins],
        }

    def keeps(self, who) -> np.ndarray:
        """Analytics events are kept only for people who allowed analytics."""
        return np.array([self.analytics[int(k)] for k in who], dtype=bool)

    def truth(self, ts_fn) -> pd.DataFrame:
        """One row per install: who it really belongs to. Grading only."""
        return pd.DataFrame({
            "install_id": [x.install_id for x in self.installs],
            "person_install_id": [self.installs[self.first[x.k]].install_id for x in self.installs],
            "platform": [x.platform for x in self.installs],
            "reason": [x.reason for x in self.installs],
            "first_ts": ts_fn([x.first_ts for x in self.installs]),
            "mmp_device_id": [x.mmp_device_id for x in self.installs],
            "account_id": [self.account.get(x.k) if not np.isnan(x.linked_ts) else None for x in self.installs],
            "linked_ts": ts_fn([x.linked_ts for x in self.installs]),
            "analytics_consent": [self.analytics[x.k] for x in self.installs],
            "att_consent": [self.att[x.k] if x.platform == "ios" else None for x in self.installs],
        })
