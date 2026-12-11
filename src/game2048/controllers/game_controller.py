from __future__ import annotations

from enum import Enum, auto

from game2048.model.events import Direction
from game2048.model.game import Game2048


class Command(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    RESTART = auto()
    UNDO = auto()
    QUIT = auto()


_DIRECTIONS = {
    Command.UP: Direction.UP,
    Command.DOWN: Direction.DOWN,
    Command.LEFT: Direction.LEFT,
    Command.RIGHT: Direction.RIGHT,
}


class GameController:
    def __init__(self, model: Game2048) -> None:
        self.model = model
        self.running = True

    def start(self) -> None:
        self.model.new_game()

    def handle(self, command: Command | None) -> None:
        if command is None:
            return
        if command is Command.QUIT:
            self.running = False
        elif command is Command.RESTART:
            self.model.new_game()
        elif command is Command.UNDO:
            self.model.undo()
        elif command in _DIRECTIONS:
            self.model.move(_DIRECTIONS[command])
