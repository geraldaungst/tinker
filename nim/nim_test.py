"""Nim: the game's Python.

This file is for testing game logic in the console without the web interface.
"""

import board

def check_counts(board_to_check: list[list[int]]) -> list[int]:
    board_size = []
    for pile in board_to_check:
        board_size.append(len(pile))
    return board_size


def main():
    start_positions = [[3, 2], [4], [], [-2]]

    for start_position in start_positions:
        print(f"Constructing board from {start_position}")
        try:
            gameboard = board.construct_board(start_position)
            if check_counts(gameboard) != start_position:
                raise ValueError("Board as returned does not match starting position definition")
        except ValueError as e:
            print(f"  ** Board construction error: {e}\n")
        else:
            print(f"  Result -> {gameboard}\n")


if __name__ == '__main__':
    main()
