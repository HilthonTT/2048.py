"""Terminal version: wires Model, View and Controller together."""

from __future__ import annotations

from game2048.controllers.game_controller import GameController
from game2048.controllers.terminal_input import read_command
from game2048.model.game import Game2048
from game2048.views.terminal_view import TerminalView


def main() -> None:
    model = Game2048()
    view = TerminalView()
    model.attach(view)
    controller = GameController(model)

    controller.start()
    try:
        while controller.running:
            controller.handle(read_command())
    except KeyboardInterrupt:
        pass
    print("\nThanks for playing!")


if __name__ == "__main__":
    main()
