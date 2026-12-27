"""Measure how hard a level is, for Assignment 6.

    docker compose run --rm python course/level_win_rate.py engine/levels/level_005.json

Plays the level 300 times at each of three skills with the engine's bot. A
skill of 0.2 is close to a typical new player and 0.5 is a strong one. The
same level always gives the same result.
"""
import sys

import match3

GAMES = 300


def main(path: str) -> None:
    level = match3.load_level(path)
    print(f"level {level['id']}: {level['moves']} moves")
    for skill in (0.1, 0.2, 0.5):
        won = sum(match3.bot_play(level, seed=g, skill=skill, bot_seed=g)["status"] == "won" for g in range(GAMES))
        p = won / GAMES
        print(f"  skill {skill}: {p:.1%} won, give or take {1.96 * (p * (1 - p) / GAMES) ** 0.5:.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
