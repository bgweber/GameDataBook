"""Chapter 26: recommendations for a store of player-made decorations.

    python code/ch26/recs.py                     # the reference run
    python code/ch26/recs.py --installs 20000 --out recs_try.json   # try 26

1. Players. Chapter 19's hidden players (REAL traits) install over eight
   weeks and play to day 84. Only their sessions and spend trait matter
   here: buying a decoration doesn't change how a player plays.
2. The store (sim/gemsim/ugc_store.py). Decorations made by players go on
   sale every day. For the first eight weeks, the "For you" slots show the
   week's top sellers, and the store logs what each player saw, looked at,
   and bought.
3. Recommenders, trained on those eight weeks: top sellers, user-based
   collaborative filtering (my Landmark approach), and a two-tower model
   whose top candidates a ranking model reorders.
4. Offline: hide each player's last purchase and check whether each
   recommender puts it back in its top 4 and top 20.
5. Online: run the last four weeks once for each recommender, and once
   with no "For you" slots at all, on the same players and the same luck.
   A recommender's purchases minus the no-slots run's are the purchases it
   caused.
"""
from __future__ import annotations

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
sys.path.insert(0, str(ROOT / "code" / "ch26"))
from gemsim.__main__ import HERE, load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402
from gemsim import ugc_store as U  # noqa: E402
import calibrate as C  # noqa: E402

OUT = ROOT / "out" / "ch26"
SEED = 26
DAYS = 84                 # calendar days simulated
INSTALL_DAYS = 56         # installs over the first eight weeks
TRAIN_END = 56            # the store logs days 0 to 55 under top sellers
CHUNK = 50_000


