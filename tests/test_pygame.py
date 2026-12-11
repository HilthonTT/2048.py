import os
import random

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")  # no sound while testing
pygame = pytest.importorskip("pygame")

from game2048 import main_pygame  # noqa: E402
from game2048.controllers import Command  # noqa: E402
from game2048.model import Direction, Game2048  # noqa: E402
from game2048.views.pygame_view import PygameView  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    yield pygame.display.set_mode((500, 600))
    pygame.quit()


def test_swipe_to_command():
    mapper = main_pygame.InputMapper()
    down = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(100, 100))
    up = pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(30, 110))
    assert mapper.to_command(down) is None
    assert mapper.to_command(up) is Command.LEFT
    # A click without movement is not a swipe.
    mapper.to_command(down)
    assert mapper.to_command(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(105, 100))) is None


def test_restart_cancels_running_animation(screen):
    view = PygameView(screen)
    game = Game2048(rng=random.Random(0))
    game.attach(view)
    game.load([[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.move(Direction.LEFT)
    assert view.moves
    game.new_game()
    assert not view.moves and view.spawned is None
    view.draw()


def test_view_draws_every_state(screen):
    view = PygameView(screen)
    game = Game2048(target=8, rng=random.Random(0))
    game.attach(view)
    game.load([[4, 4, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.move(Direction.LEFT)
    assert view.show_win
    view.draw()
    game.load([[2, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 131072]])
    view.draw()  # tiles past 2048 use the fallback colour and a smaller font
    game.load([[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]])
    assert view.state.over
    view.draw()


@pytest.mark.parametrize("size", [2, 4, 8])
def test_main_runs_a_few_frames(size):
    main_pygame.main(size=size, max_frames=3, save=False)
