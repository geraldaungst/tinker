"""Tests for controls.py.

About this file: written entirely by Claude (an AI model made by
Anthropic) at Gerald Aungst's request. Gerald decided the structure and
reviewed the result. The test cases are carried over from the earlier
nim_test.py, which Gerald wrote, except the empty_if_default() tests,
written when that function was added (2026-12-12). See "Who wrote the code" in
README.md.
"""

import unittest

import controls
import rules
from controls import ENDINGS, LAST_LOSES, TAKE_1_2, TAKE_1_2_3, THREE_PILES


class _ExpectedOrRaises:
    """The check shared by the tests below (a mixin: it has no tests of its own)."""

    def _check_call(self, function, arguments: tuple, expected: object) -> object:
        """Call function(*arguments) and check the outcome against `expected`.

        `expected` is the value the call must return, or an exception class when it must raise. Returns the result
        (None when the call raised), so a test can check more about it.
        """
        if isinstance(expected, type):
            with self.assertRaises(expected):
                function(*arguments)
            return None
        result = function(*arguments)
        self.assertEqual(result, expected)
        return result


class PresetTableTests(unittest.TestCase):
    """The PRESETS table holds rule sets that match themselves, obey the caps and differ from each other.

    The table stores tuples and frozensets, while callers pass lists and sets, so each preset is converted to
    the form a caller would pass.
    """

    def test_each_preset_matches_its_own_rules(self) -> None:
        """matching_preset() returns a preset's own code for that preset's rules."""
        for preset_code, preset in controls.PRESETS.items():
            with self.subTest(preset_code=preset_code):
                piles = list(preset.start_piles)
                takes = None if preset.allowed_takes is None else set(preset.allowed_takes)
                self.assertEqual(controls.matching_preset(piles, takes, preset.misere), preset_code)

    def test_each_preset_obeys_the_caps(self) -> None:
        """validate_rules() raises nothing for any preset."""
        for preset_code, preset in controls.PRESETS.items():
            with self.subTest(preset_code=preset_code):
                piles = list(preset.start_piles)
                takes = None if preset.allowed_takes is None else set(preset.allowed_takes)
                self.assertIsNone(rules.validate_rules(piles, takes, preset.misere))

    def test_no_two_presets_have_the_same_rules(self) -> None:
        """Identical rules would mean the first preset always wins the match."""
        self.assertEqual(len(set(controls.PRESETS.values())), len(controls.PRESETS))

    def test_the_default_preset_exists(self) -> None:
        """DEFAULT_PRESET is a key in PRESETS."""
        self.assertTrue(controls.DEFAULT_PRESET in controls.PRESETS, f"{controls.DEFAULT_PRESET} is not in PRESETS")


class EndingsTests(unittest.TestCase):
    """The ENDINGS table lists the normal ending first, then the misère ending, each with a label."""

    def test_every_label_is_a_non_empty_string(self) -> None:
        """Each ending has a label that is a string with something other than whitespace in it."""
        for ending_type, ending in ENDINGS.items():
            with self.subTest(ending_type=ending_type):
                self.assertTrue(isinstance(ending.label, str), f"Label for ending type {ending_type} is not a string")
                self.assertTrue(ending.label.strip(), f"Label for ending type {ending_type} is empty")

    def test_misere_values_are_false_then_true(self) -> None:
        """There are exactly two endings: the first is not misère and the second is."""
        misere_values = [ending.misere for ending in ENDINGS.values()]
        self.assertEqual(len(misere_values), 2)
        self.assertIs(misere_values[0], False)
        self.assertIs(misere_values[1], True)

    def test_normal_is_the_first_ending(self) -> None:
        """The first key is "normal"."""
        self.assertEqual(next(iter(ENDINGS.keys())), "normal")


