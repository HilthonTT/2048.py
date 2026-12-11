"""Command line entry point: wires Model, View and Controller together."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from game2048.controllers.game_controller import GameController
from game2048.model.game import Game2048
from game2048.session import AutoSave, save_session, start_or_resume
from game2048.storage import load_best_score
from game2048.views.terminal_view import TerminalView


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="game2048", description="Play 2048.")
    parser.add_argument("--gui", action="store_true", help="play in a pygame window")
    parser.add_argument("--size", type=int, default=4, help="board size (default: 4)")
    parser.add_argument("--target", type=int, default=2048, help="tile needed to win (default: 2048)")
    parser.add_argument("--no-colour", action="store_true", help="plain text in the terminal")
    parser.add_argument("--mute", action="store_true", help="start the window version without any sound")
    parser.add_argument("--no-music", action="store_true", help="start the window version without music")
    args = parser.parse_args(argv)
    if not 2 <= args.size <= 8:
        parser.error("--size must be between 2 and 8")
    if args.target < 4 or args.target & (args.target - 1):
        parser.error("--target must be a power of two of at least 4")
    return args


def run_terminal(size: int = 4, target: int = 2048, colour: bool = True) -> None:
    from game2048.controllers.terminal_input import read_command

    model = Game2048(size=size, target=target, best_score=load_best_score(size))
    view = TerminalView(colour=colour)
    model.attach(view)
    controller = GameController(model)

    start_or_resume(model, controller)
    model.attach(AutoSave(model))
    try:
        while controller.running:
            controller.handle(read_command())
    except KeyboardInterrupt:
        pass
    finally:
        save_session(model)
    print("\nThanks for playing!")


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    if args.gui:
        try:
            from game2048 import main_pygame
        except ImportError:
            sys.exit('The window version needs pygame: pip install -e ".[gui]"')
        main_pygame.main(size=args.size, target=args.target, sound=not args.mute, music=not args.no_music)
    else:
        run_terminal(args.size, args.target, colour=not args.no_colour)


def main_gui() -> None:
    main([*sys.argv[1:], "--gui"])


if __name__ == "__main__":
    main()
