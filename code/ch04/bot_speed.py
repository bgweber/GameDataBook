"""Chapter 4: how long the bot takes to play attempts move by move.

Times the engine's bot (match3.bot_play) on 1,000 of the attempts the
simulator played (same levels, seeds, and skills), on one core, and works
out how long playing every attempt of the run move by move would take.

    python code/ch04/bot_speed.py lake
"""
import json
import pathlib
import sys
import time

import pandas as pd

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = ROOT / "out" / "ch04"


def main(n: int = 1000) -> None:
    rp = pd.read_parquet(LAKE / "replays" / "replays.parquet").sample(n, random_state=4)
    levels = {lvl: (ROOT / "engine" / "levels" / f"level_{lvl:03d}.json").read_text() for lvl in rp.plays_like.unique()}
    t = time.perf_counter()
    for r in rp.itertuples():
        match3.bot_play(levels[r.plays_like], int(r.seed), float(r.bot_skill), bot_seed=int(r.seed))
    rate = n / (time.perf_counter() - t)
    run = json.loads((LAKE / "run.json").read_text())
    attempts = run["events"]["level_end"]
    out = {"games_per_second": round(rate, 1), "attempts": attempts,
           "hours_all_attempts_one_core": round(attempts / rate / 3600, 1),
           "run_seconds": run["seconds"]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bot_speed.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
