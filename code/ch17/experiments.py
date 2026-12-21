"""Chapter 17: experiments on Gem Garden, graded against the simulator's truth.

    python code/ch17/experiments.py                  # 100,000 installs, seed 4
    python code/ch17/experiments.py --installs 20000 # the try version

An experiment estimates what would have happened to the same players with
one thing changed. The simulator can play that out: like Chapter 14, this
script runs the reference players (seed 4, 60 days, installs over 30 days,
every attempt drawn from the win-rate tables) in memory several times, each
run differing only in the change, so every player's true effect is known.
Five runs:

- base: the game as it is. Every player the store would offer a new client
  build has an update time recorded (Chapter 17's staged rollout), but the
  build changes nothing here.
- level12: the experiment in server/config/v2.json for everyone, from the
  day the config publishes it (January 19, day 14): three more moves on
  level 12, with the win rates the bot measured that way
  (sim/data/level12_plus3.csv, from code/ch17/level12_moves.py).
- base_r and client_r, for r = 1 to 3: the game without and with a new
  client build that reaches the store on day 35, offered to the 10% of
  installs the store picks; once installed, players start more levels per
  session, a lasting lift plus a novelty boost that fades. Each player's
  luck from the release on comes from a seed of its own for each r, the
  same with and without the build, and the true effect is the average over
  the three pairs; client_1 is the world the analysis observes.
- base_7 and offer_7: Chapter 14's start booster (days 7 to 20 after
  install), without and with, with each player's luck from day 7 on coming
  from its own seed, the same in both.

Each experiment then assigns players with events/assign.py, the function the
game server uses, and analyzes the arm each player was in, the way a studio
would, next to the truth. Results go to out/ch17/experiments.json (or
--out), plus small tables for the figures (scripts/figures/ch17_figures.py).
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "events"))
from assign import assign  # noqa: E402
from gemsim.__main__ import HERE, check_stamp, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

OUT = ROOT / "out" / "ch17"
DAYS, INSTALL_DAYS, SEED = 60, 30, 4
WINDOW = 14                  # outcomes over the 14 days after exposure, or before and after a release
V2 = json.loads((ROOT / "server" / "config" / "v2.json").read_text())
LEVEL12 = V2["experiments"][0]
SIM_START = dt.datetime(2026, 1, 5, tzinfo=dt.timezone.utc)      # day 0 of the simulation (sim/gemsim/lake.py)
LAUNCH = (dt.datetime.fromisoformat(V2["published"].replace("Z", "+00:00")) - SIM_START).total_seconds()
RELEASE = 35                 # the new client reaches the store on day 35
ROLLOUT = {"salt": "client-2-0", "variants": [["eligible", 10]]}   # the store offers it to 10%
ADOPT_DAYS = 7               # updated within a week: the test group; later updaters are dropped
REPS = 3                     # pairs of runs with and without the new build
CLIENT = {"day": RELEASE, "lift": 0.08, "novelty": 0.25, "novelty_days": 3.0, "seed": 17}
OFFER = {"days": (7, 21), "start_powerups": True}                 # Chapter 14's start booster
OFFER_TEST = {"salt": "start-booster", "variants": [["treatment", 50], ["control", 50]]}
OFFER_UNTIL = 35             # offer outcomes run to day 34 after install
BOOT = 1000                  # bootstrap resamples
AA_SPLITS = 500              # A/A tests for peeking
LOOKS = 30                   # one look a day, days 1 to 30


def habits(players):
    """The chance, each session, that an eligible player installs the new
    build. Players who leave automatic updates on take it at once; the rest
    update now and then. More engaged players are likelier to have automatic
    updates on, which is the bias Twitch found in staged rollouts."""
    rng = np.random.default_rng([SEED, 17])
    days = np.array([p.play_days for p in players])
    z = (days - days.mean()) / days.std()
    auto = rng.random(len(players)) < 1 / (1 + np.exp(-(-0.6 + 1.2 * z)))
    return np.where(auto, 0.9, 0.15)


def simulate(players, levels, n, change=None, client=False, offer=None, reseed=False, rep=None, habit=None):
    """One run of every player. With `reseed`, each player's luck from day 7
    after install comes from a seed of its own; with `rep`, from the release
    day on, a seed for that replicate."""
    log = Log()
    eligible = [assign(p.install_id, ROLLOUT) == "eligible" for p in players[:n]]
    for k in range(n):
        c = dict(CLIENT, eligible=eligible[k], habit=float(habit[k]), effect=client)
        r = None
        if reseed:
            r = (7, [SEED, k, 17, 7])
        elif rep is not None:
            r = (RELEASE - int(players[k].install_ts // 86400), [SEED, k, 17, 35, rep])
        simulate_player(k, players[k], levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0,
                        offer=offer, reseed=r, level_change=change, client=c)
    return log


def tables(log, players, n):
    """Per player, per simulation day: level attempts, sessions, and revenue;
    plus each player's first level 12 start and new-client update time."""
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "plays_like", "seed", "score"])
    a = a[a.start < DAYS * 86400]          # a session can run past the last midnight
    att = np.zeros((n, DAYS), dtype=np.float32)
    np.add.at(att, (a.k.values, (a.start.values // 86400).astype(int)), 1)
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    s = s[s.start < DAYS * 86400]
    ses = np.zeros((n, DAYS), dtype=np.float32)
    np.add.at(ses, (s.k.values, (s.start.values // 86400).astype(int)), 1)
    rev = np.zeros((n, DAYS))
    if log.purchases:
        pu = pd.DataFrame(log.purchases, columns=["k", "ts", "product", "usd", "coins", "first"])
        pu = pu[pu.ts < DAYS * 86400]
        np.add.at(rev, (pu.k.values, (pu.ts.values // 86400).astype(int)), pu.usd.values)
    l12all = a[a.level == LEVEL12["level_id"]]
    before = l12all[l12all.start < LAUNCH].groupby("k").size().reindex(range(n)).fillna(0).values > 0
    l12 = l12all[l12all.start >= LAUNCH]          # exposure: the first level 12 start after the launch
    first12 = l12.groupby("k").start.min().reindex(range(n)).values
    clears = a[a.result == "win"].groupby("k")["level"].max().reindex(range(n)).fillna(0).values
    tries12 = l12.groupby("k").size().reindex(range(n)).fillna(0).values
    won12 = l12[l12.result == "win"].groupby("k").size().reindex(range(n)).fillna(0).values > 0
    upd = np.full(n, np.nan)
    for k, t in log.updates:
        upd[k] = t
    return {"att": att, "ses": ses, "rev": rev, "first12": first12, "clears": clears,
            "tries12": tries12, "won12": won12, "before12": before, "upd": upd}


def welch(x, y):
    """Difference in means of x and y, with a 95% interval and p-value."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    d = float(x.mean() - y.mean())
    se = math.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    return {"diff": d, "lo": d - 1.96 * se, "hi": d + 1.96 * se, "se": se,
            "p": float(2 * stats.norm.sf(abs(d) / se))}


def window(t, start_day, days=WINDOW):
    """Each player's total of a per-day table over `days` days from `start_day`
    (an array of simulation days, NaN for players outside)."""
    n = t.shape[0]
    out = np.full(n, np.nan)
    ok = ~np.isnan(start_day)
    idx = start_day[ok].astype(int)
    cs = np.concatenate([np.zeros((n, 1)), np.cumsum(t, axis=1)], axis=1)
    hi = np.minimum(idx + days, DAYS)
    out[ok] = cs[np.where(ok)[0], hi] - cs[np.where(ok)[0], idx]
    return out


def level12_test(base, l12, players, n):
    """Three more moves on level 12: assigned by install, analyzed on the
    players exposed (who started level 12), over the 14 days after."""
    arm = np.array([assign(p.install_id, LEVEL12) for p in players[:n]], dtype=object)
    day = np.floor(base["first12"] / 86400)
    ok = ~np.isnan(day) & (day <= DAYS - WINDOW)        # exposed, with 14 days to watch
    res = {"assigned": {v: int((arm == v).sum()) for v in ("treatment", "control")},
           "exposed": {v: int(((arm == v) & ok).sum()) for v in ("treatment", "control")},
           "reached_level12_share": round(float((~np.isnan(day)).mean()), 3),
           "played_level12_before_launch_share": round(float(base["before12"].mean()), 3),
           "launch_day": round(LAUNCH / 86400, 1)}
    metrics = {}
    for name, key in (("attempts", "att"), ("sessions", "ses"), ("revenue", "rev")):
        b, t = window(base[key], day), window(l12[key], day)
        metrics[name] = (b, t)
    active = lambda d: window((d["ses"] > 0).astype(float), day)
    metrics["active_days"] = (active(base), active(l12))
    metrics["levels_cleared"] = (base["clears"], l12["clears"])
    metrics["level12_attempts"] = (base["tries12"], l12["tries12"])
    out = {}
    for name, (b, t) in metrics.items():
        seen = np.where(arm == "treatment", t, b)                      # what the experiment observes
        tr, co = (arm == "treatment") & ok, (arm == "control") & ok
        est = welch(seen[tr], seen[co])
        true = float((t[ok] - b[ok]).mean())                           # every exposed player, both ways
        out[name] = {"treatment": round(float(seen[tr].mean()), 3), "control": round(float(seen[co].mean()), 3),
                     "estimate": round(est["diff"], 3), "lo": round(est["lo"], 3), "hi": round(est["hi"], 3),
                     "p": round(est["p"], 4), "true": round(true, 3),
                     "true_relative": round(true / float(b[ok].mean()), 4)}
    res["metrics"] = out
    # Intent to treat on everyone assigned dilutes the effect with players who
    # never reached level 12.
    tot_b, tot_t = base["att"].sum(axis=1), l12["att"].sum(axis=1)
    seen = np.where(arm == "treatment", tot_t, tot_b)
    itt = welch(seen[arm == "treatment"], seen[arm == "control"])
    res["itt_attempts_60_days"] = {"estimate": round(itt["diff"], 2), "lo": round(itt["lo"], 2),
                                   "hi": round(itt["hi"], 2), "p": round(itt["p"], 3)}
    # The smallest effect on 14-day attempts this test could detect, 80% power.
    b = metrics["attempts"][0][ok]
    m = res["exposed"]["treatment"]
    res["mde_attempts"] = round(float(2.8 * b.std(ddof=1) * math.sqrt(2 / m)), 2)
    res["mde_relative"] = round(res["mde_attempts"] / float(b.mean()), 3)
    res["needed_per_arm_for_true"] = int(math.ceil(2 * (2.8 * b.std(ddof=1) / abs(out["attempts"]["true"])) ** 2)) \
        if out["attempts"]["true"] != 0 else None
    return res


def peeking(base, players, n):
    """A/A tests (no change at all): split the players at random, look at the
    attempts per player so far every day, and count the tests that ever look
    significant, against the ones significant at the planned end."""
    rng = np.random.default_rng([SEED, 17, 2])
    install_day = np.array([int(p.install_ts // 86400) for p in players[:n]])
    cum = np.cumsum(base["att"], axis=1)
    ever = np.zeros(AA_SPLITS, dtype=bool)
    first = np.full(AA_SPLITS, -1)
    end = np.zeros(AA_SPLITS, dtype=bool)
    by_look = np.zeros(LOOKS)
    for s in range(AA_SPLITS):
        g = rng.random(n) < 0.5
        for d in range(1, LOOKS + 1):
            inn = install_day < d
            x = cum[:, d - 1]
            p = welch(x[inn & g], x[inn & ~g])["p"]
            if p < 0.05:
                if not ever[s]:
                    first[s] = d
                ever[s] = True
                by_look[d - 1] += 1
            if d == LOOKS:
                end[s] = p < 0.05
    ever_by_day = [round(float((first[ever] <= d).sum() / AA_SPLITS), 3) for d in range(1, LOOKS + 1)]
    return {"splits": AA_SPLITS, "looks": LOOKS, "significant_at_end": round(float(end.mean()), 3),
            "ever_significant": round(float(ever.mean()), 3), "ever_by_day": ever_by_day}


def rollout(bases, cls, players, n):
    """The staged rollout, analyzed as Twitch did: the test group is everyone
    who installed the new build in its first week, the control group everyone
    who didn't install it in the two weeks, and later updaters are dropped.
    Only players who played in the two weeks before the release and in its
    first week are counted: installing an update means opening the game, so
    a control group that includes players who never came back isn't
    comparable at all."""
    base, cl = bases[0], cls[0]                                       # the observed world: replicate 1
    upd_day = np.floor(cl["upd"] / 86400) - RELEASE                   # days after release, NaN if never
    pre_active = ((base["ses"][:, RELEASE - WINDOW:RELEASE].sum(axis=1) > 0)
                  & (base["ses"][:, RELEASE:RELEASE + ADOPT_DAYS].sum(axis=1) > 0))
    eligible = ~np.isnan(np.array([1.0 if assign(p.install_id, ROLLOUT) else np.nan for p in players[:n]]))
    test = pre_active & (upd_day < ADOPT_DAYS)
    late = pre_active & (upd_day >= ADOPT_DAYS) & (upd_day < WINDOW)
    control = pre_active & ~test & ~late
    pre = base["att"][:, RELEASE - WINDOW:RELEASE].sum(axis=1)       # the same in both runs
    post = cl["att"][:, RELEASE:RELEASE + WINDOW].sum(axis=1)         # what the experiment observes
    # The truth: the test group's attempts with the build minus without it,
    # averaged over the replicate pairs.
    post1s = [c["att"][:, RELEASE:RELEASE + WINDOW].sum(axis=1) for c in cls]
    post0s = [b["att"][:, RELEASE:RELEASE + WINDOW].sum(axis=1) for b in bases]
    post0 = np.mean(post0s, axis=0)
    true = float(np.mean([(a[test] - b[test]).mean() for a, b in zip(post1s, post0s)]))
    cf = float(post0[test].mean())
    naive = welch(post[test], post[control])
    dd_t, dd_c = post[test] - pre[test], post[control] - pre[control]
    did = welch(dd_t, dd_c)
    # A placebo check: the same comparison between the two weeks before the
    # release, when nothing had changed. It should be near zero.
    w1 = base["att"][:, RELEASE - WINDOW:RELEASE - ADOPT_DAYS].sum(axis=1)
    w2 = base["att"][:, RELEASE - ADOPT_DAYS:RELEASE].sum(axis=1)
    placebo = welch((w2 - w1)[test], (w2 - w1)[control])
    gap = float((post0[test] - pre[test]).mean() - (post[control] - pre[control]).mean())
    # By week after the release: the novelty boost is mostly in the first.
    weeks = {}
    for w, (lo, hi) in enumerate(((0, 7), (7, 14)), 1):
        p1 = cl["att"][:, RELEASE + lo:RELEASE + hi].sum(axis=1)
        pr = pre / 2
        d = (p1[test] - pr[test]).mean() - (p1[control] - pr[control]).mean()
        t1 = np.mean([c["att"][test, RELEASE + lo:RELEASE + hi].sum(axis=1).mean() for c in cls])
        t0 = np.mean([b["att"][test, RELEASE + lo:RELEASE + hi].sum(axis=1).mean() for b in bases])
        weeks[f"week_{w}"] = {"did_relative": round(float(d / (p1[test].mean() - d)), 4),
                              "true_relative": round(float(t1 / t0 - 1), 4)}
    rng = np.random.default_rng([SEED, 17, 3])
    boot = np.empty(BOOT)
    it, ic = np.where(test)[0], np.where(control)[0]
    for b in range(BOOT):
        bt, bc = rng.choice(it, len(it)), rng.choice(ic, len(ic))
        d = (post[bt] - pre[bt]).mean() - (post[bc] - pre[bc]).mean()
        boot[b] = d / (post[bt].mean() - d)
    active = pre_active.sum()
    adoption = [round(float((pre_active & (upd_day <= d)).sum() / active), 4) for d in range(WINDOW)]
    # Daily: the test group's attempts per player each day, with and without
    # the build, and the control group's, from 14 days before to 14 after.
    days = list(range(RELEASE - WINDOW, RELEASE + WINDOW))
    daily = {"day": [d - RELEASE for d in days],
             "test": [round(float(cl["att"][test, d].mean()), 3) for d in days],
             "test_without": [round(float(np.mean([b["att"][test, d].mean() for b in bases])), 3) for d in days],
             "control": [round(float(cl["att"][control, d].mean()), 3) for d in days]}
    # The true effect by days since each test player's update.
    since = {"day": list(range(WINDOW)), "true_relative": []}
    rows = np.where(test)[0]
    for d in range(WINDOW):
        col = (RELEASE + upd_day[rows] + d).astype(int)
        on = col < DAYS
        a1 = np.mean([c["att"][rows[on], col[on]].sum() for c in cls])
        a0 = np.mean([b["att"][rows[on], col[on]].sum() for b in bases])
        since["true_relative"].append(round(float(a1 / a0 - 1) if a0 else 0.0, 4))
    play = np.array([p.play_days for p in players[:n]])
    return {"eligible_share": round(float(eligible.mean()), 4), "pre_active": int(active),
            "test": int(test.sum()), "control": int(control.sum()), "late_dropped": int(late.sum()),
            "adoption_by_day": adoption,
            "pre_attempts": {"test": round(float(pre[test].mean()), 2), "control": round(float(pre[control].mean()), 2)},
            "play_days": {"test": round(float(play[test].mean()), 3), "control": round(float(play[control].mean()), 3)},
            "post_attempts": {"test": round(float(post[test].mean()), 2), "control": round(float(post[control].mean()), 2),
                              "test_without": round(cf, 2)},
            "true": round(true, 2), "true_relative": round(true / cf, 4),
            "naive": round(naive["diff"], 2), "naive_relative": round(naive["diff"] / float(post[control].mean()), 4),
            "naive_lo": round(naive["lo"], 2), "naive_hi": round(naive["hi"], 2),
            "did": round(did["diff"], 2), "did_lo": round(did["lo"], 2), "did_hi": round(did["hi"], 2),
            "did_relative": round(did["diff"] / (float(post[test].mean()) - did["diff"]), 4),
            "did_boot_lo": round(float(np.percentile(boot, 2.5)), 4),
            "placebo": round(placebo["diff"], 2), "placebo_lo": round(placebo["lo"], 2),
            "placebo_hi": round(placebo["hi"], 2),
            "trend_gap": round(gap, 2),
            "did_boot_hi": round(float(np.percentile(boot, 97.5)), 4),
            "daily": daily, "true_by_day_since_update": since, "weeks": weeks,
            "lift": CLIENT["lift"], "novelty": CLIENT["novelty"], "novelty_days": CLIENT["novelty_days"]}


def offer_test(b7, o7, players, n):
    """Chapter 14's start booster as an A/B test on revenue: half the
    installs get it on days 7 to 20; outcomes on days 7 to 34 after install."""
    inst = np.array([int(p.install_ts // 86400) for p in players[:n]])
    ok = inst <= DAYS - OFFER_UNTIL
    arm = np.array([assign(p.install_id, OFFER_TEST) for p in players[:n]], dtype=object)

    def per(t, a, z):
        cs = np.concatenate([np.zeros((n, 1)), np.cumsum(t, axis=1)], axis=1)
        return cs[np.arange(n), np.minimum(inst + z, DAYS)] - cs[np.arange(n), inst + a]
    out = {"players": int(ok.sum())}
    pre_rev, pre_att = per(b7["rev"], 0, 7), per(b7["att"], 0, 7)
    for name, key in (("revenue", "rev"), ("attempts", "att"), ("active_days", "ses")):
        f = (lambda t: (t > 0).astype(float)) if name == "active_days" else (lambda t: t)
        y0, y1 = per(f(b7[key]), 7, OFFER_UNTIL), per(f(o7[key]), 7, OFFER_UNTIL)
        y = np.where(arm == "treatment", y1, y0)
        tr, co = ok & (arm == "treatment"), ok & (arm == "control")
        est = welch(y[tr], y[co])
        # CUPED: subtract the part of each player's outcome their first week
        # predicts, with one coefficient per covariate fit on both arms together.
        X = np.column_stack([pre_rev, pre_att])[ok]
        Xc = X - X.mean(axis=0)
        theta = np.linalg.lstsq(Xc, y[ok] - y[ok].mean(), rcond=None)[0]
        adj = y.copy()
        adj[ok] = y[ok] - Xc @ theta
        cup = welch(adj[tr], adj[co])
        rng = np.random.default_rng([SEED, 17, 4])
        it, ic = np.where(tr)[0], np.where(co)[0]
        boot = np.array([y[rng.choice(it, len(it))].mean() - y[rng.choice(ic, len(ic))].mean() for _ in range(BOOT)])
        true = float((y1[ok] - y0[ok]).mean())
        out[name] = {"control_mean": round(float(y[co].mean()), 4), "true": round(true, 4),
                     "estimate": round(est["diff"], 4), "lo": round(est["lo"], 4), "hi": round(est["hi"], 4),
                     "p": round(est["p"], 4),
                     "cuped": round(cup["diff"], 4), "cuped_lo": round(cup["lo"], 4), "cuped_hi": round(cup["hi"], 4),
                     "cuped_p": round(cup["p"], 4), "ci_width_ratio": round(cup["se"] / est["se"], 3),
                     "boot_lo": round(float(np.percentile(boot, 2.5)), 4),
                     "boot_hi": round(float(np.percentile(boot, 97.5)), 4)}
    y0 = per(b7["rev"], 7, OFFER_UNTIL)[ok]
    payers = np.sort(y0[y0 > 0])[::-1]
    top = max(1, int(round(0.01 * ok.sum())))
    out["payer_share"] = round(float((y0 > 0).mean()), 4)
    out["top_1pct_revenue_share"] = round(float(np.sort(y0)[::-1][:top].sum() / y0.sum()), 3)
    out["largest_player_usd"] = round(float(payers[0]), 2) if len(payers) else 0.0
    out["revenue_sd"] = round(float(y0.std(ddof=1)), 3)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="experiments.json")
    a = ap.parse_args()
    t0 = time.time()
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    table = HERE.parent / "data" / "level12_plus3.csv"
    check_stamp(table)
    ch = pd.read_csv(table)
    assert np.allclose(ch.skill.values, levels.skills), "level12_plus3.csv is on another skill grid"
    change = {"level": LEVEL12["level_id"], "extra": LEVEL12["settings"]["treatment"]["extra_moves"],
              "win": ch.win_change.values, "moves_won": float(ch.moves_won_change.mean()), "from": LAUNCH}
    n = a.installs
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED))
    habit = habits(players)
    runs = {}
    arms = [("base", {}), ("level12", {"change": change})]
    for r in range(1, REPS + 1):
        arms += [(f"base_r{r}", {"rep": r}), (f"client_r{r}", {"rep": r, "client": True})]
    arms += [("base_7", {"reseed": True}), ("offer_7", {"reseed": True, "offer": OFFER})]
    for name, kw in arms:
        t = time.time()
        runs[name] = tables(simulate(players, levels, n, habit=habit, **kw), players, n)
        print(f"  {name}: {time.time() - t:.0f} s", flush=True)
    same = bool(np.array_equal(runs["base_r1"]["upd"], runs["client_r1"]["upd"], equal_nan=True))
    res = {"installs": n, "level12_win_change": [round(float(x), 3) for x in ch.win_change.values],
           "update_times_match": same,
           "level12": level12_test(runs["base"], runs["level12"], players, n),
           "peeking": peeking(runs["base"], players, n),
           "rollout": rollout([runs[f"base_r{r}"] for r in range(1, REPS + 1)],
                              [runs[f"client_r{r}"] for r in range(1, REPS + 1)], players, n),
           "offer": offer_test(runs["base_7"], runs["offer_7"], players, n)}
    res["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k != "rollout"}, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
