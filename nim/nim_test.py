"""Nim: the game's Python.

This file is for testing game logic in the console without the web interface.
"""

import board
import rules
from board import ON_BOARD, SELECTED, TAKEN
from rules import REFUSAL_CODES, REFUSAL_DISALLOWED, REFUSAL_MESSAGE, REFUSAL_TOO_MANY, REFUSAL_WRONG_PILE, REFUSAL_ZERO

# Define ANSI color codes
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"  # Resets the terminal back to default style

VALID = 1
INVALID = 0


def check_counts(board_to_check: list[list[str]]) -> list[int]:
    board_size = []
    for pile in board_to_check:
        board_size.append(len(pile))
    return board_size


def check_constructor(start_position: list[int], expected_outcome: int) -> None:
    gameboard = None  # Clears previous data from gameboard
    print(f"Constructing board from {start_position} | ", end="")
    if expected_outcome == VALID:
        gameboard = board.construct_board(start_position)
        assert check_counts(gameboard) == start_position
    else:
        try:
            gameboard = board.construct_board(start_position)
            raise AssertionError("expected ValueError for invalid start_position")
        except ValueError as e:
            print(f"{RED}  ** Board construction error: {e}{RESET} | ", end="")
    print(f"{BLUE}  Result -> {gameboard}{RESET}")


