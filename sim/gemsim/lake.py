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
import pyarrow.dataset as ds

from .play import COIN_PACKS, MAX_LIVES, STARTING_COINS

SIM_START = datetime(2026, 1, 5, tzinfo=timezone.utc)   # a Monday
APP_VERSION = "1.0.0"
RULES_VERSION = 9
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

    def __init__(self, root: pathlib.Path, players, rng: np.random.Generator):
        self.root = root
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

    def envelope(self, name: str, who: np.ndarray, when: np.ndarray, client: bool, session=None) -> dict:
        n = len(who)
        lag = self.rng.exponential(0.4, n) + 0.05
        cols = {
            "event_id": uuids(self.rng, n),
            "event_name": [name] * n,
            "schema_version": np.ones(n, dtype=np.int32),
            "client_ts": ts(when) if client else pd.Series([pd.NaT] * n, dtype="datetime64[ms, UTC]"),
            "server_ts": ts(np.asarray(when) + lag),
            "install_id": [self.players[i].install_id for i in who],
            "account_id": [None] * n,
            "client_session_id": session if session is not None else [None] * n,
            "app_version": [APP_VERSION] * n,
            "rules_version": np.full(n, RULES_VERSION, dtype=np.int32),
            "platform": [self.players[i].platform for i in who],
            "consent": [{"analytics": True}] * n,
            "country": [self.country[i] for i in who],
        }
        return cols

    def write(self, name: str, cols: dict, payload: dict) -> int:
        def arr(v):
            if isinstance(v, (pa.Array, pa.ChunkedArray)):
                return v
            if isinstance(v, list) and all(x is None for x in v):
                return pa.array(v, type=pa.string())
            return pa.array(v)
        body = pa.StructArray.from_arrays([arr(v) for v in payload.values()], list(payload.keys()))
        table = pa.table({**{k: arr(v) for k, v in cols.items()}, "payload": body})
        table = table.append_column("date", pa.array(pd.Series(cols["server_ts"]).dt.strftime("%Y-%m-%d")))
        ds.write_dataset(table, self.stage / "bronze" / name, format="parquet",
                         partitioning=ds.partitioning(pa.schema([("date", pa.string())]), flavor="hive"),
                         basename_template=f"part-{self.chunk:04d}-{{i}}.parquet",
                         existing_data_behavior="overwrite_or_ignore")
        return table.num_rows


def write_chunk(w: Writer, idx: np.ndarray, log, levels_dir: pathlib.Path, heartbeat_s: int = 60) -> dict:
    """Writes the events of the players in `idx` (indices into w.players)."""
    rng = w.rng
    players = [w.players[i] for i in idx]
    counts = {}
    n = len(idx)
    install_s = np.array([p.install_ts for p in players])

    # install (client) and attribution (server, from the MMP)
    cols = w.envelope("install", idx, install_s, client=True)
    counts["install"] = w.write("install", cols, {
        "locale": [LOCALES[w.country[i]] for i in idx],
        "os_version": ["17.4" if p.platform == "ios" else "14" for p in players],
        "device_model": ["iPhone15,2" if p.platform == "ios" else "Pixel 8" for p in players],
        "referrer": [None if p.source == "organic" else p.source for p in players],
        "campaign_params": [None] * n,
    })
    when = install_s + rng.uniform(5, 120, n)
    cols = w.envelope("attribution", idx, when, client=False)
    paid = [p.source != "organic" for p in players]
    counts["attribution"] = w.write("attribution", cols, {
        "mmp": ["simmmp"] * n,
        "mmp_device_id": uuids(rng, n),
        "is_organic": [not x for x in paid],
        "media_source": [p.source.split("_")[0] + "_" + p.source.split("_")[1] if x else None for p, x in zip(players, paid)],
        "campaign_id": [p.source if x else None for p, x in zip(players, paid)],
        "campaign_name": [p.source if x else None for p, x in zip(players, paid)],
        "touch_type": ["click" if x else None for x in paid],
        "mmp_install_ts": ts(install_s),
    })

    # heartbeats: one every heartbeat_s seconds through each session
    s = np.array(log.sessions, dtype=float).reshape(-1, 3)
    k = s[:, 0].astype(int)
    starts, ends = s[:, 1], s[:, 2]
    beats = np.maximum(1, np.floor((ends - starts) / heartbeat_s).astype(int) + 1)
    who = np.repeat(k, beats)
    offs = np.arange(beats.sum()) - np.repeat(np.cumsum(beats) - beats, beats)
    when = np.repeat(starts, beats) + offs * heartbeat_s
    session_ids = np.repeat(np.arange(len(k)), beats)
    cols = w.envelope("heartbeat", who, when, client=True, session=[f"s{x}" for x in session_ids])
    counts["heartbeat"] = w.write("heartbeat", cols, {
        "interval_s": np.full(len(who), heartbeat_s, dtype=np.int32),
        "screen": ["level"] * len(who),
        "level_id": [None] * len(who),
    })

    # level_start and level_end (client)
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed", "left", "entry", "lives", "base", "seed", "score"])
    played = a.seed.notna().values
    level_json = {int(f.stem[6:]): json.loads(f.read_text()) for f in levels_dir.glob("level_0*.json")}
    units = {lvl: goal_units(d) for lvl, d in level_json.items()}
    attempt_ids = uuids(rng, len(a))
    cols = w.envelope("level_start", a.k.values, a.start.values, client=True)
    counts["level_start"] = w.write("level_start", cols, {
        "level_id": a.level.astype("int32"), "level_config_version": np.ones(len(a), dtype=np.int32),
        "attempt_id": attempt_ids, "attempt_number": a.n.astype("int32"),
        "seed": np.where(played, a.seed.fillna(0), rng.integers(0, 2**31, len(a))).astype("int64"),
        "lives_before": a.lives.astype("int32"),
        "moves_allowed": a.allowed.astype("int32"), "entry_point": a.entry.values,
    })
    goals = [[(g, int(round(u * left))) for g, u in units[b].items()] for b, left in zip(a.base, a.left)]
    cols = w.envelope("level_end", a.k.values, a.end.values, client=True)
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
    counts["level_end"] = w.write("level_end", cols, payload)

    # Replays of the attempts the bot played move by move: with the level and
    # seed, the moves replay to the same state hash (Chapter 3). Not events;
    # they sit beside the lake, keyed by attempt_id.
    if log.played:
        pl = pd.DataFrame(log.played, columns=["row", "skill", "table_p_win", "won", "moves", "state_hash"])
        rows = pl.row.values
        (w.stage / "replays").mkdir(parents=True, exist_ok=True)
        pd.DataFrame({
            "attempt_id": [attempt_ids[r] for r in rows],
            "install_id": [w.players[a.k.values[r]].install_id for r in rows],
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

    # Ground truth: what only the simulator knows.
    (w.stage / "truth").mkdir(parents=True, exist_ok=True)
    truth = pd.DataFrame(log.truth)
    truth["country"] = [w.country[i] for i in idx]
    truth["install_ts"] = ts(truth.install_ts.values)
    truth["quit_ts"] = ts(truth.quit_ts.astype(float).values)
    truth.to_parquet(w.stage / "truth" / f"part-{w.chunk:04d}.parquet", index=False)
    w.chunk += 1
    return counts
