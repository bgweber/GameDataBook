"""Chapter 6: what split identities do to player metrics, and how much an
identity map built from the events gets back.

Reads a lake written with identity on (python -m sim.gemsim --identity
--out lake_identity). From the events alone, it builds an identity map with
two rules: an install that signed in belongs to its account
(account_linked), and a reinstall the MMP recognized belongs with the
install it replaced (the same mmp_device_id on attribution). It then counts
new players, D1/D7/D30 retention, daily active players, and revenue per
player at three levels (install, resolved player, and true person), and
measures how much of the truth each kind of data can see. The truth tables
are read only to grade.

    python code/ch06/identity_metrics.py lake_identity
Writes out/ch06/identity.json and out/ch06/identity_map_sample.csv.
"""
import argparse
import json
import pathlib

import duckdb
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def resolve(installs, links, attr, use_mmp: bool) -> dict:
    """install_id -> player key, by connected components over the rules."""
    uf = UnionFind()
    for i in installs:
        uf.find(("i", i))
    for i, acct in zip(links.install_id, links.account_id):
        uf.union(("a", acct), ("i", i))
    if use_mmp:
        for i, m in zip(attr.install_id, attr.mmp_device_id):
            uf.union(("m", m), ("i", i))
    comp = {i: uf.find(("i", i)) for i in installs}
    names = {c: n for n, c in enumerate(sorted(set(comp.values()), key=str))}
    return {i: f"p{names[c]}" for i, c in comp.items()}


def retention(act: pd.DataFrame, key: str, last_day: int, days=(1, 7, 30)) -> dict:
    """Classic day-N retention: of the units first seen on a day with at least
    30 days of data after it, the share active exactly N days later."""
    a = act[[key, "day"]].drop_duplicates()
    first = a.groupby(key).day.min().rename("d0")
    a = a.join(first, on=key)
    cohort = first[first <= last_day - max(days)]
    out = {"new_players": int(len(cohort))}
    a = a[a[key].isin(cohort.index)]
    for n in days:
        out[f"d{n}"] = float(a[a.day - a.d0 == n][key].nunique() / len(cohort))
    return out


