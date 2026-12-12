"""Tests for gamedata.py.

About this file: written entirely by Claude (an AI model made by
Anthropic) at Gerald Aungst's request. Gerald decided the structure and
reviewed the result. The test cases are carried over from the earlier
nim_test.py, which Gerald wrote. See "Who wrote the code" in
README.md.
"""

import unittest

import board
import gamedata
from board import ON_BOARD, SELECTED, TAKEN


GameEnding = gamedata.GameEnding

# Rules for the reset cases below: names Player 1 and Player 2, piles of 3 and 2, takes of 1 or 2, normal play
_FIRST_GAME = (("Player 1", "Player 2"), (3, 2), frozenset({1, 2}), False)

# Cases are (constructor arguments, reset arguments, expected state after the reset).
# The expected state is (player_names, start_piles, allowed_takes, misere, gameboard) as the object should hold
# them after the reset. Each gameboard is written out by hand from the pile sizes, using ON_BOARD. A reset never
# touches the names, so the names are the constructor's.
_RESET_CASES = [
    # The same rules passed again: only the board and the turn are fresh
    (_FIRST_GAME, _FIRST_GAME[1:],
     (["Player 1", "Player 2"], [3, 2], {1, 2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]])),
    # Every rule changes; the names stay as they were
    (_FIRST_GAME, ((4,), None, True),
     (["Player 1", "Player 2"], [4], None, True, [[ON_BOARD, ON_BOARD, ON_BOARD, ON_BOARD]])),
    # No limit on takes changes to a limit (None must not linger)
    ((("Ann", "Raj"), (4,), None, True),
     ((2, 2), frozenset({2}), False),
     (["Ann", "Raj"], [2, 2], {2}, False, [[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]])),
    # Reset handed mutable containers, as live data will be
    (_FIRST_GAME, ([1, 2, 3], {3}, False),
     (["Player 1", "Player 2"], [1, 2, 3], {3}, False,
      [[ON_BOARD], [ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD, ON_BOARD]])),
]

# Two endings already on record, for checking that an ending method refuses to record a second one
_RECORDED_ENDINGS = (GameEnding(winner=0, forfeited=False), GameEnding(winner=1, forfeited=True))


def _stale_game(constructor_args: tuple) -> gamedata.GameData:
    """Build a GameData and leave stale state behind: a selected counter, a changed turn and a recorded ending."""
    game = gamedata.GameData(*constructor_args)
    game.gameboard = board.change_state(game.gameboard, 0, 0, SELECTED)
    game.current_player = 1
    game.ending = GameEnding(winner=1, forfeited=True)
    return game


