"""The simulator's version lock.

    python -m sim.gemsim.lock            # is the simulator the locked one?
    python -m sim.gemsim.lock --check    # the same, and exit 1 if it isn't
    python -m sim.gemsim.lock --bump 1.1 # record a new version after a change

Every Gem Garden number in the book comes from this simulator, so the book
names one version of it, SIM_VERSION, and sim/LOCK.json records what that
version is made of: the simulator's code, its measured win-rate tables,
the engine the players play on, the shipped levels, every other level the
game and the book use (engine/levels/, the playtest islands and the
epilogue's levels included), the chapters' code and the event contracts
(code/ and events/), and the pinned Python packages, whose random streams
and numerics the results also depend on.
If any of them changes, the simulator is no longer the one the book's
numbers came from. That's allowed (the Try it exercises invite it), but a
change meant to stay gets a new version with --bump, and the book's
numbers are regenerated from it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOCK = ROOT / "sim" / "LOCK.json"


def _hash(files: list[pathlib.Path]) -> str:
    h = hashlib.sha256()
    for f in sorted(files):
        h.update(f.relative_to(ROOT).as_posix().encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def _chapter_code() -> list:
    """Every file of the chapters' code (code/) and the event contracts and
    assignment they share (events/), except what .gitignore leaves out
    (caches, model checkpoints, dbt's .user.yml) and the dbt models that
    Chapter 11's dbt_run.py writes from a lake each time it runs."""
    generated = ROOT / "code" / "ch11" / "dbt" / "models"
    out = []
    for top in ("code", "events"):
        for f in (ROOT / top).rglob("*"):
            if (f.is_file() and not {"__pycache__", ".pytest_cache"} & set(f.parts)
                    and f.suffix not in {".pyc", ".pt", ".pth", ".ckpt"}
                    and f.name != ".user.yml" and generated not in f.parents):
                out.append(f)
    return out


def parts() -> dict:
    """What the simulator's output depends on, one hash each."""
    sys.path.insert(0, str(ROOT / "tools"))
    from engine_fingerprint import fingerprint
    gemsim = [f for f in (ROOT / "sim" / "gemsim").glob("*.py") if f.name != "lock.py"]
    return {
        "simulator": _hash(gemsim),
        "win_rate_tables": _hash(list((ROOT / "sim" / "data").glob("*"))),
        "engine": fingerprint(ROOT / "engine"),
        "levels": _hash(list((ROOT / "engine" / "levels").glob("level_0*.json"))),
        "game_levels": _hash([f for f in (ROOT / "engine" / "levels").rglob("*")
                              if f.is_file() and "__pycache__" not in f.parts]),
        "chapter_code": _hash(_chapter_code()),
        "python_packages": _hash([ROOT / "tools" / "requirements.txt"]),
    }


def locked() -> dict:
    return json.loads(LOCK.read_text())


def changed() -> list[str]:
    """The parts that differ from the lock; empty if it's the locked simulator."""
    want = locked()["parts"]
    have = parts()
    return [k for k in want if have.get(k) != want[k]]


def main() -> None:
    ap = argparse.ArgumentParser(description="The simulator's version lock.")
    ap.add_argument("--check", action="store_true", help="exit 1 if the simulator isn't the locked one")
    ap.add_argument("--bump", metavar="VERSION", help="lock the simulator as it is now, as VERSION")
    a = ap.parse_args()
    if a.bump:
        old = locked()["sim_version"] if LOCK.exists() else None
        if a.bump == old:
            sys.exit(f"The simulator is already locked as {old}; give a new version.")
        LOCK.write_text(json.dumps({"sim_version": a.bump, "parts": parts()}, indent=1) + "\n")
        print(f"Locked the simulator as version {a.bump} (was {old}). Regenerate the book's numbers from it.")
        return
    lock, diff = locked(), changed()
    if not diff:
        print(f"Simulator version {lock['sim_version']}: matches the lock.")
        return
    print(f"The simulator differs from locked version {lock['sim_version']} in: {', '.join(diff)}.")
    print("Results won't match the book's. To keep the change, lock a new version with --bump.")
    if a.check:
        sys.exit(1)


if __name__ == "__main__":
    main()
