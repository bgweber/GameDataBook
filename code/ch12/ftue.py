"""Chapter 12: the first-time experience, as a funnel and as players' paths,
graded against the simulator's truth.

    python code/ch12/ftue.py                      # 100,000 installs, seed 4
    python code/ch12/ftue.py --installs 20000 --playtest 100 --out ftue_try.json

Two runs of the simulator in memory, like the two kinds of build a studio
ships:

- release: the reference players (seed 4), every attempt drawn from the
  win-rate tables, with the summary telemetry a released game logs (one row
  per attempt, sessions, level starts). Players learn to combine power-ups
  (Chapter 12's option in the simulator), but the release telemetry can't
  see it. One build has a bug: from install day 14, build 1.1.0, and on one
  Android phone model (phone C), starting level 3 crashes the game most of
  the time. The same players are also run without the bug, so its cost is
  known exactly.
- playtest: a small group installing on one day, every attempt played move
  by move by the engine's bot through the real engine, with the detailed
  telemetry a playtest build logs (power-ups made, fired, and combined in
  each attempt), for their first week, without quitting (people in a playtest play
  for the time they signed up for).

The release run gives the funnel and its split by build and phone; the
playtest gives what new players learn, attempt by attempt, and individual
paths. Truth comes from the simulator: who learned to combine and when, and
why each player quit. Results go to out/ch12/ftue.json.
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
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

OUT = ROOT / "out" / "ch12"
DAYS, INSTALL_DAYS, SEED = 45, 30, 4
WEEK = 7                                   # the funnel follows each install for a week
COMBOS = {"seed": SEED, "never": 0.3, "median": 40, "spread": 0.8}
BUG_FROM_DAY = 14                          # build 1.1.0 ships to installs from this day
BUG = {"seed": SEED, "levels": [3], "p": 0.7, "frustration": 1.0}
PHONES = ["phone A", "phone B", "phone C", "phone D"]   # Android models, made up
PHONE_SHARE = [0.4, 0.3, 0.2, 0.1]
BUG_PHONE = "phone C"
PLAYTEST_DAYS = 7                          # a week-long playtest group; players don't quit


def assign_builds(players):
    """Build by install day, and an Android phone model for each player
    (made up; the bug sits on one of them)."""
    rng = np.random.default_rng([SEED, 120])
    rows = []
    for k, p in enumerate(players):
        build = "1.1.0" if p.install_ts >= BUG_FROM_DAY * 86400 else "1.0.0"
        phone = PHONES[rng.choice(4, p=PHONE_SHARE)] if p.platform == "android" else p.platform
        rows.append((k, p.platform, build, phone))
    return pd.DataFrame(rows, columns=["k", "platform", "build", "phone"])


def release(players, levels, builds, bug=True, only=None):
    """The released game; returns the log. `only`, a set of players, runs just them."""
    log = Log()
    hit = set(builds.k[(builds.build == "1.1.0") & (builds.phone == BUG_PHONE)])
    for k, p in enumerate(players):
        if only is not None and k not in only:
            continue
        simulate_player(k, p, levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0,
                        combos=COMBOS, crash=BUG if bug and k in hit else None)
    return log


def frames(log):
    att = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                              "left", "entry", "lives", "plays_like", "seed", "score"])
    ses = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    cr = pd.DataFrame(log.crashes, columns=["k", "start", "level"])
    truth = pd.DataFrame(log.truth)
    return att, ses, cr, truth


STEPS = [("installed", None), ("won level 1", 1), ("won level 2", 2), ("started level 3", "s3"),
         ("won level 3", 3), ("won level 5", 5), ("won level 10", 10), ("came back on day 1", "d1"),
         ("played on day 7", "d7")]


def funnel(players, att, ses, cr, keys):
    """For each player, which funnel steps they reached in their first week,
    from what release telemetry records."""
    inst = pd.Series([p.install_ts for p in players], name="install_ts")
    inst_day = (inst // 86400).astype(int)
    a = att.join(inst, on="k")
    a = a[a.start < a.install_ts + WEEK * 86400]
    won = a[a.result == "win"].groupby("k")["level"].max()
    s = ses.join(inst_day.rename("day0"), on="k")
    s["d"] = (s.start // 86400).astype(int) - s.day0
    starts3 = set(a.k[a.level == 3]) | set(cr.k[cr.level == 3])
    out = pd.DataFrame({"k": keys})
    for name, step in STEPS:
        if step is None:
            v = np.ones(len(keys), bool)
        elif step == "s3":
            v = np.isin(keys, list(starts3))
        elif step in ("d1", "d7"):
            day = int(step[1:])
            v = np.isin(keys, s.k[s.d == day].unique())
        else:
            v = won.reindex(keys).fillna(0).values >= step
        out[name] = v
    return out


def shares(f, mask=None):
    g = f if mask is None else f[mask]
    names = [n for n, _ in STEPS]
    return {"n": int(len(g)), "reached": {n: round(float(g[n].mean()), 4) for n in names}}


def split(f, builds, cr, att, players):
    """Step by step, by build and phone: where the bug shows up."""
    f = f.merge(builds, on="k")
    res = {}
    for (build, phone), g in f.groupby(["build", "phone"]):
        r = shares(g)
        s3 = g["started level 3"].sum()
        r["finished level 3 of started"] = round(float(g["won level 3"].sum() / max(1, s3)), 4)
        res[f"{build} {phone}"] = r
    # Level starts with no level end, by group, from telemetry alone.
    starts = pd.concat([att[["k", "level"]].assign(ended=1), cr[["k", "level"]].assign(ended=0)])
    starts = starts.merge(builds, on="k")
    s3 = starts[starts.level == 3].groupby(["build", "phone"]).ended.agg(["mean", "size"])
    res_unended = {f"{b} {p}": {"level 3 starts": int(r["size"]), "with no end": round(1 - float(r["mean"]), 4)}
                   for (b, p), r in s3.iterrows()}
    return res, res_unended


def bug_cost(players, levels, builds, att, ses, truth):
    """The same affected players without the bug: what it cost, exactly."""
    hit = builds.k[(builds.build == "1.1.0") & (builds.phone == BUG_PHONE)]
    log2 = release(players, levels, builds, bug=False, only=set(hit))
    a2, s2, c2, t2 = frames(log2)
    f_bug = funnel(players, att, ses, pd.DataFrame(columns=["k", "start", "level"]), hit.values)
    f_fix = funnel(players, a2, s2, c2, hit.values)
    tb = truth.set_index("install_id").loc[[players[k].install_id for k in hit]]
    tf = t2.set_index("install_id").loc[[players[k].install_id for k in hit]]
    day = lambda t: ((t.quit_ts.fillna(DAYS * 86400) - t.install_ts) / 86400).clip(upper=DAYS)
    return {
        "players": int(len(hit)),
        "d7 with bug": round(float(f_bug["played on day 7"].mean()), 4),
        "d7 without": round(float(f_fix["played on day 7"].mean()), 4),
        "won level 3 with bug": round(float(f_bug["won level 3"].mean()), 4),
        "won level 3 without": round(float(f_fix["won level 3"].mean()), 4),
        "quit from frustration with bug": round(float((tb.quit_reason == "frustration").mean()), 4),
        "quit from frustration without": round(float((tf.quit_reason == "frustration").mean()), 4),
        "revenue with bug": round(float(tb.revenue_usd.sum()), 2),
        "revenue without": round(float(tf.revenue_usd.sum()), 2),
        "days played with bug": round(float(day(tb).mean()), 2),
        "days played without": round(float(day(tf).mean()), 2),
    }


def learners(players, f, truth):
    """Truth the release telemetry can't see: who learned to combine, and
    what it did for them."""
    t = truth.copy()
    t["k"] = np.arange(len(t))
    t = t.merge(f, on="k")
    t["group"] = np.where(t.combo_never, "never learns",
                          np.where(t.combo_learned_attempt.notna(), "learned", "quit before learning"))
    res = {}
    for g, s in t.groupby("group"):
        res[g] = {"players": int(len(s)), "share": round(len(s) / len(t), 4),
                  "levels cleared": round(float(s.levels_cleared.mean()), 1),
                  "quit from frustration": round(float((s.quit_reason == "frustration").mean()), 4),
                  "quit from boredom": round(float((s.quit_reason == "boredom").mean()), 4),
                  "won level 10 in week 1": round(float(s["won level 10"].mean()), 4)}
    lrn = t.combo_learned_attempt.dropna()
    res["learned attempt"] = {"median": float(lrn.median()), "p25": float(lrn.quantile(0.25)),
                              "p75": float(lrn.quantile(0.75))}
    return res


def learning_effect(players, levels, builds, truth):
    """The same players with no one learning to combine: what learning did
    for the players who learned, against the naive comparison of learners
    with everyone else."""
    log = Log()
    hit = set(builds.k[(builds.build == "1.1.0") & (builds.phone == BUG_PHONE)])
    for k, p in enumerate(players):
        simulate_player(k, p, levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0,
                        combos=None, crash=BUG if k in hit else None)
    base = pd.DataFrame(log.truth)
    t = truth.copy()
    learned = t.combo_learned_attempt.notna()
    days = lambda d: ((d.quit_ts.fillna(DAYS * 86400) - d.install_ts) / 86400).clip(upper=DAYS)
    out = {}
    for name, m in [("learned", learned), ("didn't learn", ~learned)]:
        out[name] = {"levels with learning": round(float(t[m].levels_cleared.mean()), 1),
                     "levels without": round(float(base[m.values].levels_cleared.mean()), 1),
                     "days with learning": round(float(days(t[m]).mean()), 2),
                     "days without": round(float(days(base[m.values]).mean()), 2),
                     "frustration quits with": round(float((t[m].quit_reason == "frustration").mean()), 4),
                     "frustration quits without": round(float((base[m.values].quit_reason == "frustration").mean()), 4),
                     "boredom quits with": round(float((t[m].quit_reason == "boredom").mean()), 4),
                     "boredom quits without": round(float((base[m.values].quit_reason == "boredom").mean()), 4)}
    return out


def playtest(levels, n, seed):
    """A playtest build: n players installing on one day, every attempt played
    move by move, with power-ups made, fired, and combined per attempt."""
    players = make_players(n, 1, np.random.default_rng([seed, 121]))
    stats = []
    play = levels.play

    def recorded(base, skill, rng, combo=0.0):
        r = play(base, skill, rng, combo)
        stats.append((r["power_ups_made"], r["power_ups_fired"], r["combos"], combo > 0))
        return r

    levels.play = recorded
    log = Log()
    try:
        for k, p in enumerate(players):
            simulate_player(k, p, levels, PLAYTEST_DAYS, 0.0, np.random.default_rng([seed, 121, k]), log, 1.0,
                            combos={**COMBOS, "seed": seed + 121}, keep_playing=True)
    finally:
        levels.play = play
    att, ses, cr, truth = frames(log)
    st = pd.DataFrame(stats, columns=["made", "fired", "combos", "planning"])
    att = pd.concat([att.reset_index(drop=True), st], axis=1)
    att["attempt"] = att.groupby("k").cumcount() + 1
    truth["k"] = np.arange(len(truth))
    return att, truth


def learning(att, truth):
    """What new players do with power-ups, from playtest telemetry, against
    who truly learned to combine."""
    first = {}
    for col in ["made", "fired", "combos"]:
        first[col] = att[att[col] > 0].groupby("k").attempt.min()
    n = truth.k.nunique()
    steps = {
        "played": 1.0,
        "made a power-up": len(first["made"]) / n,
        "fired a power-up": len(first["fired"]) / n,
        "combined two": len(first["combos"]) / n,
        "combined in 3+ attempts": float((att[att.combos > 0].groupby("k").size() >= 3).sum() / n),
    }
    t = truth.set_index("k")
    learned = t.combo_learned_attempt.notna()
    comb = att[att.combos > 0].groupby("k").size().reindex(t.index).fillna(0)
    by_attempt = []
    for a in [1, 2, 3, 5, 10, 15, 20, 30, 40]:
        alive = att.groupby("k").attempt.max() >= a
        ids = alive[alive].index
        c = att[(att.attempt <= a) & (att.combos > 0)].k.unique()
        by_attempt.append({"attempt": a, "players": int(len(ids)),
                           "combined": round(float(np.isin(ids, c).mean()), 4),
                           "learned (truth)": round(float(((t.loc[ids].combo_learned_attempt <= a)).mean()), 4)})
    per = att.groupby("k").agg(attempts=("attempt", "max"), made=("made", "sum"), combos=("combos", "sum"))
    per["learned"] = learned.reindex(per.index)
    rate = att.assign(plan=att.planning).groupby("plan")[["combos", "made"]].mean()
    # Combos per attempt, attempt by attempt, for players who learned and who
    # didn't (truth), and how well a player's own rate in their last 10
    # attempts picks out the learners.
    att = att.merge(t[["combo_learned_attempt"]], left_on="k", right_index=True)
    att["group"] = np.where(att.combo_learned_attempt.notna(), "learned", "didn't learn")
    att["window"] = ((att.attempt - 1) // 10) * 10 + 1
    curve = (att[att.attempt <= 60].groupby(["group", "window"]).combos.mean().round(3)
             .unstack(0).reset_index())
    last = att[att.attempt > att.groupby("k").attempt.transform("max") - 10]
    pr = last.groupby("k").combos.mean()
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score(learned.reindex(pr.index).astype(int), pr.values) if learned.reindex(pr.index).nunique() > 1 else None
    cut = 1.0
    flag = pr >= cut
    tl = learned.reindex(pr.index)
    return {
        "players": int(n), "attempts": int(len(att)),
        "steps": {k: round(v, 4) for k, v in steps.items()},
        "by attempt": by_attempt,
        "combos per attempt": {"before learning": round(float(rate.combos.get(False, 0)), 3),
                               "after learning": round(float(rate.combos.get(True, 0)), 3)},
        "learned (truth)": round(float(learned.mean()), 4),
        "combos per attempt by 10 attempts": curve.to_dict(orient="records"),
        "own rate, last 10 attempts, AUC for learned": None if auc is None else round(float(auc), 3),
        "rate >= 1 flags": {"players": int(flag.sum()), "of them learned": round(float(tl[flag].mean()), 4),
                            "learners found": round(float(flag[tl].mean()), 4)},
        "attempts per player": {"median": float(per.attempts.median()), "min": int(per.attempts.min())},
        "combined, of learned": round(float((comb[learned] > 0).mean()), 4),
        "combined, of not learned": round(float((comb[~learned] > 0).mean()), 4),
    }


def paths(att, truth):
    """Three players' first attempts, one row per attempt: one who learned
    early, one who learned late, one who never did."""
    t = truth.set_index("k")
    long = att.groupby("k").attempt.max()
    ok = long[long >= 25].index
    t = t.loc[ok]
    picks = {}
    early = t[(t.combo_learned_attempt >= 5) & (t.combo_learned_attempt <= 10)].index
    late = t[(t.combo_learned_attempt >= 15) & (t.combo_learned_attempt <= 30)].index
    never = t[t.combo_never].index
    for name, ids in [("learned early", early), ("learned late", late), ("never learned", never)]:
        if len(ids):
            k = int(ids[0])
            rows = att[(att.k == k) & (att.attempt <= 30)]
            picks[name] = {"player": k, "learned at": None if pd.isna(t.loc[k].combo_learned_attempt)
                           else int(t.loc[k].combo_learned_attempt),
                           "attempts": [{"n": int(r.attempt), "level": int(r.level), "won": r.result == "win",
                                         "made": int(r.made), "fired": int(r.fired), "combos": int(r.combos)}
                                        for r in rows.itertuples()]}
    return picks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--playtest", type=int, default=400)
    ap.add_argument("--out", default="ftue.json")
    a = ap.parse_args()
    t0 = time.time()
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(a.installs, INSTALL_DAYS, np.random.default_rng(SEED))
    builds = assign_builds(players)
    log = release(players, levels, builds)
    att, ses, cr, truth = frames(log)
    keys = np.arange(len(players))
    f = funnel(players, att, ses, cr, keys)
    sp, unended = split(f, builds, cr, att, players)
    res = {
        "installs": a.installs, "seed": SEED, "bug": {"build": "1.1.0", "phone": BUG_PHONE, "level": 3,
                                                      "p": BUG["p"], "from day": BUG_FROM_DAY},
        "funnel": shares(f),
        "funnel android": shares(f, (builds.platform == "android").values),
        "split": sp, "level 3 starts with no end": unended,
        "crashes": int(len(cr)),
        "bug cost": bug_cost(players, levels, builds, att, ses, truth),
        "learners": learners(players, f, truth),
        "learning effect": learning_effect(players, levels, builds, truth),
    }
    print(f"release done, {time.time() - t0:.0f} s", flush=True)
    patt, ptruth = playtest(levels, a.playtest, SEED)
    res["playtest"] = learning(patt, ptruth)
    res["paths"] = paths(patt, ptruth)
    res["seconds"] = round(time.time() - t0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1))
    patt.merge(ptruth[["k", "combo_learned_attempt", "combo_never"]], on="k").to_parquet(
        OUT / a.out.replace(".json", "_playtest.parquet"))
    print(json.dumps({k: res[k] for k in ["funnel", "bug cost", "learners", "learning effect"]}, indent=1))
    print(json.dumps(res["playtest"], indent=1))
    print(f"{res['seconds']} s")


if __name__ == "__main__":
    main()