class GameDataConstructorTests(unittest.TestCase):
    """GameData() builds a game that owns its data and starts with player 0.

    Cases are (player_names, start_piles, allowed_takes, misere), each handing over a different mix of containers.
    """

    _CASES = [
        (("A", "B"), (3, 4, 5), frozenset({1, 2}), False),  # All immutable, the way the defaults arrive
        (["A", "B"], [3, 4, 5], {1, 2}, True),  # All mutable, the way live data arrives
        (("A", "B"), (15,), None, False),  # No limit on how many counters may be taken
    ]

    def test_converts_what_it_is_handed(self) -> None:
        """The names and piles become lists and the allowed takes become a set, or stay None for no limit."""
        for player_names, start_piles, allowed_takes, misere in self._CASES:
            with self.subTest(player_names=player_names, start_piles=start_piles, allowed_takes=allowed_takes):
                game = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
                self.assertEqual(type(game.player_names), list)
                self.assertEqual(type(game.start_piles), list)
                if allowed_takes is None:
                    self.assertEqual(game.allowed_takes, None)
                else:
                    self.assertEqual(type(game.allowed_takes), set)

    def test_keeps_its_own_copies(self) -> None:
        """The game never holds the caller's containers themselves."""
        for player_names, start_piles, allowed_takes, misere in self._CASES:
            with self.subTest(player_names=player_names, start_piles=start_piles, allowed_takes=allowed_takes):
                game = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
                self.assertTrue(game.player_names is not player_names, "player_names was not copied")
                self.assertTrue(game.start_piles is not start_piles, "start_piles was not copied")
                self.assertTrue(game.allowed_takes is not allowed_takes or allowed_takes is None,
                                "allowed_takes was not copied")

    def test_changing_its_copies_leaves_the_callers_data_alone(self) -> None:
        """Adding to the game's names, piles and takes changes nothing the caller passed in."""
        for player_names, start_piles, allowed_takes, misere in self._CASES:
            with self.subTest(player_names=player_names, start_piles=start_piles, allowed_takes=allowed_takes):
                game = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
                names_before = list(player_names)
                piles_before = list(start_piles)
                takes_before = None if allowed_takes is None else set(allowed_takes)
                game.player_names.append("Extra")
                game.start_piles.append(99)
                if game.allowed_takes is not None:
                    game.allowed_takes.add(99)
                self.assertEqual(list(player_names), names_before)
                self.assertEqual(list(start_piles), piles_before)
                self.assertEqual(None if allowed_takes is None else set(allowed_takes), takes_before)

    def test_two_games_do_not_share_counters(self) -> None:
        """Two games built from the same piles have separate boards."""
        for player_names, start_piles, allowed_takes, misere in self._CASES:
            with self.subTest(player_names=player_names, start_piles=start_piles, allowed_takes=allowed_takes):
                game = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
                other = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
                game.gameboard[0][0] = SELECTED
                self.assertEqual(other.gameboard[0][0], ON_BOARD)

    def test_first_game_starts_with_player_0(self) -> None:
        """A new game has player index 0 as its starter, and the first turn belongs to the starter."""
        game = gamedata.GameData(("Ann", "Raj"), [3], frozenset({1, 2}), False)
        self.assertEqual(game.starter_index, 0)
        self.assertEqual(game.current_player, 0)


class ResetTests(unittest.TestCase):
    """GameData.reset() starts a fresh game with new rules, and keeps the names and the starter.

    Each test dirties the game first (a selected counter, a changed turn and a recorded ending), so a stale value
    shows up as a failure.
    """

    def test_applies_the_new_rules_and_a_fresh_board(self) -> None:
        """Every rule and the board are what the reset was given, and the names stay in their seats."""
        attribute_names = ("player_names", "start_piles", "allowed_takes", "misere", "gameboard")
        for constructor_args, reset_args, expected in _RESET_CASES:
            with self.subTest(constructor_args=constructor_args, reset_args=reset_args):
                game = _stale_game(constructor_args)
                game.reset(*reset_args)
                for attribute_name, wanted in zip(attribute_names, expected):
                    self.assertEqual(getattr(game, attribute_name), wanted, attribute_name)

    def test_returns_the_turn_to_the_starter_and_clears_the_ending(self) -> None:
        """After a reset it is the starter's turn (player 0 in these cases) and no ending is recorded."""
        for constructor_args, reset_args, _ in _RESET_CASES:
            with self.subTest(constructor_args=constructor_args, reset_args=reset_args):
                game = _stale_game(constructor_args)
                game.reset(*reset_args)
                self.assertEqual(game.current_player, 0)
                self.assertEqual(game.starter_index, 0)
                self.assertEqual(game.ending, None)

    def test_reads_the_starter_and_keeps_the_names_and_the_starter(self) -> None:
        """The turn comes from the starter, and the reset changes neither the starter nor the names."""
        for starter_index in (0, 1):
            with self.subTest(starter_index=starter_index):
                names = ["Ann", "Raj"]
                game = gamedata.GameData(names, [3], frozenset({1, 2}), False)
                game.starter_index = starter_index
                game.current_player = 1 - starter_index
                game.ending = GameEnding(winner=0, forfeited=False)
                game.reset([4, 2], None, True)
                self.assertEqual(game.current_player, starter_index)
                self.assertEqual(game.starter_index, starter_index)
                self.assertEqual(game.player_names, names)
                self.assertEqual(game.ending, None)
                self.assertEqual(game.whose_turn(), names[starter_index])


class WhoseTurnTests(unittest.TestCase):
    """whose_turn() names the player at current_player."""

    def test_names_the_first_player_after_a_reset_and_the_second_after_the_turn_flips(self) -> None:
        """After a reset the first name is returned, and after the turn changes to player 1, the second."""
        for constructor_args, reset_args, expected in _RESET_CASES:
            with self.subTest(constructor_args=constructor_args, reset_args=reset_args):
                game = _stale_game(constructor_args)
                game.reset(*reset_args)
                expected_names = expected[0]
                self.assertEqual(game.whose_turn(), expected_names[0])
                game.current_player = 1
                self.assertEqual(game.whose_turn(), expected_names[1])


