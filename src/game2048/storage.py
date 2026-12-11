"""Keeps the best score and the unfinished game between sessions in a small JSON file.

The file looks like
{"best_scores": {"4x4": 2048}, "games": {"4x4": {"board": [...], "score": 512}}}:
one best score and one saved game per board size, like the web version.

Older versions kept a single "best_score" for every size. It is read as the best
score of the default 4x4 board, and moved there the next time the file is saved.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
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
    """Write to a temporary file, then swap it in: a crash mid-write never damages the old file."""
    # Not being able to save must never crash the game.
    with contextlib.suppress(OSError):
        fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(data, file)
            os.replace(temp, path)
        except OSError:
            with contextlib.suppress(OSError):
                os.unlink(temp)
            raise


def _key(size: int) -> str:
    return f"{size}x{size}"


_LEGACY_SIZE = 4  # the old single "best_score" belonged to the default board


def _score(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _best_scores(data: dict[str, Any]) -> dict[str, Any]:
    """The per-size best scores in ``data``, with an old single best score moved into them."""
    scores = data.get("best_scores")
    if not isinstance(scores, dict):
        scores = data["best_scores"] = {}
    if "best_score" in data:
        legacy = _score(data.pop("best_score"))
        key = _key(_LEGACY_SIZE)
        scores[key] = max(_score(scores.get(key)), legacy)
    return scores


def load_best_score(size: int, path: Path | None = None) -> int:
    return _score(_best_scores(_read(path or default_path())).get(_key(size)))


def save_best_score(score: int, size: int, path: Path | None = None) -> None:
    path = path or default_path()
    data = _read(path)
    scores = _best_scores(data)
    if score > _score(scores.get(_key(size))):
        scores[_key(size)] = score
        _write(path, data)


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
