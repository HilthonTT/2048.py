import random

SIZE = 4
CELL = 6

def new_board():
    board = [[0] * SIZE for _ in range(SIZE)]
    add_random_tile(board)
    add_random_tile(board)
    return board

def add_random_tile(board: list[list[int]]):
    empty = [(r, c) for r in range(SIZE) for c in range(SIZE) if board[r][c] == 0]
    if empty:
        r, c = random.choice(empty)
        board[r][c] = 4 if random.random() < 0.1 else 2 # 90% a 2, 10% a 4

def print_board(board: list[list[int]], score):
    print(f"\nScore: {score}\n")
    line = "+" + ("-" * CELL + "+") * SIZE
    print(line)
    for row in board:
        cells = (f"{v if v else '.':^{CELL}}" for v in row)   # ^ = centered
        print("|" + "|".join(cells) + "|")
        print(line)
    print()
