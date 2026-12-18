"""Experiment assignment: one function, used by everything that assigns.

The game server imports it to hand out variants, and the simulator or any
analysis imports the same function to know which variant a player had, so
a player's group never depends on which program asked. A player's bucket is
a hash of the unit's ID and the experiment's salt, as a number from 0 to
100; the experiment's variants claim slices of that number line, in order,
and a bucket past the last slice is outside the experiment.

    >>> exp = {"salt": "lvl12-moves", "variants": [["treatment", 10], ["control", 10]]}
    >>> assign("00000000-0000-0000-0000-00000000cae4", exp)
    'treatment'
    >>> assign("c84e816e-e368-47a1-9d0c-418e6b78ab4b", exp) is None
    True
"""
import hashlib


def bucket(unit_id: str, salt: str) -> float:
    """A number in [0, 100) that depends only on the unit and the salt."""
    h = hashlib.sha256(f"{salt}:{unit_id}".encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64 * 100


def assign(unit_id: str, experiment: dict) -> str | None:
    """The variant for one unit, or None if it's outside the experiment.
    `experiment["variants"]` is a list of [name, percent] pairs."""
    b = bucket(unit_id, experiment["salt"])
    edge = 0.0
    for name, share in experiment["variants"]:
        edge += share
        if b < edge:
            return name
    return None
