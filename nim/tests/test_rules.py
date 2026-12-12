"""Tests for rules.py.

About this file: written entirely by Claude (an AI model made by
Anthropic) at Gerald Aungst's request. Gerald decided the structure and
reviewed the result. The test cases are carried over from the earlier
nim_test.py, which Gerald wrote. See "Who wrote the code" in
README.md.
"""

import unittest

import rules
from board import ON_BOARD, SELECTED, TAKEN
from rules import (PILE_COUNT_TOO_LARGE, PILE_COUNT_TOO_SMALL, PILE_SIZE_TOO_LARGE, PILE_SIZE_TOO_SMALL,
                   REFUSAL_CODES, REFUSAL_DISALLOWED, REFUSAL_MESSAGE, REFUSAL_TOO_MANY, REFUSAL_WRONG_PILE,
                   REFUSAL_ZERO, TAKE_SET_EMPTY, TAKE_TOO_LARGE, TAKE_TOO_SMALL)


class RefusalMessageTests(unittest.TestCase):
    """Every refusal code has a message to show the player."""

    def test_every_refusal_code_has_a_message(self) -> None:
        """Each code in REFUSAL_CODES is a key in REFUSAL_MESSAGE."""
        for refusal_code in REFUSAL_CODES:
            with self.subTest(refusal_code=refusal_code):
                self.assertTrue(refusal_code in REFUSAL_MESSAGE, f"{refusal_code} not in REFUSAL_MESSAGE")


class GenerateGoalTextTests(unittest.TestCase):
    """generate_goal_text() states the goal of the game.

    The tests look for key phrases, not whole sentences, so rewording does not break them. Normal play: making
    the last move wins. Misère: the player who makes the last move loses, so the goal is to make the other
    player move last.
    """

    def test_normal_play_goal_is_to_make_the_last_move(self) -> None:
        """The normal goal says to make the last move and does not mention the other player."""
        self._check_goal_text(False, ["To win:", "Make the last move"], ["other player"])

    def test_misere_goal_is_to_make_the_other_player_move_last(self) -> None:
        """The misère goal says to make the other player move last and does not say to make the last move."""
        self._check_goal_text(True, ["To win:", "other player", "move last"], ["Make the last move"])

    def _check_goal_text(self, misere: bool, present: list[str], absent: list[str]) -> None:
        """Check the goal sentence for the phrases that must appear and the phrases that must not."""
        goal = rules.generate_goal_text(misere)
        self.assertTrue(isinstance(goal, str), f"Goal text for misere={misere} should be a string, got {goal!r}")
        for fragment in present:
            self.assertTrue(fragment in goal, f"'{fragment}' is missing from the goal for misere={misere}: {goal!r}")
        for fragment in absent:
            self.assertFalse(fragment in goal,
                             f"'{fragment}' should not appear in the goal for misere={misere}: {goal!r}")


class GenerateRulesListTests(unittest.TestCase):
    """generate_rules_list() describes the rules of a game as a list of sentences.

    The tests look for key phrases, not whole sentences, so rewording does not break them.
    """

    def test_describes_the_pile_count_and_the_one_pile_rule(self) -> None:
        """The pile count is singular or plural, and the one-pile line appears only when there are several piles."""
        cases = [([10], {1, 2}, ["has 1 pile."], ["piles", "one pile"]),
                 ([3, 4, 5], {1, 2}, ["has 3 piles.", "one pile"], []),
                 ([3, 4, 5], None, ["one pile"], [])]
        self._check_rules_text(cases)

    def test_lists_the_allowed_takes(self) -> None:
        """The takes are sorted, "counter" is plural except for {1}, and the separator fits 2 or 3+ numbers."""
        cases = [([10], {1, 2}, ["1 or 2 counters"], []),
                 ([10], {1}, ["1 counter"], ["1 counters"]),
                 ([10], {2}, ["2 counters"], ["2 counter "]),
                 ([10], {1, 3, 4}, ["1, 3 or 4 counters"], []),
                 ([10], {9, 2, 5, 7}, ["2, 5, 7 or 9 counters"], []),
                 ([10], None, ["1 or more counters"], ["or 2"])]
        self._check_rules_text(cases)

    def test_does_not_state_who_wins(self) -> None:
        """The rules list leaves out who wins; that is the goal text's job."""
        cases = [([10], {1, 2}, [], ["wins", "loses", "last counter"]),
                 ([3, 4, 5], None, [], ["wins", "loses", "last counter"])]
        self._check_rules_text(cases)

    def test_rejects_an_empty_take_set(self) -> None:
        """An empty take set is a programming error and raises ValueError instead of producing text."""
        with self.assertRaises(ValueError):
            rules.generate_rules_list([10], set())

    def _check_rules_text(self, cases: list[tuple]) -> None:
        """Check each (start_piles, allowed_takes, phrases that must appear, phrases that must not) case."""
        for start_piles, allowed_takes, present, absent in cases:
            with self.subTest(start_piles=start_piles, allowed_takes=allowed_takes):
                lines = rules.generate_rules_list(start_piles, allowed_takes)
                for fragment in present:
                    self.assertTrue(any(fragment in line for line in lines),
                                    f"'{fragment}' is missing from the rules: {lines}")
                for fragment in absent:
                    self.assertFalse(any(fragment in line for line in lines),
                                     f"'{fragment}' should not appear in the rules: {lines}")


