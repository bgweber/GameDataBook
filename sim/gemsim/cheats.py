"""Cheaters and exploits for Chapter 15, added to a finished run, with labels.

The simulator's players play fair. This module rewrites a few of them, after
the run, as the kinds of bad actors a live game sees, and returns who is who,
so that detectors can be graded against the truth. Nothing here runs unless a
chapter calls it, so the reference lake is unchanged.

- `bot`: an automated client. Its results are real, but it plays at machine
  speed, a fraction of a second per move.
- `double_grant`: an exploit of a server bug. A retried reward request is paid
  twice, so every first win pays its coins two times.
- `tampered`: a modified client that reports a win on the first attempt at
  every level it actually had to retry. The attempts it hid never reach the
  server, nor do the lives they cost.

Every choice comes from its own random stream (`seed`), and balances are
recomputed for the players it rewrites, so coins_changed still adds up for
them, the way a server's ledger would record it.
"""
import numpy as np

from .play import STARTING_COINS

KINDS = ("bot", "double_grant", "tampered")


def inject(log, players, seed: int, share: float = 0.002) -> dict:
    """Rewrites a share of players as each kind; returns {player index: kind}."""
    rng = np.random.default_rng([seed, 15])
    n = len(players)
    order = rng.permutation(n)
    per = max(1, int(round(share * n)))
    label = {int(k): kind for i, kind in enumerate(KINDS) for k in order[i * per:(i + 1) * per]}
    if not label:
        return label

    # Attempts: (player, level, n, start, end, result, used, allowed, left, entry, lives_before, plays_like, seed, score)
    attempts, hidden = [], set()
    by_level = {}
    for i, a in enumerate(log.attempts):
        if label.get(a[0]) == "tampered":
            by_level.setdefault((a[0], a[1]), []).append(i)
    faked = set()                                   # (player, level): retried, then won
    for (k, lvl), rows in by_level.items():
        if any(log.attempts[r][5] == "win" for r in rows) and len(rows) > 1:
            faked.add((k, lvl))
            hidden.update((k, lvl, log.attempts[r][2]) for r in rows[1:])
    win_at = {}
    for a in log.attempts:
        kind = label.get(a[0])
        if kind == "tampered":
            if (a[0], a[1], a[2]) in hidden:
                continue
            if a[2] == 1 and (a[0], a[1]) in faked:
                a = a[:5] + ("win", max(3, a[6] - int(rng.integers(1, 4))), a[7], 0.0) + a[9:]
                win_at[(a[0], a[1])] = a[4]
        elif kind == "bot":
            a = a[:4] + (a[3] + a[6] * float(rng.uniform(0.3, 0.6)) + 2.0,) + a[5:]
        attempts.append(a)
    log.attempts = attempts

    # Lives: the tampered client's hidden losses never reach the server.
    log.lives = [r for r in log.lives
                 if not (r[4] == "level_lost" and (r[0], r[5]) in faked)]
    # Coins: rewards move to the reported win; double grants pay twice.
    coins = []
    for r in log.coins:
        kind = label.get(r[0])
        if kind == "tampered" and r[4] == "level_reward" and (r[0], r[5]) in win_at:
            r = (r[0], win_at[(r[0], r[5])]) + r[2:]
        coins.append(r)
        if kind == "double_grant" and r[4] == "level_reward":
            coins.append((r[0], r[1] + 2.0, r[2], r[3], r[4], r[5]))
    coins.sort(key=lambda r: (r[0], r[1]))
    balance, out = {}, []
    for r in coins:
        if r[0] in label:
            b = balance.get(r[0], STARTING_COINS) + r[2]
            balance[r[0]] = b
            r = r[:3] + (b,) + r[4:]
        out.append(r)
    log.coins = out
    return label
