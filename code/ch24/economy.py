"""Chapter 24: Gem Garden's economy, on the simulator, graded against the
simulator's truth.

    python code/ch24/economy.py                     # the reference run, about 25 minutes
    python code/ch24/economy.py --installs 20000 --out economy_try.json

The players are Chapter 19's "real" population (the hidden traits), as in
Chapter 20. Every run uses the same players and seeds, so each change is
compared on the same people. The economy is the web game's: 5 lives, one
back every 30 minutes, a loss costs a life, first wins pay coins, coins
refill lives, and real money buys coin packs. The simulator's `economy`
option (sim/gemsim/play.py) changes it:

1. Lives on the server's clock: lives come back before every attempt, as
   the game server gives them, not only at the start of a session (the
   simulator's shortcut). This is the baseline for everything after it.
2. Coins and lives over time: who hoards coins and who runs dry.
3. Grinding against buying: coins for wins on levels already beaten, as
   Ascend paid souls for every kill, at 10, 25, and 50 coins a win.
4. One currency against two: lives that come back only by paying coins
   (no timer), the way Ascend tied repairs to souls, against the timer,
   each at refill prices of 250, 500, and 1,000 coins.
5. The out-of-moves offer: 5 more moves for 300 coins after running out
   of moves, with how often a player short of coins buys a pack to go on
   at three settings, then Chapter 20's move-limit experiment rerun with
   and without the offer.
6. A rewarded ad for a life when out of lives, the simulator only.

Every price and chance in the economy option is an assumption, stated in
the chapter. Results go to out/ch24/economy.json (or --out).
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "code" / "ch19"))
sys.path.insert(0, str(ROOT / "code" / "ch20"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import MAX_LIVES, REFILL_COINS, Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
import calibrate as C  # noqa: E402
import tuning as T  # noqa: E402

OUT = ROOT / "out" / "ch24"
DAYS, INSTALL_DAYS, SEED, HORIZON = 70, 30, 24, 30
SERVER = {"regen": "always"}                     # lives on the server's clock
GRIND = [10, 25, 50]                             # coins for a win on a beaten level
PRICES = [250, 500, 1000]                        # refill prices for one currency against two
EXTRA = {"moves": 5, "coins": 300, "pack_shift": -3.0}   # the out-of-moves offer
PACK_SHIFTS = [-2.0, -4.0]                       # how often a player short of coins buys a pack to go on
AD = {"watch": 0.5, "usd": 0.01, "cap": 5}       # a rewarded ad for a life: $10 a thousand views
OFFSETS = T.OFFSETS                              # Chapter 20's move-limit groups


def extra_win(lv, tab, moves):
    """The chance that `moves` more moves win an attempt lost at the limit,
    by base level and skill: (W(limit + m) - W(limit)) / (1 - W(limit)),
    from the bot's tables at +3 and +6 moves, interpolated."""
    out = {}
    for b in lv.win:
        w0 = np.asarray(tab[0][0][b], float)
        w3, w6 = np.asarray(tab[3][0][b], float), np.asarray(tab[6][0][b], float)
        wm = w3 + (w6 - w3) * (moves - 3) / 3.0
        out[b] = np.clip(np.where(w0 < 0.999, (wm - w0) / np.maximum(1e-9, 1 - w0), 1.0), 0, 1)
    return out


