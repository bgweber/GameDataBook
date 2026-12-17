"""Chapter 4: replays the simulation of the player one_player.py picked, with
their hidden state traced after every attempt and session.

The simulator is deterministic: each player's traits come from the run's
seed, and their play from a random number generator seeded with the run's
seed and their index. So one player can be simulated again on their own and
come out the same, this time recording their frustration, boredom, and quit
chance as they change. The script checks the replay against the lake.

    python code/ch04/one_player.py lake      # first, to pick the player
    python code/ch04/trace_player.py lake
"""
import json
import pathlib
import sys

import numpy as np
import pyarrow.parquet as pq

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import load_levels  # noqa: E402
from gemsim.play import Log, simulate_player  # noqa: E402
from gemsim.players import make_players  # noqa: E402

LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = ROOT / "out" / "ch04"
SEED, DAYS, INSTALL_DAYS, SAMPLE = 4, 60, 30, 0.01


def main() -> None:
    story = json.loads((OUT / "one_player.json").read_text())
    # The lake's size decides who the players are, so read it from the lake.
    installs = pq.read_metadata(LAKE / "truth" / "players.parquet").num_rows
    players = make_players(installs, INSTALL_DAYS, np.random.default_rng(SEED))
    k = next(i for i, p in enumerate(players) if p.install_id == story["install_id"])
    p = players[k]
    levels = load_levels(ROOT / "sim" / "data" / "skill_rates.csv", ROOT / "sim" / "data" / "levels.csv")
    log, trace = Log(), []
    simulate_player(k, p, levels, DAYS, 0.0, np.random.default_rng([SEED, k]), log, SAMPLE, trace=trace)
    truth = log.truth[0]
    assert len(log.attempts) == story["events"]["attempts"], "replay doesn't match the lake"
    assert truth["quit_reason"] == story["truth"]["quit_reason"]
    out = {"install_id": p.install_id, "index": k, "install_ts": p.install_ts,
           "patience": p.patience, "boredom_tolerance": p.boredom_tolerance,
           "quit_reason": truth["quit_reason"], "trace": trace}
    att = [e for e in trace if e["kind"] == "attempt"]
    sess = [e for e in trace if e["kind"] == "session"]
    peak = max(att, key=lambda e: e["frustration"])
    worst = max(sess, key=lambda e: e["q"] if not e["quit"] else 0)
    out["summary"] = {
        "peak_frustration": round(peak["frustration"], 2), "peak_level": peak["level"],
        "peak_times_patience": round(peak["frustration"] / p.patience, 1),
        "worst_q": round(worst["q"], 4), "worst_q_session": sess.index(worst) + 1,
        "final_q": round(sess[-1]["q"], 4), "sessions": len(sess),
        "stopped_out_of_lives": sum(e["kind"] == "stopped" for e in trace),
        "final_frustration": round(att[-1]["frustration"], 2),
    }
    (OUT / "one_player_trace.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(k, json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
