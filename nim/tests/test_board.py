"""Tests for board.py.

About this file: written entirely by Claude (an AI model made by
Anthropic) at Gerald Aungst's request. Gerald decided the structure and
reviewed the result. The test cases are carried over from the earlier
nim_test.py, which Gerald wrote, except two new tests (that equal-sized piles
are separate lists, and that change_state() changes the pile and counter it
is given) and the replace_selected() tests, written when that function was
added. See "Who wrote the code" in README.md.
"""

import unittest

import board
from board import ON_BOARD, SELECTED, TAKEN


def _pile_sizes(board_to_check: list[list[str]]) -> list[int]:
    """Return the number of counters in each pile."""
    return [len(pile) for pile in board_to_check]


class ConstructBoardTests(unittest.TestCase):
    """construct_board() builds a board from a list of pile sizes."""

    def test_builds_piles_of_the_requested_sizes(self) -> None:
        """Each pile has as many counters as its start size."""
        for start_piles in ([3, 2], [4]):
            with self.subTest(start_piles=start_piles):
                self.assertEqual(_pile_sizes(board.construct_board(start_piles)), start_piles)

    def test_rejects_invalid_start_piles(self) -> None:
        """An empty list, a pile of 0 and a negative pile all raise ValueError."""
        for start_piles in ([3, 0, 5], [], [-2]):
            with self.subTest(start_piles=start_piles):
                with self.assertRaises(ValueError):
                    board.construct_board(start_piles)

    def test_equal_sized_piles_are_separate_lists(self) -> None:
        """Changing a counter in one pile leaves an equal-sized pile alone."""
        new_board = board.construct_board([2, 2])
        new_board[0][0] = SELECTED
        self.assertEqual(new_board, [[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]])


class ChangeStateTests(unittest.TestCase):
    """change_state() returns a new board with one counter in a new state."""

    def test_changes_the_requested_counter(self) -> None:
        """A legal change returns the expected board and leaves the original board alone."""
        cases = [([[ON_BOARD]], (0, 0, SELECTED), [[SELECTED]]),
                 ([[ON_BOARD]], (0, 0, TAKEN), [[TAKEN]]),
                 ([[SELECTED]], (0, 0, TAKEN), [[TAKEN]]),
                 ([[SELECTED]], (0, 0, ON_BOARD), [[ON_BOARD]]),
                 ([[ON_BOARD], [ON_BOARD]], (0, 0, SELECTED), [[SELECTED], [ON_BOARD]]),
                 ([[ON_BOARD, ON_BOARD]], (0, 1, TAKEN), [[ON_BOARD, TAKEN]])]
        for starting_board, change, expected in cases:
            with self.subTest(starting_board=starting_board, change=change):
                original = [pile.copy() for pile in starting_board]
                self.assertEqual(board.change_state(starting_board, *change), expected)
                self.assertEqual(starting_board, original)

    def test_changes_only_the_pile_and_counter_it_is_given(self) -> None:
        """The change lands on the pile and counter asked for, not on the first pile or counter."""
        starting_board = [[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]]
        self.assertEqual(board.change_state(starting_board, 1, 1, SELECTED),
                         [[ON_BOARD, ON_BOARD], [ON_BOARD, SELECTED]])

    def test_rejects_a_change_to_the_current_state(self) -> None:
        """Asking for the state a counter already has raises ValueError."""
        cases = [([[ON_BOARD]], (0, 0, ON_BOARD)),
                 ([[SELECTED]], (0, 0, SELECTED))]
        self._check_error(cases, ValueError)

    def test_rejects_any_change_to_a_taken_counter(self) -> None:
        """A taken counter cannot change to any state, including its own."""
        cases = [([[TAKEN]], (0, 0, SELECTED)),
                 ([[TAKEN]], (0, 0, TAKEN)),
                 ([[TAKEN]], (0, 0, ON_BOARD))]
        self._check_error(cases, ValueError)

    def test_rejects_an_unknown_state(self) -> None:
        """A misspelled state name raises ValueError."""
        self._check_error([([[ON_BOARD]], (0, 0, "selcted"))], ValueError)

    def test_rejects_negative_indexes(self) -> None:
        """A negative pile or counter index raises ValueError, not a wrap-around to the end."""
        cases = [([[ON_BOARD, SELECTED]], (0, -1, TAKEN)),
                 ([[ON_BOARD, SELECTED], [SELECTED, TAKEN]], (-1, 0, TAKEN))]
        self._check_error(cases, ValueError)

    def test_rejects_indexes_past_the_end(self) -> None:
        """A pile or counter index beyond the board raises IndexError."""
        cases = [([[ON_BOARD]], (1, 0, SELECTED)),
                 ([[SELECTED, TAKEN], [ON_BOARD, SELECTED]], (1, 2, SELECTED))]
        self._check_error(cases, IndexError)

    def _check_error(self, cases: list[tuple], expected_error: type) -> None:
        """Check that each (board, change) case raises expected_error and leaves its board unchanged."""
        for starting_board, change in cases:
            with self.subTest(starting_board=starting_board, change=change):
                original = [pile.copy() for pile in starting_board]
                with self.assertRaises(expected_error):
                    board.change_state(starting_board, *change)
                self.assertEqual(starting_board, original)


