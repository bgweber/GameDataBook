"""Chapter 5: the power-up fields of level_end, counted from the engine's
own events.

The engine returns the events of every move (Chapter 3). The client doesn't
send those as telemetry; level_end summarizes them. This module does the
summarizing, and run as a script it replays every attempt the simulator
played move by move (lake/replays) to count power-ups in wins and losses.

    python code/ch05/attempt_summary.py lake
"""
import json
import pathlib
import sys
from collections import Counter

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch05"

# The engine's names for power-ups, and the names players see.
NAMES = {"line_row": "hose", "line_col": "hose", "bomb": "sprinkler", "propeller": "butterfly", "rainbow": "rainbow"}


def summarize(level_text: str, seed: int, moves: list) -> tuple[dict, dict]:
    """Plays an attempt and returns the level_end power-up fields, and the
    finished game's view."""
    game = match3.Game(level_text, seed=seed)
    created, fired, combos, shuffles = Counter(), Counter(), Counter(), 0
    for move in moves:
        for e in game.step(move):
            kind = e["type"]
            if kind == "special_created" and e["special"] in NAMES:
                created[NAMES[e["special"]]] += 1
            elif kind == "special_activated" and e["special"] in NAMES:
                fired[NAMES[e["special"]]] += 1
            elif kind == "combined":
                combos["+".join(sorted(NAMES[s] for s in e["specials"]))] += 1
            elif kind == "shuffled":
                shuffles += 1
    fields = {"powerups_created": dict(created), "powerups_fired": dict(fired),
              "combos": dict(combos), "shuffles": shuffles}
    return fields, game.view()


def main() -> None:
    import pandas as pd
    lake = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
    rp = pd.read_parquet(lake / "replays" / "replays.parquet")
    levels = {n: (ROOT / "engine" / "levels" / f"level_{n:03d}.json").read_text() for n in rp.plays_like.unique()}
    rows = []
    for r in rp.itertuples():
        f, view = summarize(levels[r.plays_like], int(r.seed), json.loads(r.moves))
        rows.append({"won": r.won, "created": sum(f["powerups_created"].values()),
                     "fired": sum(f["powerups_fired"].values()), "combos": sum(f["combos"].values()),
                     "combo_kinds": f["combos"], "shuffles": f["shuffles"],
                     "created_kinds": f["powerups_created"]})
    d = pd.DataFrame(rows)
    by = d.groupby("won")
    kinds = Counter()
    for c in d.combo_kinds:
        kinds.update(c)
    made = Counter()
    for c in d.created_kinds:
        made.update(c)
    out = {
        "attempts": len(d),
        "wins": int(d.won.sum()),
        "mean_created": {str(k): round(float(v), 2) for k, v in by.created.mean().items()},
        "mean_fired": {str(k): round(float(v), 2) for k, v in by.fired.mean().items()},
        "share_with_combo": {str(k): round(float(v), 4) for k, v in by.combos.apply(lambda s: (s > 0).mean()).items()},
        "share_with_shuffle": round(float((d.shuffles > 0).mean()), 4),
        "created_by_kind": {k: v for k, v in made.most_common()},
        "combos_by_kind": {k: v for k, v in kinds.most_common()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "powerups.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))




if __name__ == "__main__":
    main()
