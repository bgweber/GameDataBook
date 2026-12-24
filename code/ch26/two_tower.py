"""A two-tower retrieval model for the decoration store (Chapter 26).

The item tower turns a decoration into a vector from its ID, tag, creator,
and price. During training the ID is dropped at random, so the tower also
learns to place a decoration from the rest alone: a decoration that went
on sale today gets a vector with no history at all.

The player tower turns a player's recent looks and purchases into a vector.
Each past decoration goes through the item tower, a flag says whether it
was bought, and attention pooling weighs the history before a small
network adds platform and country.

Training uses in-batch negatives: each (history, next decoration) pair is
scored against every other decoration in the batch, with a logQ
correction so popular decorations aren't favored for being common.
Scores are cosine similarities, so the store can keep item vectors in a
table and look players' vectors up, the way a game server would.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from torch import nn

DIM, SEQ, HID = 32, 30, 64
ID_DROP = 0.3


def small(emb: nn.Embedding, std: float = 0.1) -> nn.Embedding:
    """Embeddings start small. At the default scale (standard normal) every
    output of a ReLU network points the same way, and training collapses:
    every decoration gets nearly the same vector."""
    nn.init.normal_(emb.weight, std=std)
    return emb


class Head(nn.Module):
    """A linear map plus a small nonlinear correction."""

    def __init__(self, d_in, d_out):
        super().__init__()
        self.lin = nn.Linear(d_in, d_out)
        self.mlp = nn.Sequential(nn.Linear(d_in, HID), nn.ReLU(), nn.Linear(HID, d_out))

    def forward(self, x):
        return self.lin(x) + self.mlp(x)


class ItemTower(nn.Module):
    def __init__(self, n_ids, n_tags, n_creators, n_prices):
        super().__init__()
        # IDs start near zero, so a decoration is placed by its tag, creator,
        # and price until its own looks move it.
        self.id = small(nn.Embedding(n_ids + 1, HID, padding_idx=0), 0.01)
        with torch.no_grad():
            self.id.weight[0].zero_()
        self.tag = small(nn.Embedding(n_tags, HID))
        self.creator = small(nn.Embedding(n_creators, HID))
        self.price = small(nn.Embedding(n_prices, HID))
        self.head = Head(HID, DIM)

    def forward(self, ids, tags, creators, prices, drop: float = 0.0):
        if drop > 0:
            ids = torch.where(torch.rand(ids.shape) < drop, torch.zeros_like(ids), ids)
        return self.head(self.id(ids) + self.tag(tags) + self.creator(creators) + self.price(prices))


class PlayerTower(nn.Module):
    def __init__(self, n_platforms, n_countries):
        super().__init__()
        self.bought = small(nn.Embedding(2, DIM), 0.05)
        self.query = nn.Parameter(torch.randn(DIM) * 0.1)
        self.platform = small(nn.Embedding(n_platforms, HID))
        self.country = small(nn.Embedding(n_countries, HID))
        self.head = Head(DIM + HID, DIM)

    def forward(self, hist_vecs, hist_bought, mask, platform, country):
        h = hist_vecs + self.bought(hist_bought)                      # batch x SEQ x DIM
        att = (h @ self.query).masked_fill(~mask, -1e9)               # attention pooling
        w = torch.softmax(att, 1) * mask.any(1, keepdim=True)
        pooled = (w.unsqueeze(-1) * h).sum(1)
        ctx = self.platform(platform) + self.country(country)
        return self.head(torch.cat([pooled, ctx], 1))


class TwoTower(nn.Module):
    def __init__(self, cat, n_ids, n_platforms=3, n_countries=4):
        super().__init__()
        self.items = ItemTower(n_ids, int(cat.tag.max()) + 1, int(cat.creator.max()) + 1, 4)
        self.players = PlayerTower(n_platforms, n_countries)
        self.scale = nn.Parameter(torch.tensor(10.0))
        self.t_tag = torch.as_tensor(cat.tag, dtype=torch.long)
        self.t_creator = torch.as_tensor(cat.creator, dtype=torch.long)
        self.t_price = torch.as_tensor(np.searchsorted([0.99, 1.99, 2.99, 4.99], cat.price), dtype=torch.long)

    def item_vecs(self, items, ids, drop=0.0):
        v = self.items(ids, self.t_tag[items], self.t_creator[items], self.t_price[items], drop)
        return nn.functional.normalize(v, dim=-1)

    def player_vecs(self, hist_items, hist_ids, hist_bought, mask, platform, country, drop=0.0):
        b, s = hist_items.shape
        hv = self.item_vecs(hist_items.reshape(-1), hist_ids.reshape(-1), drop).reshape(b, s, DIM)
        hv = hv * mask.unsqueeze(-1)
        return nn.functional.normalize(self.players(hv, hist_bought, mask, platform, country), dim=-1)


def histories(L: pd.DataFrame) -> dict:
    """Each player's looks in time order: arrays of (day, item, bought)."""
    x = L[L.viewed == 1].sort_values(["k", "day", "bought", "item"])
    return {int(k): (g.day.values, g.item.values, g.bought.values) for k, g in x.groupby("k")}