def check_state_change(board_to_check: list[list[str]], which_pile: int, which_counter: int, new_state: str,
                       expected: type | list[list[str]]) -> None:
    print(f"Board: {board_to_check} | ", end="")
    print(f"Testing state change to **{new_state}** for counter {which_counter} in pile {which_pile} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
            print(f"{YELLOW}  Result -> {gameboard}{RESET}\n")
        except expected as e:
            print(f"{RED}  ** State change error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified even though change_state raised an error"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
        assert gameboard == expected, "Game board dies not match expected outcome"
        assert board_copy == board_to_check, "Board was modified"

    print(f"{BLUE}  Result -> {gameboard}{RESET}")


def check_selection(board_to_check: list[list[str]], which_pile: int, which_counter: int,
                    allowed_takes: set[int] | None, expected: type | str | None) -> None:
    print(f"Board: {board_to_check}, Selecting pile {which_pile}, counter {which_counter} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = rules.check_legal_selection(board_to_check, which_pile, which_counter, allowed_takes)
            print(f"{BLUE}  Result -> {legal}{RESET}")
        except expected as e:
            print(f"{RED}  ** Legal selection error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.check_legal_selection(board_to_check, which_pile, which_counter,
                                           allowed_takes) == expected, ("check_legal_selection did not return expected "
                                                                        "result")
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_submission(board_to_check: list[list[str]], allowed_takes: set[int] | None,
                     expected: type | str | None) -> None:
    print(f"Board: {board_to_check} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = rules.check_legal_submission(board_to_check, allowed_takes)
            print(f"{BLUE}  Result -> {legal}{RESET}")
        except expected as e:
            print(f"{RED}  ** Legal submission error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.check_legal_submission(board_to_check,
                                            allowed_takes) == expected, ("check_legal_submission did not return "
                                                                         "expected result")
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_winner(board_to_check: list[list[str]], last_mover: int, misere: bool, expected: type | int) -> None:
    print(f"Board: {board_to_check} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            winner = rules.winner(board_to_check, last_mover, misere)
            print(f"{BLUE}  Result -> {winner}{RESET}")
        except expected as e:
            print(f"{RED}  ** Winner error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.winner(board_to_check, last_mover, misere) == expected, "winner did not return expected result"
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_rules_text(start_piles: list[int], allowed_takes: set[int] | None, misere: bool,
                     present: list[str], absent: list[str]) -> None:
    """Check generated rules text for key phrases, not whole sentences, so rewording does not break the test."""
    lines = rules.generate_rules_list(start_piles, allowed_takes, misere)
    situation = f"piles={start_piles}, takes={allowed_takes}, misere={misere}"
    for fragment in present:
        assert any(
            fragment in line for line in lines), f"'{fragment}' is missing from the rules for {situation}: {lines}"
    for fragment in absent:
        assert not any(
            fragment in line for line in lines), f"'{fragment}' should not appear in the rules for {situation}: {lines}"
    print(f"Rules text OK for {situation}")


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
    # Test check_legal_selection
    # -----------------------
    cases = [
        # Basic legality
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, None),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
        ([[ON_BOARD], [ON_BOARD], [ON_BOARD]], (2, 0), {1}, None),

        # Take limit
        ([[SELECTED, ON_BOARD, ON_BOARD]], (0, 1), {1, 2}, None),
        ([[SELECTED, SELECTED, ON_BOARD]], (0, 2), {1, 2}, REFUSAL_TOO_MANY),
        ([[ON_BOARD, ON_BOARD]], (0, 0), {1}, None),
        ([[SELECTED, ON_BOARD]], (0, 1), {1}, REFUSAL_TOO_MANY),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {2, 3}, None),
        ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], (0, 2), None, None),

        # Single-pile rule
        ([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, REFUSAL_WRONG_PILE),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {1, 2}, REFUSAL_WRONG_PILE),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (1, 1), {1, 2}, None),

        # Single-pile precedence over take limit
        ([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 1), {1}, REFUSAL_WRONG_PILE),

        # Counter state
        ([[SELECTED, ON_BOARD]], (0, 0), {1, 2}, ValueError),
        ([[TAKEN, ON_BOARD]], (0, 0), {1, 2}, ValueError),
        ([[TAKEN, ON_BOARD, SELECTED]], (0, 1), {1, 2}, None),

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
        check_selection(starting_board, which_pile, which_counter, allowed_takes, expected)

    # -----------------------
    # Test check_legal_submission
    # -----------------------
    cases = [
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], None, REFUSAL_ZERO),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], {1, 2}, REFUSAL_ZERO),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], set(), ValueError),
        ([[SELECTED, ON_BOARD, ON_BOARD]], {1, 2}, None),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], None, None),
        ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], {1, 3, 4}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, TAKEN, ON_BOARD]], {1, 2}, None),
        ([[ON_BOARD, SELECTED, TAKEN, ON_BOARD]], {2, 3}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
        ([[TAKEN, ON_BOARD], [SELECTED, SELECTED, TAKEN]], {1, 2}, None),
        ([[TAKEN, ON_BOARD], [SELECTED, ON_BOARD, TAKEN]], {2, 3}, REFUSAL_DISALLOWED),
    ]

    for starting_board, allowed_takes, expected in cases:
        check_submission(starting_board, allowed_takes, expected)

    # -----------------------
    # Test winner
    # -----------------------
    cases = [
        ([[TAKEN, TAKEN, TAKEN]], 0, False, 0),
        ([[TAKEN, TAKEN, TAKEN]], 1, False, 1),
        ([[TAKEN, TAKEN, TAKEN]], 0, True, 1),
        ([[TAKEN, TAKEN, TAKEN]], 1, True, 0),
        ([[TAKEN, TAKEN, TAKEN]], 2, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN]], 100, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN]], -1, False, ValueError),
        ([[SELECTED, TAKEN, TAKEN]], 0, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN]], 1, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN], [TAKEN, TAKEN, TAKEN]], 1, False, ValueError),
        ([[TAKEN, TAKEN, ON_BOARD]], 1, False, None),
        ([[TAKEN, TAKEN, ON_BOARD]], 0, True, None),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, False, 0),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, False, 1),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, True, 1),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, True, 0),
        ([[TAKEN, TAKEN], [ON_BOARD, TAKEN]], 0, False, None),
        ([[TAKEN, ON_BOARD], [TAKEN, TAKEN]], 0, False, None),
    ]

    for starting_board, last_mover, misere, expected in cases:
        check_winner(starting_board, last_mover, misere, expected)

    # -----------------------
    # Check that all refusal codes have a message
    # -----------------------
    for refusal_code in REFUSAL_CODES:
        assert refusal_code in REFUSAL_MESSAGE, f"{refusal_code} not in REFUSAL MESSAGE"
    print("All refusal codes have a corresponding message.")

    # -----------------------
    # Check rules generation is accurate
    # -----------------------
    # Cases are (start_piles, allowed_takes, misere, phrases that must appear, phrases that must not appear).
    # Each case targets one branch of generate_rules_list.
    cases = [
        # Pile count: singular and plural, and the same-pile line only when there are several piles
        ([10], {1, 2}, False, ["has 1 pile."], ["piles", "one pile"]),
        ([3, 4, 5], {1, 2}, False, ["has 3 piles.", "one pile"], []),
        ([3, 4, 5], None, False, ["one pile"], []),

        # Take list: wording, plural only for {1}, sorted order, and the separator for 2 and 3+ numbers
        ([10], {1, 2}, False, ["1 or 2 counters"], []),
        ([10], {1}, False, ["1 counter"], ["1 counters"]),
        ([10], {2}, False, ["2 counters"], ["2 counter "]),
        ([10], {1, 3, 4}, False, ["1, 3 or 4 counters"], []),
        ([10], {9, 2, 5, 7}, False, ["2, 5, 7 or 9 counters"], []),
        ([10], None, False, ["1 or more counters"], ["or 2"]),

        # Normal play versus misère
        ([10], {1, 2}, False, ["wins"], ["loses"]),
        ([10], {1, 2}, True, ["loses"], ["wins"]),
    ]

    for start_piles, allowed_takes, misere, present, absent in cases:
        check_rules_text(start_piles, allowed_takes, misere, present, absent)

    # An empty take set is a programming error and must raise, not produce text
    try:
        rules.generate_rules_list([10], set(), False)
    except ValueError as e:
        print(f"{RED}  ** Rules generation error: {e}{RESET}")
    else:
        raise AssertionError("expected ValueError for an empty take set")

    print("\n***************\nAll tests passed!\n***************")


if __name__ == '__main__':
    main()
