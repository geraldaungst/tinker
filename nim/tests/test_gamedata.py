"""Tests for gamedata.py.

About this file: a draft authorship note. The test structure was written by
Claude (an AI model made by Anthropic) at Gerald's request. The cases are
carried over from the earlier nim_test.py, written by Gerald Aungst. See
"Who wrote the code" in README.md.
"""

import unittest

import board
import gamedata
from board import SELECTED


class SetPlayerNameTests(unittest.TestCase):
    """GameData.set_player_name() stores a name in one seat and changes nothing else.

    The setter stores exactly what it is given: cleaning happens before it, in controls.clean_player_name().
    """

    def setUp(self) -> None:
        """Build the game each test starts from: names Ann and Raj, a selected counter, and player 1 to move."""
        self.game = gamedata.GameData(("Ann", "Raj"), [3, 2], frozenset({1, 2}), False)
        self.game.gameboard = board.change_state(self.game.gameboard, 0, 0, SELECTED)
        self.game.starter_index = 1
        self.game.current_player = 1
        self.before = self._snapshot()

    def test_sets_the_name_of_the_chosen_seat(self) -> None:
        """Each seat takes the new name and the other seat keeps its own."""
        cases = [(0, "Zed", ["Zed", "Raj"]),
                 (1, "Zed", ["Ann", "Zed"])]
        self._check_stored(cases)

    def test_stores_the_name_exactly_as_given(self) -> None:
        """There is no trimming, no default for an empty name, and duplicate names are allowed."""
        cases = [(0, "  Zed  ", ["  Zed  ", "Raj"]),
                 (1, "", ["Ann", ""]),
                 (1, "Ann", ["Ann", "Ann"])]
        self._check_stored(cases)

    def test_rejects_a_seat_that_does_not_exist(self) -> None:
        """An index outside the two seats raises ValueError, including -1, which a list would accept."""
        for player_index in (-1, 2, 5):
            with self.subTest(player_index=player_index):
                self.setUp()  # Rows share one test method, so start each row from a fresh game
                with self.assertRaises(ValueError):
                    self.game.set_player_name(player_index, "Zed")
                self.assertEqual(self.game.player_names, ["Ann", "Raj"])
                self.assertEqual(self._snapshot(), self.before)

    def _check_stored(self, cases: list[tuple[int, str, list[str]]]) -> None:
        """Check that each (player_index, name, expected names) case stores the name and changes nothing else."""
        for player_index, name, expected in cases:
            with self.subTest(player_index=player_index, name=name):
                self.setUp()  # Rows share one test method, so start each row from a fresh game
                self.game.set_player_name(player_index, name)
                self.assertEqual(self.game.player_names, expected)
                self.assertEqual(self._snapshot(), self.before)

    def _snapshot(self) -> tuple:
        """Return everything about the game except the names, for checking that nothing else changed."""
        game = self.game
        return (game.starter_index, game.current_player, game.ending, list(game.start_piles),
                set(game.allowed_takes), game.misere, [pile.copy() for pile in game.gameboard])


if __name__ == "__main__":
    unittest.main()
