"""Chapter 29: measuring live ops, on the simulator, graded against the
simulator's truth.

    python code/ch29/liveops.py                                   # the reference run
    python code/ch29/liveops.py --installs 20000 --out liveops_try.json   # try 29

The players are Chapter 19's "real" population (the hidden traits), on the
server's life clock, as in Chapters 24 and 25. They install every day
and play to day 120 of a calendar that starts on Monday, January 5, 2026.
Three questions, each harder than the last:

1. Why did revenue move? The live ops calendar first. Revenue by day is
   read in the studio's time zone (Pacific) and in UTC across the
   spring-forward date (March 8, 2026), when the Pacific day has 23 hours.
2. Did a sale add anything? A double-coins sale on coin packs (every
   weekend from day 40, or one weekend in four), with players who learn
   the calendar and wait for the next sale. Every sale run is paired with
   a run without sales on the same random numbers, so its true effect on
   revenue is known, day by day. What a dashboard sees (sale days against
   other days) is graded against it.
3. Who chose it? A standing 20% discount club that players opt in to on
   their 14th day, where engaged players are likelier to join. The club
   launches for installs from day 30; earlier installs never see it. Each
   member is played twice from day 14, with and without the discount, so
   the club's true effect is known. Three estimates are graded against it:
   members against everyone else, members after joining against before,
   and members against what an LTV model trained on the earlier installs
   expected them to spend.

Everything marked ASSUMPTION is made up for the chapter; the text names
each one. Results go to out/ch29/liveops.json (or --out).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
import time
from multiprocessing import Pool
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "code" / "ch19"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
import calibrate as C  # noqa: E402

OUT = ROOT / "out" / "ch29"
SEED = 29
DAYS, INSTALL_DAYS = 120, 120         # installs keep arriving, as in a live game
START = dt.date(2026, 1, 5)            # day 0, a Monday
TZ = ZoneInfo("America/Los_Angeles")   # the studio's reporting time zone
DST_DAY = (dt.date(2026, 3, 8) - START).days   # spring forward in the US
SERVER = {"regen": "always"}

# ASSUMPTION: the sale. Double coins on every coin pack, at full price, every
# Saturday and Sunday from day 40 (or one weekend in four), like SOE's
# Double Station Cash days; on a sale day the chance of buying when out of
# lives rises by SALE_SHIFT in log-odds. A player who has bought on a sale
# waits: when the next sale is at most HORIZON days away, their chance of
# buying falls by WAIT in log-odds.
SALE_START, SALE_LENGTH = 40, 2
SALE_PRICE, SALE_COINS, SALE_SHIFT, WAIT, HORIZON = 1.0, 2.0, 1.0, 1.5, 7
WEEKLY, MONTHLY = 7, 28

# ASSUMPTION: the discount club. 20% off coin packs from a member's 14th
# day, for good; members lean into it, a lift of CLUB_SHIFT in the log-odds
# of buying when out of lives. Joining is likelier for engaged players.
CLUB_DAY, CLUB_PRICE, CLUB_SHIFT = 14, 0.8, 0.75
CLUB_SHIFTS = [0.0, 0.25, 0.5, 0.75, 1.0]   # how far members lean in, swept
CLUB_LAUNCH = 30                       # installs from this day can join
CLUB_WINDOW = 56                       # revenue counted for eight weeks after joining
JOIN_BASE, JOIN_ENGAGED = -2.2, 1.2    # log-odds of joining, and per s.d. of engagement

CHUNK = 10_000


def sale(every):
    return {"start": SALE_START, "every": every, "length": SALE_LENGTH,
            "usd": SALE_PRICE, "coins": SALE_COINS, "shift": SALE_SHIFT, "wait": WAIT,
            "horizon": HORIZON}


SCENARIOS = {
    "none": SERVER,
    "weekly": dict(SERVER, sale=sale(WEEKLY)),
    "weekly_no_wait": dict(SERVER, sale=dict(sale(WEEKLY), wait=0.0)),
    "monthly": dict(SERVER, sale=sale(MONTHLY)),
}


def is_sale_day(day, every):
    return day >= SALE_START and (day - SALE_START) % every < SALE_LENGTH


def _setup(n):
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL))
    return lv, players


_G = {}


def _init(n):
    _G["lv"], _G["players"] = _setup(n)


def play(ks, economy, reseed=None):
    """Plays the players `ks` to day DAYS. Each player's random numbers come
    from their own seed, the same in every scenario, so two runs differ
    only where a choice changed an outcome. With `reseed`, they restart on
    the player's CLUB_DAY from a seed shared by both runs of a pair."""
    lv, players = _G["lv"], _G["players"]
    log = Log()
    for k in ks:
        k = int(k)
        simulate_player(k, players[k], lv, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0,
                        economy=economy,
                        reseed=None if reseed is None else (CLUB_DAY, [SEED, k, 29, reseed]))
    return log


