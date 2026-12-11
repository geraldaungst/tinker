#!/usr/bin/env python3
"""
board.py

Description: Board-related functions

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""
# Global constants used for counters
ON_BOARD: str = "on_board"
SELECTED: str = "selected"
TAKEN: str = "taken"
LEGAL_STATES: set[str] = {ON_BOARD, SELECTED, TAKEN}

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


def replace_selected(board: list[list[str]], new_state: str) -> list[list[str]]:
    if new_state not in (ON_BOARD, TAKEN):
        raise ValueError(f"Invalid state: {new_state}")
    updated_board = [[new_state if counter == SELECTED else counter for counter in pile] for pile in board]
    return updated_board