class NewGameStarterTests(unittest.TestCase):
    """new_game_starter() sets who starts the next game from the recorded ending.

    The loser starts after a played game. After a forfeit the winner starts, because the forfeiter gives up the
    right to go first. Player 0 is "Ann" in these cases.
    """

    def test_loser_starts_after_a_played_game(self) -> None:
        """After a played game the starter is the loser, whichever player won."""
        cases = [(("Ann", "Raj"), 0, False, 1),
                 (("Ann", "Raj"), 1, False, 0)]
        self._check_next_starter(cases)

    def test_winner_starts_after_a_forfeit(self) -> None:
        """After a forfeit the starter is the winner, whichever player won."""
        cases = [(("Ann", "Raj"), 0, True, 0),
                 (("Ann", "Raj"), 1, True, 1)]
        self._check_next_starter(cases)

    def test_raises_when_no_ending_is_recorded(self) -> None:
        """A game with no ending has no next starter, so the method raises and changes nothing."""
        game = gamedata.GameData(("Ann", "Raj"), [3], frozenset({1, 2}), False)
        self.assertEqual(game.ending, None)
        with self.assertRaises(ValueError):
            game.new_game_starter()
        self.assertEqual(game.starter_index, 0)

    def test_first_turn_of_the_new_game_belongs_to_the_starter(self) -> None:
        """The New Game sequence (starter method, then reset) gives the first turn to the right player.

        Cases are (player_names, winner, forfeited, expected starter), the same rule as the starter tests above.
        """
        cases = [(("Ann", "Raj"), 0, False, 1),
                 (("Ann", "Raj"), 1, False, 0),
                 (("Ann", "Raj"), 0, True, 0),
                 (("Ann", "Raj"), 1, True, 1)]
        for player_names, winner, forfeited, expected_starter in cases:
            with self.subTest(player_names=player_names, winner=winner, forfeited=forfeited):
                game = gamedata.GameData(player_names, [3, 2], frozenset({1, 2}), False)
                game.ending = GameEnding(winner=winner, forfeited=forfeited)
                game.new_game_starter()
                game.reset(game.start_piles, game.allowed_takes, game.misere)
                self.assertEqual(game.current_player, expected_starter)
                self.assertEqual(game.whose_turn(), player_names[expected_starter])
                self.assertEqual(game.player_names, list(player_names))
                self.assertEqual(game.ending, None)

    def test_each_ending_sets_the_starter_of_the_game_that_follows(self) -> None:
        """Play out a series of endings by hand and check the starter of each game that follows.

        Cases are (endings as (winner, forfeited) pairs, expected starter of each game that follows).
        """
        cases = [
            # Played games: the loser starts, so the starter alternates when the same player keeps winning
            ([(0, False), (0, False), (0, False)], [1, 1, 1]),
            # Played games, winners alternating with the starters: the loser starts each time
            ([(0, False), (1, False), (0, False)], [1, 0, 1]),
            # A forfeit by the player who started puts the winner first; a played game then puts the loser first
            ([(0, True), (0, False)], [0, 1]),
            ([(1, False), (1, True), (0, False)], [0, 1, 1]),
        ]
        for endings, expected_starters in cases:
            with self.subTest(endings=endings):
                game = gamedata.GameData(("Ann", "Raj"), [3], frozenset({1, 2}), False)
                starters = []
                for winner, forfeited in endings:
                    game.ending = GameEnding(winner=winner, forfeited=forfeited)
                    game.new_game_starter()
                    game.reset(game.start_piles, game.allowed_takes, game.misere)
                    starters.append(game.current_player)
                self.assertEqual(starters, expected_starters)

    def _check_next_starter(self, cases: list[tuple]) -> None:
        """Check each (names, winner, forfeited, expected starter) case: only the starter changes."""
        for player_names, winner, forfeited, expected in cases:
            with self.subTest(player_names=player_names, winner=winner, forfeited=forfeited):
                game = gamedata.GameData(player_names, [3], frozenset({1, 2}), False)
                game.ending = GameEnding(winner=winner, forfeited=forfeited)
                before = (list(game.player_names), [pile.copy() for pile in game.gameboard], game.current_player,
                          game.ending)
                result = game.new_game_starter()
                self.assertEqual(result, None)
                self.assertEqual(game.starter_index, expected)
                after = (game.player_names, game.gameboard, game.current_player, game.ending)
                self.assertEqual(after, before)


