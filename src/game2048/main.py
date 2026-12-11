import os
import sys

from game2048.game import print_board, new_board
from game2048.controllers.terminal_input import get_key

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
