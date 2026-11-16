#!/usr/bin/env python3
"""
gamedata.py

Description: Contains the GameData class definition
"""


import board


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
