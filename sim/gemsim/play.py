"""How a simulated player plays: days, sessions, level attempts, lives, coins,
purchases, and the decision to quit.

Attempts run at two speeds. Most draw their result from win rates that the
engine's skill bot measured, by level and skill (`data/skill_rates.csv`, from
engine/core/examples/skill_rates.rs). A small sample (`sample`, 1% by
default) is played move by move by that same bot, through the real engine, at
the player's skill, so those attempts have real seeds, scores, goal counts and
replays, and they check that the table still matches the game. The economy follows the web game: 5 lives, one back every 30
minutes, a loss costs a life, first wins pay coins, coins refill lives, and
real money buys coin packs.

Quitting is a hazard checked after every session. It rises with frustration
(losses, running out of lives) beyond a player's patience and with boredom
(easy first-try wins) beyond their tolerance, so a difficulty sweet spot
emerges from play instead of being written into the model.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from .players import Player

MAX_LIVES = 5
LIFE_SECONDS = 30 * 60
STARTING_COINS = 200
REFILL_COINS = 500
FIRST_WIN_COINS = {"hard": 80, "super_hard": 120, "normal": 50}
COIN_PACKS = [("coins_1000", 1.99, 1000), ("coins_5500", 9.99, 5500), ("coins_12000", 19.99, 12000)]

# The quit hazard, per session: the player's own base rate plus frustration
# and boredom terms.
FRUSTRATION_QUIT = 0.15
BOREDOM_QUIT = 0.10

# Planning combos (Chapter 12): a player who has learned to combine power-ups
# plays like the bot planning combos on this share of moves; the win rates
# for it are in data/skill_rates_combo.csv, measured at this same setting.
COMBO_SETTING = 0.2

# The book has 50 levels; a live game keeps adding more. Past level 50, a
# player gets new levels that play like the hard half of the set (26 to 50),
# as if the studio shipped a new batch every week.
LATER_FROM = 26


@dataclass
class Levels:
    """Per-level facts and the bot-measured win rates by skill."""
    moves: dict
    tier: dict
    storm: dict
    skills: np.ndarray                     # the skill grid the bots played at
    win: dict                              # level -> win rate at each skill
    moves_won: dict                        # level -> mean moves used in a win
    left_lost: dict                        # level -> mean share of goals left in a loss
    count: int = 0
    boost_win: dict = field(default_factory=dict)        # level -> win rate by skill with start power-ups
    boost_moves_won: dict = field(default_factory=dict)
    combo_win: dict = field(default_factory=dict)        # level -> win rate by skill when planning combos
    combo_moves_won: dict = field(default_factory=dict)
    text: dict = field(default_factory=dict)   # level -> level JSON, for attempts played move by move
    start_goals: dict = field(default_factory=dict)

    def base(self, level: int) -> int:
        """The measured level a level plays like (itself, up to the last one)."""
        if level <= self.count:
            return level
        start = min(LATER_FROM, self.count // 2 + 1)
        span = self.count - start + 1
        return start + (level - self.count - 1) % span

    def p_win(self, level: int, skill: float, boost: bool = False, combo: bool = False) -> float:
        # A player with start power-ups uses the boosted table; one who plans
        # combos, the combo table. Neither table was measured with both.
        table = self.boost_win if boost else self.combo_win if combo else self.win
        return float(np.interp(min(max(skill, 0.0), 1.0), self.skills, table[self.base(level)]))

    def play(self, base: int, skill: float, rng: np.random.Generator, combo: float = 0.0) -> dict:
        """Plays one attempt move by move with the engine's skill bot."""
        import match3
        seed = int(rng.integers(0, 2**31))
        r = match3.bot_play(self.text[base], seed, skill, bot_seed=seed, combo=combo)
        if base not in self.start_goals:
            self.start_goals[base] = sum(goal_amount(g) for g in match3.Game(self.text[base], seed).view()["goals"])
        r["seed"] = seed
        r["left_share"] = sum(goal_amount(g) for g in r["goals"]) / max(1, self.start_goals[base])
        return r


def goal_amount(g: dict) -> int:
    """How much of one goal is still to do, from the engine's goal view."""
    for key in ("left", "jelly_left"):
        if key in g:
            return g[key]
    done = g.get("collected", g.get("caught", 0))
    return max(0, g.get("count", 0) - done)


