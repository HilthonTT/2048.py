from __future__ import annotations

import random
from collections.abc import Sequence

from game2048.model.events import (
    Board,
    BoardMoved,
    Direction,
    GameEvent,
    GameOver,
    GameStarted,
    GameState,
    GameWon,
    InvalidMove,
    MoveUndone,
    Position,
    ScoreChanged,
    StateChanged,
    TileMove,
    TileSpawned,
)
from game2048.model.observer import Subject

def slide_line(values: Sequence[int]) -> tuple[list[int], list[tuple[int, int, bool]], int]:
    """Slide one line of tiles towards index 0 and merge equal neighbours.

    Each tile merges at most once per move, so [2, 2, 2, 2] becomes [4, 4, 0, 0]
    and [2, 2, 4, 0] becomes [4, 4, 0, 0] (not [8, ...]).

    Returns:
        new_values: the line after the slide.
        moves: (source_index, destination_index, merged) for every tile.
        points: score earned by the merges in this line.
    """
    tiles = [(index, value) for index, value in enumerate(values) if value]
    result = [0] * len(values)
    moves: list[tuple[int, int, bool]] = []
    points = 0
    target = 0
    i = 0
    while i < len(tiles):
        source, value = tiles[i]
        if i + 1 < len(tiles) and tiles[i + 1][1] == value:
            merged_value = value * 2
            result[target] = merged_value
            points += merged_value
            moves.append((source, target, True))
            moves.append((tiles[i + 1][0], target, True))
            i += 2
        else:
            result[target] = value
            moves.append((source, target, False))
            i += 1
        target += 1
    return result, moves, points

_Snapshot = tuple[list[list[int]], int, bool]  # (grid, score, won)


class Game2048(Subject[GameEvent]):
    def __init__(
        self,
        size: int = 4,
        target: int = 2048,
        four_probability: float = 0.1,
        rng: random.Random | None = None,
        best_score: int = 0,
        undo_limit: int = 50,
    ) -> None:
        super().__init__()
        if size < 2:
            raise ValueError("size must be at least 2")
        if target < 4 or target & (target - 1):
            raise ValueError("target must be a power of two of at least 4")
        if not 0 <= four_probability <= 1:
            raise ValueError("four_probability must be between 0 and 1")
        self.size = size
        self.target = target
        self.four_probability = four_probability
        self._rng = rng or random.Random()
        self._grid: list[list[int]] = [[0] * size for _ in range(size)]
        self.score = 0
        self.best_score = best_score
        self.won = False
        self.over = False
        self.undo_limit = undo_limit
        self._history: list[_Snapshot] = []

    @property
    def board(self) -> Board:
        return tuple(tuple(row) for row in self._grid)

    @property
    def state(self) -> GameState:
        return GameState(
            board=self.board,
            score=self.score,
            best_tile=max(max(row) for row in self._grid),
            won=self.won,
            over=self.over,
            target=self.target,
            best_score=self.best_score,
            can_undo=bool(self._history),
        )

    def empty_cells(self) -> list[Position]:
        return [
            (r, c) for r in range(self.size) for c in range(self.size) if self._grid[r][c] == 0
        ]

    def can_move(self) -> bool:
        if self.empty_cells():
            return True
        for r in range(self.size):
            for c in range(self.size):
                value = self._grid[r][c]
                if c + 1 < self.size and self._grid[r][c + 1] == value:
                    return True
                if r + 1 < self.size and self._grid[r + 1][c] == value:
                    return True
        return False

    def new_game(self) -> None:
        self._grid = [[0] * self.size for _ in range(self.size)]
        self.score = 0
        self.won = False
        self.over = False
        self._history.clear()
        self._spawn_tile(announce=False)
        self._spawn_tile(announce=False)
        self.notify(GameStarted(self.state))
        self.notify(StateChanged(self.state))

    def load(self, board: Sequence[Sequence[int]], score: int = 0) -> None:
        if len(board) != self.size or any(len(row) != self.size for row in board):
            raise ValueError(f"board must be {self.size}x{self.size}")
        self._grid = [list(row) for row in board]
        self.score = score
        self.best_score = max(self.best_score, score)
        self._history.clear()
        self.won = any(value >= self.target for row in board for value in row)
        self.over = not self.can_move()
        self.notify(GameStarted(self.state))
        self.notify(StateChanged(self.state))

    def move(self, direction: Direction) -> bool:
        """Slide all tiles in ``direction``. Returns True if anything moved."""
        if self.over:
            return False

        new_grid = [[0] * self.size for _ in range(self.size)]
        tile_moves: list[TileMove] = []
        merges: list[tuple[Position, int]] = []
        points = 0

        for index in range(self.size):
            coords = self._line_coords(direction, index)
            values = [self._grid[r][c] for r, c in coords]
            new_values, line_moves, line_points = slide_line(values)
            points += line_points
            for (r, c), value in zip(coords, new_values):
                new_grid[r][c] = value
            for source, destination, merged in line_moves:
                tile_moves.append(
                    TileMove(coords[source], coords[destination], values[source], merged)
                )
            for destination in sorted({d for _, d, m in line_moves if m}):
                merges.append((coords[destination], new_values[destination]))

        if new_grid == self._grid:
            self.notify(InvalidMove(direction))
            return False

        if self.undo_limit > 0:
            self._history.append(([row[:] for row in self._grid], self.score, self.won))
            del self._history[: -self.undo_limit]
        self._grid = new_grid
        self.notify(BoardMoved(direction, tuple(tile_moves), tuple(merges), points))

        if points:
            self.score += points
            self.best_score = max(self.best_score, self.score)
            self.notify(ScoreChanged(self.score, points))

        if not self.won and any(value >= self.target for _, value in merges):
            self.won = True
            self.notify(GameWon(self.score))

        self._spawn_tile()

        if not self.can_move():
            self.over = True
            self.notify(GameOver(self.score))

        self.notify(StateChanged(self.state))
        return True

    def undo(self) -> bool:
        """Go back one move (also after game over). Returns False if there is nothing to undo."""
        if not self._history:
            return False
        grid, self.score, self.won = self._history.pop()
        self._grid = grid
        self.over = not self.can_move()
        self.notify(MoveUndone(self.state))
        self.notify(StateChanged(self.state))
        return True

    def _line_coords(self, direction: Direction, index: int) -> list[Position]:
        n = self.size
        if direction is Direction.LEFT:
            return [(index, c) for c in range(n)]
        if direction is Direction.RIGHT:
            return [(index, c) for c in reversed(range(n))]
        if direction is Direction.UP:
            return [(r, index) for r in range(n)]
        return [(r, index) for r in reversed(range(n))]

    def _spawn_tile(self, announce: bool = True) -> None:
        empty = self.empty_cells()
        if not empty:
            return
        position = self._rng.choice(empty)
        value = 4 if self._rng.random() < self.four_probability else 2
        r, c = position
        self._grid[r][c] = value
        if announce:
            self.notify(TileSpawned(position, value))