class TryParseIntTests(unittest.TestCase):
    """try_parse_int() turns text into an int, or returns None when the text is not an int."""

    def test_parses_whole_numbers(self) -> None:
        """Digits, leading zeros, a sign and surrounding spaces all parse."""
        cases = [("3", 3), ("0", 0), ("100", 100), ("007", 7),
                 ("-3", -3), ("-1", -1), ("+1", 1), (" 3 ", 3)]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(controls.try_parse_int(text), expected)

    def test_returns_none_for_text_that_is_not_a_whole_number(self) -> None:
        """Empty text, letters, doubled signs, decimals, exponents and a superscript digit give None."""
        cases = ["", "   ", "abc", "3a", "--3",
                 "3.0", "2.5", "1e1", "²"]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(controls.try_parse_int(text), None)


class MatchingPresetTests(unittest.TestCase):
    """matching_preset() returns the code of the preset with the given rules, or None when none matches.

    Cases are (start_piles, allowed_takes, misere, expected). Expected is a preset code or None.
    """

    def test_finds_each_preset(self) -> None:
        """The rules of each preset return that preset's code."""
        cases = [([15], {1, 2}, False, TAKE_1_2),
                 ([21], {1, 2, 3}, False, TAKE_1_2_3),
                 ([3, 4, 5], None, False, THREE_PILES),
                 ([21], {1, 2, 3}, True, LAST_LOSES)]
        self._check_matches(cases)

    def test_returns_none_for_valid_rules_that_are_not_a_preset(self) -> None:
        """A valid rule set that no preset describes returns None."""
        cases = [([10], {1, 2}, False, None),
                 ([21], {1, 2}, False, None),
                 ([3, 4, 5], None, True, None),
                 ([15], {1, 2}, True, None)]
        self._check_matches(cases)

    def test_returns_none_for_near_misses(self) -> None:
        """A preset's rules with exactly one thing changed match nothing."""
        cases = [([16], {1, 2}, False, None),  # pile size
                 ([3, 4], None, False, None),  # fewer piles
                 ([3, 4, 5, 6], None, False, None),  # more piles
                 ([5, 4, 3], None, False, None),  # same piles, different order (order matters, decided 11/24)
                 ([21], {1, 2, 4}, False, None),  # one take swapped
                 ([3, 4, 5], {1, 2, 3, 4, 5, 6, 7, 8, 9}, False, None),  # every take allowed is not "no limit"
                 ([21], None, False, None)]  # "no limit" is not any set of takes
        self._check_matches(cases)

    def test_accepts_the_takes_as_a_frozenset(self) -> None:
        """The takes may arrive as a frozenset or a set; the rules are the same."""
        self._check_matches([([15], frozenset({1, 2}), False, TAKE_1_2)])

    def test_does_not_match_the_wrong_container_types(self) -> None:
        """Rule validation should keep these out, but if they get through, they match no preset."""
        cases = [((15,), {1, 2}, False, None),  # piles passed as a tuple
                 ([15], [1, 2], False, None)]  # takes passed as a list
        self._check_matches(cases)

    def _check_matches(self, cases: list[tuple]) -> None:
        """Check that matching_preset() returns `expected` for each (start_piles, allowed_takes, misere, expected)."""
        for piles, takes, misere, expected in cases:
            with self.subTest(piles=piles, takes=takes, misere=misere):
                self.assertEqual(controls.matching_preset(piles, takes, misere), expected)


