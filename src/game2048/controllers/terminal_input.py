from __future__ import annotations

import os
import sys

from game2048.controllers.base import Command

if os.name == "nt":                     # Windows
    import msvcrt

    def get_key():
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):      # arrow keys send a prefix...
            ch = msvcrt.getwch()        # ...followed by a code
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(ch)
        return ch
else:                                   # Mac / Linux
    import termios
    import tty

    def get_key():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)              # read keys right away, no Enter needed
            ch = sys.stdin.read(1)
            if ch == "\x1b":            # arrow keys send ESC [ A/B/C/D
                ch2 = sys.stdin.read(1)
                ch3 = sys.stdin.read(1)
                if ch2 == "[":
                    return {"A": "up", "B": "down", "C": "right", "D": "left"}.get(ch3)
                return None
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)   # always restore the terminal

KEY_BINDINGS: dict[str, Command] = {
    "up": Command.UP,
    "down": Command.DOWN,
    "left": Command.LEFT,
    "right": Command.RIGHT,
    # WASD and vim keys as alternatives
    "w": Command.UP,
    "s": Command.DOWN,
    "a": Command.LEFT,
    "d": Command.RIGHT,
    "k": Command.UP,
    "j": Command.DOWN,
    "h": Command.LEFT,
    "l": Command.RIGHT,
    "r": Command.RESTART,
    "q": Command.QUIT,
    "\x1b": Command.QUIT,
}

def read_command() -> Command | None:
    key = get_key()
    if key is None:
        return None
    return KEY_BINDINGS.get(key.lower() if len(key) == 1 else key)