class IsStuckTests(unittest.TestCase):
    """is_stuck() is True when counters remain but no pile is large enough for the smallest allowed take.

    Cases are (start_piles, allowed_takes, board).
    """

    def test_is_true_when_every_pile_is_smaller_than_the_smallest_take(self) -> None:
        """A game with counters left and no legal move is stuck, at the start or after a move."""
        cases = [([3], {5}, [[ON_BOARD, ON_BOARD, ON_BOARD]]),  # stuck start
                 ([2, 3, 1], {4}, [[ON_BOARD] * 2, [ON_BOARD] * 3, [ON_BOARD]]),  # stuck start, several piles
                 ([3], {2}, [[TAKEN, TAKEN, ON_BOARD]]),  # stuck after a move
                 ([3, 1], {2}, [[TAKEN, TAKEN, ON_BOARD], [ON_BOARD]]),  # every pile too small
                 ([4, 4], {2}, [[TAKEN, TAKEN, TAKEN, ON_BOARD], [TAKEN, ON_BOARD, TAKEN, TAKEN]]),
                 ([3], {4, 9}, [[ON_BOARD, ON_BOARD, ON_BOARD]])]  # the smallest take is what counts
        self._check_stuck(cases, True)

    def test_is_false_when_a_pile_reaches_the_smallest_take(self) -> None:
        """One pile that is large enough for the smallest take is enough to keep the game going."""
        cases = [([2], {2}, [[ON_BOARD, ON_BOARD]]),  # exactly equal
                 ([3, 1], {2}, [[ON_BOARD, ON_BOARD, ON_BOARD], [ON_BOARD]]),  # one pile is enough
                 ([4, 4], {2}, [[TAKEN, TAKEN, TAKEN, ON_BOARD], [TAKEN, ON_BOARD, ON_BOARD, TAKEN]]),
                 ([3], {2, 9}, [[ON_BOARD, ON_BOARD, ON_BOARD]]),  # the largest take is too big, the smallest fits
                 ([3], {2}, [[TAKEN, ON_BOARD, ON_BOARD]])]
        self._check_stuck(cases, False)

    def test_counts_selected_counters_as_on_the_board(self) -> None:
        """A selected counter has not been taken, so it still counts toward the pile."""
        self._check_stuck([([3], {2}, [[TAKEN, SELECTED, TAKEN]]),  # one counter left, and it is selected
                           ([3], {3}, [[SELECTED, SELECTED, TAKEN]])], True)  # selected, still short of the take
        self._check_stuck([([3], {3}, [[SELECTED, SELECTED, ON_BOARD]]),  # selected plus on board reach it
                           ([3], {2}, [[SELECTED, ON_BOARD, TAKEN]])], False)

    def test_is_false_on_an_empty_board(self) -> None:
        """An empty board is game over, not stuck."""
        cases = [([3], {5}, [[TAKEN, TAKEN, TAKEN]]),
                 ([3, 2], {2, 3}, [[TAKEN, TAKEN, TAKEN], [TAKEN, TAKEN]]),
                 ([3], None, [[TAKEN, TAKEN, TAKEN]])]
        self._check_stuck(cases, False)

    def test_is_false_with_no_limit_on_takes(self) -> None:
        """With no limit on takes, any counter left can be taken."""
        cases = [([3], None, [[ON_BOARD, ON_BOARD, ON_BOARD]]),
                 ([3], None, [[TAKEN, TAKEN, ON_BOARD]])]
        self._check_stuck(cases, False)

    def test_is_false_when_the_take_set_contains_1(self) -> None:
        """A take set containing 1 is never stuck while a counter remains."""
        cases = [([1], {1, 3}, [[ON_BOARD]]),
                 ([3], {1, 2}, [[TAKEN, TAKEN, ON_BOARD]]),
                 ([3], {1}, [[TAKEN, TAKEN, SELECTED]])]
        self._check_stuck(cases, False)

    def _check_stuck(self, cases: list[tuple], expected: bool) -> None:
        """Check that is_stuck() returns `expected` for each (start_piles, allowed_takes, board) case."""
        for start_piles, allowed_takes, starting_board in cases:
            with self.subTest(start_piles=start_piles, allowed_takes=allowed_takes, starting_board=starting_board):
                game = gamedata.GameData(("Player 1", "Player 2"), start_piles, allowed_takes, False)
                game.gameboard = [pile.copy() for pile in starting_board]
                self.assertEqual(game.is_stuck(), expected)


