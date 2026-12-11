import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from game2048.model import Direction, Game2048
from game2048.views.sound_view import SOUND_DIR, SOUNDS, SoundView, playlist, track_title

ROOT = Path(__file__).resolve().parent.parent


class FakePlayer:
    def __init__(self):
        self.played = []

    def play(self, name):
        self.played.append(name)


@pytest.fixture
def played():
    game = Game2048(rng=random.Random(0))
    player = FakePlayer()
    game.attach(SoundView(player))
    return game, player.played


def test_only_moves_make_a_sound(played):
    game, sounds = played
    game.new_game()
    assert sounds == []  # starting a game is silent
    game.load([[1024, 1024, 0, 0], [0] * 4, [0] * 4, [0] * 4])
    game.move(Direction.LEFT)  # a merge that also wins: still just the move sound
    assert sounds == ["move"]
    moved = 1 + sum(game.move(direction) for direction in Direction)
    game.undo()
    game.new_game()
    assert sounds == ["move"] * moved  # undo and restart are silent


def test_invalid_move_is_silent(played):
    game, sounds = played
    game.load([[2, 0, 0, 0], [0] * 4, [0] * 4, [0] * 4])
    game.move(Direction.LEFT)
    assert sounds == []
    game.move(Direction.RIGHT)
    assert sounds == ["move"]


@pytest.mark.parametrize("name", sorted(SOUNDS))
def test_every_sound_file_exists(name):
    assert (SOUND_DIR / f"{name}.ogg").is_file()


def test_pygame_player_loads_every_sound(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    from game2048.views.sound_view import PygamePlayer

    pygame.mixer.init()
    try:
        player = PygamePlayer()
        assert set(player.sounds) == set(SOUNDS)
        player.play("move")
        assert player.toggle_mute() is True
        player.play("move")  # muted: must not raise
        assert player.toggle_mute() is False
    finally:
        pygame.mixer.quit()


def test_playlist_is_the_soundtrack_in_order():
    names = [track.name for track in playlist()]
    assert len(names) == 5
    assert names == sorted(names)
    assert names[0] == "01-playful-piano-original.ogg"


def test_playlist_of_missing_folder_is_empty(tmp_path):
    assert playlist(tmp_path / "nope") == []


def test_music_player_plays_next_track_and_mutes(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    from game2048.views.sound_view import MusicPlayer

    pygame.init()
    try:
        music = MusicPlayer()
        assert music.available
        music.start()
        assert music.started and music.index == 0
        music.on_pygame_event(pygame.event.Event(music.end_event))
        assert music.index == 1
        music.set_muted(True)
        music.on_pygame_event(pygame.event.Event(music.end_event))
        assert music.index == 1  # muted: no skipping ahead
        music.set_muted(False)
        assert music.toggle_mute() is True
        assert music.toggle_mute() is False
    finally:
        pygame.quit()


def test_music_player_muted_at_start_loads_nothing_until_unmuted(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    from game2048.views.sound_view import MusicPlayer

    pygame.init()
    try:
        music = MusicPlayer(muted=True)
        music.start()
        assert not music.started
        music.set_muted(False)
        assert music.started
    finally:
        pygame.quit()


def test_web_build_ships_the_sounds(tmp_path):
    out = tmp_path / "site"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_web.py"), "--out", str(out)], check=True)
    for name in SOUNDS:
        assert (out / "sounds" / f"{name}.ogg").is_file()
    assert (out / "js" / "sound.js").is_file()
    tracks = json.loads((out / "music" / "playlist.json").read_text())
    assert tracks == [track.name for track in playlist()]
    for name in tracks:
        assert (out / "music" / name).is_file()


@pytest.mark.parametrize(
    ("file_name", "title"),
    [
        ("01-playful-piano-jazz-trio.ogg", "Playful Piano Jazz Trio"),
        ("05-waterfall.mp3", "Waterfall"),
        ("theme.ogg", "Theme"),
        ("10_lost_shrine.ogg", "Lost Shrine"),
    ],
)
def test_track_title(file_name, title):
    assert track_title(Path(file_name)) == title


def test_next_track_skips_and_reports_titles(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    from game2048.views.sound_view import MusicPlayer

    pygame.init()
    try:
        titles = []
        music = MusicPlayer(on_track=titles.append)
        music.start()
        music.next_track()
        assert music.index == 1
        assert titles == [track_title(playlist()[0]), track_title(playlist()[1])]
        assert music.title == titles[-1]
        for _ in range(len(music.tracks) - 1):
            music.next_track()
        assert music.index == 0  # wraps around
    finally:
        pygame.quit()


def test_next_track_while_muted_plays_it_when_unmuted(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    from game2048.views.sound_view import MusicPlayer

    pygame.init()
    try:
        titles = []
        music = MusicPlayer(on_track=titles.append)
        music.start()
        music.set_muted(True)
        music.next_track()
        assert titles == [track_title(playlist()[0])]  # nothing new plays while muted
        music.set_muted(False)
        assert titles[-1] == track_title(playlist()[1])  # the skipped-to track, not a resume
    finally:
        pygame.quit()
