#!/usr/bin/env python3
"""
gamedata.py

Description: Contains the GameData class definition

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""


from collections import namedtuple
import board
import rules
import controls

# The namedtuple is so that game end state can be referenced by name
# Expected types are:
#    winner: int | None; records player index
#    forfeited: bool | None; records whether the game ended by forfeit
GameEnding = namedtuple("GameEnding", ["winner", "forfeited"])


class GameData:
    def __init__(self, player_names: tuple[str, str] | list[str], start_piles: tuple[int, ...] | list[int],
                 allowed_takes: frozenset[int] | set[int] | None, misere: bool) -> None:
        self.player_names: list[str] = list(player_names)
        # Initial game starts with player index 0
        self.starter_index: int = 0
        # All remaining initial values are set by the self.reset method
        self.start_piles: list[int]
        self.allowed_takes: set[int] | None
        self.misere: bool
        self.current_player: int
        self.gameboard: list[list[str]]
        self.ending: GameEnding | None
        self.reset(start_piles, allowed_takes, misere)

    def reset(self, start_piles: tuple[int, ...] | list[int],
              allowed_takes: frozenset[int] | set[int] | None, misere: bool) -> None:
        """
        Resets the game state. This method is also called by __init__ since instantiation requires
        the same assignments as a reset.
        """
        self.start_piles = list(start_piles)
        # allowed_takes is set to None for Nim variations where players may take any number of counters in a pile
        # The guard here is because set(None) will raise a TypeError
        self.allowed_takes = set(allowed_takes) if allowed_takes is not None else None
        self.misere = misere
        self.current_player = self.starter_index
        self.ending = None
        self.gameboard = board.construct_board(self.start_piles)

    def whose_turn(self) -> str:
        return self.player_names[self.current_player]

    def new_game_starter(self) -> None:
        # Currently, the loser of the previous game starts the next game
        # Future iterations of this game may have other options for who starts
        if self.ending is None:
            # This means the method was called before a winner was determined
            raise ValueError("new_game_starter method called when game had no winner")
        self.starter_index = self.ending.winner if self.ending.forfeited else 1 - self.ending.winner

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

    def apply_take(self) -> None:
        """Applies take action to game state.

        Changes all SELECTED counters to TAKEN, then checks for a winner:
             - if game is over, logs it
             - if game is not over, flips the turn to the other player
        """
        if self.ending is not None:
            raise ValueError("Player should not be able to take counters after game ending is set")
        self.gameboard = board.replace_selected(self.gameboard, board.TAKEN)
        the_winner = rules.winner(self.gameboard, self.current_player, self.misere)
        if the_winner is not None:
            self.ending = GameEnding(winner=the_winner, forfeited=False)
        else:
            # Flip the turn to the next player if game is not over
            self.current_player = 1 - self.current_player

    def log_stuck_ending(self) -> None:
        if self.ending is not None:
            raise ValueError("Game ending should not yet be set when log_stuck_ending is called")
        if not self.is_stuck():
            raise ValueError("Stuck ending method called when game was not stuck")
        self.gameboard = board.replace_selected(self.gameboard, board.ON_BOARD)
        if self.misere:
            self.ending = GameEnding(winner=self.current_player, forfeited=False)    # In misere game, stuck player wins
        else:
            self.ending = GameEnding(winner=(1 - self.current_player), forfeited=False)

    def log_forfeit_ending(self) -> None:
        if self.ending is not None:
            raise ValueError("Game ending should not yet be set when log_forfeit_ending is called")
        self.gameboard = board.replace_selected(self.gameboard, board.ON_BOARD)
        self.ending = GameEnding(winner=(1 - self.current_player), forfeited=True)

    def set_player_name(self, player_index: int, player_name: str) -> None:
        if not (0 <= player_index < len(self.player_names)):
            raise ValueError(f"Invalid player index: {player_index}. Must be between 0 and "
                             f"{len(controls.PLAYER_NAMES) - 1}")
        self.player_names[player_index] = player_name
