"""Start or resume a game, and save it after every move and when the player leaves.

Shared by the terminal and the pygame versions (the web version keeps its
games in the browser).
"""

from __future__ import annotations

from pathlib import Path

from game2048.controllers.game_controller import GameController
from game2048.model.events import GameEvent, StateChanged
from game2048.model.game import Game2048
from game2048.storage import clear_game, load_game, save_best_score, save_game


def start_or_resume(model: Game2048, controller: GameController, path: Path | None = None) -> bool:
    """Load the saved game for this board size, or start a new one. Returns True if resumed."""
    saved = load_game(model.size, path)
    if saved is not None:
        board, score = saved
        try:
            model.load(board, score)
        except ValueError:
            pass  # does not fit this board after all: start fresh
        else:
            if not model.over:
                return True
    controller.start()
    return False


def save_session(model: Game2048, path: Path | None = None) -> None:
    """Keep the best score, and the board unless the game is over."""
    save_best_score(model.best_score, model.size, path)
    if model.over:
        clear_game(model.size, path)
    else:
        save_game(model.board, model.score, path)


class AutoSave:
    """Observer that saves the session whenever the game changes, so a crash or a
    closed window loses nothing (the web version saves the same way)."""

    def __init__(self, model: Game2048, path: Path | None = None) -> None:
        self._model = model
        self._path = path

    def on_event(self, event: GameEvent) -> None:
        if isinstance(event, StateChanged):
            save_session(self._model, self._path)
