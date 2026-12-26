"""Write the four island levels for Chapter 22's playtest.

    python code/ch22/playtest_levels.py

Rebuilds Chapter 18's 40 islands the way Chapter 21 does (code/ch21/bots.py)
and writes four of them to engine/levels/playtest/ as levels 51 to 54, so
the local web game can load them (they're left out of the public build).
Level 51 is Chapter 21's sample island; the other three were picked from
Chapter 21's reference run (out/ch21/bots.json) as islands with different
base levels where the power-up planner raised the typical player's win rate:
one easier, one in the middle, and one harder.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "ch21"))
import bots  # noqa: E402

# Index into bots.levels() (50 shipped levels, then the 40 islands).
PICKS = {
    51: 72,  # Chapter 21's sample island, on level 50
    52: 79,  # on level 24: the typical player wins 55%, 90% with the planner
    53: 82,  # on level 9: 15%, 40% with the planner
    54: 66,  # on level 40: 5%, 20% with the planner
}


def main() -> None:
    lv = bots.levels()
    out = ROOT / "engine" / "levels" / "playtest"
    out.mkdir(parents=True, exist_ok=True)
    for new_id, i in PICKS.items():
        kind, base, L = lv[i]
        assert kind == "island", (i, kind)
        level = dict(L, id=new_id)
        (out / f"level_{new_id:03d}.json").write_text(json.dumps(level, indent=1) + "\n")
        print(f"level_{new_id:03d}.json  island on level {base}, {L['rows']} rows, {L['moves']} moves")


if __name__ == "__main__":
    main()
