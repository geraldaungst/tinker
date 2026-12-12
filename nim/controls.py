#!/usr/bin/env python3
"""
controls.py

Description: Contains the code and presets for Nim rules control panel

About this file: written by Gerald Aungst and coached by Claude (an AI
model made by Anthropic). See "Who wrote the code" in README.md.
"""
from collections import namedtuple, OrderedDict
import limits

# Preset Table
TAKE_1_2: str = "take_1_or_2"
TAKE_1_2_3: str = "take_1_2_or_3"
THREE_PILES: str = "three_piles"
LAST_LOSES: str = "last_move_loses"

# The namedtuple is so that PRESETS[preset_name].start_piles can be referenced by name instead of index
# Expected types are:
#    start_piles: tuple[int, ...]
#    allowed_takes: frozenset[int] | None
#    misere: bool
Rules = namedtuple("Rules", ['start_piles', 'allowed_takes', 'misere'])

PRESETS = OrderedDict((
    (TAKE_1_2, Rules((15,), frozenset({1, 2}), False)),
    (TAKE_1_2_3, Rules((21,), frozenset({1, 2, 3}), False)),
    (THREE_PILES, Rules((3, 4, 5), None, False)),
    (LAST_LOSES, Rules((21,), frozenset({1, 2, 3}), True)),
))

PRESET_BUTTON_LABELS = OrderedDict((
    (TAKE_1_2, "Take 1 or 2"),
    (TAKE_1_2_3, "Take 1 2 or 3"),
    (THREE_PILES, "3 Piles"),
    (LAST_LOSES, "Last Move Loses")
))

PRESET_INDICES = {key: i for i, key in enumerate(PRESET_BUTTON_LABELS, 1)}

# This namedtuple provides a structure for the misère controls stored in ENDINGS
# Expected types are:
#     misere: bool
#     label: str
Ending = namedtuple("Ending", ['misere', 'label'])

ENDINGS = OrderedDict((
    ("normal", Ending(False, "Last move wins")),
    ("misere", Ending(True, "Last move loses")),
))

CUSTOM = "custom"   # tile ID for the custom button
CUSTOM_LABEL = "Custom Rules"   # User-facing label for the custom tile

NO_LIMIT = "no_limit"   # tile ID for the No Limit button
NO_LIMIT_LABEL = "No Limit"  # User-facing label for the No Limit button

# Define the defaults
DEFAULT_PRESET = TAKE_1_2
DEFAULT_PILE_SIZE = 10
PLAYER_NAMES: tuple[str, str] = ("Player 1", "Player 2")
PLACEHOLDER_NAME: str = "Your name"


def try_parse_int(text: str) -> int | None:
    # Converts a string into an int; returns None if the string cannot be converted
    try:
        return int(text)
    except ValueError:
        return None


def matching_preset(start_piles: list[int], allowed_takes: set[int] | None, misere: bool) -> str | None:
    """matching_preset returns which preset (if any) matches the rules provided. None means there is no matching
    preset. Expects rules that have already passed validate_rules()."""
    for preset_code, preset in PRESETS.items():
        preset_piles = list(preset.start_piles)
        allowed = preset.allowed_takes
        preset_takes = allowed if allowed is None else set(allowed)
        preset_misere = preset.misere
        if (preset_piles == start_piles and
            preset_takes == allowed_takes and
            preset_misere == misere
        ):
            return preset_code
    return None


def next_take_set(current: set[int] | None, tapped: int | None) -> set[int] | None:
    if tapped is None:
        return None
    if current is None:
        return {tapped}

    if tapped in current:
        new_takes = current - {tapped}
        return new_takes if new_takes else None
    return current | {tapped}


def next_pile_list(current: list[int], target: int) -> list[int]:
    """Builds a new pile list: a list of ints defining pile sizes given a new target pile count.

    Parameters:
        current: list of pile sizes from the current game state.
        target: target number of piles to return.

    Minimum pile count is always 1, maximum is defined in limits.py by PILE_COUNT_MAX.
    Target pile count outside of this range is clamped. Target value that is not an int raises a TypeError.
    All modifications are made on a copy of the current list.
    The modified list is returned, the original is untouched.
    When the target increases the pile count, new piles (size = DEFAULT_PILE_SIZE) are added at the end of the list
    When the target decreases the pile count, piles are removed from the end of the list.
    """
    pile_list = current.copy()
    if type(target) is not int:
        raise TypeError("target pile count must be an integer")
    # Clamp target value within bounds set by limits.py
    target = max(1, min(target, limits.PILE_COUNT_MAX))

    # Create the new list by extending with default pile size, or stripping the end of the list
    # diff == 0 means the target size is the current size, so the list is left untouched
    diff = target - len(pile_list)
    if diff > 0:
        pile_list.extend([DEFAULT_PILE_SIZE] * diff)
    elif diff < 0:
        del pile_list[diff:]
    return pile_list


def replace_pile_size(current: list[int], pile_index: int, target: int) -> list[int]:
    """Replaces a single pile size with a new pile size.

    Parameters:
        current: list of pile sizes from the current game state.
        pile_index: target pile to update.
        target: new pile size.

    Minimum pile size is always 1, maximum is defined in limits.py by PILE_SIZE_MAX.
    Target pile size outside of this range is clamped. Target value that is not an int raises a TypeError.
    Negative pile_index raises a ValueError, and pile_index at or beyond the number of piles raises an IndexError.
    All modifications are made on a copy of the current list.
    The modified list is returned, the original is untouched.
    """
    pile_list = current.copy()
    if any(type(param) is not int for param in (pile_index, target)):
        raise TypeError("pile index and pile size must be integers")
    if pile_index < 0:
        raise ValueError("Pile index cannot be negative")

    # Create the new list by updating the relevant pile list size
    if target < 1: target = 1
    if target > limits.PILE_SIZE_MAX: target = limits.PILE_SIZE_MAX
    pile_list[pile_index] = target
    return pile_list


def pile_size_visible(game_started: bool, panel_open: bool, preset_code: str | None) -> bool:
    if game_started:
        return False
    if panel_open:
        return True
    if preset_code is None:
        return True
    return False


def clean_player_name(player_index: int, name_text: str) -> str:
    if not (0 <= player_index < len(PLAYER_NAMES)):
        raise ValueError(f"Invalid player index: {player_index}. Must be between 0 and {len(PLAYER_NAMES)-1}")
    name_text = " ".join(name_text.split())  # strips leading and trailing whitespace, collapses consecutive spaces
    name_text = name_text.replace("'", "’")     # Replace straight apostrophe with typographical one
    if not name_text:
        # Replace an empty field with the default name for that slot
        name_text = PLAYER_NAMES[player_index]
    return name_text


def empty_if_default(player_index: int, name_text: str) -> str:
    if not (0 <= player_index < len(PLAYER_NAMES)):
        raise ValueError(f"Invalid player index: {player_index}. Must be between 0 and {len(PLAYER_NAMES)-1}")
    if name_text == PLAYER_NAMES[player_index]:
        return ""
    return name_text
