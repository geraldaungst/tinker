#!/usr/bin/env python3
"""
board.py

Description: Board-related functions
"""

# Global constants used for counters
ON_BOARD: str = "on_board"
SELECTED: str = "selected"
TAKEN: str = "taken"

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
