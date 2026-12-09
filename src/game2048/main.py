from game2048.game import print_board, new_board


def main() -> None:
    board = new_board()
    score = 0
    print_board(board, score)


if __name__ == "__main__":
    main()
