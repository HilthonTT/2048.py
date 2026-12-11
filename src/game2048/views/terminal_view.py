from __future__ import annotations

import os
import sys
from typing import TextIO

from game2048.model.events import GameEvent, GameState, InvalidMove, StateChanged

RESET = "\033[0m"
CLEAR = "\033[H\033[2J"

# (background, foreground) as 256-colour codes, close to the original game.
TILE_COLOURS: dict[int, tuple[int, int]] = {
    0: (250, 250),
    2: (255, 238),
    4: (230, 238),
    8: (215, 231),
    16: (209, 231),
    32: (203, 231),
    64: (196, 231),
    128: (229, 238),
    256: (228, 238),
    512: (227, 238),
    1024: (221, 238),
    2048: (220, 238),
}
BIG_TILE = (93, 231)  # anything above 2048


def enable_ansi_on_windows() -> None:
    """Calling an empty system command turns on ANSI escape codes in the Windows console."""
    if os.name == "nt":
        os.system("")


class TerminalView:
    """Observer that renders the game as text."""

    def __init__(self, out: TextIO = sys.stdout, colour: bool = True, cell_width: int = 7) -> None:
        self.out = out
        self.colour = colour
        self.cell_width = cell_width
        self.message = ""
        self._last_state: GameState | None = None
        enable_ansi_on_windows()

    def on_event(self, event: GameEvent) -> None:
        if isinstance(event, InvalidMove):
            # An invalid move sends no StateChanged, so redraw the last board now
            # to show the message right away instead of after the next move.
            self.message = f"Can't move {event.direction.value}."
            if self._last_state is not None:
                self.render(self._last_state)
            self.message = ""
        elif isinstance(event, StateChanged):
            self._last_state = event.state
            self.render(event.state)
            self.message = ""

    def render(self, state: GameState) -> None:
        self.out.write(CLEAR if self.colour else "\n")
        self.out.write(self.to_text(state))
        self.out.flush()

    def to_text(self, state: GameState) -> str:
        w = self.cell_width
        lines = [
            f"  2048    Score: {state.score:<8} Best: {state.best_score:<8} Tile: {state.best_tile}",
            "",
        ]
        border = "  +" + ("-" * w + "+") * state.size
        lines.append(border)
        for row in state.board:
            pad = "  |" + "|".join(self._cell(v, " " * w) for v in row) + "|"
            text = "  |" + "|".join(self._cell(v, self._label(v).center(w)) for v in row) + "|"
            lines.extend([pad, text, pad, border])
        lines.append("")
        if state.over:
            undo = ", U to undo" if state.can_undo else ""
            lines.append(f"  GAME OVER!  Press R to play again{undo} or Q to quit.")
        elif state.won:
            lines.append(f"  You reached {state.target}! Keep going for a higher score.")
        if self.message:
            lines.append(f"  {self.message}")
        lines.append("  Arrows / WASD to move   U undo   R restart   Q quit")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _label(value: int) -> str:
        return str(value) if value else "."

    def _cell(self, value: int, text: str) -> str:
        if not self.colour:
            return text
        bg, fg = TILE_COLOURS.get(value, BIG_TILE)
        return f"\033[48;5;{bg}m\033[38;5;{fg}m\033[1m{text}{RESET}"
