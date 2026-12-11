import random

import pytest

from game2048.controllers import Command, GameController
from game2048.controllers.terminal_input import KEY_BINDINGS
from game2048.model import Game2048
from game2048.model.events import InvalidMove, StateChanged


@pytest.mark.parametrize("command", [Command.UP, Command.DOWN, Command.LEFT, Command.RIGHT])
def test_controller_forwards_moves(command, recorder):
    game = Game2048(rng=random.Random(1))
    game.attach(recorder)
    controller = GameController(game)
    controller.start()
    recorder.events.clear()
    controller.handle(command)
    assert any(isinstance(e, (StateChanged, InvalidMove)) for e in recorder.events)


def test_controller_quit_and_none():
    controller = GameController(Game2048())
    controller.handle(None)
    assert controller.running
    controller.handle(Command.QUIT)
    assert not controller.running


def test_ctrl_c_quits():
    assert KEY_BINDINGS["\x03"] is Command.QUIT
