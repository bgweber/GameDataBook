"""A store of player-made garden decorations (Chapter 26).

Off by default: nothing in the simulator calls this module. It runs after
`simulate_player`, on the sessions a run logged, and it assumes buying a
decoration doesn't change how a player plays (decorations are cosmetic and
sold for real money).

The truth it knows and the store never shows:

- Each decoration has a style, a mix over eight themes, and a quality.
  The store shows a theme tag (right 80% of the time), the creator, and
  the price.
- Each player has a taste, a mix over the same themes. The better a
  decoration fits a player's taste, the likelier the player is to look at
  it and buy it.

A store visit shows the "For you" slots a recommender fills, and usually a
theme page (two best sellers with one tag, then decorations with that tag
from the last two weeks, a different few for each visitor). A
player buys at most one decoration a visit. Every random draw is keyed by
(seed, player, day) or (seed, player, day, item), so two recommenders run
on the same players see the same luck wherever they show the same thing.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

THEMES = ["flowers", "gnomes", "water", "lights", "stone", "vegetables", "birds", "fairy"]
PRICES = np.array([0.99, 1.99, 2.99, 4.99])
PRICE_P = np.array([0.35, 0.35, 0.20, 0.10])

# Store settings: assumptions, stated in the chapter.
CREATORS = 400
START_ITEMS = 3000          # decorations on sale on day 0
NEW_PER_DAY = 40            # new decorations a day
TAG_RIGHT = 0.8             # chance the shown tag is the decoration's main theme
VISIT = 0.35                # chance a player with a session that day opens the store
BROWSE = 0.7                # chance a visit opens a theme page
PAGE = 6                    # decorations on a theme page
SLOTS = 4                   # "For you" slots
TASTE_ALPHA = 0.4           # Dirichlet concentration of tastes (low: one or two themes)
# Utility of a decoration to a player: fit to taste, quality, price, spend.
B_FIT, B_Q, B_PRICE, B_SPEND = 6.0, 0.3, 0.8, 0.8
VIEW0, BUY0 = -2.6, -6.0    # intercepts: look at it, then buy it after looking
PAGE_TOP = 2                # best sellers at the top of a theme page; the rest are new
NEW_DAYS = 14               # "new" means on sale for at most two weeks


def _mix(*xs) -> np.ndarray:
    """splitmix64 over uint64 arrays: a fixed random number per key."""
    h = np.uint64(0x9E3779B97F4A7C15)
    with np.errstate(over="ignore"):
        for x in xs:
            z = (h + np.asarray(x, dtype=np.uint64) * np.uint64(0xBF58476D1CE4E5B9)) & np.uint64(0xFFFFFFFFFFFFFFFF)
            z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            h = z ^ (z >> np.uint64(31))
    return h


def uniform(*keys) -> np.ndarray:
    """A uniform number in [0, 1) for each key: the same key always gives the same number."""
    return (_mix(*keys) >> np.uint64(11)).astype(np.float64) / float(1 << 53)


@dataclass
class Catalog:
    style: np.ndarray        # items x themes, the truth
    quality: np.ndarray      # the truth
    creator: np.ndarray
    price: np.ndarray
    tag: np.ndarray          # theme index the store shows
    release: np.ndarray      # day the decoration goes on sale

    def __len__(self) -> int:
        return len(self.price)


def make_catalog(seed: int, days: int) -> Catalog:
    rng = np.random.default_rng([seed, 26, 1])
    t = len(THEMES)
    cstyle = rng.dirichlet(np.full(t, 0.3), CREATORS)
    cskill = rng.normal(0, 0.6, CREATORS)
    cweight = rng.pareto(1.5, CREATORS) + 0.2          # a few creators make most decorations
    n = START_ITEMS + NEW_PER_DAY * days
    creator = rng.choice(CREATORS, n, p=cweight / cweight.sum())
    style = np.array([rng.dirichlet(cstyle[c] * 12 + 0.05) for c in creator])
    quality = cskill[creator] + rng.normal(0, 0.7, n)
    price = rng.choice(PRICES, n, p=PRICE_P)
    main = style.argmax(1)
    tag = np.where(rng.random(n) < TAG_RIGHT, main, rng.integers(0, t, n))
    release = np.r_[np.zeros(START_ITEMS, int), np.repeat(np.arange(days), NEW_PER_DAY)]
    return Catalog(style, quality, creator, price, tag, release)


def make_tastes(seed: int, n: int) -> np.ndarray:
    return np.random.default_rng([seed, 26, 2]).dirichlet(np.full(len(THEMES), TASTE_ALPHA), n)


@dataclass
class StoreLog:
    """Rows: (player, day, item, where, viewed, bought). `where` is 0 for a
    "For you" slot, 1 for a theme page."""
    rows: list = field(default_factory=list)

    def array(self) -> np.ndarray:
        if not self.rows:
            return np.zeros((0, 6), dtype=np.int64)
        return np.concatenate(self.rows)


class Store:
    """The store's state: who owns what, and recent sales for theme pages."""

    def __init__(self, cat: Catalog, tastes: np.ndarray, spend: np.ndarray, seed: int):
        self.cat, self.tastes, self.spend, self.seed = cat, tastes, spend, seed
        self.owned: list[set] = [set() for _ in range(len(tastes))]
        self.sales = np.zeros(len(cat))          # decayed recent sales
        self.fit = None

    def copy(self) -> "Store":
        s = Store(self.cat, self.tastes, self.spend, self.seed)
        s.owned = [set(o) for o in self.owned]
        s.sales = self.sales.copy()
        return s

    def utility(self, ks: np.ndarray, items: np.ndarray) -> np.ndarray:
        c = self.cat
        fit = np.einsum("ij,ij->i", self.tastes[ks], c.style[items])
        return (B_FIT * fit + B_Q * c.quality[items] - B_PRICE * np.log(c.price[items] / 0.99)
                + B_SPEND * self.spend[ks])

    def theme_pages(self, day: int) -> list[tuple[np.ndarray, np.ndarray]]:
        """Each tag's page: its best sellers, then decorations from the
        last two weeks (a different few for each visitor)."""
        c = self.cat
        live = c.release <= day
        pages = []
        for t in range(len(THEMES)):
            idx = np.flatnonzero(live & (c.tag == t))
            best = idx[np.argsort(-self.sales[idx])[:PAGE_TOP + 4]]
            new = idx[(day - c.release[idx]) < NEW_DAYS]
            pages.append((best, new))
        return pages

    def visit_day(self, day: int, ks: np.ndarray, recs, log: StoreLog | None) -> np.ndarray:
        """Runs the store visits of players `ks` (each with a session that
        day). `recs(k)` returns a ranked array of item ids for player k.
        Returns, for each visitor, the item bought or -1."""
        c, seed = self.cat, self.seed
        u_visit = uniform(seed, ks, day, 1)
        ks = ks[u_visit < VISIT]
        pages = self.theme_pages(day)
        bought_out = np.full(len(ks), -1)
        rows_k, rows_i, rows_w = [], [], []
        u_browse = uniform(seed, ks, day, 2)
        u_theme = uniform(seed, ks, day, 3)
        cum = np.cumsum(self.tastes[ks], 1)
        theme = (u_theme[:, None] > cum).sum(1).clip(0, len(THEMES) - 1)
        for j, k in enumerate(ks):
            own = self.owned[k]
            slots = []
            if recs is not None:
                for i in recs(k):
                    if i not in own and c.release[i] <= day:
                        slots.append(int(i))
                        if len(slots) == SLOTS:
                            break
            page = []
            if u_browse[j] < BROWSE:
                best, new = pages[theme[j]]
                for i in best:
                    if i not in own and i not in slots:
                        page.append(int(i))
                        if len(page) == PAGE_TOP:
                            break
                if len(new):
                    order = np.argsort(uniform(seed, k, day, new, 6))
                    for i in new[order]:
                        if i not in own and i not in slots and i not in page:
                            page.append(int(i))
                            if len(page) == PAGE:
                                break
            items = slots + page
            if not items:
                continue
            rows_k.append(np.full(len(items), k))
            rows_i.append(np.array(items))
            rows_w.append(np.r_[np.zeros(len(slots), int), np.ones(len(page), int)])
        if not rows_k:
            return bought_out
        K, I, W = np.concatenate(rows_k), np.concatenate(rows_i), np.concatenate(rows_w)
        u = self.utility(K, I)
        viewed = uniform(seed, K, day, I, 4) < 1 / (1 + np.exp(-(VIEW0 + u)))
        buy = viewed & (uniform(seed, K, day, I, 5) < 1 / (1 + np.exp(-(BUY0 + u))))
        # At most one purchase a visit: the one the player likes most.
        bought = np.zeros(len(K), bool)
        if buy.any():
            cand = np.flatnonzero(buy)
            order = cand[np.lexsort((-u[cand], K[cand]))]
            first = np.r_[True, K[order][1:] != K[order][:-1]]
            bought[order[first]] = True
        for k, i in zip(K[bought], I[bought]):
            self.owned[k].add(int(i))
        self.sales *= 0.8
        np.add.at(self.sales, I[bought], 1.0)
        if log is not None:
            log.rows.append(np.c_[K, np.full(len(K), day), I, W, viewed, bought].astype(np.int64))
        pos = {k: j for j, k in enumerate(ks)}
        for k, i in zip(K[bought], I[bought]):
            bought_out[pos[k]] = i
        return bought_out
