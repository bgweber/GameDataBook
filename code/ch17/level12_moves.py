"""Chapter 17: what three more moves do to level 12, measured by the bot.

    python code/ch17/level12_moves.py            # about 4 minutes on 2 cores

The level 12 experiment in server/config/v2.json gives a tenth of installs
three more moves on level 12 (23 instead of 20). The simulator draws results
from win rates the engine's bot measured, so the treatment needs its own
rates. This script has the bot play level 12 both ways, with the same game
seeds at each skill (so the difference isn't swamped by luck), and writes
the change in win rate and in moves used on a win to
sim/data/level12_plus3.csv, stamped with the rules version and level files
like the other tables. The simulator adds that change to its level 12 rates
for treated players.
"""
import json
import pathlib
import sys
from multiprocessing import Pool

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import game_stamp  # noqa: E402

GAMES = 1000
EXTRA = 3
SKILLS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]   # the grid of sim/data/skill_rates.csv
OUT = ROOT / "sim" / "data" / "level12_plus3.csv"


def play(args):
    import match3
    text, skill = args
    won, moves = 0, 0
    for seed in range(GAMES):
        r = match3.bot_play(text, seed, skill, bot_seed=seed, combo=0.0)
        if r["status"] == "won":
            won += 1
            moves += r["moves_used"]
    return won, moves


def main():
    base = json.loads((ROOT / "engine" / "levels" / "level_012.json").read_text())
    more = dict(base, moves=base["moves"] + EXTRA)
    jobs = [(json.dumps(lvl), s) for s in SKILLS for lvl in (base, more)]
    with Pool(2) as pool:
        res = pool.map(play, jobs)
    rows = []
    for i, s in enumerate(SKILLS):
        (w0, m0), (w1, m1) = res[2 * i], res[2 * i + 1]
        rows.append({"skill": s, "games": GAMES, "wins_20": w0, "wins_23": w1,
                     "win_change": round((w1 - w0) / GAMES, 4),
                     "moves_won_change": round(m1 / max(w1, 1) - m0 / max(w0, 1), 3)})
    pd.DataFrame(rows).to_csv(OUT, index=False)
    OUT.with_suffix(".stamp.json").write_text(json.dumps(game_stamp()))
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
