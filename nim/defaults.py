#!/usr/bin/env python3
"""
defaults.py

Description:  Config file containing default starting values for Nim game. All of these will eventually be
controlled with an interface on the web page.
"""


# Game Rules
START_PILES: tuple[int, ...] = (15,)
ALLOWED_TAKES: frozenset[int] | None = frozenset({1, 2})

# In standard Nim, the player taking the last counter wins the game. The misère rule reverses that so the last
# counter taken loses. A True value here means the misère rule is in effect. False means standard Nim rules apply.
MISERE: bool = False

# Default player names
PLAYER_NAMES: tuple[str, str] = ("Player 1", "Player 2")
