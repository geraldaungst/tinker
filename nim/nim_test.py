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


def check_is_legal_selection(board_to_check: list[list[str]], which_pile: int, which_counter: int, allowed_takes: set[int] | None, expected: type | bool) -> None:
    print(f"Board: {board_to_check}, Selecting pile {which_pile}, counter {which_counter}")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = board.is_legal_selection(board_to_check, which_pile, which_counter, allowed_takes)
            print(f"  Result -> {legal}\n")
        except expected as e:
            print(f"  ** Legal selection error: {e}\n")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert board.is_legal_selection(board_to_check, which_pile, which_counter, allowed_takes) == expected, "is_legal_selection did not return expected result"
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"  Result -> {expected}\n")


def check_is_legal_submission(board_to_check: list[list[str]], allowed_takes: set[int] | None, expected: type | bool) -> None:
    print(f"Board: {board_to_check}")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = board.is_legal_submission(board_to_check, allowed_takes)
            print(f"  Result -> {legal}\n")
        except expected as e:
            print(f"  ** Legal submission error: {e}\n")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert board.is_legal_submission(board_to_check, allowed_takes) == expected, "is_legal_submission did not return expected result"
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"  Result -> {expected}\n")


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
    # Test is_legal_selection
    # -----------------------
    cases = [
        # Basic legality
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, True),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, True),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, True),
        ([[ON_BOARD], [ON_BOARD], [ON_BOARD]], (2, 0), {1}, True),

        # Take limit
        ([[SELECTED, ON_BOARD, ON_BOARD]], (0, 1), {1, 2}, True),
        ([[SELECTED, SELECTED, ON_BOARD]], (0, 2), {1, 2}, False),
        ([[ON_BOARD, ON_BOARD]], (0, 0), {1}, True),
        ([[SELECTED, ON_BOARD]], (0, 1), {1}, False),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {2, 3}, True),
        ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], (0, 2), None, True),

        # Single-pile rule
        ([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, False),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {1, 2}, False),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (1, 1), {1, 2}, True),

        # Counter state
        ([[SELECTED, ON_BOARD]], (0, 0), {1, 2}, False),
        ([[TAKEN, ON_BOARD]], (0, 0), {1, 2}, False),
        ([[TAKEN, ON_BOARD, SELECTED]], (0, 1), {1, 2}, True),

        # Corrupt board (selections in two piles, or too many selections total)
        ([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
        ([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {5}, ValueError),
        ([[SELECTED, TAKEN], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
        ([[SELECTED, ON_BOARD], [TAKEN, SELECTED]], (0, 2), {1}, ValueError),
        ([[SELECTED, SELECTED], [ON_BOARD, ON_BOARD]], (1, 0), {1}, ValueError),

        # Bad arguments
        ([[ON_BOARD]], (-1, 0), {1}, ValueError),
        ([[ON_BOARD]], (0, -1), {1}, ValueError),
        ([[ON_BOARD]], (1, 0), {1}, IndexError),
        ([[ON_BOARD]], (0, 1), {1}, IndexError),
        ([[ON_BOARD]], (0, 0), set(), ValueError),
    ]

    for starting_board, selection, allowed_takes, expected in cases:
        which_pile, which_counter = selection
        check_is_legal_selection(starting_board, which_pile, which_counter, allowed_takes, expected)


    # -----------------------
    # TODO Test is_legal_submission
    # -----------------------
    cases = [
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], None, False),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], {1, 2}, False),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], set(), ValueError),
        ([[SELECTED, ON_BOARD, ON_BOARD]], {1, 2}, True),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, False),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], None, True)
    ]

    for starting_board, allowed_takes, expected in cases:
        check_is_legal_submission(starting_board, allowed_takes, expected)

    print("\n-----\nAll tests passed!\n-----")

if __name__ == '__main__':
    main()