class CheckLegalSelectionTests(unittest.TestCase):
    """check_legal_selection() returns None for a legal selection and a refusal code for an illegal one.

    It raises an exception for a counter that cannot be selected, a corrupt board or a bad argument. It never
    changes the board it is given. In every case, `expected` is None, a refusal code or an exception class.
    """

    def test_allows_a_legal_selection(self) -> None:
        """Selecting one counter on a fresh board returns None, in any pile."""
        cases = [([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
                 ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, None),
                 ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
                 ([[ON_BOARD], [ON_BOARD], [ON_BOARD]], (2, 0), {1}, None)]
        self._check_selection(cases)

    def test_refuses_a_selection_past_the_take_limit(self) -> None:
        """A selection that would exceed the largest allowed take is refused; with no limit it never is."""
        cases = [([[SELECTED, ON_BOARD, ON_BOARD]], (0, 1), {1, 2}, None),
                 ([[SELECTED, SELECTED, ON_BOARD]], (0, 2), {1, 2}, REFUSAL_TOO_MANY),
                 ([[ON_BOARD, ON_BOARD]], (0, 0), {1}, None),
                 ([[SELECTED, ON_BOARD]], (0, 1), {1}, REFUSAL_TOO_MANY),
                 ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {2, 3}, None),
                 ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], (0, 2), None, None)]
        self._check_selection(cases)

    def test_refuses_a_selection_in_a_second_pile(self) -> None:
        """Counters may be selected from only one pile at a time."""
        cases = [([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, REFUSAL_WRONG_PILE),
                 ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {1, 2}, REFUSAL_WRONG_PILE),
                 ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (1, 1), {1, 2}, None)]
        self._check_selection(cases)

    def test_wrong_pile_takes_precedence_over_the_take_limit(self) -> None:
        """A selection that breaks both rules gets the wrong-pile refusal."""
        cases = [([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 1), {1}, REFUSAL_WRONG_PILE)]
        self._check_selection(cases)

    def test_only_a_counter_on_the_board_can_be_selected(self) -> None:
        """A selected or taken counter raises ValueError; a taken counter elsewhere in the pile does not matter."""
        cases = [([[SELECTED, ON_BOARD]], (0, 0), {1, 2}, ValueError),
                 ([[TAKEN, ON_BOARD]], (0, 0), {1, 2}, ValueError),
                 ([[TAKEN, ON_BOARD, SELECTED]], (0, 1), {1, 2}, None)]
        self._check_selection(cases)

    def test_rejects_a_corrupt_board(self) -> None:
        """Selections in two piles, or more selections than the take limit allows, raise ValueError."""
        cases = [([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
                 ([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {5}, ValueError),
                 ([[SELECTED, TAKEN], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
                 ([[SELECTED, ON_BOARD], [TAKEN, SELECTED]], (0, 2), {1}, ValueError),
                 ([[SELECTED, SELECTED], [ON_BOARD, ON_BOARD]], (1, 0), {1}, ValueError)]
        self._check_selection(cases)

    def test_rejects_bad_arguments(self) -> None:
        """A negative index or an empty take set raises ValueError; an index past the end raises IndexError."""
        cases = [([[ON_BOARD]], (-1, 0), {1}, ValueError),
                 ([[ON_BOARD]], (0, -1), {1}, ValueError),
                 ([[ON_BOARD]], (1, 0), {1}, IndexError),
                 ([[ON_BOARD]], (0, 1), {1}, IndexError),
                 ([[ON_BOARD]], (0, 0), set(), ValueError)]
        self._check_selection(cases)

    def _check_selection(self, cases: list[tuple]) -> None:
        """Check each (board, (pile, counter), allowed_takes, expected) case, and that the board is unchanged."""
        for starting_board, selection, allowed_takes, expected in cases:
            with self.subTest(starting_board=starting_board, selection=selection, allowed_takes=allowed_takes):
                original = [pile.copy() for pile in starting_board]
                which_pile, which_counter = selection
                if isinstance(expected, type):
                    with self.assertRaises(expected):
                        rules.check_legal_selection(starting_board, which_pile, which_counter, allowed_takes)
                else:
                    self.assertEqual(
                        rules.check_legal_selection(starting_board, which_pile, which_counter, allowed_takes),
                        expected)
                self.assertEqual(starting_board, original)


class CheckLegalSubmissionTests(unittest.TestCase):
    """check_legal_submission() returns None for a legal Take and a refusal code for an illegal one.

    It never changes the board it is given. In every case, `expected` is None, a refusal code or an exception
    class.
    """

    def test_refuses_a_take_with_nothing_selected(self) -> None:
        """A player may not skip a turn."""
        cases = [([[ON_BOARD, ON_BOARD, ON_BOARD]], None, REFUSAL_ZERO),
                 ([[ON_BOARD, ON_BOARD, ON_BOARD]], {1, 2}, REFUSAL_ZERO)]
        self._check_submission(cases)

    def test_rejects_an_empty_take_set(self) -> None:
        """An empty take set is a programming error and raises ValueError."""
        self._check_submission([([[ON_BOARD, ON_BOARD, ON_BOARD]], set(), ValueError)])

    def test_allows_a_selection_of_an_allowed_size(self) -> None:
        """A selection whose size is in the take set, or any size when there is no limit, returns None."""
        cases = [([[SELECTED, ON_BOARD, ON_BOARD]], {1, 2}, None),
                 ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], None, None),
                 ([[SELECTED, SELECTED, TAKEN, ON_BOARD]], {1, 2}, None),
                 ([[TAKEN, ON_BOARD], [SELECTED, SELECTED, TAKEN]], {1, 2}, None)]
        self._check_submission(cases)

    def test_refuses_a_selection_of_a_size_not_allowed(self) -> None:
        """A selection whose size is not in the take set is refused, whatever else is on the board."""
        cases = [([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
                 ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], {1, 3, 4}, REFUSAL_DISALLOWED),
                 ([[ON_BOARD, SELECTED, TAKEN, ON_BOARD]], {2, 3}, REFUSAL_DISALLOWED),
                 ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
                 ([[TAKEN, ON_BOARD], [SELECTED, ON_BOARD, TAKEN]], {2, 3}, REFUSAL_DISALLOWED)]
        self._check_submission(cases)

    def _check_submission(self, cases: list[tuple]) -> None:
        """Check each (board, allowed_takes, expected) case, and that the board is unchanged."""
        for starting_board, allowed_takes, expected in cases:
            with self.subTest(starting_board=starting_board, allowed_takes=allowed_takes):
                original = [pile.copy() for pile in starting_board]
                if isinstance(expected, type):
                    with self.assertRaises(expected):
                        rules.check_legal_submission(starting_board, allowed_takes)
                else:
                    self.assertEqual(rules.check_legal_submission(starting_board, allowed_takes), expected)
                self.assertEqual(starting_board, original)


class WinnerTests(unittest.TestCase):
    """winner() names the winner of a finished game, and returns None while counters remain.

    It never changes the board it is given. In every case, `expected` is a player index, None or an exception
    class.
    """

    def test_names_the_winner_of_a_finished_game(self) -> None:
        """In normal play the last mover wins; in misère play the other player does."""
        cases = [([[TAKEN, TAKEN, TAKEN]], 0, False, 0),
                 ([[TAKEN, TAKEN, TAKEN]], 1, False, 1),
                 ([[TAKEN, TAKEN, TAKEN]], 0, True, 1),
                 ([[TAKEN, TAKEN, TAKEN]], 1, True, 0),
                 ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, False, 0),
                 ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, False, 1),
                 ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, True, 1),
                 ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, True, 0)]
        self._check_winner(cases)

    def test_returns_none_while_counters_remain(self) -> None:
        """A board with any counter still on it has no winner yet."""
        cases = [([[TAKEN, TAKEN, ON_BOARD]], 1, False, None),
                 ([[TAKEN, TAKEN, ON_BOARD]], 0, True, None),
                 ([[TAKEN, TAKEN], [ON_BOARD, TAKEN]], 0, False, None),
                 ([[TAKEN, ON_BOARD], [TAKEN, TAKEN]], 0, False, None)]
        self._check_winner(cases)

    def test_rejects_a_last_mover_that_is_not_0_or_1(self) -> None:
        """Only players 0 and 1 exist, so any other last mover raises ValueError."""
        cases = [([[TAKEN, TAKEN, TAKEN]], 2, False, ValueError),
                 ([[TAKEN, TAKEN, TAKEN]], 100, False, ValueError),
                 ([[TAKEN, TAKEN, TAKEN]], -1, False, ValueError)]
        self._check_winner(cases)

    def test_rejects_a_board_with_a_pending_selection(self) -> None:
        """Selections must be resolved first, in any pile, so a selected counter raises ValueError."""
        cases = [([[SELECTED, TAKEN, TAKEN]], 0, False, ValueError),
                 ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN]], 1, False, ValueError),
                 ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN], [TAKEN, TAKEN, TAKEN]], 1, False, ValueError)]
        self._check_winner(cases)

    def _check_winner(self, cases: list[tuple]) -> None:
        """Check each (board, last_mover, misere, expected) case, and that the board is unchanged."""
        for starting_board, last_mover, misere, expected in cases:
            with self.subTest(starting_board=starting_board, last_mover=last_mover, misere=misere):
                original = [pile.copy() for pile in starting_board]
                if isinstance(expected, type):
                    with self.assertRaises(expected):
                        rules.winner(starting_board, last_mover, misere)
                else:
                    self.assertEqual(rules.winner(starting_board, last_mover, misere), expected)
                self.assertEqual(starting_board, original)


