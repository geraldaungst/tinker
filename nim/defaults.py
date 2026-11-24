#!/usr/bin/env python3
"""
defaults.py

Description:  Config file containing default starting values for Nim game. All of these will eventually be
controlled with an interface on the web page.

This file also includes arbitrary caps on pile count, pile size, and maximum take size. Those values
will not be controlled in the interface.

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""


# Game Rules
START_PILES: tuple[int, ...] = (15,)
ALLOWED_TAKES: frozenset[int] | None = frozenset({1, 2})

# In standard Nim, the player taking the last counter wins the game. The misère rule reverses that so the last
# counter taken loses. A True value here means the misère rule is in effect. False means standard Nim rules apply.
MISERE: bool = False

# Default player names
PLAYER_NAMES: tuple[str, str] = ("Player 1", "Player 2")

# Value Caps
# The values below are arbitrary caps on pile count, pile size, and the maximum take size.
# Minimum size for each of these values is 1 and does not have a defined constant.
# The caps are based on pedagogical and UI considerations. They keep the game interface manageable
# while allowing room for users to explore various combinations of rules with relative freedom.

PILE_COUNT_MAX: int = 6
PILE_SIZE_MAX: int = 40
TAKE_SIZE_MAX: int = 9
