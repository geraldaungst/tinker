"""Nim: the game's Python.

This file is for testing game logic in the console without the web interface.
"""

import board


def main():
    gameboard = board.construct_board([3, 2])
    print(gameboard)
    gameboard = board.construct_board([4])
    print(gameboard)
    gameboard = board.construct_board([])
    print(gameboard)
    gameboard = board.construct_board([-2])
    print(gameboard)

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    main()