class NextTakeSetTests(_ExpectedOrRaises, unittest.TestCase):
    """next_take_set() returns the take set after a tap on a take size, or on No Limit (tapped is None).

    Cases are (current, tapped, expected). Expected is a set of ints or None (no limit). The function never
    changes the set it is given, and never returns that set itself.
    """

    def test_adds_a_size_that_is_not_in_the_set(self) -> None:
        """Tapping a size that is off turns it on."""
        cases = [({1, 2}, 3, {1, 2, 3}),
                 ({2}, 1, {1, 2}),
                 ({1}, 9, {1, 9})]  # top of the range
        self._check_taps(cases)

    def test_removes_a_size_that_is_in_the_set(self) -> None:
        """Tapping a size that is on turns it off and leaves the others."""
        cases = [({1, 2, 3}, 2, {1, 3}),
                 ({1, 2}, 1, {2}),
                 ({1, 9}, 9, {1}),
                 (set(range(1, 10)), 5, {1, 2, 3, 4, 6, 7, 8, 9})]  # all nine on, tap one
        self._check_taps(cases)

    def test_removing_the_last_size_gives_no_limit(self) -> None:
        """Turning off the only size left returns None."""
        cases = [({2}, 2, None),
                 ({9}, 9, None)]
        self._check_taps(cases)

    def test_tapping_a_size_while_no_limit_is_on_gives_just_that_size(self) -> None:
        """From No Limit, tapping a size returns a set holding only that size."""
        cases = [(None, 3, {3}),
                 (None, 1, {1}),
                 (None, 9, {9})]
        self._check_taps(cases)

    def test_tapping_no_limit_gives_no_limit(self) -> None:
        """Tapping No Limit returns None, whether a set is on or No Limit is already on."""
        cases = [({1, 2}, None, None),
                 ({2}, None, None),
                 (set(range(1, 10)), None, None),
                 (None, None, None)]
        self._check_taps(cases)

    def test_tapping_the_same_size_repeatedly_toggles_it(self) -> None:
        """Three taps on the same size leave it in the opposite state to where it began."""
        for current, tapped, expected in [(None, 5, {5}), ({8}, 8, None)]:
            with self.subTest(current=current, tapped=tapped):
                result = current
                for _ in range(3):
                    result = controls.next_take_set(result, tapped)
                self.assertEqual(result, expected)

    def _check_taps(self, cases: list[tuple]) -> None:
        """Check each (current, tapped, expected) case, and that the set passed in is left alone."""
        for current, tapped, expected in cases:
            with self.subTest(current=current, tapped=tapped):
                previous_set = current.copy() if current is not None else None
                result = self._check_call(controls.next_take_set, (current, tapped), expected)
                self.assertEqual(current, previous_set)
                if result is not None:
                    self.assertTrue(result is not current, "next_take_set returns the unmodified current set")