class GameStartedTests(unittest.TestCase):
    """game_started() is True once any counter has been taken from the board."""

    def test_is_false_until_a_counter_is_taken(self) -> None:
        """Counters that are only on the board or selected do not start the game."""
        cases = [[[ON_BOARD, ON_BOARD, ON_BOARD]],
                 [[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]],
                 [[SELECTED, SELECTED, SELECTED]],
                 [[SELECTED, SELECTED], [SELECTED, SELECTED]]]
        for starting_board in cases:
            with self.subTest(starting_board=starting_board):
                self.assertFalse(rules.game_started(starting_board))

    def test_is_true_once_any_counter_is_taken(self) -> None:
        """One taken counter, in any pile or position and beside any other state, starts the game."""
        cases = [[[TAKEN, ON_BOARD, ON_BOARD]],
                 [[ON_BOARD, ON_BOARD, TAKEN]],
                 [[ON_BOARD, TAKEN], [ON_BOARD, ON_BOARD]],
                 [[ON_BOARD, ON_BOARD], [TAKEN, ON_BOARD]],
                 [[ON_BOARD, SELECTED, TAKEN]],
                 [[SELECTED, SELECTED, TAKEN]],
                 [[SELECTED, TAKEN], [ON_BOARD, ON_BOARD]],
                 [[ON_BOARD, SELECTED], [TAKEN, ON_BOARD]],
                 [[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD], [TAKEN, ON_BOARD]],
                 [[ON_BOARD, ON_BOARD], [ON_BOARD, TAKEN], [SELECTED, ON_BOARD]]]
        for starting_board in cases:
            with self.subTest(starting_board=starting_board):
                self.assertTrue(rules.game_started(starting_board))


