"""Chapter 25: propensity and uplift, on the simulator, graded against the
simulator's truth.

    python code/ch25/propensity.py --installs 600000     # the reference run
    python code/ch25/propensity.py --installs 600000 --part 0 &   # or in two halves,
    python code/ch25/propensity.py --installs 600000 --part 1     # then the line above
    python code/ch25/propensity.py --installs 20000 --out propensity_try.json

The players are Chapter 19's "real" population (the hidden traits), on the
server's life clock, as in Chapter 24. The chapter follows how we brought
subscription offers in house at Sony Online Entertainment, with Gem
Garden's coins in place of a subscription. Payers are split into three
quarters by install day (the simulator compresses a quarter into ten days
of installs), because collecting response data takes time:

1. Buy or build. A first-purchase model a vendor could build (generic
   features any analytics SDK sees: sessions, days played, minutes,
   platform, country, and source) against one built in house from the
   game's own events (levels, losses, running out of lives, coins). Both
   use the same learner, backtested week by week on later installs, and
   compared by AUC and by lift in the top tenth.
2. A purchase model, in quarter one. Players who bought coins in their
   first two weeks and still play are the "subscribers." A purchase model
   predicts who buys again in the next four weeks without an offer. The
   30% least likely to buy are offered a personal discount on days 14 to
   27, with a random fifth of them held out, as we did at SOE.
3. A random sample, in quarter two. A random half of the payers gets
   the offer. That logs how players respond, and it measures
   the offer's average effect without bias.
4. Quarter three. The random sample trains a response model (who bought
   on the discount) and an uplift model (two models of four weeks'
   revenue, with and without the offer). Each targeting rule is graded on
   quarter three's payers, and the uplift model is refit on other random
   samples and on smaller ones to show how much it depends on its data.
5. Truth. Every payer is played twice from day 14, with and without the
   offer, on the same random numbers (Chapter 14's paired runs), so each
   targeting rule's incremental revenue is known, and so is what the
   holdout estimated.

The discount (30% off, and a log-odds shift in the chance of buying) is
an assumption, run at three shifts. Results go to out/ch25/propensity.json.
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import cross_val_predict

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "code" / "ch19"))
sys.path.insert(0, str(ROOT / "code" / "ch20"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
import calibrate as C  # noqa: E402

OUT = ROOT / "out" / "ch25"
DAYS, INSTALL_DAYS, SEED = 70, 30, 25
SERVER = {"regen": "always"}
FP_DAY = 3                       # first-purchase model: features from days 0 to 2
FP_HORIZON = 30                  # label: a first purchase on days 3 to 29
D = 14                           # the offer day, counted from install
WINDOW = (D, D + 14)             # the discount runs two weeks
OUTCOME = (D, D + 28)            # revenue counted for four weeks
TARGET, HOLDOUT = 0.30, 0.20     # quarter one: 30% least likely to buy, a fifth held out
SHIFTS = [0.5, 1.0, 1.5]         # the discount's effect on the chance of buying
MAIN = 1.0
PRICE = 0.7                      # 30% off
CHUNK = 50_000
REPS = 5                         # replicate pairs for each payer's expected uplift
DRAWS = 10                       # refits of the uplift model on other random samples


def learner():
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                          min_samples_leaf=40, random_state=SEED)


def tables(players, log):
    """The logs as frames with each row's day since install."""
    inst = np.array([p.install_ts for p in players])

    def frame(rows, cols, ts):
        f = pd.DataFrame(rows, columns=cols)
        f["d"] = ((f[ts].values - inst[f.k.values]) // 86400).astype(int) if len(f) else []
        return f

    a = frame(log.attempts, ["k", "level", "n", "start", "end", "result", "used", "allowed", "left", "entry",
                             "lives", "plays_like", "seed", "score"], "start")
    s = frame(log.sessions, ["k", "start", "end"], "start")
    pu = frame(log.purchases, ["k", "ts", "product", "usd", "coins", "first"], "ts")
    li = frame(log.lives, ["k", "ts", "delta", "after", "reason", "level"], "ts")
    co = frame(log.coins, ["k", "ts", "delta", "balance", "reason", "level"], "ts")
    return a, s, pu, li, co


def features(ks, players, a, s, pu, li, co, upto, recent=7):
    """Each player's features from days before `upto`: generic ones a vendor
    sees, and the game's own."""
    ks = np.asarray(ks)
    f = pd.DataFrame({"k": ks})
    idx = pd.Index(ks)

    def agg(frame, by, how="size", col=None, mask=None):
        g = frame if mask is None else frame[mask]
        g = g[g.k.isin(ks)]
        r = g.groupby("k").size() if how == "size" else getattr(g.groupby("k")[col], how)()
        return r.reindex(idx).fillna(0).values

    S = s[s.d < upto]
    S = S.assign(mins=(S.end - S.start) / 60.0)
    f["sessions"] = agg(S, "k")
    f["active_days"] = agg(S, "k", "nunique", "d")
    f["minutes"] = agg(S, "k", "sum", "mins")
    f["last_day"] = agg(S, "k", "max", "d")
    f["recent_sessions"] = agg(S, "k", mask=S.d >= upto - recent)
    f["platform"] = [{"ios": 0, "android": 1}.get(players[k].platform, 2) for k in ks]
    f["country"] = [players[k].country_tier for k in ks]
    f["paid_source"] = [int(players[k].source != "organic") for k in ks]
    vendor = list(f.columns[1:])

    A = a[a.d < upto]
    f["attempts"] = agg(A, "k")
    f["wins"] = agg(A, "k", mask=A.result == "win")
    f["win_rate"] = f.wins / np.maximum(1, f.attempts)
    f["recent_win_rate"] = agg(A, "k", mask=(A.result == "win") & (A.d >= upto - recent)) / np.maximum(
        1, agg(A, "k", mask=A.d >= upto - recent))
    f["max_level"] = agg(A, "k", "max", "level")
    L = li[li.d < upto]
    f["out_of_lives"] = agg(L, "k", mask=(L.after == 0) & (L.delta < 0))
    f["recent_out_of_lives"] = agg(L, "k", mask=(L.after == 0) & (L.delta < 0) & (L.d >= upto - recent))
    f["refills"] = agg(L, "k", mask=L.reason == "refill")
    Co = co[co.d < upto].sort_values("ts")
    f["coins"] = Co[Co.k.isin(ks)].groupby("k").balance.last().reindex(idx).fillna(200).values
    P = pu[pu.d < upto]
    f["purchases"] = agg(P, "k")
    f["usd"] = agg(P, "k", "sum", "usd")
    f["days_since_purchase"] = np.where(f.purchases > 0, upto - agg(P, "k", "max", "d"), 99)
    game = [c for c in f.columns[1:] if c not in vendor]
    return f, vendor, vendor + game


def simulate(players, lv, ks, economy, reseed=None):
    """Plays players from install. With `reseed` (a replicate number), each
    player's random numbers restart on day 14 from a seed for that
    replicate, the same with and without the offer."""
    log = Log()
    for k in ks:
        simulate_player(int(k), players[k], lv, DAYS, 0.0, np.random.default_rng([SEED, int(k)]), log, 0.0,
                        economy=economy, reseed=None if reseed is None else (D, [SEED, int(k), 25, reseed]))
    return log


def outcome(players, log, ks):
    """Revenue and purchases in the outcome window, per player."""
    _, _, pu, _, _ = tables(players, log)
    w = pu[(pu.d >= OUTCOME[0]) & (pu.d < OUTCOME[1])]
    idx = pd.Index(ks)
    sale = w[w["product"].str.endswith("_sale")]
    return pd.DataFrame({"k": ks,
                         "rev": w.groupby("k").usd.sum().reindex(idx).fillna(0).values,
                         "buys": w.groupby("k").size().reindex(idx).fillna(0).values,
                         "sale_buys": sale.groupby("k").size().reindex(idx).fillna(0).values})


def top_lift(y, p, share=0.1):
    n = max(1, int(len(p) * share))
    return float(np.mean(np.asarray(y)[np.argsort(-p)[:n]]) / max(1e-9, np.mean(y)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--out", default="propensity.json")
    ap.add_argument("--part", type=int, default=None, help="simulate only this share of the chunks (to run in parallel)")
    ap.add_argument("--parts", type=int, default=2)
    a_ = ap.parse_args()
    t0 = time.time()
    n = a_.installs
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL))
    inst_day = np.array([int(p.install_ts // 86400) for p in players])
    res = {"installs": n, "seed": SEED, "reps": REPS, "draws": DRAWS, "assumptions": {"price": PRICE, "shifts": SHIFTS, "main_shift": MAIN,
                                                        "window": WINDOW, "outcome": OUTCOME,
                                                        "target": TARGET, "holdout": HOLDOUT}}

    # The base run and the paired runs, a chunk of players at a time so the
    # logs fit in memory. Each chunk gives the first-purchase rows and the
    # payers' rows; the logs are then dropped.
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / f"cache_{n}_{SEED}"
    if (cache / "payers.parquet").exists():
        f = pd.read_parquet(cache / "first.parquet")
        g = pd.read_parquet(cache / "payers.parquet")
        meta = json.loads((cache / "meta.json").read_text())
        vendor, inhouse, cols = meta["vendor"], meta["inhouse"], meta["cols"]
        fs, gs = [f], [g]
        chunks = []
    elif all((cache / f"part{i}" / "payers.parquet").exists() for i in range(a_.parts)) and a_.part is None:
        # Halves simulated in parallel (--part 0 and --part 1): join them.
        fs = [pd.read_parquet(cache / f"part{i}" / "first.parquet") for i in range(a_.parts)]
        gs = [pd.read_parquet(cache / f"part{i}" / "payers.parquet") for i in range(a_.parts)]
        meta = json.loads((cache / "part0" / "meta.json").read_text())
        vendor, inhouse, cols = meta["vendor"], meta["inhouse"], meta["cols"]
        chunks = [0]
    else:
        fs, gs = [], []
        chunks = [lo for i, lo in enumerate(range(0, n, CHUNK)) if a_.part is None or i % a_.parts == a_.part]
    for lo in ([] if chunks == [0] and fs else chunks):
        ks_all = np.arange(lo, min(n, lo + CHUNK))
        base = simulate(players, lv, ks_all, SERVER)
        a, s, pu, li, co = tables(players, base)
        del base

        # 1. Buy or build: first purchase.
        played = s[s.d < FP_DAY].k.unique()
        early_buy = pu[pu.d < FP_DAY].k.unique()
        ks = np.setdiff1d(played, early_buy)
        f, vendor, inhouse = features(ks, players, a, s, pu, li, co, FP_DAY, recent=FP_DAY)
        first = pu[(pu.d >= FP_DAY) & (pu.d < FP_HORIZON)].k.unique()
        f["y"] = np.isin(f.k, first).astype(int)
        fs.append(f)

        # 2. The "subscribers": bought before day 14 and played in days 7 to 13.
        bought = pu[pu.d < D].k.unique()
        recent = s[(s.d >= D - 7) & (s.d < D)].k.unique()
        payers = np.intersect1d(bought, recent)
        payers = payers[inst_day[payers] + OUTCOME[1] <= DAYS]
        g, _, cols = features(payers, players, a, s, pu, li, co, D)
        later = pu[(pu.d >= OUTCOME[0]) & (pu.d < OUTCOME[1])].k.unique()
        g["lapse"] = (~np.isin(g.k, later)).astype(int)        # no purchase in four weeks, without an offer
        del a, s, pu, li, co

        # Truth: every payer played twice from day 14, with and without the offer.
        # Replicate 0 is what a studio would see; the main setting's uplift
        # is averaged over REPS replicates, each a fresh draw of the luck
        # after day 14, to estimate each payer's expected effect.
        no = outcome(players, simulate(players, lv, payers, SERVER, reseed=0), payers)
        g["rev0"] = no.rev.values
        g["buy0"] = (no.buys.values > 0).astype(int)
        for sh in SHIFTS:
            econ = dict(SERVER, discount={"days": WINDOW, "usd": PRICE, "shift": sh})
            yes = outcome(players, simulate(players, lv, payers, econ, reseed=0), payers)
            g[f"rev1_{sh}"] = yes.rev.values
            g[f"buy1_{sh}"] = (yes.buys.values > 0).astype(int)
            g[f"sale_{sh}"] = (yes.sale_buys.values > 0).astype(int)
            g[f"uplift_{sh}"] = g[f"rev1_{sh}"] - g.rev0
        ups = [g[f"uplift_{MAIN}"].values]
        econ = dict(SERVER, discount={"days": WINDOW, "usd": PRICE, "shift": MAIN})
        for r in range(1, REPS):
            r0 = outcome(players, simulate(players, lv, payers, SERVER, reseed=r), payers).rev.values
            r1 = outcome(players, simulate(players, lv, payers, econ, reseed=r), payers).rev.values
            ups.append(r1 - r0)
        g["true_uplift"] = np.mean(ups, axis=0)
        gs.append(g)
        print(f"players {lo:,} to {ks_all[-1]:,}: {len(f):,} first-purchase rows, {len(g):,} payers, "
              f"{time.time() - t0:.0f} s", flush=True)

    f = pd.concat(fs, ignore_index=True).sort_values("k", ignore_index=True)
    g = pd.concat(gs, ignore_index=True).sort_values("k", ignore_index=True)
    if a_.part is not None:
        part = cache / f"part{a_.part}"
        part.mkdir(parents=True, exist_ok=True)
        f.to_parquet(part / "first.parquet")
        g.to_parquet(part / "payers.parquet")
        (part / "meta.json").write_text(json.dumps({"vendor": vendor, "inhouse": inhouse, "cols": cols}))
        print(f"part {a_.part} saved, {time.time() - t0:.0f} s")
        return
    if chunks and not (cache / "payers.parquet").exists():
        cache.mkdir(parents=True, exist_ok=True)
        f.to_parquet(cache / "first.parquet")
        g.to_parquet(cache / "payers.parquet")
        (cache / "meta.json").write_text(json.dumps({"vendor": vendor, "inhouse": inhouse, "cols": cols}))
    f["week"] = inst_day[f.k] // 7
    weeks = []
    for w in (2, 3, 4):
        tr, te = f[f.week < w], f[f.week == w]
        if te.y.sum() < 10:
            continue
        row = {"week": int(w), "train": int(len(tr)), "test": int(len(te)), "buyers": int(te.y.sum())}
        for name, cols_ in (("vendor", vendor), ("in_house", inhouse)):
            m = learner().fit(tr[cols_], tr.y)
            p = m.predict_proba(te[cols_])[:, 1]
            row[name] = {"auc": float(roc_auc_score(te.y, p)), "lift10": top_lift(te.y, p)}
        weeks.append(row)
    res["first_purchase"] = {
        "players": int(len(f)), "rate": float(f.y.mean()), "weeks": weeks,
        "vendor_auc": float(np.mean([w["vendor"]["auc"] for w in weeks])),
        "in_house_auc": float(np.mean([w["in_house"]["auc"] for w in weeks])),
        "vendor_lift": float(np.mean([w["vendor"]["lift10"] for w in weeks])),
        "in_house_lift": float(np.mean([w["in_house"]["lift10"] for w in weeks])),
        "vendor_features": vendor, "in_house_features": inhouse}

    # Quarters: each quarter's payers are one cohort of installs (the
    # simulator compresses a quarter into ten days of installs).
    g["quarter"] = np.where(inst_day[g.k] < 10, 1, np.where(inst_day[g.k] < 20, 2, 3))
    g["rev1"], g["buy1"], g["sale"], g["uplift"] = g[f"rev1_{MAIN}"], g[f"buy1_{MAIN}"], g[f"sale_{MAIN}"], g[f"uplift_{MAIN}"]

    # Groups, from each payer's pair of outcomes (one draw each, so noisy).
    grp = np.where((g.buy0 == 1) & (g.buy1 == 1), "sure_thing",
                   np.where((g.buy0 == 0) & (g.buy1 == 1), "persuadable",
                            np.where((g.buy0 == 1) & (g.buy1 == 0), "sleeping_dog", "lost_cause")))
    g["group"] = grp
    res["payers"] = {"n": int(len(g)), **{f"q{q}": int((g.quarter == q).sum()) for q in (1, 2, 3)},
                     "lapse_rate": float(g.lapse.mean()),
                     "groups": {k: float(v) for k, v in g.group.value_counts(normalize=True).items()},
                     "group_uplift": {k: float(v) for k, v in g.groupby("group").uplift.mean().items()},
                     "uplift_all": float(g.true_uplift.mean()),
                     "uplift_all_se": float(g.true_uplift.std() / np.sqrt(len(g))),
                     "group_true_uplift": {k: float(v) for k, v in g.groupby("group").true_uplift.mean().items()},
                     "uplift_by_shift": {str(sh): float(g[f"uplift_{sh}"].mean()) for sh in SHIFTS}}
    q1, q2, q3 = (g[g.quarter == q].copy() for q in (1, 2, 3))

    def estimate(frame, offered, held, cap=None):
        """What a studio sees, offered against held out, with its standard error."""
        y1, y0 = frame.loc[offered, "rev1"], frame.loc[held, "rev0"]
        if cap is not None:
            y1, y0 = y1.clip(upper=cap), y0.clip(upper=cap)
        return float(y1.mean() - y0.mean()), float(np.sqrt(y1.var() / len(y1) + y0.var() / len(y0)))

    # Quarter one: the purchase model (who buys again in four weeks without
    # an offer), cross-fit on quarter one as a stand-in for earlier payers.
    # The 30% least likely to buy are offered, with a random fifth held out.
    q1["p_buy"] = 1 - cross_val_predict(learner(), q1[cols], q1.lapse, cv=5, method="predict_proba")[:, 1]
    cut = np.quantile(q1.p_buy, TARGET)
    rng = np.random.default_rng([SEED, 1])
    q1["targeted"] = q1.p_buy <= cut
    q1["held"] = q1.targeted & (rng.random(len(q1)) < HOLDOUT)
    q1["offered"] = q1.targeted & ~q1.held
    est, se = estimate(q1, q1.offered, q1.held)
    t = q1[q1.targeted]
    res["quarter1"] = {"auc": float(roc_auc_score(1 - q1.lapse, q1.p_buy)), "targeted": int(len(t)),
                       "offered": int(q1.offered.sum()), "held": int(q1.held.sum()), "estimate": est,
                       "estimate_se": se, "true": float(t.true_uplift.mean()),
                       "lapse": float(t.lapse.mean()), "sure_things": float((t.group == "sure_thing").mean())}

    # Quarter two: a random sample. Half of every payer gets the offer.
    q2["offered"] = np.random.default_rng([SEED, 2]).random(len(q2)) < 0.5
    q2["held"] = ~q2.offered
    cap = float(np.quantile(np.r_[q2.loc[q2.offered, "rev1"], q2.loc[q2.held, "rev0"]], 0.99))
    est, se = estimate(q2, q2.offered, q2.held)
    estc, sec = estimate(q2, q2.offered, q2.held, cap)
    o, h = q2[q2.offered], q2[q2.held]
    res["quarter2"] = {"offered": int(len(o)), "held": int(len(h)), "estimate": est, "estimate_se": se,
                       "estimate_capped": estc, "estimate_capped_se": sec, "cap": cap,
                       "true": float(q2.true_uplift.mean()), "true_pair0": float(q2.uplift.mean()),
                       "sale_rate": float(o.sale.mean()),
                       "top_share_of_revenue": float(np.sort(np.r_[o.rev1, h.rev0])[::-1][:int(0.01 * len(q2))].sum()
                                                     / np.r_[o.rev1, h.rev0].sum())}

    # Quarter three: the models, trained on what quarters one and two logged.
    from sklearn.ensemble import HistGradientBoostingRegressor

    def reg():
        return HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                             min_samples_leaf=40, random_state=SEED)

    def uplift_model(off, held):
        """Two-model (T-learner) uplift on capped revenue: spend with the
        offer minus spend without it, each learned from its own half."""
        mt = reg().fit(off[cols], off.rev1.clip(upper=cap))
        mc = reg().fit(held[cols], held.rev0.clip(upper=cap))
        return mt.predict(q3[cols]) - mc.predict(q3[cols])

    natural = pd.concat([q1.loc[~q1.offered, cols + ["lapse"]], h[cols + ["lapse"]]])
    # SOE's two stages: the purchase cutoff from quarter one, and a response
    # threshold at the median among quarter two's payers below that cutoff.
    purchase = learner().fit(natural[cols], natural.lapse)
    response = learner().fit(o[cols], o.sale)
    below = (1 - purchase.predict_proba(q2[cols])[:, 1]) <= cut
    rcut = float(np.median(response.predict_proba(q2.loc[below, cols])[:, 1]))
    q3["p_buy"] = 1 - purchase.predict_proba(q3[cols])[:, 1]
    q3["response"] = response.predict_proba(q3[cols])[:, 1]
    q3["pred_uplift"] = uplift_model(o, h)
    two = (q3.p_buy <= cut) & (q3.response >= rcut)
    nt = int(two.sum())
    res["models"] = {"purchase_trained_on": int(len(natural)),
                     "purchase_auc_q3": float(roc_auc_score(1 - q3.lapse, q3.p_buy)),
                     "response_trained_on": int(len(o)), "response_rate": float(o.sale.mean()),
                     "uplift_trained_on": [int(len(o)), int(len(h))]}

    def grade(mask):
        t = q3[mask]
        return {"n": int(mask.sum()), "share": float(mask.mean()), "incremental": float(t.true_uplift.sum()),
                "per_targeted": float(t.true_uplift.mean()) if len(t) else 0.0,
                "per_targeted_se": float(t.true_uplift.std() / np.sqrt(max(1, len(t)))),
                "per_payer": float(t.true_uplift.sum() / len(q3)),
                "sure_things": float((t.group == "sure_thing").mean()) if len(t) else 0.0,
                "persuadables": float((t.group == "persuadable").mean()) if len(t) else 0.0,
                "by_shift": {str(sh): float(t[f"uplift_{sh}"].mean()) for sh in SHIFTS}}

    def top(score, k):
        mask = np.zeros(len(q3), bool)
        mask[np.argsort(-np.asarray(score))[:k]] = True
        return pd.Series(mask, index=q3.index)
    rules = {
        "everyone": pd.Series(True, index=q3.index),
        "random": pd.Series(np.random.default_rng([SEED, 4]).random(len(q3)) < nt / len(q3), index=q3.index),
        "least_likely": q3.p_buy <= cut,
        "most_likely": top(q3.p_buy, nt),
        "response": top(q3.response, nt),
        "two_stage": two,
        "uplift_model": top(q3.pred_uplift, nt),
    }
    res["quarter3"] = {k: grade(v) for k, v in rules.items()}
    res["quarter3"]["two_stage_cuts"] = {"purchase": float(cut), "response": rcut}
    # A holdout inside the uplift model's group, as a studio would measure it.
    um = rules["uplift_model"]
    hm = np.random.default_rng([SEED, 3]).random(len(q3)) < HOLDOUT
    est, se = estimate(q3, um & ~hm, um & hm)
    res["quarter3"]["uplift_holdout"] = {"estimate": est, "estimate_se": se, "held": int((um & hm).sum()),
                                         "true": float(q3.loc[um, "true_uplift"].mean())}

    # How much the uplift model depends on its sample: refit on other random
    # halves of quarter two, and on a quarter and a half of the sample.
    curve = []
    for frac in (0.25, 0.5, 1.0):
        vals, resp_vals = [], []
        for d in range(DRAWS):
            rr = np.random.default_rng([SEED, 11, d])
            sub = q2[rr.random(len(q2)) < frac]
            tt = rr.random(len(sub)) < 0.5
            vals.append(float(q3.true_uplift.values[np.argsort(-uplift_model(sub[tt], sub[~tt]))[:nt]].mean()))
            rs = learner().fit(sub.loc[tt, cols], sub.loc[tt, "sale"]).predict_proba(q3[cols])[:, 1]
            resp_vals.append(float(q3.true_uplift.values[np.argsort(-rs)[:nt]].mean()))
        curve.append({"share": frac, "payers": int(frac * len(q2)), "uplift_mean": float(np.mean(vals)),
                      "uplift_min": float(min(vals)), "uplift_max": float(max(vals)),
                      "response_mean": float(np.mean(resp_vals)), "response_min": float(min(resp_vals)),
                      "response_max": float(max(resp_vals))})
        print(curve[-1], flush=True)
    res["quarter3"]["curve"] = curve

    # Deciles: the truth by tenth of quarter three, by each score.
    for key, score in (("by_purchase_decile", q3.p_buy), ("by_uplift_decile", q3.pred_uplift),
                       ("by_response_decile", q3.response)):
        dec = pd.qcut(score.rank(method="first"), 10, labels=False)
        res["quarter3"][key] = [{"decile": int(d), "uplift": float(x.true_uplift.mean()),
                                 "buy0": float(x.buy0.mean()),
                                 "sure_things": float((x.group == "sure_thing").mean())}
                                for d, x in q3.groupby(dec)]
    # The spend trait behind it (the simulator's truth).
    sp = np.array([players[k].spend for k in q3.k])
    q3["spend_q"] = pd.qcut(sp, 5, labels=False)
    res["quarter3"]["by_spend"] = [{"quintile": int(q), "uplift": float(x.true_uplift.mean()),
                                  "buy0": float(x.buy0.mean()), "buy1": float(x.buy1.mean())}
                                 for q, x in q3.groupby("spend_q")]
    keep = ["k", "quarter", "lapse", "p_buy", "response", "pred_uplift", "rev0", "rev1", "buy0", "buy1", "sale",
            "group", "true_uplift"] + [f"uplift_{sh}" for sh in SHIFTS]
    q3[keep].assign(spend=sp).to_parquet(OUT / a_.out.replace(".json", "_quarter3.parquet"))
    res["seconds"] = time.time() - t0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / a_.out).write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("first_purchase", "payers", "quarter1", "quarter2", "models")},
                     indent=1, default=float)[:3000])
    for k, v in res["quarter3"].items():
        if isinstance(v, dict) and "per_targeted" in v:
            print(f"{k:14s} n={v['n']:6d} per={v['per_targeted']:+.3f} (se {v['per_targeted_se']:.3f}) "
                  f"sure={v['sure_things']:.2f} pers={v['persuadables']:.2f}")
    print(res["quarter3"]["uplift_holdout"])
    print(f"{res['seconds']:.0f} s")


if __name__ == "__main__":
    main()
