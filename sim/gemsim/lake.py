"""Write what the simulated players did as raw events, and what only the
simulator knows as ground truth.

Events follow the contracts in events/contracts/ (envelope plus payload) and
land in lake/bronze/<event_name>/date=YYYY-MM-DD/, the shape the collector in
Chapter 7 will write. The truth tables go to lake/truth/, apart from the
events: the game never sends them, and the analysis chapters read them only
to grade their answers.
"""
import json
import pathlib
import shutil
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pyarrow as pa
import match3
import pyarrow.dataset as ds

from .identity import BROWSERS, Identity
from .play import COIN_PACKS, MAX_LIVES, STARTING_COINS

SIM_START = datetime(2026, 1, 5, tzinfo=timezone.utc)   # a Monday
APP_VERSION = "1.0.0"
RULES_VERSION = match3.RULES_VERSION   # the engine that played, one copy
COUNTRIES = {1: ["US", "GB", "DE", "JP", "CA"], 2: ["BR", "MX", "PL", "ES"], 3: ["IN", "ID", "PH", "VN"]}
LOCALES = {"US": "en-US", "GB": "en-GB", "DE": "de-DE", "JP": "ja-JP", "CA": "en-CA", "BR": "pt-BR",
           "MX": "es-MX", "PL": "pl-PL", "ES": "es-ES", "IN": "en-IN", "ID": "id-ID", "PH": "en-PH", "VN": "vi-VN"}


def ts(seconds) -> pd.Series:
    """Simulation seconds to UTC timestamps, at millisecond precision."""
    out = pd.to_datetime(np.round(np.asarray(seconds, dtype=float) * 1000.0), unit="ms", utc=True)
    return (out + pd.Timedelta(SIM_START.timestamp(), unit="s")).astype("datetime64[ms, UTC]")


def uuids(rng: np.random.Generator, n: int) -> list[str]:
    raw = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    raw[:, 6] = (raw[:, 6] & 0x0F) | 0x40
    raw[:, 8] = (raw[:, 8] & 0x3F) | 0x80
    out = []
    for row in raw:
        h = row.tobytes().hex()
        out.append(f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}")
    return out


def goal_units(level_json: dict) -> dict:
    """Goal amounts at the start of a level, keyed as level_end reports them."""
    lay = "".join(level_json["layout"])
    units = {}
    for g in level_json["goals"]:
        t = g["type"]
        if t == "clear_jelly":
            units["moss"] = lay.count("J") + 2 * lay.count("K")
        elif t == "break_blockers":
            for key, chars in [("logs", "123"), ("stones", "456"), ("seed_pods", "789"), ("flowers", "F"),
                               ("weeds", "W"), ("vines", "V")]:
                n = sum(lay.count(ch) for ch in chars)
                if n:
                    units[key] = n
            if lay.count("P"):
                units["planters"] = max(1, round(lay.count("P") / 5))
        elif t == "collect_acorns":
            units["acorns"] = g["count"]
        elif t == "catch_hummingbirds":
            units["hummingbirds"] = g["count"]
        elif t == "collect_color":
            units[["red", "blue", "green", "yellow", "purple"][g["color"]]] = g["count"]
    return units


