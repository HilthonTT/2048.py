import io
import random

import pytest

from game2048.controllers.base import Command, GameController
from game2048.controllers.terminal_input import KEY_BINDINGS
from game2048.events import Direction, GameOver, InvalidMove, StateChanged
from game2048.model import Game2048, slide_line
from game2048.views.terminal_view import TerminalView


class Recorder:
    def __init__(self):
        self.events = []

    def on_event(self, event):
        self.events.append(event)


@pytest.mark.parametrize(
    "line, expected, points",
    [
        ([2, 2, 2, 2], [4, 4, 0, 0], 8),
        ([2, 2, 4, 0], [4, 4, 0, 0], 4),
        ([0, 2, 0, 2], [4, 0, 0, 0], 4),
        ([2, 4, 8, 16], [2, 4, 8, 16], 0),
        ([0, 0, 0, 0], [0, 0, 0, 0], 0),
    ],
)
def test_slide_line(line, expected, points):
    result, _, earned = slide_line(line)
    assert result == expected
    assert earned == points


def make_game(board, score=0):
    game = Game2048(rng=random.Random(0))
    game.load(board, score)
    return game


def test_move_left_merges_and_scores():
    game = make_game([[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    assert game.move(Direction.LEFT)
    assert game.board[0][0] == 4
    assert game.score == 4
    assert sum(v != 0 for row in game.board for v in row) == 2  # merged tile + spawned tile


def test_invalid_move_notifies_and_changes_nothing():
    game = make_game([[2, 4, 8, 16], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    rec = Recorder()
    game.attach(rec)
    before = game.board
    assert not game.move(Direction.UP)
    assert game.board == before
    assert [type(e) for e in rec.events] == [InvalidMove]


def test_game_over_detected():
    game = make_game([[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 0]])
    rec = Recorder()
    game.attach(rec)
    # Moving down shifts the last column and a new tile fills the gap. Whether that ends
    # the game depends on the spawned value, so just check `over` agrees with can_move().
    game.move(Direction.DOWN)
    assert game.over == (not game.can_move())
    assert any(isinstance(e, GameOver) for e in rec.events) == game.over


@pytest.mark.parametrize("command", [Command.UP, Command.DOWN, Command.LEFT, Command.RIGHT])
def test_controller_forwards_moves(command):
    game = Game2048(rng=random.Random(1))
    rec = Recorder()
    game.attach(rec)
    controller = GameController(game)
    controller.start()
    rec.events.clear()
    controller.handle(command)
    assert any(isinstance(e, (StateChanged, InvalidMove)) for e in rec.events)


def test_controller_quit_and_none():
    controller = GameController(Game2048())
    controller.handle(None)
    assert controller.running
    controller.handle(Command.QUIT)
    assert not controller.running


def test_ctrl_c_quits():
    assert KEY_BINDINGS["\x03"] is Command.QUIT


def test_view_shows_invalid_move_immediately():
    game = make_game([[2, 4, 8, 16], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    out = io.StringIO()
    game.attach(TerminalView(out=out, colour=False))
    game.load(game.board)  # first render
    out.truncate(0)
    out.seek(0)

    game.move(Direction.UP)
    assert "Can't move up." in out.getvalue()

    out.truncate(0)
    out.seek(0)
    game.move(Direction.DOWN)
    assert "Can't move" not in out.getvalue()
