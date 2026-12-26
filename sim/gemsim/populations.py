"""The populations the book's players are drawn from.

The simulator's players get their traits from players.TRAITS, its
defaults. Chapter 19 makes a second population, the "real" players, whose
settings differ from the defaults and stay hidden from the fit: REAL below.
Chapter 19 fits the simulator to their telemetry and grades the fit against
REAL; from Chapter 20 on, the chapters draw their players from REAL, as a
studio would from its live game.

Each setting has a default, the range Chapter 19's fit searches, and its
hidden real value. traits(theta) turns a vector of settings into the trait
dictionary that players.make_players takes.

To try a population of your own, change the real values here. Every
chapter from 19 on uses it, and the simulator's lock (python -m
sim.gemsim.lock) will say it differs from the book's version.
"""
from __future__ import annotations

import numpy as np

from .players import TRAITS

SKILL_K = TRAITS["skill_a"] + TRAITS["skill_b"]  # skill's Beta concentration, held fixed

# The settings Chapter 19 fits, with the default, the range its design
# covers, and the hidden "real" value.
PARAMS = [
    # name, default, low, high, real
    ("skill_mean", TRAITS["skill_a"] / SKILL_K, 0.14, 0.32, 0.19),
    ("patience_median", 4.0, 2.0, 7.0, 3.2),
    ("boredom_median", 6.0, 3.0, 11.0, 8.0),
    ("play_days_shift", 0.0, -0.20, 0.15, -0.06),
    ("spend_shift", 0.0, -0.5, 0.8, 0.30),
    ("first_quit_shift", 0.0, -0.15, 0.20, 0.05),
]
NAMES = [p[0] for p in PARAMS]
DEFAULT = np.array([p[1] for p in PARAMS])
LO, HI = np.array([p[2] for p in PARAMS]), np.array([p[3] for p in PARAMS])
REAL = np.array([p[4] for p in PARAMS])


def traits(theta) -> dict:
    """A vector of the settings above as the trait dictionary make_players takes."""
    t = dict(zip(NAMES, theta))
    m = t.pop("skill_mean")
    return dict(t, skill_a=m * SKILL_K, skill_b=(1 - m) * SKILL_K)
