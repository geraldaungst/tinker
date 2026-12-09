#!/usr/bin/env python3
"""
limits.py

Description:  Config file containing user interface limits.

This file includes arbitrary caps on pile count, pile size, and maximum take size. Those limits
will not be controlled in the interface.

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""


# Value Caps
# The values below are arbitrary caps on pile count, pile size, the maximum take size, and player name length.
# Minimum size for the first three is 1 and does not have a defined constant.
# The caps are based on pedagogical and UI considerations. They keep the game interface manageable
# while allowing room for users to explore various combinations of rules with relative freedom.

PILE_COUNT_MAX: int = 6
PILE_SIZE_MAX: int = 40
TAKE_SIZE_MAX: int = 9
PLAYER_NAME_LENGTH_MAX: int = 20