def main(lake: pathlib.Path) -> dict:
    con = duckdb.connect()
    con.sql("SET TimeZone='UTC'")

    def bronze(name, cols):
        return con.sql(f"SELECT {cols} FROM read_parquet('{lake}/bronze/{name}/*/*.parquet')").df()

    tid = pd.read_parquet(lake / "truth" / "identity.parquet")
    sess = pd.read_parquet(lake / "truth" / "sessions.parquet")
    person_of = dict(zip(tid.install_id, tid.person_install_id))
    persons = tid.person_install_id.nunique()

    # ------------------------------------------------ what the simulator made
    by_person = tid.groupby("person_install_id")
    made = {
        "persons": int(persons),
        "installs": int(len(tid)),
        "installs_per_person": float(len(tid) / persons),
        "by_reason": {k: int(v) for k, v in tid.reason.value_counts().items()},
        "share_persons_multi_install": float((by_person.size() > 1).mean()),
        "share_persons_signed_in": float(by_person.account_id.apply(lambda s: s.notna().any()).mean()),
        "share_persons_analytics": float(by_person.analytics_consent.first().mean()),
        "share_ios_att": float(tid[(tid.reason == "first") & (tid.platform == "ios")].att_consent.mean()),
    }

    # ------------------------------------------------------- the identity map
    links = bronze("account_linked", "install_id, account_id, server_ts AS valid_from")
    attr = bronze("attribution", "install_id, payload.mmp_device_id AS mmp_device_id")
    seen = pd.concat([bronze(n, "DISTINCT install_id") for n in
                      ("install", "heartbeat", "lives_changed", "coins_changed", "purchase", "account_linked")])
    installs = sorted(set(seen.install_id))
    maps = {"account": resolve(installs, links, attr, use_mmp=False),
            "account_mmp": resolve(installs, links, attr, use_mmp=True)}
    graded = {}
    for name, m in maps.items():
        df = pd.DataFrame({"install_id": installs, "key": [m[i] for i in installs]})
        df["person"] = df.install_id.map(person_of)
        mixed = df.groupby("key").person.nunique()
        split = df.groupby("person").key.nunique()
        graded[name] = {
            "players": int(df.key.nunique()),
            "false_merges": int((mixed > 1).sum()),
            "persons_split": float((split > 1).mean()),
            "extra_players_vs_truth": float(df.key.nunique() / df.person.nunique() - 1),
        }
    graded["install"] = {"players": len(installs), "false_merges": 0,
                         "persons_split": float((pd.Series([person_of[i] for i in installs]).value_counts() > 1).mean()),
                         "extra_players_vs_truth": float(len(installs) / len({person_of[i] for i in installs}) - 1)}
    linked = set(links.install_id)
    mm = maps["account_mmp"]
    t2 = tid[tid.install_id.isin(installs)].copy()
    t2["rule"] = np.where(t2.install_id.isin(linked), "account",
                          np.where(t2.reason == "first", "first", "none"))
    # A reinstall joined by the MMP rule only: same key as its person's first install, not signed in.
    first_of = dict(zip(tid[tid.reason == "first"].person_install_id, tid[tid.reason == "first"].install_id))
    t2.loc[(t2.rule == "none") & (t2.apply(lambda r: mm[r.install_id] == mm.get(first_of[r.person_install_id]),
                                            axis=1)), "rule"] = "mmp_device"
    rules = {r: {k: float(v) for k, v in g.rule.value_counts(normalize=True).items()}
             for r, g in t2[t2.reason != "first"].groupby("reason")}

    # ---------------------------------------------- metrics at three levels
    hb = bronze("heartbeat", "install_id, CAST(client_ts AS DATE) AS d")
    start = hb.d.min()
    hb["day"] = (pd.to_datetime(hb.d) - pd.Timestamp(start)).dt.days
    hb["install"] = hb.install_id
    hb["resolved"] = hb.install_id.map(maps["account_mmp"])
    hb["account_only"] = hb.install_id.map(maps["account"])
    hb["person"] = hb.install_id.map(person_of)
    last_day = int(hb.day.max())
    levels = {}
    pay = bronze("purchase", "install_id, payload.price_usd_gross AS usd")
    revenue = float(pay.usd.sum())
    for key in ("install", "account_only", "resolved", "person"):
        r = retention(hb, key, last_day)
        dau = hb[hb.day.between(30, last_day)].groupby("day")[key].nunique().mean()
        units = {"install": len(installs), "account_only": graded["account"]["players"],
                 "resolved": graded["account_mmp"]["players"],
                 "person": len({person_of[i] for i in installs})}[key]
        levels[key] = {**r, "dau_days_30_on": float(dau), "players_total": int(units),
                       "revenue_per_player": revenue / units}

    # ------------------------------------------------ what each source sees
    sess["day"] = (sess.start_ts.dt.tz_convert("UTC").dt.normalize()
                   - pd.Timestamp(start).tz_localize("UTC")).dt.days
    pdays = sess[["person_install_id", "day"]].drop_duplicates()
    consent = by_person.analytics_consent.first()
    signed = by_person.account_id.apply(lambda s: s.notna().any())
    pay["person"] = pay.install_id.map(person_of)
    rev_by_person = pay.groupby("person").usd.sum()
    seen_days = hb[["person", "day"]].drop_duplicates()
    coverage = {
        "client_events": {
            "persons": float(consent.mean()),
            "player_days": float(len(seen_days) / len(pdays)),
            "revenue": float(rev_by_person[rev_by_person.index.map(consent)].sum() / revenue),
        },
        "server_events": {"persons": 1.0, "player_days": None, "revenue": 1.0},
        "signed_in": {
            "persons": float(signed.mean()),
            "player_days": float(pdays.person_install_id.map(signed).mean()),
            "revenue": float(rev_by_person[rev_by_person.index.map(signed)].sum() / revenue),
        },
        "payers_signed_in": float(signed[rev_by_person.index].mean()),
    }

    curves = {key: [retention(hb, key, last_day, days=(n,))[f"d{n}"] if n else 1.0 for n in range(0, 31)]
              for key in ("install", "resolved", "person")}

    # One person with a phone, a reinstall, and a browser, for the figure.
    kinds = tid.groupby("person_install_id").reason.agg(set)
    want = kinds[kinds.apply(lambda s: {"first", "reinstall", "second_device"} <= s)].index
    rule_of = t2.set_index("install_id").rule
    ex, fallback = None, None
    for p in sorted(want):
        rows = tid[tid.person_install_id == p].sort_values("first_ts")
        if not rows.analytics_consent.iloc[0] or (rows.reason == "reinstall").sum() != 1 or len(rows) != 3:
            continue
        fallback = fallback or p
        # Prefer a reinstall the MMP rule joins, so the figure shows both rules.
        if rule_of.get(rows[rows.reason == "reinstall"].install_id.iloc[0]) == "mmp_device":
            ex = p
            break
    ex = ex or fallback
    one = None
    if ex is not None:
        rows = tid[tid.person_install_id == ex].sort_values("first_ts")
        sd = sess[sess.person_install_id == ex]
        one = {"installs": [{
            "install_id": r.install_id, "platform": r.platform, "reason": r.reason,
            "linked_day": None if pd.isna(r.linked_ts) else float(
                (r.linked_ts.tz_convert("UTC") - pd.Timestamp(start).tz_localize("UTC")).total_seconds() / 86400),
            "key": mm[r.install_id],
            "rule": t2.set_index("install_id").rule.get(r.install_id),
            "session_days": sorted(float((x.tz_convert("UTC") - pd.Timestamp(start).tz_localize("UTC")).total_seconds()
                                         / 86400) for x in sd[sd.install_id == r.install_id].start_ts),
        } for r in rows.itertuples()], "account": rows.account_id.dropna().iloc[0] if rows.account_id.notna().any()
            else None}

    out = {"made": made, "map": graded, "how_installs_join": rules, "levels": levels,
           "coverage": coverage, "revenue_usd": revenue, "last_day": last_day, "curves": curves, "one_person": one}
    od = ROOT / "out" / "ch06"
    od.mkdir(parents=True, exist_ok=True)
    (od / "identity.json").write_text(json.dumps(out, indent=1) + "\n")
    sample = pd.DataFrame({"install_id": installs, "player_key": [mm[i] for i in installs]})
    sample = sample.merge(links[["install_id", "account_id", "valid_from"]], on="install_id", how="left")
    sample.head(2000).to_csv(od / "identity_map_sample.csv", index=False)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lake", type=pathlib.Path, nargs="?", default=ROOT / "lake_identity")
    print(json.dumps(main(ap.parse_args().lake), indent=1))
