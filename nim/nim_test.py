"""Nim: the game's Python.

This file is for testing game logic in the console without the web interface.
"""

from board import ON_BOARD, SELECTED, TAKEN
import board

VALID = 1
INVALID = 0

def check_counts(board_to_check: list[list[str]]) -> list[int]:
    board_size = []
    for pile in board_to_check:
        board_size.append(len(pile))
    return board_size


def check_constructor(start_position: list[int], expected_outcome: int) -> None:
    gameboard = None    # Clears previous data from gameboard
    print(f"Constructing board from {start_position}")
    if expected_outcome == VALID:
        gameboard = board.construct_board(start_position)
        assert check_counts(gameboard) == start_position
    else:
        try:
            gameboard = board.construct_board(start_position)
            raise AssertionError("expected ValueError for invalid start_position")
        except ValueError as e:
            print(f"  ** Board construction error: {e}\n")
    print(f"  Result -> {gameboard}\n")


def check_state_change(board_to_check: list[list[str]], which_pile: int, which_counter: int, new_state: str, expected: type | list[list[str]]) -> None:
    gameboard = None
    print(f"Board: {board_to_check}")
    print(f"Testing state change to **{new_state}** for counter {which_counter} in pile {which_pile}")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
            print(f"  Result -> {gameboard}\n")
        except expected as e:
            print(f"  ** State change error: {e}\n")
            assert board_copy == board_to_check, "Board was modified even though change_state raised an error"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
        assert gameboard == expected, "Game board dies not match expected outcome"
        assert board_copy == board_to_check, "Board was modified"

    print(f"  Result -> {gameboard}\n")


def main():

    # -----------------------
    # Test board constructor
    # -----------------------
    start_positions = [([3, 2], VALID), ([4], VALID), ([3, 0, 5], INVALID), ([], INVALID), ([-2], INVALID)]
    for start_position, expected in start_positions:
        check_constructor(start_position, expected)

    # -------------------------
    # Test counter state change
    # -------------------------
    cases = [([[ON_BOARD]], (0, 0, SELECTED), [[SELECTED]]),
             ([[ON_BOARD]], (0, 0, TAKEN), [[TAKEN]]),
             ([[ON_BOARD]], (0, 0, ON_BOARD), ValueError),
             ([[SELECTED]], (0, 0, SELECTED), ValueError),
             ([[SELECTED]], (0, 0, TAKEN), [[TAKEN]]),
             ([[SELECTED]], (0, 0, ON_BOARD), [[ON_BOARD]]),
             ([[TAKEN]], (0, 0, SELECTED), ValueError),
             ([[TAKEN]], (0, 0, TAKEN), ValueError),
             ([[TAKEN]], (0, 0, ON_BOARD), ValueError),
             ([[ON_BOARD], [ON_BOARD]], (0, 0, SELECTED), [[SELECTED], [ON_BOARD]]),
             ([[ON_BOARD, ON_BOARD]], (0, 1, TAKEN), [[ON_BOARD, TAKEN]]),
             ([[ON_BOARD]], (1, 0, SELECTED), IndexError),
             ([[ON_BOARD]], (0, 0, "selcted"), ValueError),
             ([[ON_BOARD, SELECTED]], (0, -1, TAKEN), ValueError),
             ([[ON_BOARD, SELECTED], [SELECTED, TAKEN]], (-1, 0, TAKEN), ValueError),
             ([[SELECTED, TAKEN], [ON_BOARD, SELECTED]], (1, 2, SELECTED), IndexError)
             ]

    for starting_board, state_change, expected in cases:
        which_pile, which_counter, new_state = state_change
        check_state_change(starting_board, which_pile, which_counter, new_state, expected)

    # -----------------------
    # Test is_valid_selection
    # -----------------------
    cases =

    # -----------------------
    # TODO Test is_valid_submission
    # -----------------------


    print("\n-----\nAll tests passed!\n-----")

if __name__ == '__main__':
    main()
