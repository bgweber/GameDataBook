"""Chapter 13: an in-game survey and a drop-off analysis on simulated
players, each checked against the simulator's truth.

    python code/ch13/research.py                    # 100,000 installs, seed 4
    python code/ch13/research.py --installs 20000   # the quick version

Like Chapter 14, it runs the simulator in memory (the reference players,
seed 4, every attempt from the win-rate table), because the survey needs
each player's hidden state, which no lake records.

The survey. On day 7 after install, every player who plays that day is
shown a two-question survey. The answers are an assumption of this book,
built from the state the simulator uses to decide who quits, as of the end
of day 6: frustration and boredom, each relative to the player's own limit.

- "How much are you enjoying the game?", 1 to 5: 4.0, less 0.8 for each
  unit of frustration over patience and 0.6 for each unit of boredom over
  tolerance, plus noise (SD 0.6), rounded and clipped.
- "Are the levels too hard, about right, or too easy?": the larger of the
  two, if it leads by 0.2, else about right; 15% of players answer at random.
- Who answers: a logistic model of days played in week one, the week-one
  win rate (the survey opens after a win, so players who win more see it
  more), and the rating itself (happier players answer more). Telemetry
  sees the first two, not the third, so the bias in the difficulty answers
  can be corrected and the bias in the rating mostly can't.

The drop-off analysis. For each level, the share of players who reached it
and quit there, the level's win rate, and the share of those quitters whose
last attempt was a loss (all telemetry), beside why they really quit (the
truth, standing in for interviews).

Results go to out/ch13/research.json.
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch14"))
import retention as R  # noqa: E402  (the simulator in memory, and week-one features)
from gemsim.play import Log, simulate_player  # noqa: E402

OUT = ROOT / "out" / "ch13"
SURVEY_DAY = 7
NOISE = 0.15                       # share of difficulty answers given at random
LEVELS = [1, 2, 3, 4, 10, 30, 49]  # levels shown in the drop-off table


def hidden_state(players, levels, ids):
    """Frustration and boredom over each player's own limit, at the end of
    day 6, from the simulator's trace (the same player, played to day 7)."""
    rows = []
    for k in ids:
        p = players[k]
        trace = []
        first = int(p.install_ts // 86400)
        simulate_player(k, p, levels, first + SURVEY_DAY, 0.0, np.random.default_rng([R.SEED, k]),
                        Log(), 0.0, trace=trace)
        last = next((e for e in reversed(trace) if e["kind"] in ("attempt", "stopped")),
                    {"frustration": 0.0, "boredom": 0.0})
        rows.append((k, last["frustration"] / p.patience, last["boredom"] / p.boredom_tolerance))
    return pd.DataFrame(rows, columns=["k", "frustration", "boredom"]).set_index("k")


def survey(state, x, truth, rng):
    """Answers for everyone shown the survey, and who answers."""
    s = state.copy()
    s["rating"] = np.clip(np.round(4.0 - 0.8 * s.frustration - 0.6 * s.boredom
                                   + rng.normal(0, 0.6, len(s))), 1, 5)
    hard = s.frustration > s.boredom + 0.2
    easy = s.boredom > s.frustration + 0.2
    ans = np.where(hard, "too hard", np.where(easy, "too easy", "about right"))
    noisy = rng.random(len(s)) < NOISE
    ans[noisy] = rng.choice(["too hard", "about right", "too easy"], noisy.sum())
    s["difficulty"] = ans
    days = x.loc[s.index, "active_days"].values
    z = (s.rating - s.rating.mean()).values
    win = x.loc[s.index, "win_rate"].values
    p = 1 / (1 + np.exp(-(-4.2 + 0.45 * days + 4.0 * (win - 0.65) + 0.45 * z)))
    s["answered"] = rng.random(len(s)) < p
    s["days"] = days
    return s


def estimates(s, x):
    """Two survey results, the average rating and the share answering "too
    hard": the truth, the raw average, weighted by a model of who answers,
    and doubly robust (weights plus a model of the answer)."""
    cols = ["active_days", "sessions", "attempts", "win_rate", "first_try_share", "levels",
            "out_of_lives", "purchases", "days_since_last", "ios", "paid_install", "country_tier"]
    X = x.loc[s.index, cols].values
    a = s.answered.values
    resp = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(X, a)
    pr = resp.predict_proba(X)[:, 1]
    out = {"shown": int(len(s)), "answered": int(a.sum()), "response_rate": round(float(a.mean()), 4),
           "response_by_days": {int(d): round(float(g.answered.mean()), 4) for d, g in s.groupby("days")},
           "response_7_vs_1": round(float(s[s.days == 7].answered.mean() /
                                          max(1e-9, s[s.days == 1].answered.mean())), 1)}
    for name, y in (("rating", s.rating.values.astype(float)),
                    ("too_hard", (s.difficulty == "too hard").values.astype(float))):
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, random_state=13).fit(X[a], y[a])
        mu = m.predict(X)
        out[name] = {"truth": round(float(y.mean()), 4), "raw": round(float(y[a].mean()), 4),
                     "weighted": round(float(np.average(y[a], weights=1 / pr[a])), 4),
                     "doubly_robust": round(float(np.mean(mu + a * (y - mu) / pr)), 4)}
    return out


