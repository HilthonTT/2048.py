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


@pytest.mark.parametrize(
    ("key", "command"),
    [("K_h", Command.LEFT), ("K_j", Command.DOWN), ("K_k", Command.UP), ("K_l", Command.RIGHT)],
)
def test_vim_keys_move(key, command):
    event = pygame.event.Event(pygame.KEYDOWN, key=getattr(pygame, key))
    assert main_pygame.InputMapper().to_command(event) is command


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


def test_music_and_effects_keys_toggle_separately(monkeypatch):
    """M toggles only the music, N only the sound effects."""
    from game2048.views import sound_view

    toggled = []
    monkeypatch.setattr(sound_view.MusicPlayer, "toggle_mute", lambda self: toggled.append("music"))
    monkeypatch.setattr(sound_view.PygamePlayer, "toggle_mute", lambda self: toggled.append("effects"))
    pygame.init()
    for key in (pygame.K_m, pygame.K_n, pygame.K_m):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    main_pygame.main(max_frames=1, save=False)
    assert toggled == ["music", "effects", "music"]


@pytest.mark.parametrize(
    ("sound", "music", "music_muted"), [(True, True, False), (True, False, True), (False, True, True)]
)
def test_music_follows_sound_and_music_options(monkeypatch, sound, music, music_muted):
    from game2048.views import sound_view

    created = []
    original = sound_view.MusicPlayer.__init__

    def spy(self, *args, **kwargs):
        original(self, *args, **kwargs)
        created.append(self.muted)

    monkeypatch.setattr(sound_view.MusicPlayer, "__init__", spy)
    main_pygame.main(max_frames=1, save=False, sound=sound, music=music)
    assert created == [music_muted]


def test_notice_replaces_the_help_line_for_a_while(screen):
    view = PygameView(screen)
    game = Game2048(rng=random.Random(0))
    game.attach(view)
    game.new_game()
    view.show_notice("Now playing: Test", ms=10_000)
    assert view.notice == "Now playing: Test"
    view.draw()
    view.notice_until = 0  # expired: back to the help line
    view.draw()


def test_t_key_skips_the_track(monkeypatch):
    from game2048.views import sound_view

    skipped = []
    monkeypatch.setattr(sound_view.MusicPlayer, "next_track", lambda self: skipped.append(True))
    pygame.init()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t))
    main_pygame.main(max_frames=1, save=False)
    assert skipped == [True]
