"""Observer that plays a sound for game events.

The sound files live in game2048/assets/sounds and are named after what they
are for (move.ogg). The soundtrack lives in game2048/assets/music and plays in
file-name order, looping. The web version plays the same files.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from game2048.model.events import BoardMoved, GameEvent

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SOUND_DIR = ASSETS / "sounds"
MUSIC_DIR = ASSETS / "music"
MUSIC_SUFFIXES = (".ogg", ".mp3")
MUSIC_VOLUME = 0.4

# name -> volume (0..1). The move sound plays on every move, so it is kept quiet.
SOUNDS: dict[str, float] = {
    "move": 0.35,
}


def playlist(music_dir: Path = MUSIC_DIR) -> list[Path]:
    """The soundtrack, in play order (the file names start with a track number)."""
    if not music_dir.is_dir():
        return []
    return sorted(p for p in music_dir.iterdir() if p.suffix.lower() in MUSIC_SUFFIXES)


def track_title(path: Path) -> str:
    """A readable name from a file name: '01-playful-piano-jazz-trio.ogg' -> 'Playful Piano Jazz Trio'."""
    words = [word for word in path.stem.replace("_", "-").split("-") if word]
    if words and words[0].isdigit():
        words = words[1:]  # the track number
    return " ".join(word.capitalize() for word in words)


class Player(Protocol):
    def play(self, name: str) -> None: ...


class SoundView:
    """Turns game events into sound names and hands them to a player."""

    def __init__(self, player: Player) -> None:
        self.player = player

    def on_event(self, event: GameEvent) -> None:
        if isinstance(event, BoardMoved):
            self.player.play("move")


class PygamePlayer:
    """Plays the sounds with pygame.mixer. Stays silent if there is no audio device."""

    def __init__(self, sound_dir: Path = SOUND_DIR, muted: bool = False) -> None:
        import pygame

        self.muted = muted
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            return  # no audio device: play nothing
        for name, volume in SOUNDS.items():
            try:
                sound = pygame.mixer.Sound(str(sound_dir / f"{name}.ogg"))
            except (pygame.error, FileNotFoundError):
                continue  # a missing sound file must never stop the game
            sound.set_volume(volume)
            self.sounds[name] = sound

    def play(self, name: str) -> None:
        sound = self.sounds.get(name)
        if sound is not None and not self.muted:
            sound.play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.muted:
            import pygame

            if pygame.mixer.get_init():
                pygame.mixer.stop()
        return self.muted


class MusicPlayer:
    """Plays the soundtrack with pygame.mixer.music, one track after another.

    Call on_pygame_event with every pygame event so it can start the next track
    when one ends. on_track, if given, gets the title of every track that starts.
    Stays silent if there is no audio device or no music.
    """

    def __init__(
        self,
        tracks: list[Path] | None = None,
        muted: bool = False,
        on_track: Callable[[str], None] | None = None,
    ) -> None:
        import pygame

        self.tracks = playlist() if tracks is None else tracks
        self.muted = muted
        self.on_track = on_track
        self.index = 0
        self.available = False
        self.started = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            return  # no audio device
        self.end_event = pygame.event.custom_type()
        pygame.mixer.music.set_endevent(self.end_event)
        pygame.mixer.music.set_volume(MUSIC_VOLUME)
        self.available = bool(self.tracks)

    def start(self) -> None:
        if self.available and not self.muted:
            self._play_current()

    def on_pygame_event(self, event) -> None:
        if self.available and event.type == self.end_event and not self.muted:
            self.index = (self.index + 1) % len(self.tracks)
            self._play_current()

    def set_muted(self, muted: bool) -> None:
        import pygame

        if not self.available or muted == self.muted:
            self.muted = muted
            return
        self.muted = muted
        if muted:
            pygame.mixer.music.pause()
        elif self.started:
            pygame.mixer.music.unpause()
        else:
            self._play_current()  # it was muted from the start: nothing loaded yet

    def toggle_mute(self) -> bool:
        self.set_muted(not self.muted)
        return self.muted

    @property
    def title(self) -> str | None:
        """The title of the current track (the next one to play while muted)."""
        return track_title(self.tracks[self.index]) if self.available else None

    def next_track(self) -> None:
        """Skip to the next track. While muted, it is the one that plays when unmuted."""
        if not self.available:
            return
        self.index = (self.index + 1) % len(self.tracks)
        if self.muted:
            self.started = False  # unmuting must load the new track, not resume the old one
        else:
            self._play_current()

    def _play_current(self) -> None:
        import pygame

        # A broken track is skipped; if none will load, the music stops.
        for _ in range(len(self.tracks)):
            try:
                pygame.mixer.music.load(str(self.tracks[self.index]))
                pygame.mixer.music.play()
                self.started = True
                if self.on_track is not None:
                    self.on_track(track_title(self.tracks[self.index]))
                return
            except pygame.error:
                self.index = (self.index + 1) % len(self.tracks)
        self.available = False