class Writer:
    """Writes events in chunks of players to a staging folder; `finish` swaps
    the staging folder in for the old lake, so a failed run leaves no mix."""

    def __init__(self, root: pathlib.Path, players, rng: np.random.Generator,
                 seed: int = 0, identity: bool = False, identity_params: dict | None = None):
        self.root = root
        self.seed = seed
        self.identity = identity
        self.identity_params = identity_params
        self.ident = None
        self.stage = root.parent / f".{root.name}.staging"
        shutil.rmtree(self.stage, ignore_errors=True)
        self.rng = rng
        self.players = players
        self.country = [str(rng.choice(COUNTRIES[p.country_tier])) for p in players]
        self.chunk = 0

    def finish(self) -> None:
        truth = pd.concat([pd.read_parquet(f) for f in sorted((self.stage / "truth").glob("part-*.parquet"))])
        for f in (self.stage / "truth").glob("part-*.parquet"):
            f.unlink()
        truth.to_parquet(self.stage / "truth" / "players.parquet", index=False)
        for name in ("identity", "sessions"):
            parts = sorted((self.stage / "truth" / name).glob("part-*.parquet"))
            if parts:
                pd.concat([pd.read_parquet(f) for f in parts]).to_parquet(self.stage / "truth" / f"{name}.parquet",
                                                                          index=False)
                shutil.rmtree(self.stage / "truth" / name)
        parts = sorted((self.stage / "replays").glob("part-*.parquet"))
        if parts:
            pd.concat([pd.read_parquet(f) for f in parts]).to_parquet(self.stage / "replays" / "replays.parquet", index=False)
            for f in parts:
                f.unlink()
        old = self.root.parent / f".{self.root.name}.old"
        shutil.rmtree(old, ignore_errors=True)
        if self.root.exists():
            self.root.rename(old)
        self.stage.rename(self.root)
        shutil.rmtree(old, ignore_errors=True)

    def envelope(self, name: str, who: np.ndarray, when: np.ndarray, client: bool, session=None, seq=None,
                 inst=None) -> dict:
        n = len(who)
        if inst is None:
            inst = self.ident.locate(who, when)
        idcols = self.ident.columns(who, when, inst)
        lag = self.rng.exponential(0.4, n) + 0.05
        cols = {
            "event_id": uuids(self.rng, n),
            "event_name": [name] * n,
            "schema_version": np.ones(n, dtype=np.int32),
            "client_ts": ts(when) if client else pd.Series([pd.NaT] * n, dtype="datetime64[ms, UTC]"),
            "server_ts": ts(np.asarray(when) + lag),
            "seq": pa.array(seq, type=pa.int64()) if seq is not None else pa.nulls(n, type=pa.int64()),
            "install_id": idcols["install_id"],
            "account_id": idcols["account_id"],
            "client_session_id": session if session is not None else [None] * n,
            "app_version": [APP_VERSION] * n,
            "rules_version": np.full(n, RULES_VERSION, dtype=np.int32),
            "platform": idcols["platform"],
            "consent": idcols["consent"],
            "country": [self.country[i] for i in who],
        }
        return cols

    def write(self, name: str, cols: dict, payload: dict, keep=None) -> int:
        """Writes one event's rows. `keep`, if given, drops the rows of people
        who declined analytics (their analytics events are never sent)."""
        def arr(v):
            if isinstance(v, (pa.Array, pa.ChunkedArray)):
                return v
            if isinstance(v, list) and all(x is None for x in v):
                return pa.array(v, type=pa.string())
            return pa.array(v)
        body = pa.StructArray.from_arrays([arr(v) for v in payload.values()], list(payload.keys()))
        table = pa.table({**{k: arr(v) for k, v in cols.items()}, "payload": body})
        table = table.append_column("date", pa.array(pd.Series(cols["server_ts"]).dt.strftime("%Y-%m-%d")))
        if keep is not None and not keep.all():
            table = table.filter(pa.array(keep))
            if table.num_rows == 0:
                return 0
        ds.write_dataset(table, self.stage / "bronze" / name, format="parquet",
                         partitioning=ds.partitioning(pa.schema([("date", pa.string())]), flavor="hive"),
                         basename_template=f"part-{self.chunk:04d}-{{i}}.parquet",
                         existing_data_behavior="overwrite_or_ignore")
        return table.num_rows