def links(s, x, truth):
    """Attitudes against behavior, among those who answered."""
    r = s[s.answered]
    t = truth.set_index("k").loc[r.index]
    quit14 = t.quit_day.notna() & (t.quit_day < SURVEY_DAY + 14)
    by_rating = {int(k): round(float(v), 4) for k, v in quit14.groupby(r.rating).mean().items()}
    wr = x.loc[r.index, "win_rate"]
    by_answer = {k: {"players": int((r.difficulty == k).sum()),
                     "week_one_win_rate": round(float(wr[r.difficulty == k].mean()), 4),
                     "quit_in_14_days": round(float(quit14[r.difficulty == k].mean()), 4),
                     "quit_from_frustration": round(float((quit14 & (t.quit_reason == "frustration"))
                                                        [r.difficulty == k].mean()), 4),
                     "quit_from_boredom": round(float((quit14 & (t.quit_reason == "boredom"))
                                                     [r.difficulty == k].mean()), 4)}
                 for k in ("too hard", "about right", "too easy")}
    return {"quit_in_14_days_by_rating": by_rating, "by_difficulty_answer": by_answer}


def dropoff(f, levels_shown):
    """Where players quit, from telemetry, and why, from the truth."""
    a, t = f["attempts"], f["truth"].set_index("k")
    reached = a.groupby("level")["k"].nunique()
    last = a.sort_values("start").groupby("k").last()
    quitters = t.index[t.quit_ts.notna()]
    lq = last.loc[last.index.intersection(quitters)]
    lq = lq.assign(reason=t.loc[lq.index, "quit_reason"], lost=lq.result != "win")
    win = a.groupby("level")["result"].apply(lambda r: (r == "win").mean())
    rows = {}
    for lvl, g in lq.groupby("level"):
        if reached.get(lvl, 0) < 300:
            continue
        rows[int(lvl)] = {"reached": int(reached[lvl]), "quit_here": int(len(g)),
                          "drop": round(len(g) / reached[lvl], 4), "win_rate": round(float(win[lvl]), 4),
                          "last_attempt_lost": round(float(g.lost.mean()), 4),
                          "frustration": round(float((g.reason == "frustration").mean()), 4),
                          "boredom": round(float((g.reason == "boredom").mean()), 4),
                          "no_game_reason": round(float((g.reason == "drift").mean()), 4)}
    df = pd.DataFrame(rows).T
    top_drop = df.sort_values("drop", ascending=False).head(5).index.tolist()
    top_frus = df[df.quit_here >= 50].sort_values("frustration", ascending=False).head(5).index.tolist()
    all_lost = float(lq.lost.mean())
    by_reason = {k: round(float(g.lost.mean()), 4) for k, g in lq.groupby("reason")}
    return {"levels": {k: rows[k] for k in levels_shown if k in rows},
            "top_by_drop": [int(v) for v in top_drop], "top_by_frustration": [int(v) for v in top_frus],
            "last_attempt_lost_all_quitters": round(all_lost, 4),
            "last_attempt_lost_by_reason": by_reason,
            "quit_reasons": {k: round(float(v), 4) for k, v in lq.reason.value_counts(normalize=True).items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="research.json")
    a = ap.parse_args()
    t0 = time.time()
    levels = R.load_levels(R.HERE.parent / "data" / "skill_rates.csv", R.HERE.parent / "data" / "levels.csv")
    players = R.make_players(a.installs, R.INSTALL_DAYS, np.random.default_rng(R.SEED))
    n = a.installs
    f = R.frames(players, R.simulate(players, levels, n), n)
    x = R.features(f, n)
    s_ = f["sessions"]
    shown = sorted(s_[s_.day == SURVEY_DAY].k.unique())
    state = hidden_state(players, levels, shown)
    s = survey(state, x, f["truth"], np.random.default_rng(13))
    res = {"installs": n, "survey": estimates(s, x), "links": links(s, x, f["truth"]),
           "dropoff": dropoff(f, LEVELS), "seconds": None}
    res["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