class _EndingChecks:
    """The checks shared by the tests of the ending methods (a mixin: it has no tests of its own).

    _check_endings() covers positions where the board must come back unchanged: no selection is pending, or the
    method raises. _check_selection_cleared() covers a stuck or forfeit ending with a selection pending, which the
    method puts back on the board. apply_take() changes the board when it succeeds, so its tests use only the
    refusal check here.
    """

    def _check_endings(self, method_name: str, cases: list[tuple], existing: GameEnding | None = None) -> None:
        """Put a GameData in each position, call one ending method, and compare the record with `expected`.

        Cases are (start_piles, allowed_takes, misere, board, current_player, expected). `expected` is the
        GameEnding the method must record, None when it must record nothing, or an exception class when it must
        raise (the record must then stay as it was). `existing` is a record already in place before the call.
        The method must not change the board or the turn: these cases have no selection pending, or they raise.
        """
        for start_piles, allowed_takes, misere, board_to_check, current_player, expected in cases:
            with self.subTest(method_name=method_name, start_piles=start_piles, allowed_takes=allowed_takes,
                              misere=misere, board_to_check=board_to_check, current_player=current_player,
                              existing=existing):
                game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
                game.gameboard = [pile.copy() for pile in board_to_check]
                game.current_player = current_player
                game.ending = existing
                method = getattr(game, method_name)
                if isinstance(expected, type):
                    with self.assertRaises(expected):
                        method()
                    self.assertEqual(game.ending, existing)
                else:
                    method()
                    self.assertEqual(game.ending, expected)
                self.assertEqual(game.gameboard, board_to_check)
                self.assertEqual(game.current_player, current_player)

    def _check_selection_cleared(self, method_name: str, cases: list[tuple]) -> None:
        """Call one ending method with a selection pending and check the board, the record and the turn.

        Cases are (start_piles, allowed_takes, misere, board, current_player, expected board, expected ending).
        The expected board has the selected counters back ON_BOARD. The turn must not change.
        """
        for start_piles, allowed_takes, misere, board_before, current_player, expected_board, expected in cases:
            with self.subTest(method_name=method_name, start_piles=start_piles, allowed_takes=allowed_takes,
                              misere=misere, board_before=board_before, current_player=current_player):
                game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
                game.gameboard = [pile.copy() for pile in board_before]
                game.current_player = current_player
                getattr(game, method_name)()
                self.assertEqual(game.gameboard, expected_board)
                self.assertEqual(game.ending, expected)
                self.assertEqual(game.current_player, current_player)

    def _check_refuses_a_second_ending(self, method_name: str, cases: list[tuple]) -> None:
        """Check that the method raises ValueError with each recorded ending in place, and leaves the record alone."""
        for existing in _RECORDED_ENDINGS:
            self._check_endings(method_name, cases, existing)


