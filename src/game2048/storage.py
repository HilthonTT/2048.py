"""Keeps the best score and the unfinished game between sessions in a small JSON file.

The file looks like {"best_score": 2048, "games": {"4x4": {"board": [...], "score": 512}}}:
one saved game per board size, like the web version.
"""

from __future__ import annotations

import contextlib
import json
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any, TypeGuard

SavedGame = tuple[list[list[int]], int]  # (board, score)


def default_path() -> Path:
    override = os.environ.get("GAME2048_DATA")
    if override:
        return Path(override)
    return Path.home() / ".game2048.json"


def _read(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # missing or damaged file: start from nothing
    return data if isinstance(data, dict) else {}


def _write(path: Path, data: dict[str, Any]) -> None:
    # Not being able to save must never crash the game.
    with contextlib.suppress(OSError):
        path.write_text(json.dumps(data), encoding="utf-8")


def load_best_score(path: Path | None = None) -> int:
    try:
        return max(0, int(_read(path or default_path()).get("best_score", 0)))
    except (ValueError, TypeError):
        return 0


def save_best_score(score: int, path: Path | None = None) -> None:
    path = path or default_path()
    if score <= load_best_score(path):
        return
    data = _read(path)
    data["best_score"] = score
    _write(path, data)


def _key(size: int) -> str:
    return f"{size}x{size}"


def _valid_board(board: Any, size: int) -> TypeGuard[list[list[int]]]:
    return (
        isinstance(board, list)
        and len(board) == size
        and all(isinstance(row, list) and len(row) == size for row in board)
        and all(
            isinstance(value, int) and value >= 0 and value & (value - 1) == 0 and value != 1
            for row in board
            for value in row
        )
    )


def load_game(size: int, path: Path | None = None) -> SavedGame | None:
    """The unfinished game for this board size, or None if there is none (or it is damaged)."""
    games = _read(path or default_path()).get("games")
    saved = games.get(_key(size)) if isinstance(games, dict) else None
    if not isinstance(saved, dict):
        return None
    board, score = saved.get("board"), saved.get("score", 0)
    if not _valid_board(board, size) or not isinstance(score, int) or score < 0:
        return None
    return board, score


def save_game(board: Sequence[Sequence[int]], score: int, path: Path | None = None) -> None:
    path = path or default_path()
    data = _read(path)
    games = data.get("games")
    if not isinstance(games, dict):
        games = data["games"] = {}
    games[_key(len(board))] = {"board": [list(row) for row in board], "score": score}
    _write(path, data)


def clear_game(size: int, path: Path | None = None) -> None:
    path = path or default_path()
    data = _read(path)
    games = data.get("games")
    if isinstance(games, dict) and games.pop(_key(size), None) is not None:
        _write(path, data)