@dataclass
class Log:
    """Everything that happened, as compact rows; lake.py turns it into events."""
    sessions: list = field(default_factory=list)     # (player, start, end)
    attempts: list = field(default_factory=list)     # (player, level, n, start, end, result, used, allowed, left, entry, lives_before, plays_like, seed, score)
    played: list = field(default_factory=list)       # (attempt row, skill, table win rate, won, moves, state hash)
    lives: list = field(default_factory=list)        # (player, ts, delta, after, reason, level)
    coins: list = field(default_factory=list)        # (player, ts, delta, balance, reason, level)
    purchases: list = field(default_factory=list)    # (player, ts, product, usd, coins, first)
    truth: list = field(default_factory=list)        # one dict per player
    crashes: list = field(default_factory=list)      # (player, ts, level): a level that crashed on start (Chapter 12)
    rewards: list = field(default_factory=list)      # (player, ts, streak, coins): daily rewards claimed (Chapter 16)
    updates: list = field(default_factory=list)      # (player, ts): installed the new client build (Chapter 17)
    replays: list = field(default_factory=list)      # (player, ts, level, won, coins): grinding a beaten level (Chapter 24)
    extra_moves: list = field(default_factory=list)  # (player, ts, level, coins, left, won): out-of-moves offers taken (Chapter 24)
    ads: list = field(default_factory=list)          # (player, ts, usd): rewarded ads watched for a life (Chapter 24)
    outages: list = field(default_factory=list)      # (player, ts): a session lost to an outage (Chapter 30)


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def simulate_player(k: int, p: Player, lv: Levels, days: int, shift: float,
                    rng: np.random.Generator, log: Log, sample: float = 0.0,
                    trace: list | None = None, offer: tuple | None = None,
                    reseed: tuple | None = None, combos: dict | None = None,
                    crash: dict | None = None, keep_playing: bool = False,
                    daily_reward: dict | None = None, level_change: dict | None = None,
                    client: dict | None = None, difficulty: dict | None = None,
                    economy: dict | None = None, outage: dict | None = None) -> None:
    """Plays one player from install to the end of the simulation or to quitting.

    With `trace`, also records the player's hidden state as it changes (after
    each attempt, each time they run out of lives, and each quit decision), for
    following one player closely; the result is the same with or without it.

    With `offer`, a dict, the player gets help on days `offer["days"]`
    (a pair counted from the install day, the second excluded), Chapter 14's
    retention offer: up to `refills` free refills of lives a day when they
    run out; levels made easier by `ease` (added to effective skill); and,
    with `start_powerups`, every level started with a Garden Hose and a
    Rainbow on the board, its result drawn from the win rates the bot
    measured that way (data/skill_rates_boost.csv; attempts played move by
    move don't get the power-ups).
    Without it, nothing changes: the offer check draws no random numbers. With `reseed`, a day counted from
    the install day and a seed, the player's random numbers start again from
    that seed on that day, so runs with and without an offer share the same
    history before it and the same luck after it.

    With `combos`, a dict, players learn to combine power-ups (Chapter 12).
    A share `never` never learn; for the rest, each attempt has a chance of
    being the one where it clicks, so that half of such players have learned
    after about `median` attempts, times a per-player factor (lognormal,
    sigma `spread`). Once learned, attempts use the combo win rates and
    played attempts plan combos. These draws come from their own random
    stream (`seed`, player), so the player's other draws are unchanged until
    learning changes a result; without `combos`, nothing changes.

    With `crash`, a dict (Chapter 12's bug in one build), starting a level in
    `crash["levels"]` crashes the game with chance `crash["p"]`, from its own
    random stream (`seed`, player): no attempt is played or logged (a level
    start with no level end, in `log.crashes`), the session ends, and the
    player's frustration rises by `crash["frustration"]` (default 1).

    With `daily_reward`, a dict (Chapter 16's new feature), the game ships a
    daily reward on simulation day `daily_reward["day"]`: from then on, the
    first session of each day the player plays claims coins by streak (days
    in a row, cycling through `daily_reward["coins"]`; a missed day starts
    the streak over). Claiming draws no random numbers, but the coins change
    what the player can afford later; without it, nothing changes.

    With `difficulty`, a dict (Chapter 20), levels play at other move
    limits: for each base level in `difficulty["extra"]`, the limit changes
    by that many moves, and the win rate and moves used on a win come from
    `difficulty["win"][base]` (an array over the table's skill grid) and
    `difficulty["moves_won"][base]`, measured by the bot at that limit.
    With `difficulty["dda"]`, a dict of the same shape plus `after`, an
    attempt on a level the player has already lost `after` times in a row
    uses the dda limits instead (a simple dynamic difficulty rule). It
    changes no random draws, only their outcomes; attempts played move by
    move, boosted, or by players who plan combos don't get it.

    With `level_change`, a dict (Chapter 17's level 12 experiment), level
    `level_change["level"]` gets `extra` more moves, and its win rate from
    the table rises by `win` (an array over the table's skill grid, the
    change the bot measured with those moves, sim/data/level12_plus3.csv),
    as do the moves used on a win, by `moves_won`, for attempts started at
    or after `from` (simulation seconds; the experiment's launch). It changes no random
    draws, only their outcomes; attempts played move by move don't get it.

    With `client`, a dict (Chapter 17's staged rollout), a new client build
    reaches the store on simulation day `client["day"]`. A player the store
    made `eligible` installs it at the start of a session with chance
    `habit` each session, from their own random stream (`seed`, player), so
    the update time is the same whether or not the build changes anything
    (`log.updates`). With `effect`, once updated the player's mean level
    attempts per session (beyond the first) is multiplied by
    1 + `lift` + `novelty` * exp(-days since the update / `novelty_days`):
    a lasting lift and a novelty boost that fades. Without `client`,
    nothing changes.

    With `economy`, a dict (Chapter 24), the economy changes. Its draws
    come from their own random stream (`seed`, player), so the player's
    other draws are unchanged until a choice changes an outcome; without
    it, nothing changes.
    - `regen`: "session" (the default: lives come back at the start of a
      session), "always" (also before every attempt, as the game server
      does), or "none" (no timer: lives come back only by paying coins).
    - `refill_coins`: the price of a full refill (default REFILL_COINS).
    - `replay_coins`: coins for a win on a level already beaten. A player
      who has lost the current level `grind_after` times (default 2) and
      can't afford a refill replays the beaten level they're likeliest to
      win, instead of trying again (`log.replays`). A replay won counts as
      an easy win for boredom; one lost costs a life like any loss.
    - `extra_moves`, a dict (`moves`, `coins`, and `win`, base level to an
      array over the table's skill grid: the chance that the extra moves
      win an attempt lost at the limit): after running out of moves, the
      player is offered more moves for coins. They take it with a chance
      that rises as the goals left shrink, buying a coin pack first if
      short (willingness to pay, frustration, and how close they came,
      shifted by `pack_shift`),
      and win with the table's chance scaled by how close they came
      (`log.extra_moves`).
    - `ad`, a dict (`watch`, `usd`, `cap`): out of lives, the player
      watches a rewarded ad for one life with chance `watch`, up to `cap`
      a day, before thinking about a refill (`log.ads`).
    - `discount`, a dict (`days`, `usd`, `shift`), Chapter 25's personal
      offer: on those days from the install day, a coin pack bought when
      out of lives costs `usd` times its price (product `<pack>_sale`),
      and the chance of buying one rises by `shift` in log-odds.
    - `sale`, a dict (`start`, `every`, `length`, `usd`, `shift`, `wait`,
      and optionally `coins`), Chapter 29's flash sale on the live ops
      calendar: from calendar day `start`, every `every` days for `length`
      days, a coin pack bought when out of lives costs `usd` of its price
      and gives `coins` times its coins (default 1; Chapter 30 sets a wrong
      value for a misconfigured sale; `misconfig`, a dict from calendar
      day to its own `usd` and `coins`, sets them for that day's sale
      only), and the chance of buying rises by
      `shift` in log-odds (product `<pack>_flash`). A player who has
      bought on a sale has learned the calendar: on later days without a
      sale, their chance of buying falls by `wait` in log-odds, because
      they would rather wait. With `horizon` (days), they wait only when
      the next sale starts within that many days. Draws no extra random
      numbers.

    With `outage`, a dict (`windows`, a list of (start day, end day) in
    calendar days as floats, and optionally `platform` and `frustration`),
    Chapter 30's incident: a session that would start inside a window
    can't (the server is down, or the app won't load on that platform).
    It's lost, with no events, logged in `log.outages`, the player's
    frustration rises by `frustration` (default 0.5), and they try again
    two hours later. Draws no extra random numbers.

    With `keep_playing`, the player never quits (a playtest, where people
    play for the session they signed up for); the quit draw still happens,
    so the rest of the run's random numbers are unchanged."""
    end = days * 86400.0
    lives, life_clock, coins = MAX_LIVES, None, STARTING_COINS
    level, tries, total = 1, 0, 0
    frustration = boredom = 0.0
    sessions = 0
    spent = 0.0
    quit_ts, quit_reason = None, None
    first_day = int(p.install_ts // 86400)
    gifted, gifts = None, 0                # the day and count of offer refills used
    crash_rng = np.random.default_rng([crash["seed"], k, 13]) if crash is not None else None
    learned_at, learn_p, learn_rng = None, 0.0, None
    streak, last_claim = 0, None
    update_rng = (np.random.default_rng([client["seed"], k, 17])
                  if client is not None and client.get("eligible") else None)
    updated_at = None
    econ = economy or {}
    econ_rng = np.random.default_rng([economy.get("seed", 24), k, 24]) if economy is not None else None
    regen_mode = econ.get("regen", "session")
    refill_coins = econ.get("refill_coins", REFILL_COINS)
    replay_coins = econ.get("replay_coins", 0)
    extra = econ.get("extra_moves")
    ad = econ.get("ad")
    disc = econ.get("discount")
    sale = econ.get("sale")
    learned_sale = False                   # bought on a flash sale, so waits for the next one

    def flash(day):
        """Chapter 29's flash sale, on the calendar: from day `sale["start"]`,
        every `sale["every"]` days for `sale["length"]` days."""
        return (sale is not None and day >= sale.get("start", 0)
                and (day - sale.get("start", 0)) % sale["every"] < sale["length"])

    def waits(day):
        """A player who has learned the calendar holds off buying, if the
        next sale is close enough (`sale["horizon"]` days, or always)."""
        if not learned_sale or flash(day):
            return False
        h = sale.get("horizon")
        if h is None:
            return True
        st = sale.get("start", 0)
        until = st - day if day < st else sale["every"] - (day - st) % sale["every"]
        return until <= h

    def on_sale(day):
        """Chapter 25's personal discount: on days `disc["days"]` from the
        install day, coin packs bought when out of lives cost `disc["usd"]`
        of their price, and the chance of buying rises by `disc["shift"]`
        (log-odds). Draws no extra random numbers."""
        return disc is not None and disc["days"][0] <= day - first_day < disc["days"][1]
    ad_day, ads_today = None, 0
    if combos is not None:
        learn_rng = np.random.default_rng([combos["seed"], k, 12])
        if learn_rng.random() >= combos.get("never", 0.3):
            factor = math.exp(learn_rng.normal(0.0, combos.get("spread", 0.8)))
            learn_p = 1.0 - 0.5 ** (1.0 / (combos.get("median", 40) * factor))

    def regen(now: float) -> None:
        nonlocal lives, life_clock
        if regen_mode == "none":
            return
        if lives < MAX_LIVES and life_clock is not None:
            back = int((now - life_clock) // LIFE_SECONDS)
            if back > 0:
                gained = min(back, MAX_LIVES - lives)
                lives += gained
                life_clock = None if lives >= MAX_LIVES else life_clock + back * LIFE_SECONDS
                log.lives.append((k, now, gained, lives, "regenerated", None))

    for day in range(first_day, days):
        if quit_ts is not None:
            break
        if reseed is not None and day - first_day == reseed[0]:
            rng = np.random.default_rng(reseed[1])
        # The install day always has a session; later days only some of the time.
        if day > first_day and rng.random() > p.play_days:
            continue
        n_sessions = max(1 if day == first_day else 0, rng.poisson(p.sessions_per_day))
        t = max(p.install_ts, day * 86400 + (p.preferred_hour % 24) * 3600 + rng.normal(0, 1800))
        if day == first_day:
            t = p.install_ts  # the first session is the install: players play as soon as they install
        for _ in range(n_sessions):
            if t >= end or quit_ts is not None:
                break
            if (outage is not None and outage.get("platform") in (None, p.platform)
                    and any(a * 86400 <= t < b * 86400 for a, b in outage["windows"])):
                log.outages.append((k, t))
                frustration += outage.get("frustration", 0.5)
                t += 2 * 3600                       # tries again later
                continue
            start = t
            regen(t)
            if daily_reward is not None and t >= daily_reward["day"] * 86400 and last_claim != int(t // 86400):
                today = int(t // 86400)
                streak = streak + 1 if last_claim == today - 1 else 1
                last_claim = today
                amount = daily_reward["coins"][(streak - 1) % len(daily_reward["coins"])]
                coins += amount
                log.rewards.append((k, t, streak, amount))
                log.coins.append((k, t, amount, coins, "daily_reward", None))
            if update_rng is not None and updated_at is None and t >= client["day"] * 86400:
                if update_rng.random() < client["habit"]:
                    updated_at = t
                    log.updates.append((k, t))
            if updated_at is not None and client.get("effect"):
                since = (t - updated_at) / 86400
                m = 1 + client.get("lift", 0.0) + client.get("novelty", 0.0) * math.exp(-since / client.get("novelty_days", 3.0))
                budget = 1 + rng.poisson((p.session_attempts - 1) * m)
            else:
                budget = 1 + rng.poisson(p.session_attempts - 1)
            for _ in range(budget):
                if regen_mode == "always":
                    regen(t)
                if lives == 0 and ad is not None and (ad_day != day or ads_today < ad["cap"]) \
                        and econ_rng.random() < ad["watch"]:
                    ads_today = ads_today + 1 if ad_day == day else 1
                    ad_day = day
                    lives = 1
                    if life_clock is None and regen_mode != "none":
                        life_clock = t
                    log.ads.append((k, t, ad["usd"]))
                    log.lives.append((k, t, 1, lives, "rewarded_ad", None))
                    t += 30.0                       # the ad
                if lives == 0:
                    if (offer and offer["days"][0] <= day - first_day < offer["days"][1]
                            and (gifted != day or gifts < offer.get("refills", 0))
                            and offer.get("refills", 0) > 0):
                        gifts = gifts + 1 if gifted == day else 1
                        gifted = day
                        log.lives.append((k, t, MAX_LIVES, MAX_LIVES, "offer", None))
                        lives, life_clock = MAX_LIVES, None
                    elif coins >= refill_coins and rng.random() < 0.6:
                        coins -= refill_coins
                        log.coins.append((k, t, -refill_coins, coins, "lives_refill", None))
                        log.lives.append((k, t, MAX_LIVES, MAX_LIVES, "refill", None))
                        lives, life_clock = MAX_LIVES, None
                    elif rng.random() < sigmoid(p.spend - 2.9 + 0.3 * frustration
                                                + (disc["shift"] if on_sale(day) else 0.0)
                                                + (0.0 if sale is None else sale["shift"] if flash(day)
                                                   else -sale.get("wait", 0.0) if waits(day) else 0.0)):
                        pack = COIN_PACKS[0] if p.spend < 1.0 else COIN_PACKS[1] if p.spend < 2.5 else COIN_PACKS[2]
                        if on_sale(day):
                            pack = (pack[0] + "_sale", round(pack[1] * disc["usd"], 2), pack[2])
                        if flash(day):
                            cfg = sale.get("misconfig", {}).get(day, sale)
                            pack = (pack[0] + "_flash", round(pack[1] * cfg.get("usd", sale["usd"]), 2),
                                    int(round(pack[2] * cfg.get("coins", sale.get("coins", 1)))))
                            learned_sale = True
                        log.purchases.append((k, t, pack[0], pack[1], pack[2], spent == 0.0))
                        if trace is not None:
                            trace.append({"kind": "purchase", "t": t, "usd": pack[1]})
                        spent += pack[1]
                        coins += pack[2]
                        log.coins.append((k, t, pack[2], coins, "purchase", None))
                        coins -= refill_coins
                        log.coins.append((k, t, -refill_coins, coins, "lives_refill", None))
                        log.lives.append((k, t, MAX_LIVES, MAX_LIVES, "refill", None))
                        lives, life_clock = MAX_LIVES, None
                    else:
                        frustration += 1.5          # out of lives, and not paying to go on
                        if trace is not None:
                            trace.append({"kind": "stopped", "t": t, "frustration": frustration, "boredom": boredom})
                        break
                if crash_rng is not None and level in crash["levels"] and crash_rng.random() < crash["p"]:
                    log.crashes.append((k, t, level))
                    frustration += crash.get("frustration", 1.0)
                    t += 20.0                       # the load, then the crash
                    break
                if replay_coins and level > 1 and tries >= econ.get("grind_after", 2) and coins < refill_coins:
                    # Grind: replay the beaten level likeliest to be won, for coins.
                    gskill = min(1.0, p.skill + p.learning * math.log1p(total)) - shift
                    top = min(level - 1, lv.count)
                    g = max(range(1, top + 1), key=lambda l: lv.p_win(l, gskill))
                    gwon = econ_rng.random() < lv.p_win(g, gskill)
                    gused = lv.moves_won[lv.base(g)] if gwon else lv.moves[lv.base(g)]
                    t += gused * econ_rng.uniform(3.0, 6.0) + 15.0
                    if gwon:
                        coins += replay_coins
                        log.coins.append((k, t, replay_coins, coins, "replay_reward", g))
                        boredom += 1.0
                    else:
                        lives -= 1
                        if life_clock is None:
                            life_clock = t
                        log.lives.append((k, t, -1, lives, "level_lost", g))
                        frustration += 1.0
                        boredom *= 0.5
                    log.replays.append((k, t, g, gwon, replay_coins if gwon else 0))
                    continue
                tries += 1
                total += 1
                if learn_rng is not None and learned_at is None and learn_p > 0 and learn_rng.random() < learn_p:
                    learned_at = total
                    if trace is not None:
                        trace.append({"kind": "learned_combos", "t": t, "attempt": total, "level": level})
                combo = learned_at is not None
                skill = min(1.0, p.skill + p.learning * math.log1p(total)) - shift
                boosted = False
                if offer and offer["days"][0] <= day - first_day < offer["days"][1]:
                    skill += offer.get("ease", 0.0)
                    boosted = bool(offer.get("start_powerups"))
                base = lv.base(level)
                allowed = lv.moves[base]
                tuned = None
                if difficulty is not None:
                    dda = difficulty.get("dda")
                    tuned = dda if dda is not None and tries - 1 >= dda["after"] and base in dda["extra"] else difficulty
                    if base not in tuned["extra"]:
                        tuned = None
                    else:
                        allowed = max(5, allowed + tuned["extra"][base])
                changed = (level_change is not None and level == level_change["level"]
                           and t >= level_change.get("from", 0.0))
                if changed:
                    allowed += level_change["extra"]
                seed = score = None
                if sample and rng.random() < sample:
                    # The slow speed: the bot plays this attempt on the real engine.
                    bot_skill = min(max(skill, 0.0), 1.0)
                    r = lv.play(base, bot_skill, rng, COMBO_SETTING if combo else 0.0)
                    won, used, seed, score = r["status"] == "won", r["moves_used"], r["seed"], r["score"]
                    log.played.append((len(log.attempts), bot_skill, lv.p_win(level, skill, combo=combo), won,
                                       r["moves"], r["state_hash"]))
                    if won:
                        result, left = "win", 0.0
                    else:
                        result, left = ("storm" if used < allowed else "out_of_moves"), r["left_share"]
                else:
                    # The fast speed: the result comes from the table.
                    pw = lv.p_win(level, skill, boosted, combo)
                    tuned_here = tuned is not None and not boosted and not combo
                    if tuned_here:
                        pw = float(np.interp(min(max(skill, 0.0), 1.0), lv.skills, tuned["win"][base]))
                    if changed:
                        pw = min(1.0, max(0.0, pw + float(np.interp(min(max(skill, 0.0), 1.0), lv.skills,
                                                                     level_change["win"]))))
                    won = rng.random() < pw
                    if won:
                        mw = (lv.boost_moves_won[base] if boosted else lv.combo_moves_won[base] if combo
                              else lv.moves_won[base])
                        if tuned_here:
                            mw = tuned["moves_won"][base]
                        if changed:
                            mw += level_change["moves_won"]
                        used = int(np.clip(round(rng.normal(mw, 3.0)), 3, allowed))
                        result, left = "win", 0.0
                    elif lv.storm[base] and rng.random() < 0.3:
                        used = int(rng.integers(int(allowed * 0.5), allowed))
                        result, left = "storm", float(np.clip(rng.normal(lv.left_lost[base], 0.08), 0.02, 1))
                    else:
                        used = allowed
                        result, left = "out_of_moves", float(np.clip(rng.normal(lv.left_lost[base], 0.08), 0.02, 1))
                        if extra is not None:
                            # The out-of-moves offer: more moves for coins.
                            close = 1.0 - left
                            take = False
                            if coins >= extra["coins"]:
                                take = econ_rng.random() < sigmoid(-2.0 + 4.0 * close)
                            elif econ_rng.random() < sigmoid(p.spend - 2.9 + extra.get("pack_shift", 0.0)
                                                             + 0.3 * frustration + 1.5 * (close - 0.5)):
                                pack = COIN_PACKS[0] if p.spend < 1.0 else COIN_PACKS[1] if p.spend < 2.5 else COIN_PACKS[2]
                                log.purchases.append((k, t, pack[0], pack[1], pack[2], spent == 0.0))
                                spent += pack[1]
                                coins += pack[2]
                                log.coins.append((k, t, pack[2], coins, "purchase", None))
                                take = True
                            if take:
                                coins -= extra["coins"]
                                log.coins.append((k, t, -extra["coins"], coins, "extra_moves", level))
                                q = float(np.interp(min(max(skill, 0.0), 1.0), lv.skills, extra["win"][base]))
                                q = min(1.0, max(0.0, q * close / max(0.05, 1.0 - lv.left_lost[base])))
                                won = econ_rng.random() < q
                                log.extra_moves.append((k, t, level, extra["coins"], left, won))
                                if won:
                                    used = allowed + int(econ_rng.integers(1, extra["moves"] + 1))
                                    result, left = "win", 0.0
                duration = used * rng.uniform(3.0, 6.0) + 15.0
                entry = "next_level" if tries == 1 else "retry"
                log.attempts.append((k, level, tries, t, t + duration, result, used, allowed, left, entry, lives, base, seed, score))
                t += duration
                if won:
                    reward = FIRST_WIN_COINS[lv.tier[base]]
                    coins += reward
                    log.coins.append((k, t, reward, coins, "level_reward", level))
                    boredom = boredom + 1.0 if tries == 1 else boredom * 0.7
                    frustration *= 0.6
                    level, tries = level + 1, 0
                else:
                    lives -= 1
                    if life_clock is None:
                        life_clock = t
                    log.lives.append((k, t, -1, lives, "level_lost", level))
                    frustration += 1.0
                    boredom *= 0.5
                if trace is not None:
                    trace.append({"kind": "attempt", "t": t, "level": level - won, "result": result,
                                  "frustration": frustration, "boredom": boredom, "lives": lives})
            log.sessions.append((k, start, t))
            # The decision to quit, after each session.
            sessions += 1
            base_q = p.first_quit if sessions == 1 else p.base_quit
            f = FRUSTRATION_QUIT * max(0.0, frustration - p.patience) / p.patience
            b = BOREDOM_QUIT * max(0.0, boredom - p.boredom_tolerance) / p.boredom_tolerance
            q = min(0.95, base_q + f + b)
            if rng.random() < q and not keep_playing:
                quit_ts = t
                quit_reason = ["drift", "frustration", "boredom"][int(rng.choice(3, p=np.array([base_q, f, b]) / (base_q + f + b)))]
            if trace is not None:
                trace.append({"kind": "session", "start": start, "t": t, "q": q, "q_base": base_q,
                              "q_frustration": f, "q_boredom": b, "quit": quit_ts is not None})
            t += rng.uniform(1.5, 6.0) * 3600       # the next session, later the same day

    log.truth.append({
        "install_id": p.install_id, "install_ts": p.install_ts, "source": p.source,
        "platform": p.platform, "country_tier": p.country_tier, "skill": p.skill,
        "learning": p.learning, "patience": p.patience, "boredom_tolerance": p.boredom_tolerance,
        "sessions_per_day": p.sessions_per_day, "play_days": p.play_days,
        "session_attempts": p.session_attempts, "spend": p.spend,
        "first_quit": p.first_quit, "base_quit": p.base_quit,
        "quit_ts": quit_ts, "quit_reason": quit_reason, "levels_cleared": level - 1,
        "attempts": total, "revenue_usd": round(spent, 2),
    })
    if combos is not None:
        log.truth[-1]["combo_learned_attempt"] = learned_at
        log.truth[-1]["combo_never"] = learn_p == 0.0
