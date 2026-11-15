#!/usr/bin/env python3
"""
rules.py

Description: Rules-related functions for the Nim game
"""

from board import (
    REFUSAL_DISALLOWED,
    REFUSAL_TOO_MANY,
    REFUSAL_WRONG_PILE,
    REFUSAL_ZERO,
    SELECTED,
    TAKEN,
)

# GLOBAL CONSTANTS
# Game Rules
# These will eventually be replaced by onscreen controls, but are hardcoded for now
START_PILES: list[int] = [3]
ALLOWED_TAKES: set[int] | None = {1, 2}
MISERE: bool = False  # True indicates that taking the last counter loses the game instead of winning

# REFUSAL MESSAGES
REFUSAL_MESSAGE: dict[str, str] = {
    REFUSAL_TOO_MANY: "Too many counters selected.",
    REFUSAL_WRONG_PILE: "All counters must be selected from the same pile.",
    REFUSAL_ZERO: "You must select at least one counter. You may not skip your turn.",
    REFUSAL_DISALLOWED: "Wrong number of counters. Check the rules section for how many counters you may take."
}

# RULES INTRODUCTION TEXT
RULES_INTRO_TEXT: str = ('Nim is a two-player strategy game. On your turn, you will select counters in a pile by '
                         'clicking on them according to the rules listed here. Each group of counters is a '
                         'pile. Click or tap the "Take counters" button to take them off the board. You may not skip '
                         'your turn.')


def generate_rules_list(start_piles: list[int], allowed_takes: set[int] | None, misere: bool) -> list[str]:
    if allowed_takes == set():
        raise ValueError("The take rule cannot be empty")
    pile_count: int = len(start_piles)
    rules_list: list[str] = [f"This game has {pile_count} {'pile' if pile_count == 1 else 'piles'}."]
    if pile_count > 1:
        rules_list.append("You may only take counters from one pile.")
    if allowed_takes is None:
        rules_list.append("You must take 1 or more counters from a pile, including the whole pile.")
    else:
        sorted_takes = sorted(allowed_takes)
        takes_numbers = (
            ", ".join(map(str, sorted_takes[:-1])) +
            f" or {sorted_takes[-1]}"
            if len(sorted_takes) > 1
            else str(sorted_takes[0])
        )
        rules_list.append(f"You must take {takes_numbers} "
                          f"{'counter' if allowed_takes == {1} else 'counters'} "
                          f"on your turn.")
    rules_list.append(f"Whoever takes the last counter off the board {'loses' if misere else 'wins'}.")
    return rules_list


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
