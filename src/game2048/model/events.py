from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Position = tuple[int, int]  # (row, column)
Board = tuple[tuple[int, ...], ...]  # read-only copy of the grid; 0 = empty


class Direction(Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True)
class GameState:
    board: Board
    score: int
    best_tile: int
    won: bool
    over: bool
    target: int
    best_score: int = 0
    can_undo: bool = False

    @property
    def size(self) -> int:
        return len(self.board)


@dataclass(frozen=True)
class TileMove:
    source: Position
    destination: Position
    value: int
    merged: bool


@dataclass(frozen=True)
class GameStarted:
    state: GameState


@dataclass(frozen=True)
class TileSpawned:
    position: Position
    value: int


@dataclass(frozen=True)
class BoardMoved:
    direction: Direction
    moves: tuple[TileMove, ...]
    merges: tuple[tuple[Position, int], ...]  # (position, new value) for every merge
    points: int  # points earned by this move


@dataclass(frozen=True)
class ScoreChanged:
    score: int
    delta: int


@dataclass(frozen=True)
class InvalidMove:
    direction: Direction


@dataclass(frozen=True)
class StateChanged:
    state: GameState


@dataclass(frozen=True)
class MoveUndone:
    state: GameState


@dataclass(frozen=True)
class GameWon:
    score: int


@dataclass(frozen=True)
class GameOver:
    score: int


GameEvent = (
    GameStarted
    | TileSpawned
    | BoardMoved
    | ScoreChanged
    | InvalidMove
    | MoveUndone
    | GameWon
    | GameOver
    | StateChanged
)
