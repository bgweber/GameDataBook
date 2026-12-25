"""Simulated players for chapter 27 (Predicting LTV).

Chapter 19's hidden players (the REAL traits) install Gem Garden over 150
days from 12 paid campaigns and organic search, and each plays a full year
from install on the server's life clock. What the studio can see becomes
three tables, in the shape the rest of `code/ch27/` reads:

  installs   one row per device: install day, platform, country tier,
             network, campaign, cost per install, first-week flags, and
             the truth (expected net revenue by day 30 and day 365)
  sessions   first-week activity per device and day since install
  purchases  every purchase in the device's first year, net of the store's
             30%, with the day since install

The truth is an expectation, not one draw. Every device is played again
from its day 7 with fresh luck (REPS more times), and true LTV is the
average year across the runs. The first run is the one the studio sees.

Costs per install are assumptions, set after a first run so that campaigns
land on both sides of break-even, several of them close to it. They are
small because Gem Garden's economy is small: a year's net revenue per
install is under a dollar. Campaigns differ only in platform and in an intent shift on
how committed their players are (Chapter 19's campaign model).

        python code/ch27/simdata.py --part 0 &   # optional: simulate in halves
    python code/ch27/simdata.py --part 1
    python code/ch27/simdata.py              # joins the halves (or runs all)
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import time

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "code" / "ch19"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
import calibrate as C  # noqa: E402

OUT = ROOT / "out" / "ch27"
SEED = 27
INSTALL_DAYS = 150
HORIZON = 365
WEEK = 7
REPS = 4                    # extra runs from day 7 for each device's true LTV
NET_SHARE = 0.70            # the studio keeps 70% after the app store's share
ECONOMY = {"regen": "always"}
CHUNK = 25_000

# (network, platform, share of installs, intent shift, cost per install in $)
CAMPAIGNS = [
    ("organic", None, 0.25, 0.00, 0.00),
    ("net_a", "ios", 0.07, 0.05, 0.76),
    ("net_a", "android", 0.07, -0.05, 0.38),
    ("net_b", "ios", 0.06, -0.10, 0.49),
    ("net_b", "android", 0.07, -0.20, 0.29),
    ("net_c", "ios", 0.06, -0.25, 0.36),
    ("net_c", "android", 0.07, -0.30, 0.20),
    ("net_d", "ios", 0.06, -0.40, 0.32),
    ("net_d", "android", 0.07, -0.45, 0.15),
    ("net_e", "ios", 0.06, 0.10, 0.68),
    ("net_e", "android", 0.06, 0.00, 0.43),
    ("social", "ios", 0.07, -0.15, 0.43),
    ("social", "android", 0.07, -0.35, 0.21),
]


def campaign_name(c):
    return c[0] if c[0] == "organic" else f"{c[0]}_{c[1]}"


def network_of(campaign: pd.Series) -> pd.Series:
    """net_a_ios -> net_a; organic stays organic."""
    return campaign.where(campaign == "organic", campaign.str.rsplit("_", n=1).str[0])


def players(n):
    camps = [(campaign_name(c), c[1], c[2], c[3]) for c in CAMPAIGNS]
    return make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL), campaigns=camps)


def simulate_chunk(pl, lv, ks):
    """Plays devices `ks`: the studio's run and REPS reruns from day 7."""
    t0 = time.time()
    base = Log()
    for k in ks:
        d0 = int(pl[k].install_ts // 86400)
        simulate_player(int(k), pl[k], lv, d0 + HORIZON, 0.0, np.random.default_rng([SEED, int(k)]), base, 0.0,
                        economy=ECONOMY)
    inst_day = {int(k): int(pl[k].install_ts // 86400) for k in ks}
    inst_ts = {int(k): pl[k].install_ts for k in ks}

    def since(rows, i_ts):
        return [(r[0], int((r[i_ts] - inst_ts[r[0]]) // 86400)) for r in rows]

    # Purchases (the studio's run).
    pu = pd.DataFrame(base.purchases, columns=["device_id", "ts", "product", "usd", "coins", "first"])
    pu["day"] = ((pu.ts - pu.device_id.map(inst_ts)) // 86400).astype(int)
    pu["net"] = pu.usd * NET_SHARE
    pu = pu[pu.day < HORIZON][["device_id", "day", "product", "net"]]
    # First-week activity.
    s = pd.DataFrame(base.sessions, columns=["device_id", "start", "end"])
    s["day"] = ((s.start - s.device_id.map(inst_ts)) // 86400).astype(int)
    s["block"] = ((s.start % 86400) // (4 * 3600)).astype(int)
    s = s[s.day < WEEK]
    a = pd.DataFrame([(r[0], r[1], r[3], r[5]) for r in base.attempts], columns=["device_id", "level", "start", "result"])
    a["day"] = ((a.start - a.device_id.map(inst_ts)) // 86400).astype(int)
    a = a[a.day < WEEK]
    li = pd.DataFrame(base.lives, columns=["device_id", "ts", "delta", "after", "reason", "level"])
    li["day"] = ((li.ts - li.device_id.map(inst_ts)) // 86400).astype(int)
    li = li[li.day < WEEK]
    co = pd.DataFrame(base.coins, columns=["device_id", "ts", "delta", "balance", "reason", "level"])
    co["day"] = ((co.ts - co.device_id.map(inst_ts)) // 86400).astype(int)
    co = co[co.day < WEEK]
    g = s.groupby(["device_id", "day"])
    ses = pd.DataFrame({"sessions": g.size(), "blocks": g.block.nunique(),
                        "minutes": (s.end - s.start).groupby([s.device_id, s.day]).sum() / 60}).reset_index()
    ga = a.groupby(["device_id", "day"])
    att = pd.DataFrame({"attempts": ga.size(), "wins": ga["result"].apply(lambda r: int((r == "win").sum())),
                        "max_level": ga["level"].max()}).reset_index()
    ses = ses.merge(att, on=["device_id", "day"], how="left").fillna({"attempts": 0, "wins": 0, "max_level": 0})
    out_of_lives = li[(li.after == 0) & (li.delta < 0)].groupby(["device_id", "day"]).size().rename("out_of_lives")
    ses = ses.merge(out_of_lives.reset_index(), on=["device_id", "day"], how="left").fillna({"out_of_lives": 0})
    coins_end = co.sort_values("ts").groupby("device_id").balance.last()

    # The truth: the studio's run plus REPS reruns from day 7.
    def revenue(log, rep):
        r = pd.DataFrame(log.purchases, columns=["device_id", "ts", "product", "usd", "coins", "first"])
        r["day"] = ((r.ts - r.device_id.map(inst_ts)) // 86400).astype(int)
        r["net"] = r.usd * NET_SHARE
        return pd.DataFrame({f"d30_{rep}": r[r.day < 30].groupby("device_id").net.sum(),
                             f"d365_{rep}": r[r.day < HORIZON].groupby("device_id").net.sum()})
    truth = [revenue(base, 0)]
    for rep in range(1, REPS + 1):
        log = Log()
        for k in ks:
            d0 = int(pl[k].install_ts // 86400)
            simulate_player(int(k), pl[k], lv, d0 + HORIZON, 0.0, np.random.default_rng([SEED, int(k)]), log, 0.0,
                            economy=ECONOMY, reseed=(WEEK, [SEED, int(k), 27, rep]))
        truth.append(revenue(log, rep))
    tr = pd.concat(truth, axis=1).reindex(pd.Index(ks, name="device_id")).fillna(0)
    true = pd.DataFrame({"true_ltv_d30": tr[[f"d30_{r}" for r in range(REPS + 1)]].mean(axis=1),
                         "true_ltv_d365": tr[[f"d365_{r}" for r in range(REPS + 1)]].mean(axis=1)})
    true["coins_d7"] = coins_end.reindex(true.index)
    true["install_day"] = [inst_day[int(k)] for k in true.index]
    print(f"  {len(ks):,} devices in {time.time() - t0:.0f} s", flush=True)
    return true.reset_index(), ses, pu


def generate(n_devices: int = 200_000, part: int | None = None, parts: int = 2) -> dict | None:
    """The three tables for `n_devices` installs, cached in out/ch27/sim_<n>_<seed>/."""
    cache = OUT / f"sim_{n_devices}_{SEED}"
    names = ("installs", "sessions", "purchases")
    if all((cache / f"{x}.parquet").exists() for x in names) and part is None:
        out = {x: pd.read_parquet(cache / f"{x}.parquet") for x in names}
        # Costs are assumptions, not simulated: always take them from CAMPAIGNS.
        out["installs"]["cpi"] = out["installs"].campaign.map({campaign_name(c): c[4] for c in CAMPAIGNS})
        out["installs"]["network"] = network_of(out["installs"].campaign)
        return out
    pl = players(n_devices)
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    starts = list(range(0, n_devices, CHUNK))
    mine = [lo for i, lo in enumerate(starts) if part is None or i % parts == part]
    for lo in mine:
        f = cache / "chunks" / f"{lo}.parquet"
        if f.exists():
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        true, ses, pu = simulate_chunk(pl, lv, np.arange(lo, min(n_devices, lo + CHUNK)))
        true.to_parquet(cache / "chunks" / f"{lo}_true.parquet")
        ses.to_parquet(cache / "chunks" / f"{lo}_ses.parquet")
        pu.to_parquet(cache / "chunks" / f"{lo}_pu.parquet")
        f.write_text("done")
    if part is not None and not all((cache / "chunks" / f"{lo}.parquet").exists() for lo in starts):
        return None
    true = pd.concat([pd.read_parquet(cache / "chunks" / f"{lo}_true.parquet") for lo in starts], ignore_index=True)
    ses = pd.concat([pd.read_parquet(cache / "chunks" / f"{lo}_ses.parquet") for lo in starts], ignore_index=True)
    pu = pd.concat([pd.read_parquet(cache / "chunks" / f"{lo}_pu.parquet") for lo in starts], ignore_index=True)
    cpi = {campaign_name(c): c[4] for c in CAMPAIGNS}
    inst = pd.DataFrame({
        "device_id": np.arange(n_devices),
        "platform": [p.platform for p in pl],
        "country_tier": [f"t{p.country_tier}" for p in pl],
        "campaign": [p.source for p in pl],
    })
    inst["network"] = network_of(inst.campaign)
    inst["cpi"] = inst.campaign.map(cpi)
    inst = inst.merge(true, on="device_id")
    # Hidden traits, for the chapter's checks only (never a feature).
    inst["spend_trait"] = [pl[k].spend for k in inst.device_id]
    inst["spender"] = inst.true_ltv_d365 > 0
    cache.mkdir(parents=True, exist_ok=True)
    out = {"installs": inst, "sessions": ses, "purchases": pu}
    for x in names:
        out[x].to_parquet(cache / f"{x}.parquet")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=200_000)
    ap.add_argument("--part", type=int, default=None)
    ap.add_argument("--parts", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    d = generate(a.installs, a.part, a.parts)
    if d is not None:
        i = d["installs"]
        print(f"{len(i):,} installs, {i.spender.mean():.1%} ever spend (expected), "
              f"true LTV d365 ${i.true_ltv_d365.mean():.3f}, d30 ${i.true_ltv_d30.mean():.3f}, "
              f"{len(d['purchases']):,} purchases, {time.time() - t0:.0f} s")
