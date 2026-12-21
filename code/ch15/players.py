"""Chapter 15: segments for the studio, and the players who don't play fair,
graded against the simulator's truth.

    python code/ch15/players.py                  # 100,000 installs, seed 4
    python code/ch15/players.py --installs 20000 # the quick version (try 15)

Runs the simulator in memory (the reference players, every attempt from the
win-rate table), then rewrites a few players as bad actors with
sim/gemsim/cheats.py: bots, a double-grant exploit, and tampered clients,
200 of each at full size, with labels. Then:

1. Segments: k-means on what each player did, the profile a studio reads,
   and how much of each hidden trait the segments explain.
2. Anomalies: an autoencoder (scikit-learn's MLP, trained to reproduce each
   player's features through a narrow middle layer) and the players it
   reproduces worst, graded by kind of cheat.
3. Checks that know the game: the ledger (coins per first win) and
   replaying reported wins on the engine (Chapter 3), which a tampered
   client can't pass.

Results go to out/ch15/players.json, plus small tables for the figures
(scripts/figures/ch15_figures.py).
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.cheats import KINDS, inject  # noqa: E402
from gemsim.play import FIRST_WIN_COINS, Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

OUT = ROOT / "out" / "ch15"
DAYS, INSTALL_DAYS, SEED = 60, 30, 4
K = 4                         # segments
SEGMENT_FEATURES = ["active_days", "sessions_per_day", "attempts_per_session", "levels",
                    "win_rate", "spend"]
ANOMALY_FEATURES = SEGMENT_FEATURES + ["first_try_share", "sec_per_move", "lives_lost_per_attempt",
                                       "coins_per_win", "refills"]
TRAITS = ["skill", "patience", "boredom_tolerance", "play_days", "sessions_per_day",
          "session_attempts", "spend"]
FLAG_SHARE = 0.01             # the autoencoder flags the 1% it reproduces worst
REPLAYS = 300                 # reported wins replayed on the engine, per group


def simulate(n, levels):
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED))
    log = Log()
    for k in range(n):
        simulate_player(k, players[k], levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0)
    return players, log


def features(log, n):
    """One row per player, from what the server and client report."""
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "base", "seed", "score"])
    s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
    c = pd.DataFrame(log.coins, columns=["k", "t", "delta", "balance", "reason", "level"])
    lv = pd.DataFrame(log.lives, columns=["k", "t", "delta", "after", "reason", "level"])
    pu = pd.DataFrame(log.purchases, columns=["k", "t", "product", "usd", "coins", "first"])
    f = pd.DataFrame(index=pd.RangeIndex(n, name="k"))
    s["day"] = (s.start // 86400).astype(int)
    f["sessions"] = s.groupby("k").size()
    f["active_days"] = s.groupby("k").day.nunique()
    f["attempts"] = a.groupby("k").size()
    a["won"] = a.result == "win"
    f["wins"] = a.groupby("k").won.sum()
    f["levels"] = a[a.won].groupby("k")["level"].nunique()
    f["first_try"] = a[a.won & (a.n == 1)].groupby("k").size()
    f["move_seconds"] = (a.end - a.start).groupby(a.k).sum()
    f["moves"] = a.groupby("k").used.sum()
    f["lives_lost"] = lv[lv.reason == "level_lost"].groupby("k").size()
    f["refills"] = lv[lv.reason == "refill"].groupby("k").size()
    f["reward_coins"] = c[c.reason == "level_reward"].groupby("k").delta.sum()
    f["spend"] = pu.groupby("k").usd.sum()
    f = f.fillna(0.0)
    f["sessions_per_day"] = f.sessions / f.active_days.clip(lower=1)
    f["attempts_per_session"] = f.attempts / f.sessions.clip(lower=1)
    f["win_rate"] = f.wins / f.attempts.clip(lower=1)
    f["first_try_share"] = f.first_try / f.levels.clip(lower=1)
    f["sec_per_move"] = f.move_seconds / f.moves.clip(lower=1)
    f["lives_lost_per_attempt"] = f.lives_lost / f.attempts.clip(lower=1)
    f["coins_per_win"] = f.reward_coins / f.levels.clip(lower=1)
    return f


def scaled(f, cols):
    x = f[cols].astype(float).copy()
    for col in ("active_days", "levels", "spend", "refills", "attempts_per_session", "sessions_per_day"):
        if col in x:
            x[col] = np.log1p(x[col])
    return StandardScaler().fit_transform(x)


def segments(f, truth, seed=15):
    """k-means for the studio's report, and what it explains of the truth."""
    x = scaled(f, SEGMENT_FEATURES)
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(x), size=min(10_000, len(x)), replace=False)
    sil = {}
    for k in range(2, 9):
        lab = KMeans(k, n_init=4, random_state=seed).fit_predict(x)
        sil[k] = round(float(silhouette_score(x[pick], lab[pick])), 3)
    km = KMeans(K, n_init=10, random_state=seed).fit(x)
    lab = km.labels_
    again = KMeans(K, n_init=10, random_state=seed + 1).fit(x[rng.permutation(len(x))[: len(x) // 2]])
    stability = round(float(adjusted_rand_score(lab, again.predict(x))), 3)
    prof = f[SEGMENT_FEATURES].assign(segment=lab).groupby("segment").mean()
    # A typical player in each segment: the one closest to its center, for
    # the qualitative review that names a segment (read their history).
    typical = {}
    for c in range(K):
        idx = np.where(lab == c)[0]
        k = int(idx[np.argmin(((x[idx] - km.cluster_centers_[c]) ** 2).sum(axis=1))])
        row = f.loc[k]
        tr = truth.loc[k]
        typical[c] = {"player": k, "active_days": int(row.active_days), "sessions": int(row.sessions),
                      "attempts": int(row.attempts), "levels": int(row.levels),
                      "win_rate": round(float(row.win_rate), 3), "spend": round(float(row.spend), 2),
                      "quit_reason": tr.quit_reason, "quit_day": None if pd.isna(tr.quit_ts) else round(float((tr.quit_ts - tr.install_ts) / 86400), 1),
                      "skill": round(float(tr.skill), 2), "patience": round(float(tr.patience), 2)}
    z = (prof - f[SEGMENT_FEATURES].mean()) / f[SEGMENT_FEATURES].std()
    share = pd.Series(lab).value_counts(normalize=True).sort_index()
    rev = f.spend.groupby(lab).sum() / max(f.spend.sum(), 1e-9)
    t = truth.set_index(truth.index)
    explained = {}
    for tr in TRAITS:
        y = t[tr].values
        m = pd.Series(y).groupby(lab).transform("mean").values
        explained[tr] = round(float(1 - ((y - m) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3)
    quit_mix = pd.crosstab(lab, truth.quit_reason.fillna("still_playing"), normalize="index").round(3)
    return lab, {"silhouette": sil, "k": K, "stability_ari": stability,
                 "share": {int(i): round(float(v), 3) for i, v in share.items()},
                 "revenue_share": {int(i): round(float(v), 3) for i, v in rev.items()},
                 "profile_mean": {int(i): {c: round(float(v), 3) for c, v in r.items()} for i, r in prof.iterrows()},
                 "profile_z": {int(i): {c: round(float(v), 2) for c, v in r.items()} for i, r in z.iterrows()},
                 "trait_variance_explained": explained, "typical": typical,
                 "quit_mix": {int(i): r.to_dict() for i, r in quit_mix.iterrows()}}


def autoencoder(f, label, seed=15):
    """Train to reproduce each player's features through 3 numbers; the
    players reproduced worst are the anomalies."""
    x = scaled(f, ANOMALY_FEATURES)
    ae = MLPRegressor(hidden_layer_sizes=(8, 3, 8), activation="tanh", max_iter=200,
                      early_stopping=True, random_state=seed)
    ae.fit(x, x)
    err = ((ae.predict(x) - x) ** 2).mean(axis=1)
    flagged = err >= np.quantile(err, 1 - FLAG_SHARE)
    kind = pd.Series([label.get(k, "fair") for k in range(len(f))])
    caught = {kd: round(float(flagged[kind == kd].mean()), 3) for kd in KINDS}
    precision = round(float((kind[flagged] != "fair").mean()), 3)
    # Which features the worst-reproduced players differ on most.
    worst = np.argsort(err)[::-1][:20]
    resid = pd.DataFrame((ae.predict(x) - x)[worst], columns=ANOMALY_FEATURES).abs().mean().sort_values(ascending=False)
    # How many to flag: precision and recall at other shares of players.
    curve = {}
    for share in (0.0025, 0.005, 0.01, 0.02, 0.05):
        fl = err >= np.quantile(err, 1 - share)
        bad = kind != "fair"
        curve[str(share)] = {"flagged": int(fl.sum()), "precision": round(float(bad[fl].mean()), 3),
                             "recall": round(float(fl[bad].mean()), 3)}
    return err, {"flag_share": FLAG_SHARE, "flagged": int(flagged.sum()), "precision": precision,
                 "curve": curve,
                 "recall_by_kind": caught, "fair_flagged": int(((kind == "fair") & flagged).sum()),
                 "top_residual_features": [str(c) for c in resid.index[:4]]}


def ledger_check(f, label):
    """No first win pays more than the hardest tier."""
    bad = f.coins_per_win > max(FIRST_WIN_COINS.values()) + 1e-9
    kind = pd.Series([label.get(k, "fair") for k in range(len(f))])
    return {"flagged": int(bad.sum()), "by_kind": {kd: int((bad & (kind == kd)).sum()) for kd in KINDS},
            "fair_flagged": int((bad & (kind == "fair")).sum())}


def speed_check(f, label, floor=2.0):
    """No person makes a move in under `floor` seconds, on average, across a game."""
    bad = (f.sec_per_move < floor) & (f.moves > 0)
    kind = pd.Series([label.get(k, "fair") for k in range(len(f))])
    return {"floor_seconds": floor, "flagged": int(bad.sum()),
            "by_kind": {kd: int((bad & (kind == kd)).sum()) for kd in KINDS},
            "fair_flagged": int((bad & (kind == "fair")).sum())}


def replay_check(log, label, players, levels, seed=15):
    """The server replays a reported win's seed and moves on the engine. An
    honest win replays to a win; a tampered one replays to whatever really
    happened. Moves come from the engine's bot at the player's skill: a run
    of the attempt's seed that ended the way the attempt really did."""
    import match3
    rng = np.random.default_rng([seed, 3])
    a = pd.DataFrame(log.attempts, columns=["k", "level", "n", "start", "end", "result", "used", "allowed",
                                            "left", "entry", "lives", "base", "seed", "score"])
    a["kind"] = a.k.map(label).fillna("fair")
    honest = a[(a.kind == "fair") & (a.result == "win")].sample(REPLAYS, random_state=seed)
    faked = a[(a.kind == "tampered") & (a.result == "win") & (a.n == 1)]
    faked = faked.sample(min(REPLAYS, len(faked)), random_state=seed)
    out, ms = {}, []
    for name, rows, want in (("honest", honest, "won"), ("tampered", faked, "lost")):
        passed = tried = 0
        for r in rows.itertuples():
            skill = float(np.clip(players[r.k].skill + players[r.k].learning * np.log1p(r.n), 0, 1))
            text = levels.text[r.base]
            for _ in range(40):                      # find a run of the level that ended this way
                s = int(rng.integers(0, 2**31))
                bot = match3.bot_play(text, s, skill, bot_seed=s)
                if bot["status"] == want:
                    break
            else:
                continue
            tried += 1
            t0 = time.perf_counter()
            g = match3.Game(text, s)
            for mv in bot["moves"]:
                g.step(mv)
            ms.append(1000 * (time.perf_counter() - t0))
            passed += g.status == "won"            # the client reported a win
        out[name] = {"replayed": tried, "replay_says_won": passed}
    out["ms_per_replay_median"] = round(float(np.median(ms)), 2)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--installs", type=int, default=100_000)
    a = ap.parse_args()
    t = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players, log = simulate(a.installs, levels)
    label = inject(log, players, SEED, share=0.002)
    truth = pd.DataFrame(log.truth)
    f = features(log, a.installs)
    lab, seg = segments(f, truth)
    err, ae = autoencoder(f, label)
    res = {"installs": a.installs, "cheaters": {kd: sum(v == kd for v in label.values()) for kd in KINDS},
           "segments": seg, "autoencoder": ae, "ledger_check": ledger_check(f, label),
           "speed_check": speed_check(f, label), "replay_check": replay_check(log, label, players, levels)}
    kind = pd.Series([label.get(k, "fair") for k in range(a.installs)])
    feats = f[ANOMALY_FEATURES].assign(segment=lab, kind=kind.values, error=err)
    feats.to_parquet(OUT / f"players_{a.installs}.parquet")
    res["seconds"] = round(time.time() - t, 1)
    (OUT / ("players.json" if a.installs == 100_000 else f"players_{a.installs}.json")).write_text(
        json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