def sessions(n: int) -> tuple[list, pd.DataFrame]:
    """Each player's session days (calendar), cached by size and seed."""
    OUT.mkdir(parents=True, exist_ok=True)
    players = make_players(n, INSTALL_DAYS, np.random.default_rng(SEED), C.traits(C.REAL))
    cache = OUT / f"sessions_{n}_{SEED}.parquet"
    if cache.exists():
        return players, pd.read_parquet(cache)
    lv = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    frames = []
    for lo in range(0, n, CHUNK):
        log = Log()
        for k in range(lo, min(n, lo + CHUNK)):
            simulate_player(k, players[k], lv, DAYS, 0.0, np.random.default_rng([SEED, k]), log, 0.0)
        s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
        s["day"] = (s.start // 86400).astype(int)
        frames.append(s[["k", "day"]].drop_duplicates())
        print(f"  sessions for {min(n, lo + CHUNK):,} players", flush=True)
    s = pd.concat(frames, ignore_index=True)
    s.to_parquet(cache)
    return players, s


COLS = ["k", "day", "item", "where", "viewed", "bought"]


def frame(log: U.StoreLog) -> pd.DataFrame:
    return pd.DataFrame(log.array(), columns=COLS)


def run_store(store: U.Store, s: pd.DataFrame, days: range, policy, log: U.StoreLog, before=None):
    """Runs the store over `days`. Every seven days `policy(store, day,
    logged)` returns a function k -> ranked items, where `logged` is
    everything the store has logged so far (`before` plus this run)."""
    by_day = {d: g.k.values for d, g in s.groupby("day")}
    recs = None
    for d in days:
        if recs is None or d % 7 == 0:
            logged = frame(log) if before is None else pd.concat([before, frame(log)], ignore_index=True)
            recs = policy(store, d, logged)
        ks = by_day.get(d)
        if ks is not None and len(ks):
            store.visit_day(d, np.sort(ks), recs, log)


def sellers(logged: pd.DataFrame, day: int, cat, n: int = 50) -> np.ndarray:
    """The week's best sellers on sale, from the store's own log."""
    w = logged[(logged.day < day) & (logged.day >= day - 7) & (logged.bought == 1)]
    counts = np.bincount(w.item.values, minlength=len(cat)).astype(float)
    counts += 1e-6 * cat.release                     # ties: newer first
    live = np.flatnonzero(cat.release <= day)
    return live[np.argsort(-counts[live])[:n]]


VIEW_W, BUY_W = 1.0, 3.0   # weights of a look and a purchase in the interaction matrix
NEIGHBORS = 50
TOWER_END = 42             # the two-tower model trains on days 0 to 41
DIM = 32
SEQ = 30


def interactions(L: pd.DataFrame, upto: int) -> pd.DataFrame:
    """Looks and purchases before `upto`, one row per player and item."""
    x = L[(L.day < upto) & (L.viewed == 1)]
    w = np.where(x.bought == 1, BUY_W, VIEW_W)
    return (pd.DataFrame({"k": x.k.values, "item": x.item.values, "w": w})
            .groupby(["k", "item"], as_index=False).w.max())


class UserCF:
    """User-based collaborative filtering, the Landmark design: find the
    players whose looks and purchases are most like a player's, and
    recommend what they liked. No description of the items needed."""

    def __init__(self, inter: pd.DataFrame, n_items: int, n_players: int):
        from scipy import sparse
        X = sparse.csr_matrix((inter.w.values, (inter.k.values, inter.item.values)), shape=(n_players, n_items))
        norm = np.sqrt(np.asarray(X.multiply(X).sum(1)).ravel())
        self.X = X
        self.Xn = sparse.diags(1 / np.maximum(norm, 1e-9)) @ X
        counts = np.diff(X.indptr)
        self.pool = np.flatnonzero(counts >= 3)          # neighbors come from players with 3+ interactions
        self.users = np.flatnonzero(counts > 0)

    def recommend(self, n: int = 50, batch: int = 1000) -> dict:
        out = {}
        P = self.Xn[self.pool]
        for lo in range(0, len(self.users), batch):
            us = self.users[lo:lo + batch]
            S = (self.Xn[us] @ P.T).toarray()
            for r, u in enumerate(us):
                row = S[r]
                row[self.pool == u] = 0
                nb = np.argpartition(-row, min(NEIGHBORS, len(row) - 1))[:NEIGHBORS]
                score = np.asarray(self.X[self.pool[nb]].T @ row[nb]).ravel()
                score[self.X[u].indices] *= 0.5               # already looked at: keep, but lower
                top = np.argpartition(-score, n)[:n]
                top = top[np.argsort(-score[top])]
                out[int(u)] = top[score[top] > 0]
        return out


CANDIDATES = 100            # the two-tower model's candidates for the ranking stage
LIST = 50                  # length of each player's ranked list


def looks_table(L: pd.DataFrame, cat) -> pd.DataFrame:
    x = L[L.viewed == 1][["k", "day", "item", "bought"]].copy()
    x["tag"], x["creator"] = cat.tag[x.item.values], cat.creator[x.item.values]
    return x


def asof(left: pd.DataFrame, right: pd.DataFrame, by: list, cols: list) -> pd.DataFrame:
    """Counts in `right` (cumulative by day) as of the day before each row of `left`."""
    left = left.assign(_d=left.day - 1).sort_values("_d")
    right = right.sort_values("day")
    m = pd.merge_asof(left, right.rename(columns={"day": "_d"}), on="_d", by=by, direction="backward")
    return m.drop(columns="_d").fillna({c: 0 for c in cols})


def rank_features(pairs: pd.DataFrame, looks: pd.DataFrame, cat) -> pd.DataFrame:
    """Features for (k, item, day) rows: what the ranking model sees."""
    f = pairs.copy()
    f["tag"], f["creator"] = cat.tag[f.item.values], cat.creator[f.item.values]
    f["price"] = cat.price[f.item.values]
    f["age"] = f.day - cat.release[f.item.values]
    # The decoration's looks and purchases over the previous week.
    daily = looks.groupby(["item", "day"]).agg(l=("k", "size"), b=("bought", "sum")).reset_index()
    full = []
    for d in np.unique(f.day.values):
        w = daily[(daily.day < d) & (daily.day >= d - 7)].groupby("item")[["l", "b"]].sum()
        g = f[f.day == d]
        full.append(pd.DataFrame({"item_looks": w.l.reindex(g.item.values).fillna(0).values,
                                  "item_buys": w.b.reindex(g.item.values).fillna(0).values}, index=g.index))
    f = f.join(pd.concat(full))
    # The player's history: looks, purchases, and looks with this tag and creator.
    pl = looks.groupby(["k", "day"]).agg(pl=("item", "size"), pb=("bought", "sum")).groupby(level=0).cumsum()
    f = asof(f, pl.reset_index(), ["k"], ["pl", "pb"])
    pt = looks.groupby(["k", "tag", "day"]).size().groupby(level=[0, 1]).cumsum().rename("tag_looks")
    f = asof(f, pt.reset_index(), ["k", "tag"], ["tag_looks"])
    pc = looks.groupby(["k", "creator", "day"]).size().groupby(level=[0, 1]).cumsum().rename("creator_looks")
    f = asof(f, pc.reset_index(), ["k", "creator"], ["creator_looks"])
    f["tag_share"] = f.tag_looks / np.maximum(1, f.pl)
    return f


RANK_COLS = ["cos", "price", "age", "item_looks", "item_buys", "pl", "pb", "tag_share", "creator_looks"]


def tower_lists(model, hist, ks, day, cat, owned, n=LIST, live_only=True):
    """Each player's top `n` decorations on sale by cosine, and their scores."""
    import two_tower as TT
    iv = TT.item_table(model, len(cat))
    live = np.flatnonzero(cat.release <= day) if live_only else np.arange(len(cat))
    pv = TT.player_table(model, hist, ks, day)
    out, cos = {}, {}
    S = pv @ iv[live].T
    for r, k in enumerate(ks):
        row = S[r]
        top = np.argpartition(-row, n)[:n * 2]
        top = top[np.argsort(-row[top])]
        items = live[top]
        keep = [j for j, i in enumerate(items) if i not in owned.get(int(k), ())][:n]
        out[int(k)] = items[keep]
        cos[int(k)] = row[top][keep]
    return out, cos


def recall(lists: dict, fallback: np.ndarray, buys: pd.DataFrame, ns=(4, 20, 100)) -> dict:
    """Share of held-out purchases found in each player's top n."""
    hits = {n: 0 for n in ns}
    for k, item in zip(buys.k.values, buys.item.values):
        lst = lists.get(int(k), fallback)
        for n in ns:
            hits[n] += int(item in lst[:n])
    return {f"at_{n}": hits[n] / max(1, len(buys)) for n in ns}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installs", type=int, default=200_000)
    ap.add_argument("--out", default="recs.json")
    ap.add_argument("--epochs", type=int, default=10)
    a = ap.parse_args()
    t0 = time.time()
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    try:
        import two_tower as TT
    except ModuleNotFoundError as e:
        if e.name != "torch":
            raise
        sys.exit("Chapter 26's two-tower model needs PyTorch, which the tools image has. Without Docker, "
                 "install the small CPU-only build:\n"
                 "  pip install torch --index-url https://download.pytorch.org/whl/cpu")

    def say(msg):
        print(f"[{time.time() - t0:5.0f} s] {msg}", flush=True)

    players, s = sessions(a.installs)
    n = len(players)
    say(f"{len(s):,} session days for {n:,} players")
    cat = U.make_catalog(SEED, DAYS)
    tastes = U.make_tastes(SEED, n)
    spend = np.array([p.spend for p in players])
    store = U.Store(cat, tastes, spend, SEED)
    res = {"installs": n, "seed": SEED, "items": len(cat), "creators": U.CREATORS,
           "settings": {"start_items": U.START_ITEMS, "new_per_day": U.NEW_PER_DAY, "visit": U.VISIT,
                        "browse": U.BROWSE, "page": U.PAGE, "slots": U.SLOTS, "tag_right": U.TAG_RIGHT,
                        "train_days": TRAIN_END, "test_days": DAYS - TRAIN_END, "candidates": CANDIDATES}}

    # 1. Eight weeks under a top-sellers list.
    log = U.StoreLog()
    run_store(store, s, range(0, TRAIN_END), lambda st, d, lg: (lambda k, lst=sellers(lg, d, cat): lst), log)
    L = frame(log)
    B = L[L.bought == 1]
    res["train"] = {"impressions": int(len(L)), "looks": int(L.viewed.sum()), "purchases": int(len(B)),
                    "visitors": int(L.k.nunique()), "buyers": int(B.k.nunique()),
                    "revenue": float(cat.price[B.item.values].sum()),
                    "items_live": int((cat.release < TRAIN_END).sum()), "items_sold": int(B.item.nunique()),
                    "items_looked": int(L[L.viewed == 1].item.nunique()),
                    "slot_share": float((B["where"] == 0).mean()),
                    "top1pct_items_share": float(np.sort(np.bincount(B.item, minlength=len(cat)))[::-1]
                                                 [:max(1, len(cat) // 100)].sum() / max(1, len(B)))}
    say(f"train: {res['train']}")

    # 2. Retrieval, offline: the two-tower model learns from days 0 to 41;
    #    each recommender lists 100 decorations at days 42 and 49, and the
    #    purchases of the following week (of decorations already on sale)
    #    are the held-out answers.
    model, vocab, _ = TT.train(L, cat, players, TOWER_END, SEED, epochs=a.epochs, log=say)
    off = {"top": [], "cf": [], "tower": []}
    cold = {"top": [], "cf": [], "tower": []}
    pages = {"top": [], "cf": [], "tower": []}
    fit4 = {"top": [], "cf": [], "tower": [], "best": [], "random": []}
    n_heldout, n_new_skipped = 0, 0
    for snap in (TOWER_END, TOWER_END + 7):
        before = L[L.day < snap]
        owned = before[before.bought == 1].groupby("k").item.apply(set).to_dict()
        wk = B[(B.day >= snap) & (B.day < snap + 7)]
        n_new_skipped += int((cat.release[wk.item.values] > snap).sum())
        wk = wk[cat.release[wk.item.values] <= snap]
        n_heldout += len(wk)
        seen = set(before[before.viewed == 1].k.unique())
        is_cold = np.array([k not in seen for k in wk.k.values])
        top = sellers(before, snap, cat, 100)
        cf = UserCF(interactions(L, snap), len(cat), n).recommend(100)
        hist = TT.histories(before)
        ks = np.unique(wk.k.values)
        tw, _ = tower_lists(model, hist, ks, snap, cat, owned, n=100)
        on_page = wk["where"].values == 1
        live = np.flatnonzero(cat.release <= snap)
        for name, lists in (("top", {}), ("cf", cf), ("tower", tw)):
            off[name].append(recall(lists, top, wk))
            cold[name].append(recall(lists, top, wk[is_cold]))
            pages[name].append(recall(lists, top, wk[on_page]))
            # The simulator's truth: how well the top 4 fit each player's taste.
            f = [float((cat.style[lists.get(int(k), top)[:4]] @ tastes[k]).mean()) for k in ks]
            fit4[name].append(float(np.mean(f)))
        allfit = tastes[ks] @ cat.style[live].T
        fit4["best"].append(float(np.sort(allfit, 1)[:, -4:].mean()))
        fit4["random"].append(float(allfit.mean()))
        say(f"offline at day {snap}: " + ", ".join(f"{k} {v[-1]}" for k, v in off.items()))
    res["offline"] = {k: {m: float(np.mean([r[m] for r in v])) for m in v[0]} for k, v in off.items()}
    res["offline_cold"] = {k: {m: float(np.mean([r[m] for r in v])) for m in v[0]} for k, v in cold.items()}
    res["offline_pages"] = {k: {m: float(np.mean([r[m] for r in v])) for m in v[0]} for k, v in pages.items()}
    res["offline_fit4"] = {k: float(np.mean(v)) for k, v in fit4.items()}
    res["offline_n"] = n_heldout
    res["offline_new_skipped"] = n_new_skipped

    # 3. Ranking: a boosted-tree model on days 42 to 55's impressions,
    #    with the two-tower score among its features.
    looks = looks_table(L, cat)
    hist_all = TT.histories(L)
    imp = L[L.day >= TOWER_END][["k", "item", "day", "bought"]].reset_index(drop=True)
    iv = TT.item_table(model, len(cat))
    cos = np.zeros(len(imp))
    for d, g in imp.groupby("day"):
        uk = np.unique(g.k.values)
        pv = TT.player_table(model, hist_all, uk, d)
        pos = np.searchsorted(uk, g.k.values)
        cos[g.index] = np.einsum("ij,ij->i", pv[pos], iv[g.item.values])
    imp["cos"] = cos
    F = rank_features(imp, looks, cat)

    def ranker():
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                              min_samples_leaf=50, random_state=SEED)
    tr, te = F[F.day < TOWER_END + 7], F[F.day >= TOWER_END + 7]
    r0 = ranker().fit(tr[RANK_COLS], tr.bought)
    auc_rank = float(roc_auc_score(te.bought, r0.predict_proba(te[RANK_COLS])[:, 1]))
    auc_cos = float(roc_auc_score(te.bought, te.cos))
    rank_model = ranker().fit(F[RANK_COLS], F.bought)
    res["ranking"] = {"rows": int(len(F)), "positives": int(F.bought.sum()), "auc": auc_rank, "auc_cos_only": auc_cos}
    say(f"ranking: {res['ranking']}")

    # 4. Online: the last four weeks, once per recommender, on the same
    #    players and the same luck, against no "For you" slots at all.
    next_week = {d: set(s[(s.day >= d) & (s.day < d + 7)].k.unique()) for d in range(TRAIN_END, DAYS, 7)}

    def owned_of(st):
        return {k: o for k, o in enumerate(st.owned) if o}

    def pol_top(st, d, lg):
        lst = sellers(lg, d, cat)
        return lambda k: lst

    def pol_cf(st, d, lg):
        lists = UserCF(interactions(lg, d), len(cat), n).recommend(LIST)
        lst = sellers(lg, d, cat)
        return lambda k: lists.get(int(k), lst)

    def pol_tower(st, d, lg, rank=False):
        ks = np.array(sorted(next_week.get(d, ())), dtype=np.int64)
        hist = TT.histories(lg)
        lists, coss = tower_lists(model, hist, ks, d, cat, owned_of(st), n=CANDIDATES if rank else LIST)
        if rank and len(ks):
            pairs = pd.DataFrame({"k": np.repeat(list(lists), [len(v) for v in lists.values()]),
                                  "item": np.concatenate(list(lists.values())),
                                  "cos": np.concatenate(list(coss.values()))})
            pairs["day"] = d
            pairs["bought"] = 0
            f = rank_features(pairs, looks_table(lg, cat), cat)
            f["p"] = rank_model.predict_proba(f[RANK_COLS])[:, 1]
            f = f.sort_values(["k", "p"], ascending=[True, False])
            lists = {int(k): g.item.values[:LIST] for k, g in f.groupby("k")}
        return lambda k: lists.get(int(k), np.zeros(0, np.int64))

    policies = {"none": None, "top": pol_top, "cf": pol_cf, "tower": pol_tower,
                "tower_rank": lambda st, d, lg: pol_tower(st, d, lg, rank=True)}
    online, logs = {}, {}
    for name, pol in policies.items():
        st = store.copy()
        lg = U.StoreLog()
        if pol is None:
            run_store(st, s, range(TRAIN_END, DAYS), lambda st_, d, l_: None, lg, before=L)
        else:
            run_store(st, s, range(TRAIN_END, DAYS), pol, lg, before=L)
        logs[name] = frame(lg)
        say(f"online {name}: {int(logs[name].bought.sum()):,} purchases")
    base = logs["none"]
    visitors = np.unique(np.concatenate([g.k.values for g in logs.values()]))

    def per_player(df, what):
        b = df[df.bought == 1]
        v = cat.price[b.item.values] if what == "usd" else np.ones(len(b))
        return pd.Series(v, index=b.k.values).groupby(level=0).sum().reindex(visitors).fillna(0).values

    base_usd, base_n = per_player(base, "usd"), per_player(base, "n")
    base_pairs = set(zip(base[base.bought == 1].k.values, base[base.bought == 1].item.values))
    for name, df in logs.items():
        b = df[df.bought == 1]
        usd, cnt = per_player(df, "usd"), per_player(df, "n")
        slots = b[b["where"] == 0]
        anyway = sum((k, i) in base_pairs for k, i in zip(slots.k.values, slots.item.values))
        shown = df[df["where"] == 0]
        online[name] = {
            "purchases": int(len(b)), "revenue": float(usd.sum()),
            "inc_purchases": float(cnt.sum() - base_n.sum()), "inc_revenue": float(usd.sum() - base_usd.sum()),
            "inc_revenue_per_visitor": float((usd - base_usd).mean()),
            "inc_revenue_se": float((usd - base_usd).std() / np.sqrt(len(visitors))),
            "slot_purchases": int(len(slots)), "slot_bought_anyway": int(anyway),
            "new_item_purchases": int((cat.release[b.item.values] >= TRAIN_END).sum()),
            "slot_new_share": float((cat.release[shown.item.values] >= TRAIN_END).mean()) if len(shown) else 0.0,
            "slot_items_shown": int(shown.item.nunique()), "items_sold": int(b.item.nunique()),
            "slot_ctr": float(shown.viewed.mean()) if len(shown) else 0.0,
            "slot_conversion": float(shown.bought.mean()) if len(shown) else 0.0}
        say(f"{name}: {online[name]}")
    res["online"] = online
    res["test_visitors"] = int(len(visitors))
    res["seconds"] = time.time() - t0
    (OUT / a.out).write_text(json.dumps(res, indent=1))
    say(f"wrote {OUT / a.out}")


if __name__ == "__main__":
    main()