def batch_history(hist: dict, ks, before_days, vocab):
    """Padded history tensors for players `ks`, using looks before each day."""
    n = len(ks)
    items = np.zeros((n, SEQ), np.int64)
    bought = np.zeros((n, SEQ), np.int64)
    mask = np.zeros((n, SEQ), bool)
    for r, (k, d) in enumerate(zip(ks, before_days)):
        h = hist.get(int(k))
        if h is None:
            continue
        j = np.searchsorted(h[0], d, side="left")
        lo = max(0, j - SEQ)
        m = j - lo
        if m:
            items[r, :m] = h[1][lo:j]
            bought[r, :m] = h[2][lo:j]
            mask[r, :m] = True
    ids = vocab[items]
    return (torch.as_tensor(items), torch.as_tensor(ids), torch.as_tensor(bought), torch.as_tensor(mask))


def train(L: pd.DataFrame, cat, players, upto: int, seed: int, epochs: int = 10, batch: int = 256,
          log=print, logq_weight: float = 0.5, lr: float = 5e-3, targets: str = "chosen") -> tuple:
    """Trains on looks before day `upto`. Returns (model, vocab, hist)."""
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    rng = np.random.default_rng([seed, 260])
    x = L[(L.viewed == 1) & (L.day < upto)]
    seen = np.unique(x.item.values)
    vocab = np.zeros(len(cat), np.int64)
    vocab[seen] = np.arange(1, len(seen) + 1)                      # items with no looks keep ID 0
    hist = histories(L[L.day < upto])
    model = TwoTower(cat, len(seen))
    plat = np.array([{"ios": 0, "android": 1}.get(p.platform, 2) for p in players])
    country = np.array([p.country_tier for p in players])
    if targets == "chosen":
        # Looks the player chose to make on a theme page, and every purchase.
        # Looks at the slots everyone saw mostly record what was shown.
        x = x[(x["where"] == 1) | (x.bought == 1)]
    tgt = x[["k", "day", "item", "bought"]].values
    weight = np.where(tgt[:, 3] == 1, 3.0, 1.0)
    freq = np.bincount(tgt[:, 2], weights=weight, minlength=len(cat))
    logq = logq_weight * torch.as_tensor(np.log(np.maximum(freq, 1) / freq.sum()), dtype=torch.float32)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for ep in range(epochs):
        order = rng.permutation(len(tgt))
        tot, nb = 0.0, 0
        for lo in range(0, len(order), batch):
            b = tgt[order[lo:lo + batch]]
            ks, days, items = b[:, 0], b[:, 1], b[:, 2]
            hi, hid, hb, hm = batch_history(hist, ks, days, vocab)
            pv = model.player_vecs(hi, hid, hb, hm, torch.as_tensor(plat[ks]), torch.as_tensor(country[ks]),
                                   drop=ID_DROP)
            it = torch.as_tensor(items)
            iv = model.item_vecs(it, torch.as_tensor(vocab[items]), drop=ID_DROP)
            logits = model.scale * pv @ iv.T - logq[it][None, :]
            same = it[None, :] == it[:, None]
            logits = logits.masked_fill(same & ~torch.eye(len(b), dtype=torch.bool), -1e9)
            w = torch.as_tensor(weight[order[lo:lo + batch]], dtype=torch.float32)
            loss = (nn.functional.cross_entropy(logits, torch.arange(len(b)), reduction="none") * w).sum() / w.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += float(loss.detach())
            nb += 1
        log(f"  two-tower epoch {ep + 1}: loss {tot / nb:.3f}")
    model.eval()
    model.plat, model.country, model.vocab = plat, country, vocab
    return model, vocab, hist


@torch.no_grad()
def item_table(model, n_items) -> np.ndarray:
    items = torch.arange(n_items)
    return model.item_vecs(items, torch.as_tensor(model.vocab[np.arange(n_items)])).numpy()


@torch.no_grad()
def player_table(model, hist, ks, day) -> np.ndarray:
    out = []
    ks = np.asarray(ks)
    for lo in range(0, len(ks), 4096):
        b = ks[lo:lo + 4096]
        hi, hid, hb, hm = batch_history(hist, b, np.full(len(b), day), model.vocab)
        out.append(model.player_vecs(hi, hid, hb, hm, torch.as_tensor(model.plat[b]),
                                     torch.as_tensor(model.country[b])).numpy())
    return np.concatenate(out) if out else np.zeros((0, DIM), np.float32)
