"""Pygame version: wires Model, View and Controller together."""

from __future__ import annotations

import pygame

from game2048.controllers.game_controller import Command, GameController
from game2048.model import Game2048
from game2048.session import AutoSave, save_session, start_or_resume
from game2048.storage import load_best_score
from game2048.views.pygame_view import PygameView
from game2048.views.sound_view import MusicPlayer, PygamePlayer, SoundView

KEY_BINDINGS = {
    pygame.K_UP: Command.UP,
    pygame.K_DOWN: Command.DOWN,
    pygame.K_LEFT: Command.LEFT,
    pygame.K_RIGHT: Command.RIGHT,
    pygame.K_w: Command.UP,
    pygame.K_s: Command.DOWN,
    pygame.K_a: Command.LEFT,
    pygame.K_d: Command.RIGHT,
    pygame.K_k: Command.UP,
    pygame.K_j: Command.DOWN,
    pygame.K_h: Command.LEFT,
    pygame.K_l: Command.RIGHT,
    pygame.K_r: Command.RESTART,
    pygame.K_u: Command.UNDO,
    pygame.K_z: Command.UNDO,
    pygame.K_BACKSPACE: Command.UNDO,
    pygame.K_q: Command.QUIT,
    pygame.K_ESCAPE: Command.QUIT,
}

SWIPE_MIN_PIXELS = 30


class InputMapper:
    """Turns pygame events into commands: keys, plus mouse drags as swipes."""

    def __init__(self) -> None:
        self._drag_start: tuple[int, int] | None = None

    def to_command(self, event: pygame.event.Event) -> Command | None:
        if event.type == pygame.QUIT:
            return Command.QUIT
        if event.type == pygame.KEYDOWN:
            return KEY_BINDINGS.get(event.key)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._drag_start = event.pos
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._drag_start:
            (x1, y1), (x2, y2) = self._drag_start, event.pos
            self._drag_start = None
            dx, dy = x2 - x1, y2 - y1
            if max(abs(dx), abs(dy)) < SWIPE_MIN_PIXELS:
                return None
            if abs(dx) > abs(dy):
                return Command.RIGHT if dx > 0 else Command.LEFT
            return Command.DOWN if dy > 0 else Command.UP
        return None


def to_command(event: pygame.event.Event) -> Command | None:
    """Key-only mapping, kept for callers that don't need swipes."""
    if event.type == pygame.QUIT:
        return Command.QUIT
    if event.type == pygame.KEYDOWN:
        return KEY_BINDINGS.get(event.key)
    return None


MUSIC_KEY = pygame.K_m  # music on/off
EFFECTS_KEY = pygame.K_n  # sound effects on/off
NEXT_TRACK_KEY = pygame.K_t


def main(
    size: int = 4,
    target: int = 2048,
    max_frames: int | None = None,
    save: bool = True,
    sound: bool = True,
    music: bool = True,
) -> None:
    pygame.init()
    pygame.display.set_caption(str(target))

    model = Game2048(size=size, target=target, best_score=load_best_score(size) if save else 0)
    tile_size = 100 if size <= 5 else max(56, 500 // size)  # keep big boards on screen
    view = PygameView(pygame.Surface((1, 1)), tile_size=tile_size)
    view.screen = pygame.display.set_mode(view.window_size(size))
    model.attach(view)
    player = PygamePlayer(muted=not sound)
    model.attach(SoundView(player))
    music_player = MusicPlayer(
        muted=not (sound and music), on_track=lambda title: view.show_notice(f"Now playing: {title}")
    )
    music_player.start()
    controller = GameController(model)
    if save:
        start_or_resume(model, controller)
        model.attach(AutoSave(model))
    else:
        controller.start()
    mapper = InputMapper()

    clock = pygame.time.Clock()
    frames = 0
    try:
        while controller.running:
            for event in pygame.event.get():
                music_player.on_pygame_event(event)
                # Sound settings belong to the views, not the game: no command.
                if event.type == pygame.KEYDOWN and event.key == MUSIC_KEY:
                    music_player.toggle_mute()
                    continue
                if event.type == pygame.KEYDOWN and event.key == EFFECTS_KEY:
                    player.toggle_mute()
                    continue
                if event.type == pygame.KEYDOWN and event.key == NEXT_TRACK_KEY:
                    music_player.next_track()
                    if music_player.muted and music_player.title:
                        view.show_notice(f"Next track: {music_player.title} (music is off)")
                    continue
                controller.handle(mapper.to_command(event))
            view.draw()
            pygame.display.flip()
            clock.tick(60)
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
    finally:
        if save:
            save_session(model)
        pygame.quit()


if __name__ == "__main__":
    main()