class ApplyTakeTests(_EndingChecks, unittest.TestCase):
    """apply_take() turns the selected counters into taken ones, then records a win if the board is cleared or
    passes the turn if it is not.

    Cases are (start_piles, allowed_takes, misere, board, current_player, expected board, expected ending). The
    board holds the Take's counters as SELECTED, and the expected board has them TAKEN. current_player is the
    player taking. The turn stays with that player when an ending is recorded and passes to the other player when
    nothing is recorded, so the expected turn follows from the expected ending.
    """

    def test_last_mover_wins_a_cleared_board_in_normal_play(self) -> None:
        """When the Take clears the board the taker wins, with several piles or with no limit on takes too."""
        cases = [([3], {1, 2}, False, [[TAKEN, SELECTED, SELECTED]], 0, [[TAKEN] * 3],
                  GameEnding(winner=0, forfeited=False)),
                 ([3], {1, 2}, False, [[TAKEN, TAKEN, SELECTED]], 1, [[TAKEN] * 3],
                  GameEnding(winner=1, forfeited=False)),
                 ([2, 1, 3], {1, 2, 3}, False, [[TAKEN] * 2, [TAKEN], [SELECTED] * 3], 0,
                  [[TAKEN] * 2, [TAKEN], [TAKEN] * 3], GameEnding(winner=0, forfeited=False)),
                 ([3], None, False, [[SELECTED] * 3], 1, [[TAKEN] * 3], GameEnding(winner=1, forfeited=False))]
        self._check_apply_take(cases)

    def test_last_mover_loses_a_cleared_board_in_misere(self) -> None:
        """When the Take clears the board under misère rules the taker loses."""
        cases = [([3], {1, 2}, True, [[TAKEN, SELECTED, SELECTED]], 0, [[TAKEN] * 3],
                  GameEnding(winner=1, forfeited=False)),
                 ([3], {1, 2}, True, [[TAKEN, TAKEN, SELECTED]], 1, [[TAKEN] * 3],
                  GameEnding(winner=0, forfeited=False))]
        self._check_apply_take(cases)

    def test_takes_only_the_selected_counters_and_passes_the_turn_while_counters_remain(self) -> None:
        """Counters left on the board stay there, counters taken earlier stay taken, and other piles are untouched.

        Nothing is recorded, and the turn passes to the other player, whichever player took.
        """
        cases = [([3], {1, 2}, False, [[SELECTED, ON_BOARD, ON_BOARD]], 0, [[TAKEN, ON_BOARD, ON_BOARD]], None),
                 ([3, 2], {1, 2}, True, [[TAKEN, TAKEN, TAKEN], [SELECTED, ON_BOARD]], 1,
                  [[TAKEN, TAKEN, TAKEN], [TAKEN, ON_BOARD]], None),
                 # The selection in a middle pile, with counters on the board and taken counters in the other piles
                 ([2, 3, 2], {1, 2, 3}, False,
                  [[TAKEN, ON_BOARD], [ON_BOARD, SELECTED, SELECTED], [ON_BOARD, ON_BOARD]], 0,
                  [[TAKEN, ON_BOARD], [ON_BOARD, TAKEN, TAKEN], [ON_BOARD, ON_BOARD]], None)]
        self._check_apply_take(cases)

    def test_records_nothing_and_passes_the_turn_when_the_take_leaves_a_stuck_board(self) -> None:
        """A board left stuck is not a cleared board: the turn passes to the player who is now stuck.

        The stuck ending is recorded later, by log_stuck_ending(), which reads that player as current_player.
        """
        cases = [([3], {2}, False, [[SELECTED, SELECTED, ON_BOARD]], 0, [[TAKEN, TAKEN, ON_BOARD]], None),
                 ([3], {2}, True, [[SELECTED, SELECTED, ON_BOARD]], 1, [[TAKEN, TAKEN, ON_BOARD]], None)]
        self._check_apply_take(cases)

    def test_raises_before_changing_the_board_when_an_ending_is_already_recorded(self) -> None:
        """A recorded ending makes the method raise, the selection is still SELECTED and the turn has not passed.

        The check comes first, so this holds for a Take that would clear the board and one that would not.
        """
        cases = [([3], {1, 2}, False, [[TAKEN, SELECTED, SELECTED]], 0, ValueError),
                 ([3], {1, 2}, False, [[SELECTED, ON_BOARD, ON_BOARD]], 0, ValueError)]
        self._check_refuses_a_second_ending("apply_take", cases)

    def test_turns_alternate_over_a_whole_game(self) -> None:
        """Take after Take on one board, the turn passes each time until the Take that clears the board.

        One case: a pile of 4, takes of 1 or 2, normal play. Player 0 takes 1, player 1 takes 2, player 0 takes the
        last counter and wins, and the turn stays with player 0.
        """
        game = gamedata.GameData(("Ann", "Raj"), [4], {1, 2}, False)
        players_after_each_take = []
        for counters_to_select in ([0], [1, 2], [3]):
            for counter_index in counters_to_select:
                game.gameboard = board.change_state(game.gameboard, 0, counter_index, SELECTED)
            game.apply_take()
            players_after_each_take.append(game.current_player)
        self.assertEqual(players_after_each_take, [1, 0, 0])
        self.assertEqual(game.ending, GameEnding(winner=0, forfeited=False))
        self.assertEqual(game.gameboard, [[TAKEN] * 4])

    def _check_apply_take(self, cases: list[tuple]) -> None:
        """Call apply_take() in each position and compare the board, the record and whose turn it is."""
        for start_piles, allowed_takes, misere, board_before, current_player, expected_board, expected in cases:
            with self.subTest(start_piles=start_piles, allowed_takes=allowed_takes, misere=misere,
                              board_before=board_before, current_player=current_player):
                game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
                game.gameboard = [pile.copy() for pile in board_before]
                game.current_player = current_player
                result = game.apply_take()
                self.assertEqual(result, None)
                self.assertEqual(game.gameboard, expected_board)
                self.assertEqual(game.ending, expected)
                expected_player = current_player if expected is not None else 1 - current_player
                self.assertEqual(game.current_player, expected_player)