class NextPileListTests(_ExpectedOrRaises, unittest.TestCase):
    """next_pile_list() returns a new pile list with the target number of piles.

    Cases are (current, target, expected). Expected is a list of ints or an exception class. New piles have
    DEFAULT_PILE_SIZE (10) and go at the end; piles are removed from the end. The target is clamped to 1 up to the
    pile-count cap (6). The list passed in is never changed or returned itself.
    """

    def test_adds_default_sized_piles_at_the_end(self) -> None:
        """Growing keeps the existing piles and adds piles of 10 after them."""
        cases = [([3], 2, [3, 10]),
                 ([3, 4, 5], 4, [3, 4, 5, 10]),
                 ([40, 1], 3, [40, 1, 10]),
                 ([3], 4, [3, 10, 10, 10]),
                 ([40, 1], 6, [40, 1, 10, 10, 10, 10]),
                 ([3, 4, 5, 6, 7], 6, [3, 4, 5, 6, 7, 10])]
        self._check_targets(cases)

    def test_removes_piles_from_the_end(self) -> None:
        """Shrinking drops the last piles and keeps the first."""
        cases = [([3, 4, 5], 2, [3, 4]),
                 ([3, 4], 1, [3]),
                 ([3, 4, 5, 6, 7, 8], 5, [3, 4, 5, 6, 7]),
                 ([3, 4, 5, 6, 7, 8], 3, [3, 4, 5]),
                 ([3, 4, 5, 6, 7, 8], 1, [3])]
        self._check_targets(cases)

    def test_removes_the_last_pile_whatever_its_size(self) -> None:
        """The first, last, largest and smallest piles all differ in these cases, and some are duplicates."""
        cases = [([9, 7, 5, 3], 3, [9, 7, 5]),
                 ([1, 9, 2, 8], 3, [1, 9, 2]),
                 ([2, 2, 8, 2], 3, [2, 2, 8]),
                 ([9, 7, 7, 9], 3, [9, 7, 7]),
                 ([9, 7, 5, 3], 2, [9, 7])]
        self._check_targets(cases)

    def test_target_equal_to_the_current_count_returns_an_equal_list(self) -> None:
        """No pile is added or removed."""
        cases = [([3, 4, 5], 3, [3, 4, 5]),
                 ([10], 1, [10]),
                 ([3, 4, 5, 6, 7, 8], 6, [3, 4, 5, 6, 7, 8])]
        self._check_targets(cases)

    def test_clamps_a_target_above_the_cap(self) -> None:
        """A target above 6 behaves like 6."""
        cases = [([3, 4, 5], 7, [3, 4, 5, 10, 10, 10]),
                 ([3, 4, 5], 100, [3, 4, 5, 10, 10, 10]),
                 ([3, 4, 5, 6, 7, 8], 7, [3, 4, 5, 6, 7, 8]),
                 ([3, 4, 5, 6, 7, 8], 1000, [3, 4, 5, 6, 7, 8]),
                 ([3, 4, 5, 6, 7], 9, [3, 4, 5, 6, 7, 10])]
        self._check_targets(cases)

    def test_clamps_a_target_below_1(self) -> None:
        """A target below 1 behaves like 1."""
        cases = [([3, 4, 5], 0, [3]),
                 ([3, 4, 5], -1, [3]),
                 ([3, 4, 5], -100, [3]),
                 ([10], 0, [10]),
                 ([10], -5, [10])]
        self._check_targets(cases)

    def test_rejects_a_target_that_is_not_an_int(self) -> None:
        """A bool is rejected even though True == 1, and so are floats, text and None."""
        cases = [([3, 4, 5], True, TypeError),
                 ([3, 4, 5], False, TypeError),
                 ([3, 4, 5], 1.0, TypeError),
                 ([3, 4, 5], 2.5, TypeError),
                 ([3, 4, 5], "3", TypeError),
                 ([3, 4, 5], None, TypeError)]
        self._check_targets(cases)

    def test_chaining_targets_past_both_extremes_keeps_clamping(self) -> None:
        """Feeding each result back in, with targets that pass the cap and then go below 1, still clamps."""
        min_to_max = [5]
        max_to_min = [9, 8, 7, 6, 5, 4]
        for target in range(1, 11):  # Intentionally going past the extremes more than once
            min_to_max = controls.next_pile_list(min_to_max, target)
            max_to_min = controls.next_pile_list(max_to_min, 7 - target)  # Target values will range from 6 down to -3
        self.assertEqual(min_to_max, [5, 10, 10, 10, 10, 10])
        self.assertEqual(max_to_min, [9])

    def test_a_pile_added_after_a_removal_has_the_default_size(self) -> None:
        """Removing a pile and then adding one back does not bring back the removed size."""
        test_pile = [3, 4, 5]
        test_pile = controls.next_pile_list(test_pile, 2)
        test_pile = controls.next_pile_list(test_pile, 3)
        self.assertEqual(test_pile, [3, 4, 10])

    def _check_targets(self, cases: list[tuple]) -> None:
        """Check each (current, target, expected) case, and that a returned list is new and the original is intact."""
        for current, target, expected in cases:
            with self.subTest(current=current, target=target):
                previous_list = current.copy()
                result = self._check_call(controls.next_pile_list, (current, target), expected)
                if not isinstance(expected, type):
                    self.assertEqual(current, previous_list)
                    self.assertTrue(result is not current, "next_pile_list returns the original object")


