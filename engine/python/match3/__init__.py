"""Gem Garden match-3 engine for Python.

The rules live in Rust (engine/core) and are specified in engine/RULES.md.
Moves and events are plain dicts, in the same JSON shapes the web client uses.

    import match3
    game = match3.Game(match3.load_level("levels/level_001.json"), seed=42)
    move = game.legal_moves()[0]
    events = game.step(move)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ._match3 import RULES_VERSION, RawGame, __version__, bot_play_json, bot_search_json

__all__ = ["Game", "load_level", "bot_play", "RULES_VERSION", "__version__"]

Move = dict[str, Any]
Event = dict[str, Any]


def load_level(path: str | Path) -> dict:
    """Reads a level JSON file into a dict."""
    return json.loads(Path(path).read_text())


def bot_play(level: dict | str, seed: int, skill: float, bot_seed: int = 0, combo: float = 0.0,
             setup: float = 0.0) -> dict:
    """Plays a whole level as the engine's skill bot, in Rust.

    Skill runs from 0 (random moves) to 1 (always looks one move ahead).
    Combo, 0 to 1, is the share of moves on which the bot plans power-up
    combos (Chapter 12); setup, 0 to 1, the share on which it may build or
    set up a power-up when no move does much for the goals (Chapter 21).
    With both at 0 it plays exactly as before. Returns the status, moves
    used, score, the moves played (with the level and seed, a replay), the
    final goals, the state hash, and counts of power-ups made, fired, and
    combined, and of the planner's setup moves.
    """
    text = level if isinstance(level, str) else json.dumps(level)
    return json.loads(bot_play_json(text, seed, max(0.0, min(1.0, skill)), bot_seed,
                                    max(0.0, min(1.0, combo)), max(0.0, min(1.0, setup))))


def bot_search(level: dict | str, seed: int, bot_seed: int = 0, rollouts: int = 4, depth: int = 4) -> dict:
    """Plays a whole level with the Monte Carlo search bot (Chapter 21): for
    every legal move, `rollouts` short games of `depth` moves by the skill-1
    bot on copies that guess the refills. Returns the same fields as
    bot_play."""
    text = level if isinstance(level, str) else json.dumps(level)
    return json.loads(bot_search_json(text, seed, bot_seed, rollouts, depth))


class Game:
    """One play of one level. Same level and seed give the same game."""

    def __init__(self, level: dict | str, seed: int, *, _raw: RawGame | None = None):
        if _raw is not None:
            self._raw = _raw
            return
        level_json = level if isinstance(level, str) else json.dumps(level)
        self._raw = RawGame(level_json, seed)

    @classmethod
    def from_json(cls, state: str) -> "Game":
        """Restores a game saved with to_json()."""
        return cls(None, 0, _raw=RawGame.from_json(state))

    def to_json(self) -> str:
        return self._raw.to_json()

    def clone(self) -> "Game":
        """An independent copy, for lookahead bots."""
        return Game(None, 0, _raw=self._raw.clone_game())

    def legal_moves(self) -> list[Move]:
        """Legal swaps, then a hammer on every tile."""
        return json.loads(self._raw.legal_moves_json())

    def legal_swaps(self) -> list[Move]:
        return json.loads(self._raw.legal_swaps_json())

    def step(self, move: Move) -> list[Event]:
        """Plays a move and returns its events. Raises ValueError if illegal."""
        return json.loads(self._raw.step_json(json.dumps(move)))

    def view(self) -> dict:
        """Board, counters and goal progress, as the renderer sees them."""
        return json.loads(self._raw.view_json())

    def state_hash(self) -> int:
        return self._raw.state_hash()

    @property
    def status(self) -> str:
        return self._raw.status

    @property
    def over(self) -> bool:
        return self._raw.status != "in_progress"

    @property
    def score(self) -> int:
        return self._raw.score

    @property
    def moves_left(self) -> int:
        return self._raw.moves_left

    @property
    def moves_made(self) -> int:
        return self._raw.moves_made

    def __repr__(self) -> str:
        return f"<Game status={self.status} score={self.score} moves_left={self.moves_left}>"
