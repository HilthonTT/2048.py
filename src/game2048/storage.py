"""Keeps the best score between sessions in a small JSON file."""

from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path


def default_path() -> Path:
    override = os.environ.get("GAME2048_DATA")
    if override:
        return Path(override)
    return Path.home() / ".game2048.json"


def load_best_score(path: Path | None = None) -> int:
    path = path or default_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return max(0, int(data.get("best_score", 0)))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0  # missing or damaged file: start from zero


def save_best_score(score: int, path: Path | None = None) -> None:
    path = path or default_path()
    if score <= load_best_score(path):
        return
    # Not being able to save the best score must never crash the game.
    with contextlib.suppress(OSError):
        path.write_text(json.dumps({"best_score": score}), encoding="utf-8")