class LogStuckEndingTests(_EndingChecks, unittest.TestCase):
    """log_stuck_ending() records the result when the player to move is stuck.

    Cases are (start_piles, allowed_takes, misere, board, current_player, expected). The current player is the
    player who is stuck. The stuck player loses under normal play and wins under misère.
    """

    def test_stuck_player_loses_in_normal_play(self) -> None:
        """The other player wins, whichever player is stuck, with one pile or several."""
        cases = [([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=1, forfeited=False)),
                 ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 1, GameEnding(winner=0, forfeited=False)),
                 # Several piles, every pile too small
                 ([3, 1], {2}, False, [[TAKEN, TAKEN, ON_BOARD], [ON_BOARD]], 1,
                  GameEnding(winner=0, forfeited=False))]
        self._check_endings("log_stuck_ending", cases)

    def test_stuck_player_wins_in_misere(self) -> None:
        """The stuck player wins, whichever player is stuck."""
        cases = [([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=0, forfeited=False)),
                 ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 1, GameEnding(winner=1, forfeited=False))]
        self._check_endings("log_stuck_ending", cases)

    def test_puts_a_pending_selection_back_on_the_board(self) -> None:
        """A refused Take can leave a selection; the ending puts it back, under normal play or misère.

        Selected counters count as on the board for is_stuck(), so the position is still stuck with them.
        """
        cases = [([3], {2}, False, [[TAKEN, SELECTED, TAKEN]], 0, [[TAKEN, ON_BOARD, TAKEN]],
                  GameEnding(winner=1, forfeited=False)),
                 ([3], {2}, True, [[TAKEN, SELECTED, TAKEN]], 0, [[TAKEN, ON_BOARD, TAKEN]],
                  GameEnding(winner=0, forfeited=False)),
                 # Several piles: only the selected counter changes
                 ([3, 1], {2}, False, [[TAKEN, TAKEN, SELECTED], [ON_BOARD]], 1, [[TAKEN, TAKEN, ON_BOARD], [ON_BOARD]],
                  GameEnding(winner=0, forfeited=False))]
        self._check_selection_cleared("log_stuck_ending", cases)

    def test_raises_when_the_position_is_not_stuck(self) -> None:
        """A position that is not stuck (a legal move, no limit, or an empty board) raises ValueError."""
        cases = [([3], {2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD]], 0, ValueError),
                 ([3], {1, 2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError),
                 ([3], None, False, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError),
                 ([3], {2}, False, [[TAKEN, TAKEN, TAKEN]], 0, ValueError),
                 # A selection pending in a position that is not stuck: it stays selected
                 ([3], {2}, False, [[SELECTED, ON_BOARD, ON_BOARD]], 0, ValueError)]
        self._check_endings("log_stuck_ending", cases)

    def test_raises_when_an_ending_is_already_recorded(self) -> None:
        """A recorded ending makes the method raise, even in a position where it would otherwise record.

        A pending selection stays selected, because the check comes before the board changes.
        """
        cases = [([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError),
                 ([3], {2}, False, [[TAKEN, SELECTED, TAKEN]], 0, ValueError)]
        self._check_refuses_a_second_ending("log_stuck_ending", cases)


class LogForfeitEndingTests(_EndingChecks, unittest.TestCase):
    """log_forfeit_ending() records that the other player wins by forfeit.

    Cases are (start_piles, allowed_takes, misere, board, current_player, expected). The current player is the
    player who forfeits.
    """

    def test_other_player_wins_under_either_ending(self) -> None:
        """Whichever player forfeits, and under normal or misère play, the other player wins."""
        cases = [([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
                 ([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True)),
                 ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
                 ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True))]
        self._check_endings("log_forfeit_ending", cases)

    def test_forfeit_is_recorded_at_any_position(self) -> None:
        """A forfeit is recorded before any Take and on a stuck board (a pending selection has its own test)."""
        cases = [
            # Before anyone has taken a counter: legal under the rules (only the interface hides the button)
            ([3], {1, 2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True)),
            # A board left stuck
            ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
        ]
        self._check_endings("log_forfeit_ending", cases)

    def test_puts_a_pending_selection_back_on_the_board(self) -> None:
        """Counters selected before the forfeit go back on the board; taken counters and other piles are untouched."""
        cases = [([3, 2], {1, 2}, False, [[SELECTED, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], 0,
                  [[ON_BOARD, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], GameEnding(winner=1, forfeited=True)),
                 ([3, 2], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD], [SELECTED, SELECTED]], 1,
                  [[TAKEN, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], GameEnding(winner=0, forfeited=True))]
        self._check_selection_cleared("log_forfeit_ending", cases)

    def test_raises_when_an_ending_is_already_recorded(self) -> None:
        """A recorded ending makes the method raise; the record stays as it was and a selection stays selected."""
        cases = [([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, ValueError),
                 ([3], {1, 2}, False, [[TAKEN, SELECTED, ON_BOARD]], 0, ValueError)]
        self._check_refuses_a_second_ending("log_forfeit_ending", cases)


class EndingThenNewGameStarterTests(unittest.TestCase):
    """End to end: an ending method records the ending, then new_game_starter() reads it.

    Cases are (start_piles, allowed_takes, misere, board, current_player, expected starter index). The loser
    starts after a played game; after a forfeit the winner starts.
    """

    def test_after_a_cleared_board(self) -> None:
        """Normal play (last mover wins) and misère (last mover loses): the loser starts next."""
        cases = [([3], {1, 2}, False, [[TAKEN, SELECTED, SELECTED]], 0, 1),
                 ([3], {1, 2}, False, [[TAKEN, SELECTED, SELECTED]], 1, 0),
                 ([3], {1, 2}, True, [[TAKEN, SELECTED, SELECTED]], 0, 0),
                 ([3], {1, 2}, True, [[TAKEN, SELECTED, SELECTED]], 1, 1)]
        self._check_starter("apply_take", cases)

    def test_after_a_stuck_position(self) -> None:
        """Normal play and misère, each player stuck: the loser starts next."""
        cases = [([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, 0),
                 ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 1, 1),
                 ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, 1),
                 ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 1, 0)]
        self._check_starter("log_stuck_ending", cases)

    def test_after_a_forfeit(self) -> None:
        """Each player forfeiting, under either ending: the forfeiter does not start next."""
        cases = [([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, 1),
                 ([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 1, 0),
                 ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 0, 1),
                 ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 1, 0)]
        self._check_starter("log_forfeit_ending", cases)

    def _check_starter(self, method_name: str, cases: list[tuple]) -> None:
        """Check that, after the ending method records, new_game_starter() picks the expected starter."""
        for start_piles, allowed_takes, misere, board_to_check, current_player, expected in cases:
            with self.subTest(method_name=method_name, start_piles=start_piles, allowed_takes=allowed_takes,
                              misere=misere, board_to_check=board_to_check, current_player=current_player):
                game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
                game.gameboard = [pile.copy() for pile in board_to_check]
                game.current_player = current_player
                getattr(game, method_name)()
                game.new_game_starter()
                self.assertEqual(game.starter_index, expected, f"record: {game.ending}")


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