class ValidateRulesTests(unittest.TestCase):
    """validate_rules() raises ValueError for a rule set that breaks a cap, TypeError for a wrong type, and
    returns None otherwise.

    The ValueError carries a message and the list of violation codes (`args[1]`). In every case, `expected` is a
    list of violation codes (empty when the rules are valid) or an exception class. Codes are compared without
    regard to order, but each code must appear exactly as many times as listed (a code is reported once however
    many piles or takes trigger it). The caps are written as literal numbers (6 piles, 40 counters, takes of 9)
    so that the tests state the spec. If a cap in limits.py changes on purpose, the boundary cases here must
    change with it.
    """

    def test_accepts_valid_rule_sets(self) -> None:
        """Rule sets within every cap pass without raising, including the smallest and largest."""
        cases = [([15], {1, 2}, False, []),
                 ([15], None, False, []),
                 ([1], {1}, True, []),  # smallest of everything
                 ([40] * 6, set(range(1, 10)), False, []),  # largest of everything
                 ([3], {9}, False, [])]  # a take larger than every pile is valid by design (no stuck-position rule yet)
        self._check_validation(cases)

    def test_checks_the_pile_count(self) -> None:
        """Six piles are allowed, seven are too many, and none is too few."""
        cases = [([5] * 6, {1}, False, []),
                 ([5] * 7, {1}, False, [PILE_COUNT_TOO_LARGE]),
                 ([], {1}, False, [PILE_COUNT_TOO_SMALL])]
        self._check_validation(cases)

    def test_checks_the_pile_sizes(self) -> None:
        """A pile of 1 to 40 counters is allowed; a violation is reported once however many piles cause it."""
        cases = [([40], None, False, []),
                 ([41], None, False, [PILE_SIZE_TOO_LARGE]),
                 ([1], None, False, []),
                 ([0], None, False, [PILE_SIZE_TOO_SMALL]),
                 ([-3], None, False, [PILE_SIZE_TOO_SMALL]),
                 ([5, 41, 50], None, False, [PILE_SIZE_TOO_LARGE]),  # reported once
                 ([0, 41], None, False, [PILE_SIZE_TOO_SMALL, PILE_SIZE_TOO_LARGE])]
        self._check_validation(cases)

    def test_checks_the_take_sizes(self) -> None:
        """A take of 1 to 9 is allowed; a violation is reported once however many takes cause it."""
        cases = [([15], {9}, False, []),
                 ([15], {10}, False, [TAKE_TOO_LARGE]),
                 ([15], {1}, False, []),
                 ([15], {0}, False, [TAKE_TOO_SMALL]),
                 ([15], {-1, 2}, False, [TAKE_TOO_SMALL]),
                 ([15], {1, 10, 11}, False, [TAKE_TOO_LARGE]),  # reported once
                 ([15], {0, 10}, False, [TAKE_TOO_SMALL, TAKE_TOO_LARGE])]
        self._check_validation(cases)

    def test_reports_an_empty_take_set(self) -> None:
        """An empty take set is a violation; it is not the same as None, which means no limit."""
        self._check_validation([([15], set(), False, [TAKE_SET_EMPTY])])

    def test_reports_several_kinds_of_violation_together(self) -> None:
        """Violations of different kinds are all reported in the same error."""
        cases = [([], set(), False, [PILE_COUNT_TOO_SMALL, TAKE_SET_EMPTY]),
                 ([5, 41, 5, 5, 5, 5, 5], {10}, True, [PILE_COUNT_TOO_LARGE, PILE_SIZE_TOO_LARGE, TAKE_TOO_LARGE])]
        self._check_validation(cases)

    def test_rejects_wrong_types(self) -> None:
        """A value of the wrong type raises TypeError; a bool is not accepted as a number."""
        cases = [([True], {1}, False, TypeError),
                 ([5, True], {1}, False, TypeError),
                 ([5.0], {1}, False, TypeError),
                 ([2.5], {1}, False, TypeError),
                 (["7"], {1}, False, TypeError),
                 ([15], {True}, False, TypeError),
                 ([15], {2.5}, False, TypeError),
                 ([15], {"2"}, False, TypeError),
                 ([15], {1, 2}, 1, TypeError),
                 ([15], {1, 2}, 0, TypeError),
                 ([15], {1, 2}, None, TypeError),
                 ([15], {1, 2}, "True", TypeError)]
        self._check_validation(cases)

    def test_wrong_type_raises_even_with_cap_violations(self) -> None:
        """A wrong type raises TypeError even when the rule set also breaks a cap."""
        cases = [([41, "7"], {1}, False, TypeError),
                 ([5] * 7, {10, "2"}, False, TypeError)]
        self._check_validation(cases)

    def test_error_carries_a_message_and_the_codes(self) -> None:
        """A cap violation raises ValueError with two arguments: a text message, then the list of codes."""
        with self.assertRaises(ValueError) as caught:
            rules.validate_rules([41], {1}, False)
        error_args = caught.exception.args
        self.assertEqual(len(error_args), 2)
        self.assertIsInstance(error_args[0], str)
        self.assertEqual(error_args[1], [PILE_SIZE_TOO_LARGE])

    def _check_validation(self, cases: list[tuple]) -> None:
        """Check each (start_piles, allowed_takes, misere, expected) case."""
        for start_piles, allowed_takes, misere, expected in cases:
            with self.subTest(start_piles=start_piles, allowed_takes=allowed_takes, misere=misere):
                if isinstance(expected, type):
                    with self.assertRaises(expected):
                        rules.validate_rules(start_piles, allowed_takes, misere)
                elif expected:
                    with self.assertRaises(ValueError) as caught:
                        rules.validate_rules(start_piles, allowed_takes, misere)
                    self.assertEqual(sorted(caught.exception.args[1]), sorted(expected))
                else:
                    self.assertIsNone(rules.validate_rules(start_piles, allowed_takes, misere))


if __name__ == "__main__":
    unittest.main()
