import random

import pytest

from game2048.model import Game2048


class Recorder:
    """Observer that keeps every event it receives."""

    def __init__(self):
        self.events = []

    def on_event(self, event):
        self.events.append(event)


@pytest.fixture
def recorder():
    return Recorder()


@pytest.fixture
def make_game():
    def _make(board, score=0):
        game = Game2048(rng=random.Random(0))
        game.load(board, score)
        return game

    return _make
