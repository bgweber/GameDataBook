"""Chapter 30: red alerts, on the simulator, scored against the incident log.

    python code/ch30/redalerts.py                                      # the reference run
    python code/ch30/redalerts.py --installs 30000 --out redalerts_try.json   # try 30

Gem Garden runs for 13 weeks of a calendar that starts on Monday, April 6,
2026, with installs every day and a double-coins weekend every two weeks
(Chapter 29's flash sale, on the live ops calendar). Every player is played
twice on the same random numbers: once in a quiet quarter, and once in a
quarter with four incidents, so each incident's true cost is known.

1. A crash. Android installs from day 36 to day 42 get build 1.4.0, which
   crashes on starting level 3 most of the time (Chapter 12's bug).
2. An outage. On day 44, from 15:00 to 19:00 UTC, the iOS app won't load.
3. A misconfigured sale. The double-coins weekend on days 47 and 48 ships
   with 20 times the coins instead of 2.
4. A tracking bug. From day 56 to day 62, Android build 1.5.0 drops the
   player ID from purchase events, so the data lake can't join those
   purchases to players. The store's receipts still count them. Players
   behave exactly as before; only the data is wrong.

Four detectors are scored against the incident log, from a daily DAU alarm
to hourly forecast bands by platform that know the live ops calendar. Then
the tracking bug's second act: an LTV model retrained every day on the
lake learns from the broken days, and keeps predicting low after the bug
is fixed, until the broken days are quarantined.

Everything marked ASSUMPTION is made up for the chapter; the text names
each one. Results go to out/ch30/redalerts.json (or --out).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import sys
import time
from multiprocessing import Pool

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

OUT = ROOT / "out" / "ch30"
SEED = 30
DAYS = INSTALL_DAYS = 91               # 13 weeks, installs every day
START = dt.date(2026, 4, 6)            # day 0, a Monday
H = DAYS * 24
PLATFORMS = ["ios", "android"]
METRICS = ["sessions", "attempts", "purchases", "revenue"]

# The live ops calendar: double coins every other weekend from day 19.
SALE = {"start": 19, "every": 14, "length": 2, "usd": 1.0, "coins": 2.0,
        "shift": 1.0, "wait": 1.5, "horizon": 7}

# ASSUMPTION: the four incidents.
CRASH_DAYS = (36, 43)                  # Android installs on these days get build 1.4.0
CRASH = {"seed": SEED, "levels": [3], "p": 0.7, "frustration": 1.0}
OUTAGE_DAY, OUTAGE_HOURS = 44, (15, 19)
OUTAGE = {"windows": [(OUTAGE_DAY + OUTAGE_HOURS[0] / 24, OUTAGE_DAY + OUTAGE_HOURS[1] / 24)],
          "platform": "ios", "frustration": 0.5}
MISCONFIG_DAYS, MISCONFIG_COINS = (47, 48), 20.0
TRACK_DAYS = (56, 63)                  # build 1.5.0 drops the player ID; fixed on day 63
TRACK_SHARE = 0.4                      # Android players on build 1.5.0 in that week
QUARANTINE_DAY = 64                    # the broken days leave the training data

# The change timeline: every change to the game, stamped when it finished
# rolling out (day, hour UTC, kind, platform or None for all, what changed).
# ASSUMPTION: the hours. The outage is not on it: nothing was changed.
TIMELINE = [
    (CRASH_DAYS[0], 0, "client release", "android", "Build 1.4.0 in the store"),
    (CRASH_DAYS[1], 0, "client release", "android", "Build 1.4.1 fixes the level 3 crash"),
    (MISCONFIG_DAYS[0] - 1, 18, "remote config", None, "Sale config for the weekend of day 47"),
    (TRACK_DAYS[0], 0, "client release", "android", "Build 1.5.0 in the store"),
    (59, 10, "server deploy", None, "Matchmaking service update"),
    (TRACK_DAYS[1], 0, "client release", "android", "Build 1.5.1 restores the player ID"),
    (QUARANTINE_DAY, 9, "data", "android", "Days 56 to 62 quarantined from training"),
]

# Each incident's window for scoring: when it starts, and the latest an
# alert still counts as catching it.
INCIDENTS = {
    "crash": (CRASH_DAYS[0], CRASH_DAYS[1] + 7),
    "outage": (OUTAGE_DAY + OUTAGE_HOURS[0] / 24, OUTAGE_DAY + 3),
    "misconfigured sale": (MISCONFIG_DAYS[0] - 1 / 24, MISCONFIG_DAYS[0] + 14),   # sale days are local: the first opens at 23:00 UTC
    "tracking bug": (TRACK_DAYS[0], TRACK_DAYS[1] + 1),
}
INCIDENT_PLATFORM = {"crash": "android", "outage": "ios", "tracking bug": "android"}
SCORE_FROM = 28                        # detectors need three weeks of history
NORMAL_RATIO = 0.0                     # coins per dollar on a sale purchase, from the catalog (set in main)

# The LTV model (Chapter 27's idea, small): the first week's revenue from
# the first two days, retrained every day on the cohorts whose week has ended.
LABEL_DAYS, FEATURE_DAYS, TRAIN_DAYS = 7, 2, 14
CHUNK = 10_000


def sale(misconfig):
    s = dict(SALE)
    if misconfig:
        s["misconfig"] = {d: {"coins": MISCONFIG_COINS} for d in MISCONFIG_DAYS}
    return s


def sale_days():
    return [d for d in range(DAYS) if d >= SALE["start"] and (d - SALE["start"]) % SALE["every"] < SALE["length"]]


def _setup(n):
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL))
    return lv, players


_G = {}


def _init(n):
    _G["lv"], _G["players"] = _setup(n)


def crashed(k, p):
    return p.platform == "android" and CRASH_DAYS[0] * 86400 <= p.install_ts < CRASH_DAYS[1] * 86400


def on_build_150(k, p):
    """The Android players who had build 1.5.0 in the tracking bug's week."""
    return p.platform == "android" and np.random.default_rng([SEED, k, 150]).random() < TRACK_SHARE


