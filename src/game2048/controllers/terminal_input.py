from __future__ import annotations

import os
import sys

from game2048.controllers.game_controller import Command

if os.name == "nt":                     # Windows
    import msvcrt

    def get_key():
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):      # arrow keys send a prefix...
            ch = msvcrt.getwch()        # ...followed by a code
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(ch)
        return ch
else:                                   # Mac / Linux
    import select
    import termios
    import tty

    def _read_byte(fd: int) -> str:
        return os.read(fd, 1).decode("latin-1")

    def get_key():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)              # read keys right away, no Enter needed
            ch = _read_byte(fd)
            if ch == "\x1b":            # arrow keys send ESC [ A/B/C/D
                # A lone Esc press sends nothing after it: don't wait for more bytes.
                if not select.select([fd], [], [], 0.05)[0]:
                    return ch
                ch2 = _read_byte(fd)
                if ch2 not in ("[", "O"):
                    # Alt+key sends only ESC + key: reading a third byte would hang.
                    return None
                ch3 = _read_byte(fd)
                return {"A": "up", "B": "down", "C": "right", "D": "left"}.get(ch3)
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
    "u": Command.UNDO,
    "z": Command.UNDO,
    "q": Command.QUIT,
    "\x1b": Command.QUIT,
    "\x03": Command.QUIT,  # Ctrl+C arrives as a character in raw mode, not as KeyboardInterrupt
}

def read_command() -> Command | None:
    key = get_key()
    if key is None:
        return None
    return KEY_BINDINGS.get(key.lower() if len(key) == 1 else key)
