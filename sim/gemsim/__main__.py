"""Simulate Gem Garden's players and write their events to the lake.

    python -m gemsim --installs 100000 --days 60 --out lake

Installs arrive over the first `--install-days` days; everyone is then
followed until day `--days`. `--shift` makes the game harder for everyone (it
lowers each player's effective skill), for experiments with difficulty.
`--sample` is the share of attempts the engine's bot plays move by move (the
rest come from the bot's win-rate table); those attempts get real seeds,
scores and replays (lake/replays/), and the run ends by checking them against
the table.
"""
import argparse
import hashlib
import json
import pathlib
import re
import time

import numpy as np
import pandas as pd

from .lake import Writer, write_chunk
from .play import Levels, Log, simulate_player
from .players import make_players

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def game_stamp() -> dict:
    """The rules version and a hash of the level files: what the bots measured."""
    rules = int(re.search(r"RULES_VERSION: u32 = (\d+)", (ROOT / "engine/core/src/game.rs").read_text()).group(1))
    h = hashlib.sha256()
    for f in sorted((ROOT / "engine/levels").glob("level_0*.json")):
        h.update(f.name.encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return {"rules_version": rules, "levels_sha256": h.hexdigest()[:16]}


def check_stamp(rates_csv: pathlib.Path) -> None:
    """Refuse to simulate a game the bots didn't measure (Chapter 3's drift)."""
    meta = rates_csv.with_suffix(".stamp.json")
    have = json.loads(meta.read_text()) if meta.exists() else None
    want = game_stamp()
    if have != want:
        raise SystemExit(f"{rates_csv.name} was measured for {have}, but the game is now {want}. "
                         "Re-measure with engine/core/examples/skill_rates.rs and run gemsim --stamp.")


def load_levels(rates_csv: pathlib.Path, levels_csv: pathlib.Path) -> Levels:
    check_stamp(rates_csv)
    r = pd.read_csv(rates_csv).sort_values(["level", "skill"])
    meta = pd.read_csv(levels_csv).set_index("level_id")
    skills = np.sort(r.skill.unique())
    win, moves_won, left_lost = {}, {}, {}
    for lvl, g in r.groupby("level"):
        g = g.set_index("skill").reindex(skills)
        win[lvl] = (g.wins / g.games).values
        moves_won[lvl] = float(np.nanmean(g.mean_moves_won.values))
        left_lost[lvl] = float(np.nanmean(g.mean_left_lost.values)) if g.mean_left_lost.notna().any() else 0.2
    text = {int(f.stem[6:]): f.read_text() for f in (ROOT / "engine" / "levels").glob("level_0*.json")}
    boost_win, boost_moves = {}, {}
    boost_csv = rates_csv.with_name("skill_rates_boost.csv")
    if boost_csv.exists():
        # Win rates with a Garden Hose and a Rainbow on the board at the
        # start, for Chapter 14's offer; measured the same way, on the same seeds.
        check_stamp(boost_csv)
        rb = pd.read_csv(boost_csv).sort_values(["level", "skill"])
        for lvl, g in rb.groupby("level"):
            g = g.set_index("skill").reindex(skills)
            boost_win[lvl] = (g.wins / g.games).values
            boost_moves[lvl] = float(np.nanmean(g.mean_moves_won.values))
    combo_win, combo_moves = {}, {}
    combo_csv = rates_csv.with_name("skill_rates_combo.csv")
    if combo_csv.exists():
        # Win rates for a bot that plans power-up combos (Chapter 12), at
        # play.COMBO_SETTING; measured the same way, on the same seeds.
        check_stamp(combo_csv)
        rc = pd.read_csv(combo_csv).sort_values(["level", "skill"])
        for lvl, g in rc.groupby("level"):
            g = g.set_index("skill").reindex(skills)
            combo_win[lvl] = (g.wins / g.games).values
            combo_moves[lvl] = float(np.nanmean(g.mean_moves_won.values))
    return Levels(moves=meta.moves.to_dict(), tier=meta.tier.to_dict(), storm=meta.storm.to_dict(),
                  skills=skills, win=win, moves_won=moves_won, left_lost=left_lost, count=len(win), text=text,
                  boost_win=boost_win, boost_moves_won=boost_moves,
                  combo_win=combo_win, combo_moves_won=combo_moves)


def calibration(replays: pd.DataFrame) -> dict:
    """Played attempts against the table: if the bot or the game changed since
    the table was measured, the played win rate drifts from the predicted one."""
    if replays.empty:
        return {}
    bins = pd.cut(replays.bot_skill, [-0.01, 0.2, 0.4, 0.6, 1.0])
    by = replays.groupby(bins, observed=True).agg(n=("won", "size"), played=("won", "mean"), table=("table_p_win", "mean"))
    n, played, table = len(replays), replays.won.mean(), replays.table_p_win.mean()
    # A gap of a point or so can be the table's own noise (100 games per level
    # and skill); code/ch04/grid_check.py works out how much.
    return {"played_attempts": n, "played_win_rate": round(float(played), 4), "table_win_rate": round(float(table), 4),
            "gap_points": round(100 * float(played - table), 2),
            "by_skill": {str(k): {c: round(float(v), 4) for c, v in row.items()} for k, row in by.iterrows()}}


# Chapter 16's daily reward: coins for days 1 to 7 of a streak, then it cycles.
DAILY_REWARD_COINS = [20, 30, 40, 50, 60, 80, 150]


def run(installs: int, days: int, install_days: int, seed: int, shift: float, out: pathlib.Path,
        write: bool = True, chunk: int = 10_000, sample: float = 0.0,
        identity: bool = False, identity_params: dict | None = None,
        daily_reward: dict | None = None) -> tuple:
    """Simulates every player; with `write`, writes the lake in chunks of
    players (to keep memory flat) and returns the event counts. Without it,
    returns the in-memory log of all players, for quick experiments."""
    rng = np.random.default_rng(seed)
    levels = load_levels(HERE.parent / "data" / "skill_rates.csv", HERE.parent / "data" / "levels.csv")
    players = make_players(installs, install_days, rng)
    if not write:
        log = Log()
        for k, p in enumerate(players):
            simulate_player(k, p, levels, days, shift, np.random.default_rng([seed, k]), log, sample,
                            daily_reward=daily_reward)
        return players, log, {}
    w = Writer(out, players, rng, seed=seed, identity=identity, identity_params=identity_params)
    counts = {}
    for start in range(0, installs, chunk):
        idx = np.arange(start, min(installs, start + chunk))
        log = Log()
        for k in idx:
            simulate_player(int(k), players[k], levels, days, shift, np.random.default_rng([seed, int(k)]), log, sample,
                            daily_reward=daily_reward)
        for name, n in write_chunk(w, idx, log, ROOT / "engine" / "levels").items():
            counts[name] = counts.get(name, 0) + n
    w.finish()
    return players, None, counts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--installs", type=int, default=100_000)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--install-days", type=int, default=30)
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--shift", type=float, default=0.0)
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "lake")
    ap.add_argument("--sample", type=float, default=0.01,
                    help="share of attempts the bot plays move by move on the real engine (default 0.01)")
    ap.add_argument("--identity", action="store_true",
                    help="give people reinstalls, browsers, sign-ins, and consent choices (Chapter 6)")
    ap.add_argument("--identity-scale", type=float, default=1.0,
                    help="multiply the reinstall, browser, and storage-reset rates (with --identity)")
    ap.add_argument("--daily-reward-day", type=int, default=None,
                    help="ship Chapter 16's daily reward on this simulation day (off by default)")
    ap.add_argument("--stamp", action="store_true",
                    help="record that data/skill_rates.csv matches the current rules and levels, then exit")
    a = ap.parse_args()
    if a.stamp:
        for name in ("skill_rates", "skill_rates_boost", "skill_rates_combo", "skill_rates_moves"):
            (HERE.parent / "data" / f"{name}.stamp.json").write_text(json.dumps(game_stamp()) + "\n")
        print(game_stamp())
        return
    t = time.time()
    params = None
    if a.identity and a.identity_scale != 1.0:
        from .identity import PARAMS
        params = {key: min(1.0, PARAMS[key] * a.identity_scale)
                  for key in ("reinstall_after_gap", "reinstall_any", "browser_share", "storage_reset")}
    _, log, counts = run(a.installs, a.days, a.install_days, a.seed, a.shift, a.out, sample=a.sample,
                         identity=a.identity, identity_params=params,
                         daily_reward=None if a.daily_reward_day is None else
                         {"day": a.daily_reward_day, "coins": DAILY_REWARD_COINS})
    report = {"seconds": round(time.time() - t, 1), "events": counts,
              "identity": {"on": a.identity, "scale": a.identity_scale if a.identity else None}}
    rp = a.out / "replays" / "replays.parquet"
    if rp.exists():
        report["calibration"] = calibration(pd.read_parquet(rp))
        (a.out / "replays" / "calibration.json").write_text(json.dumps(report["calibration"], indent=1) + "\n")
    (a.out / "run.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
