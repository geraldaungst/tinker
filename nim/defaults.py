#!/usr/bin/env python3
"""
defaults.py

Description:  Config file containing default starting values for Nim game. All of these will eventually be
controlled with an interface on the web page.
"""


# Game Rules
# During testing, values here may vary from the code specification
START_PILES: tuple[int, ...] = (3, 4, 5)    # Temporary for testing
ALLOWED_TAKES: frozenset[int] | None = frozenset({1, 2, 3, 4})   # Temporary for testing

# In standard Nim, the player taking the last counter wins the game. The misére rule reverses that so the last
# counter taken loses. A True value here means the misére rule is in effect. False means standard Nim rules apply.
MISERE: bool = False

# Default player names
PLAYER_NAMES: tuple[str, str] = ("Player 1", "Player 2")
