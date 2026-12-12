#!/usr/bin/env python3
"""
rules.py

Description: Rules-related functions for the Nim game

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""

from board import SELECTED, TAKEN, get_this_counter
from limits import PILE_COUNT_MAX, PILE_SIZE_MAX, TAKE_SIZE_MAX

# GLOBAL CONSTANTS
# Global refusal reason codes
REFUSAL_TOO_MANY: str = "too_many"
REFUSAL_WRONG_PILE: str = "wrong_pile"
REFUSAL_ZERO: str = "zero_counters"
REFUSAL_DISALLOWED: str = "disallowed_move"
REFUSAL_CODES: set[str] = {REFUSAL_TOO_MANY, REFUSAL_WRONG_PILE, REFUSAL_ZERO, REFUSAL_DISALLOWED}

# REFUSAL MESSAGES
REFUSAL_MESSAGE: dict[str, str] = {
    REFUSAL_TOO_MANY: "Too many counters selected.",
    REFUSAL_WRONG_PILE: "All counters must be selected from the same pile.",
    REFUSAL_ZERO: "You must select at least one counter. You may not skip your turn.",
    REFUSAL_DISALLOWED: 'Wrong number of counters. Open “How to play” to see how many counters you may take.'
}

STUCK_START_NOTICE: str = "Neither player has a legal move with these rules. Try different rules."

# CAP SIZE VALIDATION CODES
PILE_COUNT_TOO_SMALL: str = "pile_count_too_small"
PILE_COUNT_TOO_LARGE: str = "pile_count_too_large"
PILE_SIZE_TOO_SMALL: str = "pile_size_too_small"
PILE_SIZE_TOO_LARGE: str = "pile_size_too_large"
TAKE_TOO_SMALL: str = "take_too_small"
TAKE_TOO_LARGE: str = "take_too_large"
TAKE_SET_EMPTY: str = "take_set_empty"
CAP_CODES: set[str] = {PILE_COUNT_TOO_SMALL, PILE_COUNT_TOO_LARGE, PILE_SIZE_TOO_SMALL, PILE_SIZE_TOO_LARGE,
                       TAKE_TOO_SMALL, TAKE_TOO_LARGE, TAKE_SET_EMPTY}

# RULES INTRODUCTION TEXT
RULES_INTRO_TEXT: str = ('On your turn, select counters by clicking on them. Each group of counters is a pile. '
                         'Click or tap the “Take counters” button to take them off the board. '
                         'You may not skip your turn.')


def format_with_or(numbers: list[int] | set[int], joint_str: str) -> str:
    if not numbers:
        return ""

    items = sorted(numbers)
    if len(items) == 1:
        return str(items[0])

    head = joint_str.join(str(item) for item in items[:-1])
    return f"{head} or {items[-1]}"


def pluralize(number: int, word: str) -> str:
    return f"{word}{'' if number == 1 else 's'}"


def generate_goal_text(misere: bool) -> str:
    if misere:
        return "To win: Make the other player move last."
    return "To win: Make the last move."


def generate_rules_list(start_piles: list[int], allowed_takes: set[int] | None) -> list[str]:
    if allowed_takes == set():
        raise ValueError("The take rule cannot be empty")
    rules_list: list[str] = []
    if allowed_takes is None:
        rules_list.append("You must take 1 or more counters from a pile, including the whole pile.")
    else:
        sorted_takes = sorted(allowed_takes)
        # Using sum(allowed_takes) as the quantity value is a concise way to isolate {1} for
        # singular and all other sets for plural of "counter".
        rules_list.append(f"You must take {format_with_or(sorted_takes, ', ')} "
                          f"{pluralize(sum(allowed_takes), 'counter')}.")
    pile_count: int = len(start_piles)
    rules_list.append(f"This game has {pile_count} {'pile' if pile_count == 1 else 'piles'}.")
    if pile_count > 1:
        rules_list.append("You may only take counters from one pile.")
    return rules_list


def check_legal_selection(board: list[list[str]], which_pile: int, which_counter: int,
                          allowed_takes: set[int] | None) -> str | None:
    max_takes = max(allowed_takes) if allowed_takes is not None else None

    selections: list[int] = []
    for pile in board:
        selections.append(pile.count(SELECTED))  # generates a list of how many counters are selected in each pile

    selection_count = max(selections)  # The number of counters selected in a single pile
    if max_takes is not None and selection_count > max_takes:
        raise ValueError(
            f"Existing selection count {selection_count} exceeds max takes {max_takes}. This should not be possible.")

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
    if selection_count > 0 and selections.index(
        selection_count) != which_pile:
        return REFUSAL_WRONG_PILE  # Cannot select in multiple piles
    if max_takes is not None and selection_count + 1 > max_takes:
        return REFUSAL_TOO_MANY  # Cannot select any more
    # counters

    return None  # Otherwise, this is a legal selection


def check_legal_submission(board: list[list[str]], allowed_takes: set[int] | None) -> str | None:
    if allowed_takes == set():
        raise ValueError("The take rule cannot be empty")

    # We assume there are selections in only one pile, since the check_legal_selection() function prevents selecting in
    # multiple piles. Thus, the highest value in the list is the number of selected counters
    selection_count = max([pile.count(SELECTED) for pile in board])
    if selection_count == 0:
        return REFUSAL_ZERO  # Cannot skip a turn
    if allowed_takes is not None and selection_count not in allowed_takes:
        return REFUSAL_DISALLOWED  # Selection is not legal size
    return None


def winner(board: list[list[str]], last_mover: int, misere: bool) -> int | None:
    if last_mover not in (0, 1):
        raise ValueError("Invalid value for last_mover. Must be 0 or 1.")
    if any(SELECTED in pile for pile in board):  # No board should be sent with pending selections
        raise ValueError("Cannot check for winner with moves still pending. Must resolve selections first.")
    all_counters = sum(len(pile) for pile in board)
    taken_counters = sum(pile.count(TAKEN) for pile in board)
    if all_counters == taken_counters:  # Game is over
        # Return the winner's index depending on the last variant
        # Only 2-player versions of Nim are supported in this implementation
        return 1 - last_mover if misere else last_mover
    return None  # Game is not yet over, there is no winner


def game_started(board: list[list[str]]) -> bool:
    """game_started returns True if any counters have been taken from the board."""
    return any(TAKEN in pile for pile in board)


def validate_rules(start_piles: list[int], allowed_takes: set[int] | None, misere: bool) -> None:
    # First check that all inputs are the correct type
    if not isinstance(start_piles, list):
        raise TypeError("start_piles must be a list")
    # type(pile) is required here to reject a bool, because isinstance(True, int) would return True
    if any(type(pile) is not int for pile in start_piles):
        raise TypeError("start_piles must be a list of integers")
    if allowed_takes is not None and not isinstance(allowed_takes, set):
        raise TypeError("allowed_takes must be a set or None")
    # type(take) is required here to reject a bool
    if allowed_takes is not None and any(type(take) is not int for take in allowed_takes):
        raise TypeError("allowed_takes must be a set of integers")
    if not isinstance(misere, bool):
        raise TypeError("misere must be a boolean")

    # Now check that values of rules are within the cap set in limits.py
    cap_violations = []
    if len(start_piles) < 1:
        cap_violations.append(PILE_COUNT_TOO_SMALL)
    if len(start_piles) > PILE_COUNT_MAX:
        cap_violations.append(PILE_COUNT_TOO_LARGE)
    if allowed_takes is not None:
        if len(allowed_takes) == 0:
            cap_violations.append(TAKE_SET_EMPTY)
        if any(take < 1 for take in allowed_takes):
            cap_violations.append(TAKE_TOO_SMALL)
        if any(take > TAKE_SIZE_MAX for take in allowed_takes):
            cap_violations.append(TAKE_TOO_LARGE)
    if any(pile < 1 for pile in start_piles):
        cap_violations.append(PILE_SIZE_TOO_SMALL)
    if any(pile > PILE_SIZE_MAX for pile in start_piles):
        cap_violations.append(PILE_SIZE_TOO_LARGE)

    if cap_violations:
        raise ValueError(f"validate_rules returned {len(cap_violations)} errors.", cap_violations)