class ReplacePileSizeTests(_ExpectedOrRaises, unittest.TestCase):
    """replace_pile_size() returns a new pile list with one pile set to a new size.

    Cases are (current, pile_index, target, expected). Expected is a list of ints or an exception class. The
    target is clamped to 1 up to the pile-size cap (40). A negative pile index raises ValueError, like
    board.get_this_counter(), and an index past the last pile raises IndexError. The list passed in is never
    changed, and a list that is returned is never the original.
    """

    def test_replaces_only_the_pile_at_the_index(self) -> None:
        """First, middle and last piles are covered, and the piles have distinct sizes where possible so that a
        pile changed by mistake cannot be mistaken for an untouched one."""
        cases = [([3, 4, 5], 0, 9, [9, 4, 5]),
                 ([3, 4, 5], 1, 9, [3, 9, 5]),
                 ([3, 4, 5], 2, 9, [3, 4, 9]),
                 ([10], 0, 7, [7]),
                 ([3, 4, 5, 6, 7, 8], 4, 1, [3, 4, 5, 6, 1, 8]),
                 ([2, 2, 2], 1, 6, [2, 6, 2])]
        self._check_replacements(cases)

    def test_target_equal_to_the_current_size_returns_an_equal_list(self) -> None:
        """Nothing changes, but a new list comes back."""
        cases = [([3, 4, 5], 1, 4, [3, 4, 5]),
                 ([10], 0, 10, [10])]
        self._check_replacements(cases)

    def test_accepts_the_limits_themselves(self) -> None:
        """A size of 1 and a size of 40 (the cap) are valid as they are."""
        cases = [([3, 4, 5], 1, 1, [3, 1, 5]),
                 ([3, 4, 5], 1, 40, [3, 40, 5])]
        self._check_replacements(cases)

    def test_clamps_a_target_above_the_cap(self) -> None:
        """A target above 40 behaves like 40."""
        cases = [([3, 4, 5], 1, 41, [3, 40, 5]),
                 ([3, 4, 5], 1, 1000, [3, 40, 5]),
                 ([40, 4, 5], 0, 41, [40, 4, 5])]
        self._check_replacements(cases)

    def test_clamps_a_target_below_1(self) -> None:
        """A target below 1 behaves like 1."""
        cases = [([3, 4, 5], 1, 0, [3, 1, 5]),
                 ([3, 4, 5], 1, -1, [3, 1, 5]),
                 ([3, 4, 5], 1, -100, [3, 1, 5]),
                 ([1, 4, 5], 0, 0, [1, 4, 5])]
        self._check_replacements(cases)

    def test_rejects_a_target_that_is_not_an_int(self) -> None:
        """A bool is rejected even though True == 1, and so are floats, text and None."""
        cases = [([3, 4, 5], 1, True, TypeError),
                 ([3, 4, 5], 1, False, TypeError),
                 ([3, 4, 5], 1, 2.0, TypeError),
                 ([3, 4, 5], 1, 2.5, TypeError),
                 ([3, 4, 5], 1, "2", TypeError),
                 ([3, 4, 5], 1, None, TypeError)]
        self._check_replacements(cases)

    def test_rejects_a_pile_index_that_is_not_an_int(self) -> None:
        """With a valid target, a bool, float, text or None index raises TypeError."""
        cases = [([3, 4, 5], True, 9, TypeError),
                 ([3, 4, 5], False, 9, TypeError),
                 ([3, 4, 5], 1.0, 9, TypeError),
                 ([3, 4, 5], "1", 9, TypeError),
                 ([3, 4, 5], None, 9, TypeError)]
        self._check_replacements(cases)

    def test_rejects_a_negative_pile_index(self) -> None:
        """A negative index raises ValueError, and does not count from the end of the list."""
        cases = [([3, 4, 5], -1, 9, ValueError),
                 ([3, 4, 5], -3, 9, ValueError),
                 ([3, 4, 5], -4, 9, ValueError),
                 ([10], -1, 9, ValueError)]
        self._check_replacements(cases)

    def test_rejects_a_pile_index_past_the_last_pile(self) -> None:
        """An index equal to the number of piles, or beyond it, raises IndexError."""
        cases = [([3, 4, 5], 3, 9, IndexError),
                 ([3, 4, 5], 10, 9, IndexError),
                 ([10], 1, 9, IndexError),
                 ([], 0, 9, IndexError)]
        self._check_replacements(cases)

    def test_chaining_replacements_across_piles_clamps_each_target(self) -> None:
        """Feeding each result back in, with targets past both caps, gives the clamped sizes."""
        chained = [3, 4, 5]
        chained = controls.replace_pile_size(chained, 0, 100)
        chained = controls.replace_pile_size(chained, 2, -3)
        chained = controls.replace_pile_size(chained, 1, 12)
        self.assertEqual(chained, [40, 12, 1])

    def _check_replacements(self, cases: list[tuple]) -> None:
        """Check each (current, pile_index, target, expected) case, and that the original list is intact."""
        for current, pile_index, target, expected in cases:
            with self.subTest(current=current, pile_index=pile_index, target=target):
                previous_list = current.copy()
                result = self._check_call(controls.replace_pile_size, (current, pile_index, target), expected)
                self.assertEqual(current, previous_list)
                if not isinstance(expected, type):
                    self.assertTrue(result is not current, "replace_pile_size returns the original object")


