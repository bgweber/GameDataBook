"""Who installs Gem Garden: the hidden traits behind every simulated player.

Every number here is an assumption, chosen to give plausible free-to-play
behavior, not measured from a real game. Chapter 19 fits them to data. The
game never sees these traits; they go to the ground-truth tables, which the
chapters grade their analysis against.
"""
from dataclasses import dataclass

import numpy as np

CAMPAIGNS = [
    # (source, platform, share of installs, intent shift): paid installs
    # come in a little less committed than organic ones.
    ("organic", None, 0.55, 0.0),
    ("net_a_ios_t1", "ios", 0.15, -0.15),
    ("net_a_android_t2", "android", 0.18, -0.30),
    ("net_b_android_t1", "android", 0.12, -0.20),
]


@dataclass
class Player:
    install_id: str
    install_ts: float          # seconds since the simulation start
    source: str
    platform: str
    country_tier: int          # 1 (high spend) to 3
    skill: float               # 0 to 1, on the same scale as the bots
    learning: float            # how fast skill grows with practice
    patience: float            # losses absorbed before frustration bites
    boredom_tolerance: float   # easy wins absorbed before boredom bites
    sessions_per_day: float    # mean sessions on a day the player plays
    play_days: float           # chance of playing on a given day
    session_attempts: float    # mean level attempts per session
    spend: float               # latent willingness to pay (log-odds shift)
    first_quit: float          # chance of leaving after the first session
    base_quit: float           # chance of quitting after any later session
    preferred_hour: float      # local hour the player tends to play


TRAITS = {
    # The settings behind the trait distributions below, the ones Chapter 19
    # fits: skill ~ Beta(skill_a, skill_b); patience and boredom tolerance
    # lognormal around these medians; shifts added to the chance of playing
    # on a day, to willingness to pay, and to the chance of leaving after
    # the first session.
    "skill_a": 1.8, "skill_b": 6.0, "patience_median": 4.0, "boredom_median": 6.0,
    "play_days_shift": 0.0, "spend_shift": 0.0, "first_quit_shift": 0.0,
}


def make_players(n: int, install_days: int, rng: np.random.Generator,
                 traits: dict | None = None, campaigns: list | None = None) -> list[Player]:
    """n players installing over the first `install_days` days, more on weekends.

    `traits` overrides any of the settings in TRAITS, and `campaigns` the
    list of campaigns; with neither, the draws are exactly the defaults'."""
    t = dict(TRAITS, **(traits or {}))
    CAMPAIGNS_ = campaigns if campaigns is not None else CAMPAIGNS
    days = np.arange(install_days)
    weight = np.where(days % 7 >= 5, 1.25, 1.0)          # day 0 is a Monday
    day = rng.choice(days, size=n, p=weight / weight.sum())
    seconds = day * 86400 + rng.uniform(0, 86400, n)
    order = np.argsort(seconds)

    shares = np.array([c[2] for c in CAMPAIGNS_])
    which = rng.choice(len(CAMPAIGNS_), size=n, p=shares / shares.sum())
    raw = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    raw[:, 6] = (raw[:, 6] & 0x0F) | 0x40          # a version 4 UUID
    raw[:, 8] = (raw[:, 8] & 0x3F) | 0x80
    ids = [r.tobytes().hex() for r in raw]

    players = []
    for k, i in enumerate(order):
        source, platform, _, intent = CAMPAIGNS_[which[i]]
        if platform is None:
            platform = "ios" if rng.random() < 0.45 else "android"
        tier = int(rng.choice([1, 2, 3], p=[0.35, 0.40, 0.25]))
        players.append(Player(
            install_id=f"{ids[i][:8]}-{ids[i][8:12]}-{ids[i][12:16]}-{ids[i][16:20]}-{ids[i][20:]}",
            install_ts=float(seconds[i]),
            source=source,
            platform=platform,
            country_tier=tier,
            skill=float(rng.beta(t["skill_a"], t["skill_b"])),
            learning=float(rng.uniform(0.01, 0.05)),
            patience=float(rng.lognormal(np.log(t["patience_median"]) + intent, 0.45)),
            boredom_tolerance=float(rng.lognormal(np.log(t["boredom_median"]), 0.4)),
            sessions_per_day=float(rng.gamma(2.0, 0.9) + 1.0),
            play_days=float(np.clip(rng.beta(3.0, 2.0) + intent * 0.3 + t["play_days_shift"], 0.05, 0.98)),
            session_attempts=float(rng.gamma(3.0, 1.4) + 1.0),
            spend=float(rng.normal(0.4 - 0.6 * (tier - 1) + intent + t["spend_shift"], 1.1)),
            first_quit=float(np.clip(rng.beta(2.0, 3.5) - intent * 0.3 + t["first_quit_shift"], 0.02, 0.95)),
            base_quit=float(np.exp(rng.normal(np.log(0.02) - intent, 1.0))),
            preferred_hour=float(rng.choice([8.0, 12.5, 19.0, 21.5], p=[0.2, 0.2, 0.35, 0.25]) + rng.normal(0, 1.0)),
        ))
    return players