def run(lv, n, economy=None, difficulty=None, groups=None):
    """Simulate n players and reduce the run to per-player tables over each
    player's first 30 days, plus coin balances by day."""
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL))
    log = Log()
    for k, p in enumerate(players):
        d = groups[k % len(groups)] if groups else difficulty
        simulate_player(k, p, lv, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0,
                        difficulty=d, economy=economy)
    inst = np.array([p.install_ts for p in players])
    spend = np.array([p.spend for p in players])

    def day(frame, col):
        return ((frame[col].values - inst[frame.k.values]) // 86400).astype(int)

    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a["d"] = day(a, "start")
    a["won"] = a.result == "win"
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s["d"] = day(s, "start")
    pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
    pu["d"] = day(pu, "ts") if len(pu) else []
    pu = pu[pu.d < HORIZON]
    co = pd.DataFrame(log.coins, columns=["k", "ts", "delta", "balance", "reason", "level"])
    co["d"] = day(co, "ts")
    li = pd.DataFrame(log.lives, columns=["k", "ts", "delta", "after", "reason", "level"])
    li["d"] = day(li, "ts")
    truth = pd.DataFrame(log.truth)
    del log.attempts, log.lives

    f = pd.DataFrame({"k": np.arange(n), "spend": spend})
    f["week5"] = np.isin(f.k, s.k[(s.d >= 28) & (s.d < 35)].unique())
    f["active30"] = s[s.d < HORIZON].groupby("k").d.nunique().reindex(f.k).fillna(0).values
    f["rev30"] = pu.groupby("k").usd.sum().reindex(f.k).fillna(0).values
    f["cleared30"] = a[a.won & (a.d < HORIZON)].groupby("k")["level"].max().reindex(f.k).fillna(0).values
    f["quit30"] = ((truth.quit_ts - inst) < HORIZON * 86400).fillna(False).values
    f["reason"] = truth.quit_reason.values
    f["early_quit"] = f.quit30 & (f.active30 <= 3)

    # Out of lives: a loss that left 0 lives, with no refill, ad, or offer
    # within a minute, so the player had to stop.
    li = li.sort_values(["k", "ts"]).reset_index(drop=True)
    nxt_k, nxt_ts, nxt_reason = li.k.shift(-1), li.ts.shift(-1), li.reason.shift(-1)
    zero = (li.after == 0) & (li.delta < 0) & (li.d < HORIZON)
    rescued = (nxt_k == li.k) & (nxt_ts - li.ts <= 60) & nxt_reason.isin(["refill", "offer", "rewarded_ad"])
    f["dry30"] = li[zero & ~rescued].groupby("k").size().reindex(f.k).fillna(0).values
    f["refills30"] = li[(li.reason == "refill") & (li.d < HORIZON)].groupby("k").size().reindex(f.k).fillna(0).values

    # Coin balance at the end of each day since install, carried forward.
    last = co.groupby(["k", "d"]).balance.last()
    bal = {}
    for dd in (1, 7, 14, 28):
        b = last[last.index.get_level_values(1) < dd].groupby(level=0).last()
        bal[dd] = b.reindex(f.k).values
    act28 = np.isin(f.k, s.k[(s.d >= 21) & (s.d < 28)].unique())
    coins = {}
    for dd, v in bal.items():
        m = act28 & ~np.isnan(v)
        coins[dd] = {"mean": round(float(np.nanmean(v[m])), 1), "median": round(float(np.nanmedian(v[m])), 1),
                     "share_refill": round(float((v[m] >= REFILL_COINS).mean()), 4)}
    # By what players can afford, among those still playing in week 4.
    payer = f.rev30.values > 0
    sinks = co[(co.d < HORIZON) & (co.delta < 0)].groupby("reason").delta.sum().abs()
    faucets = co[(co.d < HORIZON) & (co.delta > 0)].groupby("reason").delta.sum()

    out = {"f": f, "coins": coins,
           "hoard": {"week4_active": int(act28.sum()),
                     "payer_mean": round(float(np.nanmean(bal[28][act28 & payer])), 1),
                     "nonpayer_mean": round(float(np.nanmean(bal[28][act28 & ~payer])), 1),
                     "nonpayer_median": round(float(np.nanmedian(bal[28][act28 & ~payer])), 1),
                     "nonpayer_dry": round(float((np.nan_to_num(bal[28][act28 & ~payer]) < REFILL_COINS).mean()), 4),
                     "top_payer_share_over_5000": round(float((np.nan_to_num(bal[28][act28 & payer]) >= 5000).mean()), 4)},
           "sinks": {r: int(v) for r, v in sinks.items()}, "faucets": {r: int(v) for r, v in faucets.items()}}
    if log.replays:
        r = pd.DataFrame(log.replays, columns=["k", "ts", "level", "won", "coins"])
        r["d"] = day(r, "ts")
        r = r[r.d < HORIZON]
        out["replays"] = {"per_player": round(len(r) / n, 3), "players": round(r.k.nunique() / n, 4),
                          "win": round(float(r.won.mean()), 4), "coins_per_player": round(float(r.coins.sum() / n), 1),
                          "share_of_plays": round(len(r) / (len(r) + int((a.d < HORIZON).sum())), 4)}
    if log.extra_moves:
        e = pd.DataFrame(log.extra_moves, columns=["k", "ts", "level", "coins", "left", "won"])
        e["d"] = day(e, "ts")
        e = e[e.d < HORIZON]
        oom = int(((a.result == "out_of_moves") | (a.result == "win") & (a.used > a.allowed))[a.d < HORIZON].sum())
        e["close"] = pd.cut(1 - e.left, [0, 0.5, 0.75, 0.9, 1.0001], right=False)
        out["extra_moves"] = {"taken_per_player": round(len(e) / n, 3), "players": round(e.k.nunique() / n, 4),
                              "take_rate": round(len(e) / max(1, oom), 4), "won": round(float(e.won.mean()), 4),
                              "coins_per_player": round(float(e.coins.sum() / n), 1),
                              "by_close": {str(iv): {"taken": int(len(g)), "won": round(float(g.won.mean()), 4)}
                                           for iv, g in e.groupby("close", observed=True)}}
    if log.ads:
        ad = pd.DataFrame(log.ads, columns=["k", "ts", "usd"])
        ad["d"] = day(ad, "ts")
        ad = ad[ad.d < HORIZON]
        f["ads30"] = ad.groupby("k").size().reindex(f.k).fillna(0).values
        f["adrev30"] = ad.groupby("k").usd.sum().reindex(f.k).fillna(0).values
    return out


def coin_flows(r):
    """Coins in by source and out by sink over the first 30 days, and the
    balances by day since install."""
    return {"coins": r["coins"], "hoard": r["hoard"], "sinks": r["sinks"], "faucets": r["faucets"]}


def summary(r):
    f = r["f"]
    q = f.reason.where(f.quit30)
    out = {"players": int(len(f)), "week5": round(float(f.week5.mean()), 4),
           "active_days_30": round(float(f.active30.mean()), 3),
           "revenue_30": round(float(f.rev30.mean()), 4), "payers_30": round(float((f.rev30 > 0).mean()), 4),
           "levels_cleared_30": round(float(f.cleared30.mean()), 2),
           "early_quit": round(float(f.early_quit.mean()), 4),
           "quit_frustration": round(float((q == "frustration").mean()), 4),
           "quit_boredom": round(float((q == "boredom").mean()), 4),
           "out_of_lives_30": round(float(f.dry30.mean()), 3), "refills_30": round(float(f.refills30.mean()), 3)}
    top = f.spend >= f.spend.quantile(0.9)
    out["revenue_30_top_spend"] = round(float(f.rev30[top].mean()), 4)
    out["revenue_30_rest"] = round(float(f.rev30[~top].mean()), 4)
    if "adrev30" in f:
        out["ad_revenue_30"] = round(float(f.adrev30.mean()), 4)
        out["ads_30"] = round(float(f.ads30.mean()), 3)
    return out


def paired(base, new):
    """The change on the same players, with standard errors from the
    paired differences."""
    b, n = summary(base), summary(new)
    out = {k: round(n[k] - b[k], 4) for k in b if k != "players" and k in n}
    for k, col in (("week5", "week5"), ("active_days_30", "active30"), ("revenue_30", "rev30")):
        d = new["f"][col].astype(float).values - base["f"][col].astype(float).values
        out[k + "_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 4)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="economy.json")
    a = ap.parse_args()
    t0 = time.time()
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    tab = T.tables(lv)
    n = a.installs
    res = {"installs": n, "seed": SEED, "days": DAYS, "horizon": HORIZON, "assumptions": {
        "refill_coins": REFILL_COINS, "max_lives": MAX_LIVES, "extra_moves": EXTRA, "ad": AD, "grind": GRIND,
        "prices": PRICES}}

    # A checkpoint after each run, so an interrupted run picks up where it
    # stopped (the baseline is always rerun, since every change is paired
    # against it).
    part = OUT / (a.out + ".partial")
    done = json.loads(part.read_text()) if part.exists() else {}
    if done.get("installs") == n:
        res.update({k: v for k, v in done.items() if k not in res})
        print(f"resuming from {part.name}", flush=True)

    def say(msg):
        OUT.mkdir(parents=True, exist_ok=True)
        part.write_text(json.dumps(res, default=float))
        print(f"{msg}, {time.time() - t0:.0f} s", flush=True)

    # 1. Lives on the server's clock.
    base = run(lv, n, SERVER)
    if "server_change" not in res:
        built = run(lv, n)
        res["as_built"], res["server"] = summary(built), summary(base)
        res["server_change"] = paired(built, base)
        del built
    say("lives clock")

    # 2. Hoarding and running dry, on the baseline.
    res["coins"], res["hoard"] = base["coins"], base["hoard"]
    res["sinks"], res["faucets"] = base["sinks"], base["faucets"]
    f = base["f"]
    f["spend_q"] = pd.qcut(f.spend, 5, labels=False)
    res["by_spend"] = [{"quintile": int(q), "revenue_30": round(float(g.rev30.mean()), 3),
                        "out_of_lives_30": round(float(g.dry30.mean()), 2),
                        "refills_30": round(float(g.refills30.mean()), 2),
                        "week5": round(float(g.week5.mean()), 4)} for q, g in f.groupby("spend_q")]

    # 3. Grinding against buying.
    res.setdefault("grind", [])
    for c in GRIND:
        if any(g["coins"] == c for g in res["grind"]):
            continue
        r = run(lv, n, dict(SERVER, replay_coins=c))
        res["grind"].append(dict(coins=c, **summary(r), change=paired(base, r), replays=r["replays"],
                                 flows=coin_flows(r)))
        del r
        say(f"grind {c}")

    # 4. One currency against two, across refill prices.
    res.setdefault("prices", [])
    for mode in ("always", "none"):
        for c in PRICES:
            if any(p["regen"] == mode and p["refill_coins"] == c for p in res["prices"]):
                continue
            r = base if (mode == "always" and c == REFILL_COINS) else run(lv, n, {"regen": mode, "refill_coins": c})
            res["prices"].append(dict(regen=mode, refill_coins=c, **summary(r), change=paired(base, r),
                                      flows=coin_flows(r)))
            if r is not base:
                del r
            say(f"prices {mode} {c}")

    # 5. The out-of-moves offer, then Chapter 20's experiment with and without it.
    ex = dict(EXTRA, win=extra_win(lv, tab, EXTRA["moves"]))
    if "offer" not in res:
        r = run(lv, n, dict(SERVER, extra_moves=ex))
        res["offer"] = dict(**summary(r), change=paired(base, r), extra_moves=r["extra_moves"],
                            flows=coin_flows(r))
        del r
        say("offer")
    res.setdefault("offer_sensitivity", [])
    for ps in PACK_SHIFTS:
        if any(o["pack_shift"] == ps for o in res["offer_sensitivity"]):
            continue
        r = run(lv, n, dict(SERVER, extra_moves=dict(ex, pack_shift=ps)))
        res["offer_sensitivity"].append(dict(pack_shift=ps, **summary(r), change=paired(base, r)))
        del r
        say(f"offer, pack setting {ps:+g}")
    bases = sorted(lv.win)
    groups = [T.setting(tab, {b: d for b in bases}) if d else None for d in OFFSETS]
    res.setdefault("experiment", [])
    for label, econ in (("without", SERVER), ("with", dict(SERVER, extra_moves=ex))):
        if any(e["offer"] == label for e in res["experiment"]):
            continue
        r = run(lv, n, econ, groups=groups)
        f = r["f"]
        for i, d in enumerate(OFFSETS):
            g = f[f.k % len(OFFSETS) == i]
            q = g.reason.where(g.quit30)
            res["experiment"].append({
                "offer": label, "offset": d, "players": int(len(g)), "week5": round(float(g.week5.mean()), 4),
                "week5_se": round(float(g.week5.std(ddof=1) / np.sqrt(len(g))), 4),
                "revenue_30": round(float(g.rev30.mean()), 4),
                "revenue_30_se": round(float(g.rev30.std(ddof=1) / np.sqrt(len(g))), 4),
                "active_days_30": round(float(g.active30.mean()), 3),
                "levels_cleared_30": round(float(g.cleared30.mean()), 2),
                "quit_frustration": round(float((q == "frustration").mean()), 4)})
        del r
        say(f"experiment {label}")

    # 6. A rewarded ad for a life.
    if "ad" not in res:
        r = run(lv, n, dict(SERVER, ad=AD))
        res["ad"] = dict(**summary(r), change=paired(base, r))
        del r
        say("ad")

    res["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1, default=float))
    part.unlink(missing_ok=True)
    print(json.dumps({k: res[k] for k in res if k not in ("experiment", "prices")}, indent=1, default=float))
    print(f"{res['seconds']} s")


if __name__ == "__main__":
    main()
