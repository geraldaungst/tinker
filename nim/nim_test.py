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


def test_constructor(start_position: list[int], expected_outcome: int) -> None:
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


def test_state_change(board_to_check: list[list[str]], which_pile: int, which_counter: int, new_state: str, expected_outcome: int) -> None:
    gameboard = None
    print(f"Testing state change to *{new_state}* for counter {which_counter} in pile {which_pile}")
    if expected_outcome == VALID:
        gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
        assert check_counts(gameboard) == check_counts(board_to_check)
        for pile in range(len(gameboard)):
            for counter in range(len(gameboard[pile])):
                if pile == which_pile and counter == which_counter:
                    assert gameboard[pile][counter] != board_to_check[pile][counter]
                else:
                    assert gameboard[pile][counter] == board_to_check[pile][counter]
    else:
        try:
            gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
            raise AssertionError("expected ValueError or IndexError for invalid new_state")
        except ValueError as e:
            print(f"  ** State change error: {e}\n")
        except IndexError as e:
            print(f"  ** State change error: {e}\n")
    print(f"  Result -> {gameboard}\n")


def main():
    start_positions = [([3, 2], VALID), ([4], VALID), ([3, 0, 5], INVALID), ([], INVALID), ([-2], INVALID)]
    for start_position, expected_outcome in start_positions:
        test_constructor(start_position, expected_outcome)

    state_changes = [([3, 2], (0, 0, TAKEN), VALID),
                     ([5], (0, 3, SELECTED), VALID),
                     ([5], (1, 2, TAKEN), INVALID),
                     ([4, 6], (1, 3, ON_BOARD), INVALID)
                     ]
    for start_position, state_change, expected_outcome in state_changes:
        board_to_change = board.construct_board(start_position)
        which_pile, which_counter, new_state = state_change
        test_state_change(board_to_change, which_pile, which_counter, new_state, expected_outcome)

if __name__ == '__main__':
    main()
