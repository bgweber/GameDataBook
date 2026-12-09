"""Stand-in data for chapter 27 (Predicting LTV).

The book's simulator (chapter 4) doesn't exist yet. This module generates a
table with the same shape the simulator's gold tables will have, so the LTV
chapter's code can be written and run now. Swap `generate()` for a read of
the simulator's tables later; nothing downstream should need to change.

Every device has latent traits (engagement, whether it's a spender, how
often and how much it spends). Because we know them, we also know each
device's true expected LTV, which no real game can tell you.

Outputs (pandas DataFrames):
  installs   one row per device: install day, platform, country, campaign,
             the latent traits, and true expected net LTV at D30 and D365
  sessions   first-7-day activity per device and day (for features)
  purchases  every purchase in the first 365 days (net of platform share)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NET_SHARE = 0.70          # studio keeps 70% after the app store's share
PRICES = np.array([0.99, 1.99, 4.99, 9.99, 19.99, 49.99, 99.99])
HORIZON = 365

# Campaigns: (network, platform, country tier, quality, cost per install)
CAMPAIGNS = [
    ("net_a", "ios", "t1", 1.30, 3.20), ("net_a", "android", "t1", 1.10, 1.50),
    ("net_b", "ios", "t1", 1.00, 2.10), ("net_b", "android", "t2", 0.80, 0.80),
    ("net_c", "ios", "t2", 0.90, 0.90), ("net_c", "android", "t1", 1.20, 2.20),
    ("net_d", "android", "t3", 0.60, 0.30), ("net_d", "ios", "t3", 0.70, 0.40),
    ("net_e", "android", "t2", 1.00, 0.80), ("net_e", "ios", "t1", 0.85, 2.90),
    ("social", "ios", "t1", 1.15, 2.90), ("social", "android", "t1", 1.05, 1.50),
]
TIER_SPEND = {"t1": 1.0, "t2": 0.55, "t3": 0.25}   # spend-amount multiplier


def _retention(a, b, t):
    """Probability a device is active on day t (0 = install day)."""
    return np.clip(a[:, None] * (t[None, :] + 1.0) ** (-b[:, None]), 0, 1)


def generate(n_devices: int = 200_000, n_install_days: int = 150,
             seed: int = 27) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    n = n_devices

    # --- who installs, from where ------------------------------------
    camp_idx = rng.integers(0, len(CAMPAIGNS), n)
    camp = [CAMPAIGNS[i] for i in camp_idx]
    network = np.array([c[0] for c in camp])
    platform = np.array([c[1] for c in camp])
    tier = np.array([c[2] for c in camp])
    quality = np.array([c[3] for c in camp])
    campaign = np.array([f"{c[0]}_{c[1]}_{c[2]}" for c in camp])
    install_day = rng.integers(0, n_install_days, n)
    is_ios = (platform == "ios").astype(float)

    # --- latent traits ------------------------------------------------
    engagement = rng.lognormal(0.0, 0.6, n) * quality ** 0.5
    # retention: active-day probability a * (t+1)^-b
    a = np.clip(0.55 + 0.25 * np.tanh(engagement - 1), 0.2, 0.95)
    b = np.clip(rng.normal(0.55, 0.12, n) / engagement ** 0.3, 0.15, 1.2)
    # spender: a minority of devices will ever pay
    logit = (-3.6 + 0.9 * np.log(engagement) + 0.5 * is_ios
             + 0.6 * np.log(quality) + rng.normal(0, 0.5, n))
    spender = rng.random(n) < 1 / (1 + np.exp(-logit))
    # how often a spender buys on an active day, and how much
    buy_rate = np.where(spender, rng.beta(1.5, 7.0, n), 0.0)
    tier_mult = np.vectorize(TIER_SPEND.get)(tier)
    spend_scale = np.where(spender, rng.lognormal(2.0, 0.9, n) * tier_mult, 0.0)

    # --- true expected LTV (noise-free, from the traits) ----------------
    t = np.arange(HORIZON)
    # mean purchase amount for a spender: E[price drawn around spend_scale]
    price_idx_mu = np.log(np.maximum(spend_scale, 1e-9))
    true_cum = np.zeros((n, 2))
    chunk = 20_000
    mean_amount = _mean_amount(price_idx_mu)
    for s in range(0, n, chunk):
        r = _retention(a[s:s + chunk], b[s:s + chunk], t)
        daily = r * (buy_rate[s:s + chunk] * mean_amount[s:s + chunk])[:, None]
        true_cum[s:s + chunk, 0] = daily[:, :30].sum(1)
        true_cum[s:s + chunk, 1] = daily.sum(1)
    true_cum *= NET_SHARE

    installs = pd.DataFrame({
        "device_id": np.arange(n), "install_day": install_day,
        "platform": platform, "country_tier": tier, "network": network,
        "campaign": campaign, "cpi": np.array([c[4] for c in camp]),
        "engagement": engagement, "ret_a": a, "ret_b": b,
        "spender": spender, "buy_rate": buy_rate, "spend_scale": spend_scale,
        "true_ltv_d30": true_cum[:, 0], "true_ltv_d365": true_cum[:, 1],
    })

    # --- first-week sessions for everyone (feature source) ---------------
    week = np.arange(7)
    active7 = rng.random((n, 7)) < _retention(a, b, week)
    sess_rate = 1.5 * engagement
    sessions = np.where(active7, 1 + rng.poisson(sess_rate[:, None], (n, 7)), 0)
    # distinct four-hour blocks used (6 per day), at most the session count
    blocks = np.minimum(sessions, rng.binomial(6, np.clip(
        0.25 * engagement[:, None], 0, 0.9), (n, 7)) + active7)
    moves = rng.poisson(np.maximum(sessions, 0) * 45 * engagement[:, None] ** 0.3)
    dev, day = np.nonzero(active7)
    sess_df = pd.DataFrame({
        "device_id": dev, "day": day, "sessions": sessions[dev, day],
        "blocks": blocks[dev, day], "moves": moves[dev, day]})

    # --- flags ----------------------------------------------------------
    any7 = active7.any(1)
    installs["tutorial_done"] = any7 & (rng.random(n) < np.clip(0.6 + 0.2 * engagement, 0, 0.98))
    installs["added_friend"] = any7 & (rng.random(n) < np.clip(0.05 * engagement, 0, 0.6))
    installs["joined_team"] = any7 & (rng.random(n) < np.clip(0.08 * engagement ** 1.5, 0, 0.7))
    store_p = np.clip(0.08 * engagement + 0.45 * spender, 0, 0.95)
    installs["opened_store"] = any7 & (rng.random(n) < store_p)

    # --- purchases for spenders over the full horizon -------------------
    purchases = _purchases(rng, np.nonzero(spender)[0], a, b, buy_rate,
                           spend_scale, active7)
    return {"installs": installs, "sessions": sess_df, "purchases": purchases}


def _price_probs(mu):
    """Probability of each price point for a device with log-scale mu."""
    z = (np.log(PRICES)[None, :] - mu[:, None]) / 0.6
    w = np.exp(-0.5 * z ** 2)
    return w / w.sum(1, keepdims=True)


def _mean_amount(mu):
    out = np.zeros_like(mu)
    pos = np.isfinite(mu) & (mu > -20)
    out[pos] = _price_probs(mu[pos]) @ PRICES
    return out


def _purchases(rng, ids, a, b, buy_rate, spend_scale, active7):
    t = np.arange(HORIZON)
    r = _retention(a[ids], b[ids], t)
    active = rng.random(r.shape) < r
    active[:, :7] = active7[ids]               # keep week one consistent
    buy = active & (rng.random(r.shape) < buy_rate[ids][:, None])
    row, day = np.nonzero(buy)
    probs = _price_probs(np.log(spend_scale[ids][row]))
    pick = (rng.random(len(row))[:, None] > probs.cumsum(1)).sum(1)
    gross = PRICES[np.minimum(pick, len(PRICES) - 1)]
    return pd.DataFrame({"device_id": ids[row], "day": day,
                         "gross": gross, "net": gross * NET_SHARE})


if __name__ == "__main__":
    d = generate()
    i, p = d["installs"], d["purchases"]
    print(i.shape, d["sessions"].shape, p.shape)
    print("spender share", i.spender.mean().round(4))
    print("true D30, D365 per install", i.true_ltv_d30.mean().round(3),
          i.true_ltv_d365.mean().round(3))
    real = p.groupby("device_id").net.sum().reindex(i.device_id, fill_value=0)
    print("realized D365 per install", real.mean().round(3))