class PileSizeVisibleTests(unittest.TestCase):
    """pile_size_visible() says whether the pile-size controls show.

    Cases are (game_started, panel_open, preset_code, expected). The preset code is a preset's code, or None when
    the rules match no preset. All eight combinations of the three facts are listed.
    """

    def test_hidden_while_a_game_is_in_progress(self) -> None:
        """Hidden no matter what else is true."""
        cases = [(True, True, TAKE_1_2, False),
                 (True, True, None, False),
                 (True, False, TAKE_1_2, False),
                 (True, False, None, False)]
        self._check_visibility(cases)

    def test_visible_with_the_panel_open_and_no_game_in_progress(self) -> None:
        """Visible whether or not a preset matches."""
        cases = [(False, True, TAKE_1_2, True),
                 (False, True, None, True)]
        self._check_visibility(cases)

    def test_visible_with_the_panel_closed_only_when_no_preset_matches(self) -> None:
        """With no game in progress and the panel closed, the controls show only for custom rules."""
        cases = [(False, False, None, True),
                 (False, False, TAKE_1_2, False)]
        self._check_visibility(cases)

    def _check_visibility(self, cases: list[tuple]) -> None:
        """Check each (game_started, panel_open, preset_code, expected) case; the result must be that exact bool."""
        for game_started, panel_open, preset_code, expected in cases:
            with self.subTest(game_started=game_started, panel_open=panel_open, preset_code=preset_code):
                result = controls.pile_size_visible(game_started, panel_open, preset_code)
                self.assertIs(result, expected)


class CleanPlayerNameTests(_ExpectedOrRaises, unittest.TestCase):
    """clean_player_name() turns what was typed in a name field into the name to use.

    Cases are (player_index, text, expected). Expected is the cleaned name, or an exception class. Cleaning
    trims the ends, collapses any run of whitespace to one space, replaces a straight apostrophe with the
    typographic one (U+2019, written \\u2019 in these cases so it cannot be mistaken for a straight one), and
    replaces an empty result with the default name for that seat. It does not check the length: the browser's
    maxlength does that.
    """

    def test_leaves_a_clean_name_alone(self) -> None:
        """Nothing to clean."""
        self._check_names([(0, "Ann", "Ann"), (1, "Raj", "Raj"), (0, "A", "A")])

    def test_trims_spaces_at_the_ends(self) -> None:
        """Leading and trailing spaces are removed."""
        self._check_names([(0, "  Ann", "Ann"), (0, "Ann  ", "Ann"), (1, "   Raj   ", "Raj")])

    def test_collapses_runs_of_spaces_inside_the_name(self) -> None:
        """Several spaces in a row become one."""
        cases = [(0, "Mary  Jane", "Mary Jane"), (0, "Mary     Jane", "Mary Jane"),
                 (1, "  Mary   Jane   Doe  ", "Mary Jane Doe")]
        self._check_names(cases)

    def test_turns_other_whitespace_into_a_single_space(self) -> None:
        """Tabs and newlines count as whitespace."""
        cases = [(0, "Mary\tJane", "Mary Jane"), (0, "Mary\nJane", "Mary Jane"),
                 (1, "\tMary \t Jane\n", "Mary Jane")]
        self._check_names(cases)

    def test_gives_the_default_for_an_empty_or_blank_field(self) -> None:
        """An empty or blank field gives the default name for that seat."""
        cases = [(0, "", "Player 1"), (1, "", "Player 2"),
                 (0, "   ", "Player 1"), (1, "   ", "Player 2"), (1, " \t\n ", "Player 2")]
        self._check_names(cases)

    def test_keeps_punctuation_accents_and_symbols_as_typed(self) -> None:
        """Only whitespace and straight apostrophes are cleaned; other characters stay as typed."""
        cases = [(1, "José", "José"), (0, "Dr. Who?", "Dr. Who?"), (0, 'Ann "AJ" Lee', 'Ann "AJ" Lee')]
        self._check_names(cases)

    def test_replaces_a_straight_apostrophe_with_a_typographic_one(self) -> None:
        """A straight apostrophe anywhere in the name becomes U+2019, so names match the rest of the text."""
        cases = [(0, "O'Brien-Smith", "O\u2019Brien-Smith"), (1, "D'Arcy O'Neil", "D\u2019Arcy O\u2019Neil"),
                 (0, "'Ana", "\u2019Ana"), (1, "Chris'", "Chris\u2019")]
        self._check_names(cases)

    def test_leaves_a_typographic_apostrophe_alone(self) -> None:
        """A name that already has U+2019 comes back unchanged."""
        self._check_names([(0, "O\u2019Brien", "O\u2019Brien"), (1, "  O\u2019Neil ", "O\u2019Neil")])

    def test_allows_another_seats_default_name(self) -> None:
        """Typing the default name of the other seat is allowed."""
        self._check_names([(1, "Player 1", "Player 1"), (0, "Player 2", "Player 2")])

    def test_does_not_cut_a_long_name(self) -> None:
        """The browser limits the length, not this function."""
        self._check_names([(0, "x" * 30, "x" * 30)])

    def test_rejects_a_seat_that_does_not_exist(self) -> None:
        """An index outside the two seats raises ValueError, including -1, which a tuple would accept."""
        self._check_names([(-1, "Ann", ValueError), (2, "Ann", ValueError), (-1, "", ValueError)])

    def _check_names(self, cases: list[tuple]) -> None:
        """Check each (player_index, text, expected) case."""
        for player_index, name_text, expected in cases:
            with self.subTest(player_index=player_index, name_text=name_text):
                self._check_call(controls.clean_player_name, (player_index, name_text), expected)


