import os
import sys

from game2048.game import print_board, new_board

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

def clear():
    import subprocess
    subprocess.call("cls" if os.name == "nt" else "clear", shell=True)

board = new_board()
score = 0

def main() -> None:
   clear()
   print_board(board, score)
   print("Arrow keys to move, q to quit")

   while True:
        k = get_key()
        if k in ("q", "Q"):
            break
        elif k == "left":
            print("TODO: move left")
            pass
        elif k == "right":
            print("TODO: move right")
            pass
        elif k == "up":
            print("TODO: move up")
            pass
        elif k == "down":
            print("TODO: move down")
            pass

if __name__ == "__main__":
    main()