class ClientOrder:
    """What a client adds to each of its events: the session it happened in
    (client_session_id, a new random ID per session, as the web game makes one
    per page load) and seq, a per-install counter across all client events in
    the order they happened. Server events get neither."""

    # At the same instant, an attempt ends before the next one starts.
    RANK = {"install": 0, "level_end": 1, "level_start": 2, "heartbeat": 3}

    def __init__(self, rng: np.random.Generator, sessions: np.ndarray):
        self.sessions = pd.DataFrame({"k": sessions[:, 0].astype(int), "start": sessions[:, 1]})
        self.sessions["sid"] = uuids(rng, len(self.sessions))
        self.sessions = self.sessions.sort_values("start", kind="stable")
        self.kinds = {}

    def add(self, name: str, who: np.ndarray, when: np.ndarray, install=None) -> None:
        """`install` keys seq: a counter per install, not per person, since a
        reinstall or a second device starts its own count."""
        who = np.asarray(who, dtype=int)
        key = who if install is None else np.asarray(install, dtype=int)
        self.kinds[name] = (who, np.asarray(when, dtype=float), key)

    def session(self, name: str) -> list:
        """The session each event falls in: the last one started at or before
        it, or, for an event a moment before its session's first heartbeat,
        the next one."""
        who, when, _ = self.kinds[name]
        ev = pd.DataFrame({"k": who, "t": when, "i": np.arange(len(who))}).sort_values("t", kind="stable")
        back = pd.merge_asof(ev, self.sessions, left_on="t", right_on="start", by="k", direction="backward")
        fwd = pd.merge_asof(ev, self.sessions, left_on="t", right_on="start", by="k", direction="forward")
        sid = back.sid.fillna(fwd.sid).values
        out = np.empty(len(sid), dtype=object)
        out[ev.i.values] = sid
        return list(out)

    def seq(self) -> dict:
        names = list(self.kinds)
        k = np.concatenate([self.kinds[n][2] for n in names])
        t = np.concatenate([self.kinds[n][1] for n in names])
        rank = np.concatenate([np.full(len(self.kinds[n][0]), self.RANK[n]) for n in names])
        order = np.lexsort((rank, t, k))
        ks = k[order]
        first = np.r_[0, np.flatnonzero(ks[1:] != ks[:-1]) + 1]
        counter = np.arange(len(ks)) - np.repeat(first, np.diff(np.r_[first, len(ks)])) + 1
        seq = np.empty(len(ks), dtype=np.int64)
        seq[order] = counter
        out, at = {}, 0
        for n in names:
            m = len(self.kinds[n][0])
            out[n] = seq[at:at + m]
            at += m
        return out


