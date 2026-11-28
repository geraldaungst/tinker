#!/usr/bin/env python3
"""
controls.py

Description: Contains the code and presets for Nim rules control panel
"""
from collections import namedtuple, OrderedDict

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

CUSTOM = "custom"   # tile ID for the custom button
CUSTOM_LABEL = "Custom Rules"   # User-facing label for the custom tile

# Define the default preset; replaces individual default rules in defaults.py
DEFAULT_PRESET = TAKE_1_2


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
