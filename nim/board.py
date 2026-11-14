#!/usr/bin/env python3
"""
board.py

Description: Board-related functions
"""
# Global constants used for counters
ON_BOARD: str = "on_board"
SELECTED: str = "selected"
TAKEN: str = "taken"
LEGAL_STATES: set[str] = {ON_BOARD, SELECTED, TAKEN}

# Global refusal reason codes
REFUSAL_CODES: set[str] = {}
REFUSAL_TOO_MANY: str = "too_many"
REFUSAL_WRONG_PILE: str = "wrong_pile"
REFUSAL_ZERO: str = "zero_counters"
REFUSAL_DISALLOWED: str = "disallowed_move"
REFUSAL_CODES: set[str] = {REFUSAL_TOO_MANY, REFUSAL_WRONG_PILE, REFUSAL_ZERO, REFUSAL_DISALLOWED}

def get_this_counter(board: list[list[str]], which_pile: int, which_counter: int) -> str:
    if which_pile < 0:
        raise ValueError("Pile index cannot be negative")
    if which_counter < 0:
        raise ValueError("Counter index cannot be negative")
    return board[which_pile][which_counter]


def construct_board(start_piles: list[int]) -> list[list[str]]:
    board = []  # Board begins as an empty list
    if not start_piles:
        raise ValueError("There must be at least one pile")
    for pile in start_piles:
        if pile <= 0:
            raise ValueError("Pile must have more than 0 counters")
        this_pile = [ON_BOARD for _ in range(pile)]  # pile is a list; all counters begin on the board
        board.append(this_pile)
    return board


def change_state(board: list[list[str]], which_pile: int, which_counter: int, new_state: str) -> list[list[str]]:
    if new_state not in LEGAL_STATES:
        raise ValueError(f"Invalid state: {new_state}")

    this_counter = get_this_counter(board, which_pile, which_counter)
    if this_counter == TAKEN:
        raise ValueError("This counter has already been taken from the board")
    if this_counter == new_state:
        raise ValueError("Counter new_state must be different from its current state")

    new_board = [pile.copy() for pile in board]
    new_board[which_pile][which_counter] = new_state
    return new_board


def check_legal_selection(board: list[list[str]], which_pile: int, which_counter: int, allowed_takes: set[int] | None) -> str | None:
    max_takes = max(allowed_takes) if allowed_takes is not None else None

    selections: list[int] = []
    for pile in board:
        selections.append(pile.count(SELECTED)) # generates a list of how many counters are selected in each pile

    selection_count = max(selections)   # The number of counters selected in a single pile
    if max_takes is not None and selection_count > max_takes:
        raise ValueError(f"Existing selection count {selection_count} exceeds max takes {max_takes}. This should not be possible.")

    # This implementation of Nim does not allow selection from multiple piles
    # Moore's k-Nim, Exact k-Nim, and Wythoff's Game cannot be played in this engine
    # Therefore, any state with selections in multiple piles raises an exception
    if selection_count != sum(selections):
        raise ValueError("Board has existing selections in more than one pile. This should not be possible.")

    this_counter = get_this_counter(board, which_pile, which_counter)
    if this_counter == TAKEN:
        raise ValueError("Cannot select a counter not on the board")
    if this_counter == SELECTED:
        raise ValueError("Cannot select a counter that is already selected")
    if selection_count > 0 and selections.index(selection_count) != which_pile: return REFUSAL_WRONG_PILE    # Cannot select in multiple piles
    if max_takes is not None and selection_count + 1 > max_takes: return REFUSAL_TOO_MANY    # Cannot select any more counters

    return None     # Otherwise, this is a legal selection


def check_legal_submission(board: list[list[str]], allowed_takes: set[int] | None) -> str | None:
    if allowed_takes == set():
        raise ValueError("The take rule cannot be empty")
    selections: list[int] = []
    for pile in board:
        selections.append(pile.count(SELECTED))     # generates a list of how many counters are selected in each pile

    # We assume there are selections in only one pile, since the check_legal_selection() function prevents selecting in
    # multiple piles. Thus, the highest value in the list is the number of selected counters
    selection_count = max(selections)
    if selection_count == 0: return REFUSAL_ZERO   # Cannot skip a turn
    if allowed_takes is not None and selection_count not in allowed_takes: return REFUSAL_DISALLOWED # Selection is not legal size
    return None


def winner(board: list[list[str]], last_mover: int, misere: bool) -> int | None:
    if last_mover not in (0, 1):
        raise ValueError("Invalid value for last_mover. Must be 0 or 1.")
    if any(SELECTED in pile for pile in board):    # No board should be sent with pending selections
        raise ValueError("Cannot check for winner with moves still pending. Must resolve selections first.")
    all_counters = sum(len(pile) for pile in board)
    taken_counters = sum(pile.count(TAKEN) for pile in board)
    if all_counters == taken_counters:  # Game is over
        # Return the winner's index depending on the last variant
        # Only 2-player versions of Nim are supported in this implementation
        return 1 - last_mover if misere else last_mover
    return None # Game is not yet over, there is no winner