class EmptyIfDefaultTests(_ExpectedOrRaises, unittest.TestCase):
    """empty_if_default() gives "" for a seat's own default name, so the name field shows its placeholder.

    Cases are (player_index, text, expected). Expected is the text to put in the field, or an exception class. The
    comparison is exact: it does not trim or change case, because names reach this function already cleaned.
    """

    def test_gives_an_empty_string_for_the_seats_own_default(self) -> None:
        """Seat 0 with "Player 1" and seat 1 with "Player 2" both give ""."""
        self._check_fields([(0, "Player 1", ""), (1, "Player 2", "")])

    def test_keeps_the_other_seats_default_name(self) -> None:
        """A seat holding the other seat's default name keeps it, as clean_player_name() allows it."""
        self._check_fields([(0, "Player 2", "Player 2"), (1, "Player 1", "Player 1")])

    def test_keeps_any_other_name(self) -> None:
        """A name that is not the seat's default comes back unchanged."""
        self._check_fields([(0, "Ann", "Ann"), (1, "Raj", "Raj"), (0, "O\u2019Brien", "O\u2019Brien")])

    def test_keeps_an_empty_string_empty(self) -> None:
        """Empty text stays empty."""
        self._check_fields([(0, "", ""), (1, "", "")])

    def test_matches_the_default_exactly(self) -> None:
        """Another case or extra spaces make a different name, so the text is kept."""
        cases = [(0, "player 1", "player 1"), (0, "Player 1 ", "Player 1 "), (1, "Player  2", "Player  2")]
        self._check_fields(cases)

    def test_rejects_a_seat_that_does_not_exist(self) -> None:
        """An index outside the two seats raises ValueError, including -1, which a tuple would accept."""
        self._check_fields([(-1, "Player 1", ValueError), (2, "Player 1", ValueError), (-1, "", ValueError)])

    def _check_fields(self, cases: list[tuple]) -> None:
        """Check each (player_index, text, expected) case."""
        for player_index, name_text, expected in cases:
            with self.subTest(player_index=player_index, name_text=name_text):
                self._check_call(controls.empty_if_default, (player_index, name_text), expected)


if __name__ == "__main__":
    unittest.main()
