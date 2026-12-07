#!/usr/bin/env python3
"""
gamedata.py

Description: Contains the GameData class definition

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""


import board
import rules


class GameData:
    def __init__(self, player_names: tuple[str, str] | list[str], start_piles: tuple[int, ...] | list[int],
                 allowed_takes: frozenset[int] | set[int] | None, misere: bool) -> None:
        # All initial values are set by the self.reset method
        self.player_names: list[str]
        self.start_piles: list[int]
        self.allowed_takes: set[int] | None
        self.misere: bool
        self.current_player: int
        self.gameboard: list[list[str]]
        self.reset(player_names, start_piles, allowed_takes, misere)

    def reset(self, player_names: tuple[str, str] | list[str], start_piles: tuple[int, ...] | list[int],
              allowed_takes: frozenset[int] | set[int] | None, misere: bool) -> None:
        """
        Resets the game state. This method is also called by __init__ since instantiation requires
        the same assignments as a reset.
        """
        self.player_names = list(player_names)
        self.start_piles = list(start_piles)
        # allowed_takes is set to None for Nim variations where players may take any number of counters in a pile
        # The guard here is because set(None) will raise a TypeError
        self.allowed_takes = set(allowed_takes) if allowed_takes is not None else None
        self.misere = misere
        self.current_player = 0
        self.gameboard = board.construct_board(self.start_piles)

    def whose_turn(self) -> str:
        return self.player_names[self.current_player]

    def new_game_player_list(self) -> list[str]:
        # Currently, the loser of the previous game starts the next game
        # Future iterations of this game may have other options for who starts
        preselection_board = [[board.ON_BOARD if counter == board.SELECTED else counter for counter in pile]
                              for pile in self.gameboard]
        the_winner = rules.winner(preselection_board, self.current_player, self.misere)
        if the_winner is None:
            # This means current player is forfeiting since game is not over
            # Forfeiting player loses, but also gives up the right to go first in the next game
            return [self.player_names[1 - self.current_player], self.player_names[self.current_player]]
        return [self.player_names[1 - the_winner], self.player_names[the_winner]]

    def is_stuck(self) -> bool:
        # Checks for a stuck game state where counters remain but no player can make a move.
        # Specifically: checks for a state where the largest pile is smaller than the smallest allowed take
        piles: list[int] = []
        for pile in self.gameboard:
            piles.append(pile.count(board.SELECTED) + pile.count(board.ON_BOARD))
        largest_pile = max(piles)
        if largest_pile == 0:
            return False    # Game is not stuck when no counters remain; game is over instead
        # self.allowed_takes == None means no limit, so any number is a valid take.
        # 0 is always smaller than any positive pile size in that case.
        smallest_take = min(self.allowed_takes) if self.allowed_takes else 0
        return largest_pile < smallest_take
