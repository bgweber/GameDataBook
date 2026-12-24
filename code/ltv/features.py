"""Features and labels for chapter 27: one row per install, built from the
first seven days of Gem Garden's simulated players, with labels that
respect what has been observed by a given calendar day ("today")."""
from __future__ import annotations

import numpy as np
import pandas as pd

WEEK = 7
CATEGORICAL = ["platform", "country_tier", "campaign"]


def build_table(data: dict[str, pd.DataFrame], today: int) -> pd.DataFrame:
    inst = data["installs"].copy()
    ses = data["sessions"]
    pur = data["purchases"].merge(inst[["device_id", "install_day"]], on="device_id")
    # only what has happened by today
    pur = pur[pur.install_day + pur.day < today]

    # --- intensity of play in the first week ---------------------------
    g = ses.groupby("device_id")
    play = pd.DataFrame({
        "days_active_7": g.day.nunique(),
        "sessions_7": g.sessions.sum(),
        "blocks_7": g.blocks.sum(),          # distinct 4-hour blocks active
        "minutes_7": g.minutes.sum(),
        "attempts_7": g.attempts.sum(),       # level attempts
        "wins_7": g.wins.sum(),
        "max_level_7": g.max_level.max(),
        "out_of_lives_7": g.out_of_lives.sum(),   # times the player ran out of lives
        "active_late_week": g.day.max().ge(4).astype(int),
    })
    play["win_rate_7"] = play.wins_7 / play.attempts_7.where(play.attempts_7 > 0)
    d1 = ses[ses.day == 0].set_index("device_id")
    play["sessions_d1"] = d1.sessions

    # --- spending in the first week -------------------------------------
    p7 = pur[pur.day < WEEK]
    gp = p7.groupby("device_id")
    spend = pd.DataFrame({
        "spend_7": gp.net.sum(),
        "purchases_7": gp.net.size(),
        "max_purchase_7": gp.net.max(),
        "first_purchase_day": gp.day.min(),
        "spend_d1": p7[p7.day == 0].groupby("device_id").net.sum(),
        "spend_d4_d7": p7[p7.day >= 3].groupby("device_id").net.sum(),
    })

    t = inst.set_index("device_id").join(play).join(spend)
    fill0 = [c for c in list(play.columns) + list(spend.columns)
             if c not in ("first_purchase_day", "win_rate_7")]
    t[fill0] = t[fill0].fillna(0)
    t["ran_out_of_lives"] = (t.out_of_lives_7 > 0).astype(int)
    for c in CATEGORICAL:
        t[c] = t[c].astype("category")

    # --- labels: realized net revenue, only where the window has closed ---
    age_today = today - t.install_day
    for h in (7, 30):
        rev = pur[pur.day < h].groupby("device_id").net.sum()
        t[f"rev_d{h}"] = rev.reindex(t.index).fillna(0)
        # the window is still open: no label yet
        t.loc[age_today < h, f"rev_d{h}"] = np.nan
    t["week_observed"] = age_today >= WEEK
    return t.reset_index()


FEATURES = [
    "platform", "country_tier", "campaign",   # campaign: network x platform
    "days_active_7", "sessions_7", "blocks_7", "minutes_7", "active_late_week",
    "sessions_d1", "attempts_7", "wins_7", "win_rate_7", "max_level_7",
    "out_of_lives_7", "ran_out_of_lives", "coins_d7",
    "spend_7", "purchases_7", "max_purchase_7",
    "first_purchase_day", "spend_d1", "spend_d4_d7",
]


def cohort_curve(data: dict[str, pd.DataFrame], today: int) -> pd.DataFrame:
    """Cumulative net revenue per install by days since install, pooled over
    every cohort old enough to have reached that age by `today`."""
    inst = data["installs"][["device_id", "install_day"]]
    pur = data["purchases"].merge(inst, on="device_id")
    pur = pur[pur.install_day + pur.day < today]
    max_age = today - inst.install_day.min()
    ages = np.arange(1, max_age + 1)
    # devices that have reached each age
    n_at_age = np.array([(today - inst.install_day >= a).sum() for a in ages])
    # revenue earned before each age, by devices that have reached it
    rows = []
    for a, n in zip(ages, n_at_age):
        ok = (today - pur.install_day >= a) & (pur.day < a)
        rows.append((a, pur.loc[ok, "net"].sum() / n, n))
    return pd.DataFrame(rows, columns=["age", "rev_per_install", "installs"])
