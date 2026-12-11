from __future__ import annotations

import pygame

from game2048.controllers.game_controller import Command, GameController
from game2048.model import Game2048
from game2048.views.pygame_view import PygameView

KEY_BINDINGS = {
    pygame.K_UP: Command.UP,
    pygame.K_DOWN: Command.DOWN,
    pygame.K_LEFT: Command.LEFT,
    pygame.K_RIGHT: Command.RIGHT,
    pygame.K_w: Command.UP,
    pygame.K_s: Command.DOWN,
    pygame.K_a: Command.LEFT,
    pygame.K_d: Command.RIGHT,
    pygame.K_r: Command.RESTART,
    pygame.K_q: Command.QUIT,
    pygame.K_ESCAPE: Command.QUIT,
}

def to_command(event: pygame.event.Event) -> Command | None:
    if event.type == pygame.QUIT:
        return Command.QUIT
    if event.type == pygame.KEYDOWN:
        return KEY_BINDINGS.get(event.key)
    return None

def main(size: int = 4, max_frames: int | None = None) -> None:
    pygame.init()
    pygame.display.set_caption("2048")

    model = Game2048(size=size)
    view = PygameView(pygame.display.set_mode((1, 1)))
    view.screen = pygame.display.set_mode(view.window_size(size))
    model.attach(view)
    controller = GameController(model)
    controller.start()

    clock = pygame.time.Clock()
    frames = 0
    while controller.running:
        for event in pygame.event.get():
            controller.handle(to_command(event))
        view.draw()
        pygame.display.flip()
        clock.tick(60)
        frames += 1
        if max_frames is not None and frames >= max_frames:
            break

    pygame.quit()

if __name__ == "__main__":
    main()