class ReplaceSelectedTests(unittest.TestCase):
    """replace_selected() returns a new board with every SELECTED counter set to ON_BOARD or TAKEN."""

    def test_replaces_only_the_selected_counters(self) -> None:
        """Selected counters change; counters on the board and taken counters stay as they were, in every pile.

        Cases are (board, new state, expected board).
        """
        cases = [
            # A Take: the selection becomes TAKEN
            ([[TAKEN, SELECTED, SELECTED]], TAKEN, [[TAKEN, TAKEN, TAKEN]]),
            # Putting a selection back: it becomes ON_BOARD
            ([[TAKEN, SELECTED, ON_BOARD]], ON_BOARD, [[TAKEN, ON_BOARD, ON_BOARD]]),
            # Several piles with every state, the selection in a middle pile
            ([[TAKEN, ON_BOARD], [ON_BOARD, SELECTED, SELECTED], [ON_BOARD, TAKEN]], TAKEN,
             [[TAKEN, ON_BOARD], [ON_BOARD, TAKEN, TAKEN], [ON_BOARD, TAKEN]]),
            # Selected counters in more than one pile all change
            ([[SELECTED], [SELECTED, ON_BOARD]], ON_BOARD, [[ON_BOARD], [ON_BOARD, ON_BOARD]]),
            # Nothing selected: the board comes back the same
            ([[ON_BOARD, TAKEN], [ON_BOARD]], TAKEN, [[ON_BOARD, TAKEN], [ON_BOARD]]),
        ]
        for starting_board, new_state, expected in cases:
            with self.subTest(starting_board=starting_board, new_state=new_state):
                self.assertEqual(board.replace_selected(starting_board, new_state), expected)

    def test_leaves_the_board_it_is_given_unchanged(self) -> None:
        """The board passed in keeps its selection; the result is a separate board."""
        starting_board = [[TAKEN, SELECTED], [SELECTED, ON_BOARD]]
        original = [pile.copy() for pile in starting_board]
        result = board.replace_selected(starting_board, TAKEN)
        self.assertEqual(starting_board, original)
        result[1][1] = TAKEN
        self.assertEqual(starting_board, original)

    def test_rejects_any_state_but_on_board_or_taken(self) -> None:
        """SELECTED (which would change nothing) and an unknown state raise ValueError, leaving the board alone."""
        for new_state in (SELECTED, "selcted", ""):
            with self.subTest(new_state=new_state):
                starting_board = [[TAKEN, SELECTED, ON_BOARD]]
                with self.assertRaises(ValueError):
                    board.replace_selected(starting_board, new_state)
                self.assertEqual(starting_board, [[TAKEN, SELECTED, ON_BOARD]])


if __name__ == "__main__":
    unittest.main()