def lost_id(k, p, ts):
    return on_build_150(k, p) and TRACK_DAYS[0] * 86400 <= ts < TRACK_DAYS[1] * 86400


def hour_of(ts):
    return np.minimum(H - 1, (np.asarray(ts) // 3600).astype(int))


def chunk(args):
    """One chunk of players in one quarter (quiet or live): hourly metrics by
    platform, daily active players, the new-install funnel, and a row per
    player for the LTV model."""
    live, lo, hi = args
    lv, players = _G["lv"], _G["players"]
    econ = {"regen": "always", "sale": sale(live)}
    log = Log()
    for k in range(lo, hi):
        p = players[k]
        simulate_player(k, p, lv, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0, economy=econ,
                        crash=CRASH if live and crashed(k, p) else None,
                        outage=OUTAGE if live else None)
    plat = np.array([players[k].platform == "android" for k in range(len(players))])
    out = {m: np.zeros((2, H)) for m in METRICS + ["lake_revenue"]}
    out["flash_coins"], out["flash_usd"] = np.zeros(DAYS), np.zeros(DAYS)
    s = np.array(log.sessions) if log.sessions else np.zeros((0, 3))
    a = np.array([(r[0], r[1], r[3]) for r in log.attempts]) if log.attempts else np.zeros((0, 3))
    pu = log.purchases
    np.add.at(out["sessions"], (plat[s[:, 0].astype(int)].astype(int), hour_of(s[:, 1])), 1)
    np.add.at(out["attempts"], (plat[a[:, 0].astype(int)].astype(int), hour_of(a[:, 2])), 1)
    for k, ts, prod, usd, coins, first in pu:
        i, h = int(plat[k]), int(min(H - 1, ts // 3600))
        out["purchases"][i, h] += 1
        out["revenue"][i, h] += usd
        if not (live and lost_id(k, players[k], ts)):
            out["lake_revenue"][i, h] += usd
    # Daily active players by platform.
    dau = np.zeros((2, DAYS))
    if len(s):
        kd = np.unique(np.stack([s[:, 0].astype(int), (s[:, 1] // 86400).astype(int)], 1), axis=0)
        kd = kd[kd[:, 1] < DAYS]
        np.add.at(dau, (plat[kd[:, 0]].astype(int), kd[:, 1]), 1)
    # A row per player: install, platform, the first two days, and the first week's revenue.
    ks = np.arange(lo, hi)
    inst = np.array([players[k].install_ts for k in ks])
    f = pd.DataFrame({"k": ks, "android": plat[ks], "install_day": (inst // 86400).astype(int)})
    off = lo
    sd = s[:, 1] - inst[s[:, 0].astype(int) - off] if len(s) else np.zeros(0)
    early = sd < FEATURE_DAYS * 86400
    sk = s[early, 0].astype(int) - off
    f["sessions"] = np.bincount(sk, minlength=len(ks))
    f["minutes"] = np.bincount(sk, weights=(s[early, 2] - s[early, 1]) / 60, minlength=len(ks))
    ad = a[:, 2] - inst[a[:, 0].astype(int) - off] if len(a) else np.zeros(0)
    ea = ad < FEATURE_DAYS * 86400
    ak = a[ea, 0].astype(int) - off
    f["attempts"] = np.bincount(ak, minlength=len(ks))
    mx = np.zeros(len(ks))
    np.maximum.at(mx, ak, a[ea, 1])
    f["max_level"] = mx
    day1 = ad < 86400
    r4 = np.zeros(len(ks), bool)
    r4[a[day1 & (a[:, 1] >= 4), 0].astype(int) - off] = True
    f["reached_4"] = r4
    for col in ("purchases", "rev2", "rev7", "rev2_lake", "rev7_lake"):
        f[col] = 0.0
    if pu:
        P = pd.DataFrame(pu, columns=["k", "ts", "product", "usd", "coins", "first"])
        P["age"] = P.ts - inst[P.k - off]
        P["lake"] = [not (live and lost_id(k, players[k], ts)) for k, ts in zip(P.k, P.ts)]
        e2, e7 = P.age < FEATURE_DAYS * 86400, P.age < LABEL_DAYS * 86400
        idx = P.k - off
        f["purchases"] = np.bincount(idx[e2 & P.lake], minlength=len(ks))
        f["rev2"] = np.bincount(idx[e2], weights=P.usd[e2], minlength=len(ks))
        f["rev7"] = np.bincount(idx[e7], weights=P.usd[e7], minlength=len(ks))
        f["rev2_lake"] = np.bincount(idx[e2 & P.lake], weights=P.usd[e2 & P.lake], minlength=len(ks))
        f["rev7_lake"] = np.bincount(idx[e7 & P.lake], weights=P.usd[e7 & P.lake], minlength=len(ks))
        flash = P[P["product"].str.endswith("_flash")]
        ratio = flash.groupby(flash.ts // 3600).apply(lambda g: (g.coins / g.usd).max(), include_groups=False)
        fd = (flash.ts // 86400).astype(int).clip(upper=DAYS - 1)
        np.add.at(out["flash_coins"], fd, flash.coins)
        np.add.at(out["flash_usd"], fd, flash.usd)
    else:
        ratio = pd.Series(dtype=float)
    return live, out, dau, f, ratio, len(log.outages), len(log.crashes)


# --- Detectors --------------------------------------------------------------

def band_alerts(x, lags, start, z=4.0, window=14 * 24):
    """Hourly forecast bands. The forecast for an hour is the median of the
    same hour `lags` hours back, scaled by growth (the last `lags[0]` hours
    against the `lags[0]` before them). The band is a robust spread of the
    log residuals in the trailing `window` hours, leaving out the last day
    so an incident can't widen its own band. An hour outside the band is
    replaced by its forecast in the history, so an incident doesn't come
    back as an echo a week later. An alert needs two hours in a row on the
    same side. Returns -1 (low), 1 (high), or 0 for each hour, and the
    forecast."""
    xc = np.array(x, float)
    f = np.full(len(x), np.nan)
    r = np.full(len(x), np.nan)
    side = np.zeros(len(x), int)
    L = lags[0]
    for h in range(start, len(x)):
        if h - 2 * L < 0:
            continue
        past = [xc[h - l] for l in lags if h - l >= 0]
        g = xc[h - L:h].sum() / max(1.0, xc[h - 2 * L:h - L].sum())
        f[h] = np.median(past) * g ** (np.mean(lags) / L)
        r[h] = np.log1p(x[h]) - np.log1p(f[h])
        hist = r[max(0, h - window):max(0, h - 24)]
        hist = hist[~np.isnan(hist)]
        if len(hist) < 7 * 24:
            continue
        mid = np.median(hist)
        sd = 1.4826 * np.median(np.abs(hist - mid)) + 1e-6
        zz = (r[h] - mid) / sd
        if abs(zz) > z:
            side[h] = -1 if zz < 0 else 1
            xc[h] = f[h]
            r[h] = np.nan
    keep = np.zeros(len(x), int)
    keep[1:] = np.where((side[1:] != 0) & (side[1:] == side[:-1]), side[1:], 0)
    return keep, f


def episodes(hours, gap=12):
    """Alert hours grouped into episodes (alerts less than `gap` hours apart
    are one page)."""
    hs = sorted(set(int(h) for h in hours))
    eps = []
    for h in hs:
        if eps and h - eps[-1][1] <= gap:
            eps[-1][1] = h
        else:
            eps.append([h, h])
    return eps


def score(alerts, sales):
    """`alerts`: a list of (source, alert hours). Each source's alerts are
    grouped into pages; a page belongs to the latest incident whose window
    it starts in. An incident is caught if any page belongs to it; its time
    to detect is from its start to its first page. Pages that belong to no
    incident are false alarms (pages from different sources within 12
    hours count once), and those in the week before a planned sale or the
    three days after its start are the calendar's."""
    pages = [(src, e) for src, hrs in alerts for e in episodes(hrs)]
    res = {name: {"caught": False, "hours": None, "by": []} for name in INCIDENTS}
    false = []
    for src, (st, _) in pages:
        plat = next((p for p in PLATFORMS if src.endswith(p)), None)
        owner = [n for n, (a, b) in INCIDENTS.items() if a * 24 - 1e-6 <= st < b * 24
                 and plat in (None, INCIDENT_PLATFORM.get(n, plat))]
        if owner:
            n = max(owner, key=lambda n: INCIDENTS[n][0])
            r = res[n]
            hrs = st - INCIDENTS[n][0] * 24
            if r["hours"] is None or hrs < r["hours"]:
                r["hours"] = float(max(0.0, hrs))
                r["first_hour"] = int(st)
            r["caught"] = True
            if src not in r["by"]:
                r["by"].append(src)
        else:
            false.append(st)
    fp = episodes(false)
    cal = [e for e in fp if any((d - 7) * 24 <= e[0] < (d + 3) * 24 for d in sales)]
    return {"incidents": res, "false_alarms": len(fp), "false_alarms_calendar": len(cal),
            "false_alarm_days": [round(e[0] / 24, 1) for e in fp]}


def detect(m, dau, funnel, sales, ratio):
    """The four detectors, from the simplest to the best."""
    from_h = SCORE_FROM * 24
    out = {}
    # A: daily alarms on totals, the classic: DAU or the lake's revenue below
    # 85% of the same day last week.
    tot = dau.sum(0)
    rev = m["lake_revenue"].sum(0).reshape(DAYS, 24).sum(1)
    # A day can only be read once it's over, so its page is stamped with the
    # day's last hour, like the checks below that read whole days.
    A = [("dau", [d * 24 + 23 for d in range(SCORE_FROM, DAYS) if tot[d] < 0.85 * tot[d - 7]]),
         ("revenue", [d * 24 + 23 for d in range(SCORE_FROM, DAYS) if rev[d] < 0.85 * rev[d - 7]])]
    out["daily_totals"] = score(A, sales)

    def bands(series, lags):
        res = []
        for name, x in series:
            fl, _ = band_alerts(x, lags, from_h)
            res.append((name, [h for h in range(from_h, H) if fl[h] != 0]))
        return res
    weekly = [168, 336, 504]
    cal = [336, 672]                   # the same hour of the last two sale cycles
    keys = ("sessions", "attempts", "purchases", "lake_revenue")
    totals = [(k, m[k].sum(0)) for k in keys]
    by_plat = [(f"{k} {PLATFORMS[i]}", m[k][i]) for k in keys for i in range(2)]
    # B and C: hourly bands, on totals and by platform.
    out["hourly_total"] = score(bands(totals, weekly), sales)
    out["hourly_platform"] = score(bands(by_plat, weekly), sales)
    # D: by platform, on the calendar's forecast, plus three checks that know
    # the game: the new-install funnel by platform (Chapter 12), coins per
    # dollar on every sale purchase against the catalog, and the lake's
    # revenue against the store's receipts.
    D_ = bands(by_plat, cal)
    rate = funnel.reached / funnel.installs
    for i in range(2):
        r = rate.xs(bool(i), level="android")
        ni = funnel.installs.xs(bool(i), level="android")
        hrs = []
        for d in range(SCORE_FROM, DAYS):
            hist = r.loc[d - 14:d - 1]
            sd = np.sqrt(hist.mean() * (1 - hist.mean()) / max(ni.get(d, 1), 1))
            if d in r.index and r[d] < hist.mean() - 4 * sd:
                hrs.append((d + 1) * 24 + 23)   # a day's installs need a day to play, so read a day later
        D_.append((f"funnel {PLATFORMS[i]}", hrs))
    D_.append(("coins per dollar", [int(h) for h, v in ratio.items()
                                     if h >= from_h and v > 1.5 * NORMAL_RATIO]))
    lake, rec = m["lake_revenue"].reshape(2, DAYS, 24).sum(2), m["revenue"].reshape(2, DAYS, 24).sum(2)
    for i in range(2):
        D_.append((f"receipts {PLATFORMS[i]}", [d * 24 + 23 for d in range(SCORE_FROM, DAYS)
                                                if lake[i, d] < 0.97 * rec[i, d]]))
    out["calendar_and_checks"] = score(D_, sales)
    return out


def ltv_curve(f, label, feat_rev, quarantine):
    """Each day from SCORE_FROM: retrain on the cohorts whose week has ended,
    and predict the first week's revenue for the installs of two days ago."""
    feats = ["sessions", "minutes", "attempts", "max_level", "purchases", feat_rev]
    pts = {}
    for t in range(SCORE_FROM, DAYS):
        tr = f[(f.install_day >= t - LABEL_DAYS - TRAIN_DAYS) & (f.install_day < t - LABEL_DAYS)]
        if quarantine and t >= QUARANTINE_DAY:
            touched = tr.android & (tr.install_day + LABEL_DAYS > TRACK_DAYS[0]) & (tr.install_day < TRACK_DAYS[1])
            tr = tr[~touched]
        model = PoissonRegressor(alpha=1e-4, max_iter=1000).fit(np.log1p(tr[feats]), tr[label])
        new = f[f.install_day == t - FEATURE_DAYS]
        pts[t] = float(model.predict(np.log1p(new[feats])).mean())
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=150_000)
    ap.add_argument("--out", default="redalerts.json")
    ap.add_argument("--workers", type=int, default=2)
    a_ = ap.parse_args()
    t0 = time.time()
    n = a_.installs
    OUT.mkdir(parents=True, exist_ok=True)
    chunks = [(lo, min(n, lo + CHUNK)) for lo in range(0, n, CHUNK)]
    M = {live: dict({m: np.zeros((2, H)) for m in METRICS + ["lake_revenue"]},
                    flash_coins=np.zeros(DAYS), flash_usd=np.zeros(DAYS)) for live in (False, True)}
    D = {live: np.zeros((2, DAYS)) for live in (False, True)}
    F = {False: [], True: []}
    ratio, lost_sessions, crashes = [], 0, 0
    # The played quarters are cached, keyed by every assumption the players
    # see, so changing one plays them again and changing a detector doesn't.
    key = hashlib.md5(json.dumps([SALE, CRASH_DAYS, CRASH, OUTAGE, MISCONFIG_DAYS, MISCONFIG_COINS,
                                  TRACK_DAYS, TRACK_SHARE, DAYS, LABEL_DAYS, FEATURE_DAYS],
                                 sort_keys=True).encode()).hexdigest()[:8]
    cache = OUT / f"cache_{n}_{SEED}_{key}"
    if (cache / "metrics.npz").exists():
        z = np.load(cache / "metrics.npz")
        for live in (False, True):
            for k in M[live]:
                M[live][k] = z[f"{int(live)}_{k}"]
            D[live] = z[f"{int(live)}_dau"]
        f = {live: pd.read_parquet(cache / f"players_{int(live)}.parquet") for live in (False, True)}
        ratio = pd.read_parquet(cache / "ratio.parquet")["ratio"]
        lost_sessions, crashes = int(z["lost"]), int(z["crashes"])
    else:
        with Pool(a_.workers, initializer=_init, initargs=(n,)) as pool:
            jobs = [(live, lo, hi) for live in (False, True) for lo, hi in chunks]
            for live, out, dau, f_, rt, lo_, cr in pool.imap_unordered(chunk, jobs):
                for k in out:
                    M[live][k] += out[k]
                D[live] += dau
                F[live].append(f_)
                if live:
                    ratio.append(rt)
                    lost_sessions += lo_
                    crashes += cr
        f = {live: pd.concat(F[live]).sort_values("k", ignore_index=True) for live in F}
        ratio = pd.concat(ratio).groupby(level=0).max().sort_index()
        cache.mkdir(parents=True, exist_ok=True)
        np.savez(cache / "metrics.npz", lost=lost_sessions, crashes=crashes,
                 **{f"{int(live)}_{k}": M[live][k] for live in M for k in M[live]},
                 **{f"{int(live)}_dau": D[live] for live in D})
        for live in f:
            f[live].to_parquet(cache / f"players_{int(live)}.parquet")
        pd.DataFrame({"ratio": ratio}).to_parquet(cache / "ratio.parquet")
    print(f"both quarters played, {time.time() - t0:.0f} s", flush=True)
    sales = sale_days()[::SALE["length"]]
    m, dau = M[True], D[True]
    fl = f[True]
    funnel = fl.groupby(["android", "install_day"]).agg(installs=("k", "size"), reached=("reached_4", "sum"))
    res = {"installs": n, "seed": SEED, "days": DAYS, "start": str(START),
           "assumptions": {"sale": SALE, "crash_days": CRASH_DAYS, "crash_p": CRASH["p"],
                           "outage_day": OUTAGE_DAY, "outage_hours": OUTAGE_HOURS,
                           "misconfig_days": MISCONFIG_DAYS, "misconfig_coins": MISCONFIG_COINS,
                           "track_days": TRACK_DAYS, "track_share": TRACK_SHARE,
                           "quarantine_day": QUARANTINE_DAY}}

    # --- What each incident cost (live against quiet, same random numbers) ---
    q, l = M[False], M[True]
    daily = lambda x: x.reshape(2, DAYS, 24).sum(2)
    hit = fl.android & (fl.install_day >= CRASH_DAYS[0]) & (fl.install_day < CRASH_DAYS[1])
    o0, o1 = OUTAGE_DAY * 24 + OUTAGE_HOURS[0], OUTAGE_DAY * 24 + OUTAGE_HOURS[1]
    mis = slice(MISCONFIG_DAYS[0], MISCONFIG_DAYS[0] + 14)
    rq, rl = daily(q["revenue"]).sum(0), daily(l["revenue"]).sum(0)
    sale_rev = lambda x: x[MISCONFIG_DAYS[0]:MISCONFIG_DAYS[1] + 1].sum()
    tb = slice(TRACK_DAYS[0], TRACK_DAYS[1])
    res["cost"] = {
        "crash_installs": int(hit.sum()),
        "crash_reached_4": float(fl.reached_4[hit].mean()), "crash_reached_4_quiet": float(f[False].reached_4[hit.values].mean()),
        "crash_rev7": float(fl.rev7[hit].sum()), "crash_rev7_quiet": float(f[False].rev7[hit.values].sum()),
        "crashes": crashes,
        "outage_lost_sessions": int(lost_sessions),
        "outage_ios_sessions_quiet": float(q["sessions"][0, o0:o1].sum()),
        "outage_ios_sessions_live": float(l["sessions"][0, o0:o1].sum()),
        "outage_dau_change": float(dau.sum(0)[OUTAGE_DAY] / D[False].sum(0)[OUTAGE_DAY] - 1),
        "misconfig_two_weeks": float((rl - rq)[mis].sum()), "misconfig_quiet_two_weeks": float(rq[mis].sum()),
        "misconfig_sale_days": float(sale_rev(rl) - sale_rev(rq)),
        "misconfig_after": float((rl - rq)[MISCONFIG_DAYS[1] + 1:MISCONFIG_DAYS[0] + 14].sum()),
        "misconfig_coins_per_dollar": float(ratio[(ratio.index >= MISCONFIG_DAYS[0] * 24) & (ratio.index < (MISCONFIG_DAYS[1] + 1) * 24)].max()),
        "normal_coins_per_dollar": float(ratio[ratio.index < SCORE_FROM * 24].max()),
        "misconfig_coins": float(l["flash_coins"][MISCONFIG_DAYS[0] - 1:MISCONFIG_DAYS[1] + 2].sum()),
        "misconfig_coins_quiet": float(q["flash_coins"][MISCONFIG_DAYS[0] - 1:MISCONFIG_DAYS[1] + 2].sum()),
        "misconfig_usd": float(l["flash_usd"][MISCONFIG_DAYS[0] - 1:MISCONFIG_DAYS[1] + 2].sum()),
        "misconfig_to_end": float((rl - rq)[MISCONFIG_DAYS[0]:].sum()),
        "quiet_to_end": float(rq[MISCONFIG_DAYS[0]:].sum()),
        "track_lake_android": float(daily(l["lake_revenue"])[1, tb].sum()),
        "track_receipts_android": float(daily(l["revenue"])[1, tb].sum()),
        "track_lake_total": float(daily(l["lake_revenue"]).sum(0)[tb].sum()),
        "track_receipts_total": float(daily(l["revenue"]).sum(0)[tb].sum()),
    }
    c = res["cost"]
    c["track_android_drop"] = 1 - c["track_lake_android"] / c["track_receipts_android"]
    c["track_total_drop"] = 1 - c["track_lake_total"] / c["track_receipts_total"]
    c["misconfig_change"] = c["misconfig_two_weeks"] / c["misconfig_quiet_two_weeks"]

    # --- The detectors ------------------------------------------------------
    global NORMAL_RATIO
    NORMAL_RATIO = float(ratio[ratio.index < SCORE_FROM * 24].max())   # the catalog's, from earlier sales
    res["detectors"] = detect(m, dau, funnel, sales, ratio)
    res["sale_starts"] = sales
    # Join each incident's first page to the timeline: the changes that
    # finished rolling out in the 48 hours before it, on its platform or all.
    joins = {}
    for name, x in res["detectors"]["calendar_and_checks"]["incidents"].items():
        if not x.get("first_hour"):
            continue
        plat = INCIDENT_PLATFORM.get(name)
        joins[name] = [c[4] for c in TIMELINE
                       if 0 <= x["first_hour"] - (c[0] * 24 + c[1]) <= 48 + 24 * (name == "crash")
                       and (c[3] is None or plat is None or c[3] == plat)]
    res["timeline"] = [{"day": c[0], "hour": c[1], "kind": c[2], "platform": c[3], "change": c[4]} for c in TIMELINE]
    res["timeline_joins"] = joins

    # --- The tracking bug's second act: the LTV model -----------------------
    truth = ltv_curve(fl, "rev7", "rev2", False)
    broken = ltv_curve(fl, "rev7_lake", "rev2_lake", False)
    fixed = ltv_curve(fl, "rev7_lake", "rev2_lake", True)
    days = sorted(truth)
    rb = np.array([broken[d] / truth[d] for d in days])
    rf = np.array([fixed[d] / truth[d] for d in days])
    after = [i for i, d in enumerate(days) if d >= TRACK_DAYS[1]]
    res["ltv"] = {
        "days": days, "truth": [truth[d] for d in days], "broken": [broken[d] for d in days],
        "quarantined": [fixed[d] for d in days],
        "min_ratio": float(rb.min()), "min_day": int(days[int(rb.argmin())]),
        "ratio_at_fix": float(rb[days.index(TRACK_DAYS[1])]),
        "overbid_to_hold": float(1 / rb.min() - 1),
        "days_low_after_fix": int(sum(rb[i] < 0.97 for i in after)),
        "days_low_after_fix_quarantined": int(sum(rf[i] < 0.97 for i in after)),
        "last_low_day": int(max([days[i] for i in after if rb[i] < 0.97], default=TRACK_DAYS[1])),
        "last_low_day_quarantined": int(max([days[i] for i in after if rf[i] < 0.97], default=TRACK_DAYS[1])),
        "truth_mean": float(np.mean([truth[d] for d in days])),
        "after_fix_mean": float(np.mean([rb[i] for i, d in enumerate(days) if TRACK_DAYS[1] + 2 <= d <= TRACK_DAYS[1] + 12]) - 1),
        "after_fix_mean_quarantined": float(np.mean([rf[i] for i, d in enumerate(days) if TRACK_DAYS[1] + 2 <= d <= TRACK_DAYS[1] + 12]) - 1)}

    # --- Series for the figures --------------------------------------------
    res["hourly"] = {k: [[round(float(v), 2) for v in m[k][i]] for i in range(2)]
                     for k in ("sessions", "purchases", "revenue", "lake_revenue")}
    res["hourly_quiet"] = {k: [[round(float(v), 2) for v in q[k][i]] for i in range(2)]
                           for k in ("sessions", "revenue")}
    _, fc = band_alerts(m["sessions"][0], [336, 672], SCORE_FROM * 24)
    w = slice((OUTAGE_DAY - 2) * 24, (OUTAGE_DAY + 2) * 24)
    res["outage_window"] = {"from_hour": w.start, "ios_sessions": [float(v) for v in m["sessions"][0][w]],
                            "forecast": [round(float(v), 1) for v in fc[w]],
                            "quiet": [float(v) for v in q["sessions"][0][w]]}
    res["dau"] = [[float(v) for v in dau[i]] for i in range(2)]
    res["dau_quiet"] = [[float(v) for v in D[False][i]] for i in range(2)]
    res["seconds"] = round(time.time() - t0, 1)
    (OUT / a_.out).write_text(json.dumps(res, indent=1))

    print(f"crash: {c['crash_installs']:,} Android installs on build 1.4.0; "
          f"{c['crash_reached_4']:.0%} reached level 4 on day one (quiet {c['crash_reached_4_quiet']:.0%})")
    print(f"outage: {c['outage_lost_sessions']:,} iOS sessions lost")
    print(f"misconfigured sale: two weeks' revenue {c['misconfig_change']:+.0%} "
          f"(sale days {c['misconfig_sale_days']:+,.0f}, after {c['misconfig_after']:+,.0f})")
    print(f"tracking bug: Android revenue in the lake {-c['track_android_drop']:+.0%} against receipts")
    for name, v in res["detectors"].items():
        caught = ", ".join(f"{k} {'%.0fh' % x['hours'] if x['caught'] else 'missed'}" for k, x in v["incidents"].items())
        print(f"{name}: {caught}; {v['false_alarms']} false alarms ({v['false_alarms_calendar']} near a sale)")
        print("   ", {k: x["by"] for k, x in v["incidents"].items()}, v["false_alarm_days"])
    L = res["ltv"]
    print(f"LTV: lowest {L['min_ratio'] - 1:+.0%} on day {L['min_day']}; low until day {L['last_low_day']} "
          f"without quarantine, day {L['last_low_day_quarantined']} with it")
    print(f"Results in {(OUT / a_.out).relative_to(ROOT)}, {res['seconds']:.0f} s")


if __name__ == "__main__":
    main()