def hourly(log):
    """Revenue and level attempts in each UTC hour of the run."""
    rev, att = np.zeros(DAYS * 24), np.zeros(DAYS * 24)
    if log.purchases:
        p = np.array([(r[1], r[3]) for r in log.purchases])
        np.add.at(rev, np.minimum(DAYS * 24 - 1, (p[:, 0] // 3600).astype(int)), p[:, 1])
    if log.attempts:
        t = np.array([r[3] for r in log.attempts])
        np.add.at(att, np.minimum(DAYS * 24 - 1, (t // 3600).astype(int)), 1)
    return rev, att


def scenario_chunk(args):
    """One chunk of players under one sales scenario: revenue by hour, and
    purchases on sale days by flash product."""
    name, lo, hi = args
    log = play(range(lo, hi), SCENARIOS[name])
    flash = sum(r[3] for r in log.purchases if r[2].endswith("_flash"))
    rev, att = hourly(log)
    return name, rev, att, flash, len(log.purchases)


def base_tables(log, ks):
    """Per player: features from their first CLUB_DAY days, revenue before and
    after CLUB_DAY (to CLUB_DAY + CLUB_WINDOW)."""
    players = _G["players"]
    inst = {k: players[k].install_ts for k in ks}
    idx = pd.Index(list(ks))
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s["d"] = ((s.start - s.k.map(inst)) // 86400).astype(int)
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    pu["d"] = ((pu.ts - pu.k.map(inst)) // 86400).astype(int) if len(pu) else []
    a = pd.DataFrame([(r[0], r[1], r[3], r[5]) for r in log.attempts], columns=["k", "level", "start", "result"])
    a["d"] = ((a.start - a.k.map(inst)) // 86400).astype(int)
    S, P, A = s[s.d < CLUB_DAY], pu[pu.d < CLUB_DAY], a[a.d < CLUB_DAY]
    f = pd.DataFrame({"k": list(ks)})
    f["sessions"] = S.groupby("k").size().reindex(idx).fillna(0).values
    f["active_days"] = S.groupby("k").d.nunique().reindex(idx).fillna(0).values
    f["minutes"] = ((S.end - S.start) / 60).groupby(S.k).sum().reindex(idx).fillna(0).values
    f["recent_days"] = S[S.d >= CLUB_DAY - 7].groupby("k").d.nunique().reindex(idx).fillna(0).values
    f["attempts"] = A.groupby("k").size().reindex(idx).fillna(0).values
    f["max_level"] = A.groupby("k")["level"].max().reindex(idx).fillna(0).values
    f["purchases"] = P.groupby("k").size().reindex(idx).fillna(0).values
    f["pre_rev"] = P.groupby("k").usd.sum().reindex(idx).fillna(0).values
    W = pu[(pu.d >= CLUB_DAY) & (pu.d < CLUB_DAY + CLUB_WINDOW)]
    f["post_rev"] = W.groupby("k").usd.sum().reindex(idx).fillna(0).values
    f["install_day"] = [int(players[k].install_ts // 86400) for k in ks]
    return f


def base_chunk(args):
    lo, hi = args
    ks = list(range(lo, hi))
    return base_tables(play(ks, SERVER, reseed=0), ks)


def club_chunk(args):
    """Members played from CLUB_DAY with the discount (`shift` is the lift in
    buying), on the same reseeded luck as their base run."""
    ks, shift = args
    econ = dict(SERVER, discount={"days": (CLUB_DAY, 10 ** 6), "usd": CLUB_PRICE, "shift": shift})
    log = play(ks, econ, reseed=0)
    t = base_tables(log, ks)
    return t[["k", "post_rev"]]


def local_days(hourly):
    """Daily revenue in Pacific and in UTC days, from revenue by UTC hour."""
    base = dt.datetime(START.year, START.month, START.day, tzinfo=dt.timezone.utc)
    days = {}
    for h, v in enumerate(hourly):
        t = (base + dt.timedelta(hours=h)).astimezone(TZ)
        days[t.date()] = days.get(t.date(), 0.0) + v
    return days


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=200_000)
    ap.add_argument("--out", default="liveops.json")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--club-shift", type=float, default=CLUB_SHIFT, help="members' lift in buying (an assumption)")
    a_ = ap.parse_args()
    t0 = time.time()
    n = a_.installs
    OUT.mkdir(parents=True, exist_ok=True)
    chunks = [(lo, min(n, lo + CHUNK)) for lo in range(0, n, CHUNK)]
    res = {"installs": n, "seed": SEED, "days": DAYS, "install_days": INSTALL_DAYS,
           "assumptions": {"sale_start": SALE_START, "sale_length": SALE_LENGTH, "sale_price": SALE_PRICE, "sale_coins": SALE_COINS,
                           "sale_shift": SALE_SHIFT, "wait": WAIT, "horizon": HORIZON, "club_day": CLUB_DAY,
                           "club_price": CLUB_PRICE, "club_shift": CLUB_SHIFT, "club_launch": CLUB_LAUNCH,
                           "club_window": CLUB_WINDOW, "join_base": JOIN_BASE, "join_engaged": JOIN_ENGAGED}}

    with Pool(a_.workers, initializer=_init, initargs=(n,)) as pool:
        # --- 1 and 2: the sales scenarios ------------------------------------
        cache = OUT / f"cache_{n}_{SEED}.npz"
        if cache.exists():
            z_ = np.load(cache)
            hourly = {k: z_[k] for k in SCENARIOS}
            attempts = z_["attempts"]
            flash = {k: float(z_["flash_" + k]) for k in SCENARIOS}
        else:
            hourly = {k: np.zeros(DAYS * 24) for k in SCENARIOS}
            attempts = np.zeros(DAYS * 24)
            flash = {k: 0.0 for k in SCENARIOS}
            jobs = [(name, lo, hi) for name in SCENARIOS for lo, hi in chunks]
            for name, h, att, fl, nb in pool.imap_unordered(scenario_chunk, jobs):
                hourly[name] += h
                flash[name] += fl
                if name == "none":
                    attempts += att
            np.savez(cache, attempts=attempts, **hourly, **{"flash_" + k: np.array(v) for k, v in flash.items()})
        print(f"sales scenarios done, {time.time() - t0:.0f} s", flush=True)

        # --- 3: the club's base run, then members with the discount ----------
        f = pd.concat(pool.map(base_chunk, chunks), ignore_index=True).sort_values("k", ignore_index=True)
        rng = np.random.default_rng([SEED, 3])
        z = (np.log1p(f.minutes) - np.log1p(f.minutes).mean()) / np.log1p(f.minutes).std()
        joins = rng.random(len(f)) < 1 / (1 + np.exp(-(JOIN_BASE + JOIN_ENGAGED * z)))
        eligible = (f.install_day >= CLUB_LAUNCH) & (f.install_day + CLUB_DAY + CLUB_WINDOW <= DAYS)
        f["member"] = joins & eligible & (f.recent_days > 0)    # still playing in their second week
        members = f.k[f.member].to_numpy()
        parts = [members[i::a_.workers * 4] for i in range(a_.workers * 4)]
        shifts = sorted(set(CLUB_SHIFTS) | {a_.club_shift})
        for shift in shifts:
            r = pd.concat(pool.map(club_chunk, [(list(p), shift) for p in parts if len(p)]), ignore_index=True)
            f = f.merge(r.rename(columns={"post_rev": f"club_rev_{shift}"}), on="k", how="left")
        f["club_rev"], f["club_rev_no_lean"] = f[f"club_rev_{a_.club_shift}"], f["club_rev_0.0"]
        print(f"discount club done, {time.time() - t0:.0f} s", flush=True)

    # --- 1. Why did revenue move? -----------------------------------------
    daily = {k: v.reshape(DAYS, 24).sum(1) for k, v in hourly.items()}
    base = daily["none"]
    # The Pacific day of March 8 has 23 hours. Its expected loss is the
    # share of a day's revenue in the missing hour (07:00 to 08:00 UTC);
    # a single day's revenue is too noisy to show it, so the day itself is
    # shown with level attempts, which have far less noise.
    dst = START + dt.timedelta(days=DST_DAY)
    R = hourly["none"].reshape(DAYS, 24)
    week = slice(DST_DAY - 14, DST_DAY + 15)
    hour_share = float(R[week, 7].sum() / R[week].sum())
    pac_att, pac_rev = local_days(attempts), local_days(hourly["none"])
    utc_att = attempts.reshape(DAYS, 24).sum(1)
    around = [dst + dt.timedelta(days=d) for d in (-7, 7)]
    res["dst"] = {
        "date": str(dst), "lost_hour_share": hour_share,
        "attempts_pacific_change": float(pac_att[dst] / np.mean([pac_att[d] for d in around]) - 1),
        "attempts_utc_change": float(utc_att[DST_DAY] / np.mean([utc_att[DST_DAY - 7], utc_att[DST_DAY + 7]]) - 1),
        "revenue_pacific_change": float(pac_rev[dst] / np.mean([pac_rev[d] for d in around]) - 1),
        "attempts_pacific_days": {str(d): float(pac_att[d]) for d in sorted(pac_att) if abs((d - dst).days) <= 10},
        "attempts_utc_days": {str(START + dt.timedelta(days=i)): float(utc_att[i])
                              for i in range(DST_DAY - 10, DST_DAY + 11)}}

    # --- 2. Did the sale add anything? -------------------------------------
    win = slice(SALE_START, DAYS)
    sales = {}
    for name, every in (("weekly", WEEKLY), ("weekly_no_wait", WEEKLY), ("monthly", MONTHLY)):
        y = daily[name]
        on = np.array([is_sale_day(d, every) for d in range(DAYS)])
        on_w = on[win]
        diff = (y - base)[win]
        # The dashboard: sale days against the other days of the same weeks.
        dash_lift = float(y[win][on_w].mean() / y[win][~on_w].mean() - 1)
        dash_incr = float((y[win][on_w].mean() - y[win][~on_w].mean()) * on_w.sum())
        # After a sale ends: the next two days against the two before it.
        ends = [d for d in range(SALE_START, DAYS - 2) if on[d] and not on[d + 1]]
        after = float(np.mean([y[d + 1:d + 3].sum() for d in ends]))
        before = float(np.mean([y[d - SALE_LENGTH - 1:d - SALE_LENGTH + 1].sum() for d in ends
                                if d - SALE_LENGTH - 1 >= SALE_START - 2]))
        after_true = float(np.mean([(y - base)[d + 1:d + 3].sum() for d in ends]))
        sales[name] = {
            "revenue": float(y[win].sum()), "revenue_none": float(base[win].sum()),
            "true_incremental": float(diff.sum()), "true_change": float(diff.sum() / base[win].sum()),
            "on_sale_days": float(diff[on_w].sum()), "other_days": float(diff[~on_w].sum()),
            "dashboard_lift": dash_lift, "dashboard_incremental": dash_incr,
            "flash_revenue": float(flash[name]), "sale_days": int(on_w.sum()),
            "after_sale_two_days": after, "before_sale_two_days": before,
            "after_sale_true": after_true}
    res["sales"] = sales
    res["daily"] = {k: [round(float(v), 2) for v in daily[k]] for k in ("none", "weekly", "monthly")}

    # --- 3. Who chose it? --------------------------------------------------
    m = f[f.member]
    others = f[eligible & ~f.member & (f.recent_days > 0)]
    true_lift = float(m.club_rev.mean() / m.post_rev.mean() - 1)
    true_lift_no_lean = float(m.club_rev_no_lean.mean() / m.post_rev.mean() - 1)
    naive = float(m.club_rev.mean() / others.post_rev.mean() - 1)
    # Before and after: daily revenue after joining against before, members
    # against the eligible players who didn't join (a difference in the change).
    pre_m, post_m = m.pre_rev.mean() / CLUB_DAY, m.club_rev.mean() / CLUB_WINDOW
    pre_o, post_o = others.pre_rev.mean() / CLUB_DAY, others.post_rev.mean() / CLUB_WINDOW
    pre_post = float(post_m / pre_m - 1)
    pre_post_others = float(post_o / pre_o - 1)
    did = float((post_m / pre_m) / (post_o / pre_o) - 1)
    # The LTV baseline: a model of the next eight weeks' revenue from the
    # first two, trained on installs from before the club launched.
    feats = ["sessions", "active_days", "minutes", "recent_days", "attempts", "max_level", "purchases", "pre_rev"]
    train = f[(f.install_day < CLUB_LAUNCH) & (f.recent_days > 0)]
    # A Poisson regression on the log of each feature: with a few thousand
    # training installs, a simple model extrapolates to the heaviest players
    # better than a tree ensemble, which flattens the top.
    model = PoissonRegressor(alpha=1e-4, max_iter=1000).fit(np.log1p(train[feats]), train.post_rev)
    pred_m = model.predict(np.log1p(m[feats]))
    pred_o = model.predict(np.log1p(others[feats]))
    ltv = float(m.club_rev.mean() / pred_m.mean() - 1)
    ltv_others = float(others.post_rev.mean() / pred_o.mean() - 1)
    res["club"] = {
        "eligible": int((eligible & (f.recent_days > 0)).sum()), "members": int(len(m)),
        "join_rate": float(len(m) / (eligible & (f.recent_days > 0)).sum()),
        "member_minutes": float(m.minutes.mean()), "other_minutes": float(others.minutes.mean()),
        "member_pre_rev": float(m.pre_rev.mean()), "other_pre_rev": float(others.pre_rev.mean()),
        "member_rev": float(m.club_rev.mean()), "member_rev_without": float(m.post_rev.mean()),
        "member_rev_no_lean": float(m.club_rev_no_lean.mean()), "other_rev": float(others.post_rev.mean()),
        "true_lift": true_lift, "true_lift_no_lean": true_lift_no_lean,
        "naive": naive, "pre_post": pre_post, "pre_post_others": pre_post_others, "did": did,
        "ltv": ltv, "ltv_others": ltv_others,
        "ltv_pred_member": float(pred_m.mean()), "ltv_pred_other": float(pred_o.mean()),
        "train": int(len(train)),
        "member_spenders": float((m.club_rev > 0).mean()), "member_spenders_without": float((m.post_rev > 0).mean()),
        "shift": a_.club_shift,
        "lift_by_shift": {str(sh): float(m[f"club_rev_{sh}"].mean() / m.post_rev.mean() - 1) for sh in shifts}}
    art = OUT / pathlib.Path(a_.out).stem
    art.mkdir(parents=True, exist_ok=True)
    f[eligible | (f.install_day < CLUB_LAUNCH)].to_parquet(art / "club.parquet")
    res["seconds"] = round(time.time() - t0, 1)
    (OUT / a_.out).write_text(json.dumps(res, indent=2))

    s, c, d = res["sales"], res["club"], res["dst"]
    print(f"daylight saving: the lost hour holds {d['lost_hour_share']:.1%} of a day's revenue; level attempts "
          f"on the Pacific day {d['attempts_pacific_change']:+.1%} against a week before and after, "
          f"on the UTC day {d['attempts_utc_change']:+.1%}")
    for name in ("weekly", "weekly_no_wait", "monthly"):
        v = s[name]
        print(f"{name}: dashboard says sale days {v['dashboard_lift']:+.0%}; true change {v['true_change']:+.1%} "
              f"(sale days {v['on_sale_days']:+,.0f}, other days {v['other_days']:+,.0f})")
    print(f"club: {c['members']:,} members ({c['join_rate']:.0%} joined); true lift {c['true_lift']:+.0%} "
          f"({c['true_lift_no_lean']:+.0%} if they didn't lean in); naive {c['naive']:+.0%}, "
          f"pre and post {c['pre_post']:+.0%}, against non-members {c['did']:+.0%}, LTV baseline {c['ltv']:+.0%}")
    print(f"Results in {(OUT / a_.out).relative_to(ROOT)}, {res['seconds']:.0f} s")


if __name__ == "__main__":
    main()