def write_chunk(w: Writer, idx: np.ndarray, log, levels_dir: pathlib.Path, heartbeat_s: int = 60) -> dict:
    """Writes the events of the players in `idx` (indices into w.players)."""
    rng = w.rng
    players = [w.players[i] for i in idx]
    counts = {}
    n = len(idx)
    install_s = np.array([p.install_ts for p in players])

    # Every client event's time first, so each can get its session and seq.
    s = np.array(log.sessions, dtype=float).reshape(-1, 3)
    k = s[:, 0].astype(int)
    starts, ends = s[:, 1], s[:, 2]
    beats = np.maximum(1, np.floor((ends - starts) / heartbeat_s).astype(int) + 1)
    hb_who = np.repeat(k, beats)
    offs = np.arange(beats.sum()) - np.repeat(np.cumsum(beats) - beats, beats)
    hb_when = np.repeat(starts, beats) + offs * heartbeat_s
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed", "left", "entry", "lives", "base", "seed", "score"])
    ident = Identity(w.players, idx, s, log.purchases, w.country, w.seed, w.chunk, uuids,
                     w.identity, w.identity_params)
    w.ident = ident
    I = ident.installs
    inst_who = np.array([x.k for x in I], dtype=int)
    inst_when = np.array([x.first_ts for x in I], dtype=float)
    inst_ix = np.arange(len(I))
    hb_inst = ident.locate(hb_who, hb_when)
    st_inst = ident.locate(a.k.values, a.start.values)
    en_inst = ident.locate(a.k.values, a.end.values)
    client = ClientOrder(rng, s)
    client.add("install", inst_who, inst_when, inst_ix)
    client.add("heartbeat", hb_who, hb_when, hb_inst)
    client.add("level_start", a.k.values, a.start.values, st_inst)
    client.add("level_end", a.k.values, a.end.values, en_inst)
    seq = client.seq()

    # install (client) and attribution (server, from the MMP). A reinstall, a
    # browser, or a cleared browser is a new install; only phones get an MMP
    # callback.
    cols = w.envelope("install", inst_who, inst_when, client=True, session=client.session("install"),
                      seq=seq["install"], inst=inst_ix)
    original = [x.reason == "first" for x in I]
    src = [w.players[x.k].source for x in I]
    counts["install"] = w.write("install", cols, {
        "locale": [LOCALES[w.country[x.k]] for x in I],
        "os_version": [BROWSERS[int(x.install_id[:2], 16) % len(BROWSERS)] if x.platform == "web"
                       else "17.4" if x.platform == "ios" else "14" for x in I],
        "device_model": [None if x.platform == "web" else "iPhone15,2" if x.platform == "ios" else "Pixel 8"
                         for x in I],
        "referrer": [None if (s_ == "organic" or not o) else s_ for s_, o in zip(src, original)],
        "campaign_params": [None] * len(I),
    }, keep=ident.keeps(inst_who))
    mob = np.array([i for i, x in enumerate(I) if x.platform != "web"], dtype=int)
    nm = len(mob)
    when = inst_when[mob] + rng.uniform(5, 120, nm)
    cols = w.envelope("attribution", inst_who[mob], when, client=False, inst=mob)
    drawn = uuids(rng, nm)
    for j, i in enumerate(mob):
        x = I[i]
        x.mmp_device_id = I[ident.first[x.k]].mmp_device_id if x.mmp_device_id == "@first" else drawn[j]
    paid = [I[i].reason == "first" and src[i] != "organic" for i in mob]
    counts["attribution"] = w.write("attribution", cols, {
        "mmp": ["simmmp"] * nm,
        "mmp_device_id": [I[i].mmp_device_id for i in mob],
        "is_organic": [not x for x in paid],
        "media_source": [src[i].split("_")[0] + "_" + src[i].split("_")[1] if x else None for i, x in zip(mob, paid)],
        "campaign_id": [src[i] if x else None for i, x in zip(mob, paid)],
        "campaign_name": [src[i] if x else None for i, x in zip(mob, paid)],
        "touch_type": ["click" if x else None for x in paid],
        "mmp_install_ts": ts(inst_when[mob]),
    }, keep=ident.keeps(inst_who[mob]))

    # heartbeats: one every heartbeat_s seconds through each session
    cols = w.envelope("heartbeat", hb_who, hb_when, client=True, session=client.session("heartbeat"),
                      seq=seq["heartbeat"], inst=hb_inst)
    counts["heartbeat"] = w.write("heartbeat", cols, {
        "interval_s": np.full(len(hb_who), heartbeat_s, dtype=np.int32),
        "screen": ["level"] * len(hb_who),
        "level_id": [None] * len(hb_who),
    }, keep=ident.keeps(hb_who))

    # level_start and level_end (client)
    played = a.seed.notna().values
    level_json = {int(f.stem[6:]): json.loads(f.read_text()) for f in levels_dir.glob("level_0*.json")}
    units = {lvl: goal_units(d) for lvl, d in level_json.items()}
    attempt_ids = uuids(rng, len(a))
    cols = w.envelope("level_start", a.k.values, a.start.values, client=True,
                      session=client.session("level_start"), seq=seq["level_start"], inst=st_inst)
    counts["level_start"] = w.write("level_start", cols, {
        "level_id": a.level.astype("int32"), "level_config_version": np.ones(len(a), dtype=np.int32),
        "attempt_id": attempt_ids, "attempt_number": a.n.astype("int32"),
        "seed": np.where(played, a.seed.fillna(0), rng.integers(0, 2**31, len(a))).astype("int64"),
        "lives_before": a.lives.astype("int32"),
        "moves_allowed": a.allowed.astype("int32"), "entry_point": a.entry.values,
    }, keep=ident.keeps(a.k.values))
    goals = [[(g, int(round(u * left))) for g, u in units[b].items()] for b, left in zip(a.base, a.left)]
    cols = w.envelope("level_end", a.k.values, a.end.values, client=True,
                      session=client.session("level_end"), seq=seq["level_end"], inst=en_inst)
    payload = {
        "level_id": pa.array(a.level.astype("int32")), "level_config_version": pa.array(np.ones(len(a), dtype=np.int32)),
        "attempt_id": pa.array(attempt_ids), "result": pa.array(a.result.values),
        "moves_used": pa.array(a.used.astype("int32")), "moves_remaining": pa.array((a.allowed - a.used).astype("int32")),
        "score": pa.array(np.where(played, a.score.fillna(0),
                                   a.used * 55 + np.where(a.result == "win", 1500, 0)).astype("int64")),
        "goals_remaining": pa.array(goals, type=pa.map_(pa.string(), pa.int32())),
        "hammers_used": pa.array(np.zeros(len(a), dtype=np.int32)),
        "extra_moves_bought": pa.array(np.zeros(len(a), dtype=np.int32)),
        "duration_ms": pa.array(((a.end - a.start) * 1000).astype("int64")),
    }
    counts["level_end"] = w.write("level_end", cols, payload, keep=ident.keeps(a.k.values))

    # Replays of the attempts the bot played move by move: with the level and
    # seed, the moves replay to the same state hash (Chapter 3). Not events;
    # they sit beside the lake, keyed by attempt_id.
    if log.played:
        pl = pd.DataFrame(log.played, columns=["row", "skill", "table_p_win", "won", "moves", "state_hash"])
        rows = pl.row.values
        (w.stage / "replays").mkdir(parents=True, exist_ok=True)
        pd.DataFrame({
            "attempt_id": [attempt_ids[r] for r in rows],
            "install_id": [I[st_inst[r]].install_id for r in rows],
            "level_id": a.level.values[rows].astype("int32"), "plays_like": a.base.values[rows].astype("int32"),
            "seed": a.seed.values[rows].astype("int64"), "rules_version": RULES_VERSION,
            "bot_skill": pl.skill.values, "table_p_win": pl.table_p_win.values, "won": pl.won.values.astype(bool),
            "moves_used": a.used.values[rows].astype("int32"), "score": a.score.values[rows].astype("int64"),
            "moves": [json.dumps(m, separators=(",", ":")) for m in pl.moves],
            "state_hash": pl.state_hash.values,
        }).to_parquet(w.stage / "replays" / f"part-{w.chunk:04d}.parquet", index=False)
        counts["replays"] = len(pl)

    # lives_changed and coins_changed (server), starting grants included
    lv = pd.DataFrame(log.lives, columns=["k", "t", "delta", "after", "reason", "level"])
    lv = pd.concat([pd.DataFrame({"k": idx, "t": install_s, "delta": MAX_LIVES, "after": MAX_LIVES,
                                  "reason": "starting_grant", "level": None}), lv]).sort_values("t", kind="stable")
    cols = w.envelope("lives_changed", lv.k.values, lv.t.values, client=False)
    counts["lives_changed"] = w.write("lives_changed", cols, {
        "delta": lv.delta.astype("int32"), "lives_after": lv.after.astype("int32"),
        "lives_max": np.full(len(lv), MAX_LIVES, dtype=np.int32), "reason": lv.reason.values,
        "level_id": pd.array(lv.level, dtype="Int32"),
    })
    c = pd.DataFrame(log.coins, columns=["k", "t", "delta", "balance", "reason", "level"])
    c = pd.concat([pd.DataFrame({"k": idx, "t": install_s, "delta": STARTING_COINS, "balance": STARTING_COINS,
                                 "reason": "starting_grant", "level": None}), c]).sort_values("t", kind="stable")
    cols = w.envelope("coins_changed", c.k.values, c.t.values, client=False)
    counts["coins_changed"] = w.write("coins_changed", cols, {
        "currency": ["coins"] * len(c), "delta": c.delta.astype("int32"), "balance_after": c.balance.astype("int64"),
        "reason": c.reason.values, "level_id": pd.array(c.level, dtype="Int32"),
    })

    # daily_reward_claimed (server): Chapter 16's new feature, when it's on
    rw = pd.DataFrame(log.rewards, columns=["k", "t", "streak", "coins"])
    if len(rw):
        cols = w.envelope("daily_reward_claimed", rw.k.values, rw.t.values, client=False)
        counts["daily_reward_claimed"] = w.write("daily_reward_claimed", cols, {
            "streak_day": rw.streak.astype("int32"), "coins": rw.coins.astype("int32"),
        })

    # purchase (server)
    pu = pd.DataFrame(log.purchases, columns=["k", "t", "product", "usd", "coins", "first"])
    if len(pu):
        cols = w.envelope("purchase", pu.k.values, pu.t.values, client=False)
        counts["purchase"] = w.write("purchase", cols, {
            "transaction_id": uuids(rng, len(pu)), "product_id": pu["product"].values,
            "price_local": pu.usd.astype(float), "currency_local": ["USD"] * len(pu),
            "price_usd_gross": pu.usd.astype(float), "coins_granted": pu.coins.astype("int32"),
            "payment_provider": ["app_store" if w.players[i].platform == "ios" else "google_play" for i in pu.k],
            "is_first_purchase": pu["first"].astype(bool),
        })

    # account_linked (server): an install signed in to an account
    if ident.links:
        L = pd.DataFrame(ident.links)
        cols = w.envelope("account_linked", L.k.values, L.t.values, client=False, inst=L.inst.values)
        counts["account_linked"] = w.write("account_linked", cols, {
            "account_id": L.account_id.values,
            "provider": ["apple" if I[i].platform == "ios" else "google" for i in L.inst],
            "is_new_account": L.new.astype(bool).values, "installs_on_account": L.installs.astype("int32").values,
            "trigger": L.trigger.values, "progress": L.progress.values,
        })

    # Ground truth: what only the simulator knows.
    (w.stage / "truth").mkdir(parents=True, exist_ok=True)
    if w.identity:
        (w.stage / "truth" / "identity").mkdir(parents=True, exist_ok=True)
        ident.truth(ts).to_parquet(w.stage / "truth" / "identity" / f"part-{w.chunk:04d}.parquet", index=False)
        # Every session, including those of people who declined analytics,
        # whose activity never reaches the events.
        (w.stage / "truth" / "sessions").mkdir(parents=True, exist_ok=True)
        pd.DataFrame({
            "person_install_id": [I[ident.first[int(x)]].install_id for x in k],
            "install_id": [I[ident.session_install[r]].install_id for r in range(len(k))],
            "start_ts": ts(starts), "end_ts": ts(ends),
        }).to_parquet(w.stage / "truth" / "sessions" / f"part-{w.chunk:04d}.parquet", index=False)
    truth = pd.DataFrame(log.truth)
    truth["country"] = [w.country[i] for i in idx]
    truth["install_ts"] = ts(truth.install_ts.values)
    truth["quit_ts"] = ts(truth.quit_ts.astype(float).values)
    truth.to_parquet(w.stage / "truth" / f"part-{w.chunk:04d}.parquet", index=False)
    w.chunk += 1
    return counts
