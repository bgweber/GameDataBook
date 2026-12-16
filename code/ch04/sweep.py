"""Chapter 4: the difficulty sweet spot, from the simulator.

Runs the same 20,000 installs at seven difficulties (the --shift option,
which lowers every player's effective skill) and records D30 retention, the
win rate, and why players quit. Every attempt here comes from the bot's
win-rate table (no attempts are played move by move), which keeps the sweep
fast. Nothing in the simulator names a best
difficulty; frustration and boredom alone produce one.

    python code/ch04/sweep.py
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.__main__ import run  # noqa: E402

OUT = ROOT / "out" / "ch04"
SHIFTS = [-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3]


def main(installs: int = 20_000) -> None:
    rows = []
    for shift in SHIFTS:
        players, log, _ = run(installs, 60, 30, 4, shift, OUT, write=False)
        inst = np.array([p.install_ts for p in players])
        s = pd.DataFrame(log.sessions, columns=["k", "start", "end"])
        s["day"] = ((s.start - inst[s.k]) // 86400).astype(int)
        a = pd.DataFrame(log.attempts).iloc[:, [0, 5]]
        a.columns = ["k", "result"]
        t = pd.DataFrame(log.truth)
        by30 = t.quit_ts.notna() & (t.quit_ts < t.install_ts + 30 * 86400)
        reasons = t[by30].quit_reason.value_counts()
        rows.append({
            "shift": shift,
            "win_rate": round(float((a.result == "win").mean()), 4),
            "d7": round(s[s.day == 7].k.nunique() / installs, 4),
            "d30": round(s[s.day == 30].k.nunique() / installs, 4),
            "quit_frustration": round(float(reasons.get("frustration", 0) / installs), 4),
            "quit_boredom": round(float(reasons.get("boredom", 0) / installs), 4),
            "quit_drift": round(float(reasons.get("drift", 0) / installs), 4),
        })
        print(rows[-1])
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "sweep.csv", index=False)


if __name__ == "__main__":
    main()
