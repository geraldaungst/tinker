"""Nim: the game's Python.

This file is for testing game logic in the console without the web interface.

About this file: written by Gerald Aungst and reviewed by Claude (an AI
model made by Anthropic). Claude wrote some of the later tests at
Gerald's request. See "Who wrote the code" in README.md.
"""

import board
import controls
import gamedata
import rules
from board import ON_BOARD, SELECTED, TAKEN
from rules import (PILE_COUNT_TOO_LARGE, PILE_COUNT_TOO_SMALL, PILE_SIZE_TOO_LARGE, PILE_SIZE_TOO_SMALL,
                   REFUSAL_CODES, REFUSAL_DISALLOWED, REFUSAL_MESSAGE, REFUSAL_TOO_MANY, REFUSAL_WRONG_PILE,
                   REFUSAL_ZERO, TAKE_SET_EMPTY, TAKE_TOO_LARGE, TAKE_TOO_SMALL)
from controls import (TAKE_1_2, TAKE_1_2_3, THREE_PILES, LAST_LOSES, ENDINGS)

# Define ANSI color codes
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"  # Resets the terminal back to default style

VALID = 1
INVALID = 0


def check_counts(board_to_check: list[list[str]]) -> list[int]:
    board_size = []
    for pile in board_to_check:
        board_size.append(len(pile))
    return board_size


def check_constructor(start_position: list[int], expected_outcome: int) -> None:
    gameboard = None  # Clears previous data from gameboard
    print(f"Constructing board from {start_position} | ", end="")
    if expected_outcome == VALID:
        gameboard = board.construct_board(start_position)
        assert check_counts(gameboard) == start_position
    else:
        try:
            gameboard = board.construct_board(start_position)
            raise AssertionError("expected ValueError for invalid start_position")
        except ValueError as e:
            print(f"{RED}  ** Board construction error: {e}{RESET} | ", end="")
    print(f"{BLUE}  Result -> {gameboard}{RESET}")


def check_state_change(board_to_check: list[list[str]], which_pile: int, which_counter: int, new_state: str,
                       expected: type | list[list[str]]) -> None:
    print(f"Board: {board_to_check} | ", end="")
    print(f"Testing state change to **{new_state}** for counter {which_counter} in pile {which_pile} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
            print(f"{YELLOW}  Result -> {gameboard}{RESET}\n")
        except expected as e:
            print(f"{RED}  ** State change error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified even though change_state raised an error"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        gameboard = board.change_state(board_to_check, which_pile, which_counter, new_state)
        assert gameboard == expected, "Game board dies not match expected outcome"
        assert board_copy == board_to_check, "Board was modified"

    print(f"{BLUE}  Result -> {gameboard}{RESET}")


def check_selection(board_to_check: list[list[str]], which_pile: int, which_counter: int,
                    allowed_takes: set[int] | None, expected: type | str | None) -> None:
    print(f"Board: {board_to_check}, Selecting pile {which_pile}, counter {which_counter} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = rules.check_legal_selection(board_to_check, which_pile, which_counter, allowed_takes)
            print(f"{BLUE}  Result -> {legal}{RESET}")
        except expected as e:
            print(f"{RED}  ** Legal selection error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.check_legal_selection(board_to_check, which_pile, which_counter,
                                           allowed_takes) == expected, ("check_legal_selection did not return expected "
                                                                        "result")
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_submission(board_to_check: list[list[str]], allowed_takes: set[int] | None,
                     expected: type | str | None) -> None:
    print(f"Board: {board_to_check} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            legal = rules.check_legal_submission(board_to_check, allowed_takes)
            print(f"{BLUE}  Result -> {legal}{RESET}")
        except expected as e:
            print(f"{RED}  ** Legal submission error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.check_legal_submission(board_to_check,
                                            allowed_takes) == expected, ("check_legal_submission did not return "
                                                                         "expected result")
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_winner(board_to_check: list[list[str]], last_mover: int, misere: bool, expected: type | int) -> None:
    print(f"Board: {board_to_check} | ", end="")
    board_copy = [pile.copy() for pile in board_to_check]
    if isinstance(expected, type):
        try:
            winner = rules.winner(board_to_check, last_mover, misere)
            print(f"{BLUE}  Result -> {winner}{RESET}")
        except expected as e:
            print(f"{RED}  ** Winner error: {e}{RESET}")
            assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
            return
        raise AssertionError(f"Expected {expected}, but no error was raised")
    else:
        assert rules.winner(board_to_check, last_mover, misere) == expected, "winner did not return expected result"
        assert board_copy == board_to_check, "Board was modified in a function that should not modify it"
        print(f"{BLUE}  Result -> {expected}{RESET}")


def check_rules_text(start_piles: list[int], allowed_takes: set[int] | None,
                     present: list[str], absent: list[str]) -> None:
    """Check generated rules text for key phrases, not whole sentences, so rewording does not break the test."""
    lines = rules.generate_rules_list(start_piles, allowed_takes)
    situation = f"piles={start_piles}, takes={allowed_takes}"
    for fragment in present:
        assert any(
            fragment in line for line in lines), f"'{fragment}' is missing from the rules for {situation}: {lines}"
    for fragment in absent:
        assert not any(
            fragment in line for line in lines), f"'{fragment}' should not appear in the rules for {situation}: {lines}"
    print(f"Rules text OK for {situation}")


def check_goal_text(misere: bool, present: list[str], absent: list[str]) -> None:
    """Check the generated goal sentence for key phrases, not the whole sentence, so rewording does not break the test."""
    goal = rules.generate_goal_text(misere)
    assert isinstance(goal, str), f"Goal text for misere={misere} should be a string, got {type(goal).__name__}"
    for fragment in present:
        assert fragment in goal, f"'{fragment}' is missing from the goal for misere={misere}: {goal!r}"
    for fragment in absent:
        assert fragment not in goal, f"'{fragment}' should not appear in the goal for misere={misere}: {goal!r}"
    print(f"Goal text OK for misere={misere}")


# Placeholder for expected values that must be supplied by hand. A reset case that still holds it fails loudly,
# so an unfinished case cannot pass by accident.
FILL_IN = object()


def check_copies(player_names: tuple[str, str] | list[str], start_piles: tuple[int, ...] | list[int],
                 allowed_takes: frozenset[int] | set[int] | None, misere: bool) -> None:
    """Check that GameData holds its own mutable copies, whatever kind of container it is handed."""
    situation = f"names={player_names}, piles={start_piles}, takes={allowed_takes}"
    print(f"Copy check for {situation} | ", end="")
    game = gamedata.GameData(player_names, start_piles, allowed_takes, misere)

    # The object converts what it is handed: lists for names and piles, a set (or None) for the allowed takes
    assert type(game.player_names) is list, f"player_names should be a list for {situation}"
    assert type(game.start_piles) is list, f"start_piles should be a list for {situation}"
    if allowed_takes is None:
        assert game.allowed_takes is None, f"None should stay None for {situation}"
    else:
        assert type(game.allowed_takes) is set, f"allowed_takes should be a set for {situation}"

    # The object keeps its own copies, never the caller's containers
    assert game.player_names is not player_names, f"player_names was not copied for {situation}"
    assert game.start_piles is not start_piles, f"start_piles was not copied for {situation}"
    assert game.allowed_takes is not allowed_takes or allowed_takes is None, \
        f"allowed_takes was not copied for {situation}"

    # Changing the object's copies leaves what the caller passed untouched
    names_before = list(player_names)
    piles_before = list(start_piles)
    takes_before = None if allowed_takes is None else set(allowed_takes)
    game.player_names.append("Extra")
    game.start_piles.append(99)
    if game.allowed_takes is not None:
        game.allowed_takes.add(99)
    assert list(player_names) == names_before, f"player_names changed through the object for {situation}"
    assert list(start_piles) == piles_before, f"start_piles changed through the object for {situation}"
    assert (None if allowed_takes is None else set(allowed_takes)) == takes_before, \
        f"allowed_takes changed through the object for {situation}"

    # Two objects built from the same piles must not share any counter
    other = gamedata.GameData(player_names, start_piles, allowed_takes, misere)
    game.gameboard[0][0] = SELECTED
    assert other.gameboard[0][0] == ON_BOARD, f"two GameData objects share a pile for {situation}"
    print(f"{BLUE}  OK{RESET}")


def check_reset(constructor_args: tuple, reset_args: tuple, expected: tuple | object) -> None:
    """Build a GameData, leave stale state behind, reset it, and compare every attribute with `expected`.

    `expected` is (player_names, start_piles, allowed_takes, misere, gameboard) as the object should hold them
    after the reset. The turn is checked separately: it must always return to the first player.
    """
    print(f"Reset {constructor_args} -> {reset_args} | ", end="")
    assert expected is not FILL_IN, "The expected values for this reset case have not been filled in"
    game = gamedata.GameData(*constructor_args)

    # Leave stale state behind: a selected counter and a changed turn
    game.gameboard = board.change_state(game.gameboard, 0, 0, SELECTED)
    game.current_player = 1
    game.ending = gamedata.GameEnding(winner=1, forfeited=True)

    game.reset(*reset_args)
    attribute_names = ("player_names", "start_piles", "allowed_takes", "misere", "gameboard")
    for attribute_name, wanted in zip(attribute_names, expected):
        actual = getattr(game, attribute_name)
        assert actual == wanted, f"{attribute_name} after reset is {actual}, expected {wanted}"
    assert game.current_player == 0, f"current_player after reset is {game.current_player}, expected 0"
    assert game.ending is None, f"ending after reset is {game.ending}, expected None"

    # whose_turn() names the player at current_player: the first name after a reset, the second after the turn flips
    assert game.whose_turn() == expected[0][0], \
        f"whose_turn() after reset is {game.whose_turn()}, expected {expected[0][0]}"
    game.current_player = 1
    assert game.whose_turn() == expected[0][1], \
        f"whose_turn() on the second turn is {game.whose_turn()}, expected {expected[0][1]}"
    print(f"{BLUE}  OK{RESET}")


def check_player_order(player_names: tuple[str, str] | list[str], winner: int, forfeited: bool,
                       expected: list[str] | object) -> None:
    """Record an ending by hand, ask who starts the next game, and compare with `expected`.

    This tests only the order rule: the loser starts after a played game, and after a forfeit the winner starts
    (the forfeiter gives up the right to go first). The method must only read the game: the board, the turn, the
    names and the record must be unchanged afterward, and the list it returns must not be the object's own
    `player_names` list.
    """
    print(f"Next game order | names {player_names}, winner {winner}, forfeited {forfeited} | ", end="")
    assert expected is not FILL_IN, "The expected player order for this case has not been filled in"
    game = gamedata.GameData(player_names, [3], frozenset({1, 2}), False)
    game.ending = gamedata.GameEnding(winner=winner, forfeited=forfeited)
    before = (list(game.player_names), [pile.copy() for pile in game.gameboard], game.current_player, game.ending)

    result = game.new_game_player_list()

    assert result == expected, f"new_game_player_list() returned {result}, expected {expected}"
    assert result is not game.player_names, "new_game_player_list() returned the object's own player_names list"
    after = (game.player_names, game.gameboard, game.current_player, game.ending)
    assert after == before, f"new_game_player_list() changed the game: {before} -> {after}"
    print(f"{BLUE}  Result -> {result}{RESET}")


def check_order_without_ending() -> None:
    """A game with no ending recorded has no next-game order: new_game_player_list() must raise."""
    print("Next game order with no ending recorded | ", end="")
    game = gamedata.GameData(("Ann", "Raj"), [3], frozenset({1, 2}), False)
    assert game.ending is None, f"A new game should have no ending recorded, found {game.ending}"
    try:
        game.new_game_player_list()
    except ValueError as e:
        print(f"{RED}  ** {e}{RESET}")
    else:
        raise AssertionError("new_game_player_list() should raise when no ending is recorded")


def check_ending(method_name: str, start_piles: list[int], allowed_takes: set[int] | None, misere: bool,
                 board_to_check: list[list[str]], current_player: int, expected: object,
                 existing: object = None) -> None:
    """Put a GameData in a position, call one ending method, and compare the record with `expected`.

    `expected` is the GameEnding the method must record, None when it must record nothing, or an exception class
    when it must raise (the record must then stay as it was). `existing` is a record already in place before the
    call. Whatever happens, the method must not change the board or the turn.
    """
    print(f"{method_name} | piles {start_piles}, takes {allowed_takes}, misere {misere}, board {board_to_check}, "
          f"current_player {current_player}, existing {existing} | ", end="")
    game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
    game.gameboard = [pile.copy() for pile in board_to_check]
    game.current_player = current_player
    game.ending = existing
    method = getattr(game, method_name)

    if isinstance(expected, type):
        try:
            method()
        except expected as e:
            print(f"{RED}  ** {e}{RESET}")
        else:
            raise AssertionError(f"{method_name}() should have raised {expected.__name__}")
        assert game.ending == existing, f"{method_name}() changed the record while raising: {game.ending}"
    else:
        method()
        assert game.ending == expected, f"{method_name}() recorded {game.ending}, expected {expected}"
        print(f"{BLUE}  OK{RESET}")
    assert game.gameboard == board_to_check, f"{method_name}() changed the board: {game.gameboard}"
    assert game.current_player == current_player, f"{method_name}() changed the turn: {game.current_player}"


def check_ending_then_order(method_name: str, start_piles: list[int], allowed_takes: set[int] | None, misere: bool,
                            board_to_check: list[list[str]], current_player: int, expected: list[str]) -> None:
    """End-to-end: an ending method records the ending, then new_game_player_list() reads it."""
    print(f"{method_name} then next game order | piles {start_piles}, takes {allowed_takes}, misere {misere}, "
          f"board {board_to_check}, current_player {current_player} | ", end="")
    game = gamedata.GameData(("Ann", "Raj"), start_piles, allowed_takes, misere)
    game.gameboard = [pile.copy() for pile in board_to_check]
    game.current_player = current_player
    getattr(game, method_name)()
    result = game.new_game_player_list()
    assert result == expected, f"The next game order is {result}, expected {expected} (record: {game.ending})"
    print(f"{BLUE}  Result -> {result}{RESET}")


def main():
    # -----------------------
    # Test board constructor
    # -----------------------
    start_positions = [([3, 2], VALID), ([4], VALID), ([3, 0, 5], INVALID), ([], INVALID), ([-2], INVALID)]
    for start_position, expected in start_positions:
        check_constructor(start_position, expected)

    # -------------------------
    # Test counter state change
    # -------------------------
    cases = [([[ON_BOARD]], (0, 0, SELECTED), [[SELECTED]]),
             ([[ON_BOARD]], (0, 0, TAKEN), [[TAKEN]]),
             ([[ON_BOARD]], (0, 0, ON_BOARD), ValueError),
             ([[SELECTED]], (0, 0, SELECTED), ValueError),
             ([[SELECTED]], (0, 0, TAKEN), [[TAKEN]]),
             ([[SELECTED]], (0, 0, ON_BOARD), [[ON_BOARD]]),
             ([[TAKEN]], (0, 0, SELECTED), ValueError),
             ([[TAKEN]], (0, 0, TAKEN), ValueError),
             ([[TAKEN]], (0, 0, ON_BOARD), ValueError),
             ([[ON_BOARD], [ON_BOARD]], (0, 0, SELECTED), [[SELECTED], [ON_BOARD]]),
             ([[ON_BOARD, ON_BOARD]], (0, 1, TAKEN), [[ON_BOARD, TAKEN]]),
             ([[ON_BOARD]], (1, 0, SELECTED), IndexError),
             ([[ON_BOARD]], (0, 0, "selcted"), ValueError),
             ([[ON_BOARD, SELECTED]], (0, -1, TAKEN), ValueError),
             ([[ON_BOARD, SELECTED], [SELECTED, TAKEN]], (-1, 0, TAKEN), ValueError),
             ([[SELECTED, TAKEN], [ON_BOARD, SELECTED]], (1, 2, SELECTED), IndexError)
             ]

    for starting_board, state_change, expected in cases:
        which_pile, which_counter, new_state = state_change
        check_state_change(starting_board, which_pile, which_counter, new_state, expected)

    # -----------------------
    # Test check_legal_selection
    # -----------------------
    cases = [
        # Basic legality
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, None),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], (0, 0), {1, 2}, None),
        ([[ON_BOARD], [ON_BOARD], [ON_BOARD]], (2, 0), {1}, None),

        # Take limit
        ([[SELECTED, ON_BOARD, ON_BOARD]], (0, 1), {1, 2}, None),
        ([[SELECTED, SELECTED, ON_BOARD]], (0, 2), {1, 2}, REFUSAL_TOO_MANY),
        ([[ON_BOARD, ON_BOARD]], (0, 0), {1}, None),
        ([[SELECTED, ON_BOARD]], (0, 1), {1}, REFUSAL_TOO_MANY),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], (0, 0), {2, 3}, None),
        ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], (0, 2), None, None),

        # Single-pile rule
        ([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 0), {1, 2}, REFUSAL_WRONG_PILE),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {1, 2}, REFUSAL_WRONG_PILE),
        ([[ON_BOARD, ON_BOARD], [SELECTED, ON_BOARD]], (1, 1), {1, 2}, None),

        # Single-pile precedence over take limit
        ([[SELECTED, ON_BOARD], [ON_BOARD, ON_BOARD]], (1, 1), {1}, REFUSAL_WRONG_PILE),

        # Counter state
        ([[SELECTED, ON_BOARD]], (0, 0), {1, 2}, ValueError),
        ([[TAKEN, ON_BOARD]], (0, 0), {1, 2}, ValueError),
        ([[TAKEN, ON_BOARD, SELECTED]], (0, 1), {1, 2}, None),

        # Corrupt board (selections in two piles, or too many selections total)
        ([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
        ([[SELECTED, ON_BOARD], [SELECTED, ON_BOARD]], (0, 0), {5}, ValueError),
        ([[SELECTED, TAKEN], [SELECTED, ON_BOARD]], (0, 1), {5}, ValueError),
        ([[SELECTED, ON_BOARD], [TAKEN, SELECTED]], (0, 2), {1}, ValueError),
        ([[SELECTED, SELECTED], [ON_BOARD, ON_BOARD]], (1, 0), {1}, ValueError),

        # Bad arguments
        ([[ON_BOARD]], (-1, 0), {1}, ValueError),
        ([[ON_BOARD]], (0, -1), {1}, ValueError),
        ([[ON_BOARD]], (1, 0), {1}, IndexError),
        ([[ON_BOARD]], (0, 1), {1}, IndexError),
        ([[ON_BOARD]], (0, 0), set(), ValueError),
    ]

    for starting_board, selection, allowed_takes, expected in cases:
        which_pile, which_counter = selection
        check_selection(starting_board, which_pile, which_counter, allowed_takes, expected)

    # -----------------------
    # Test check_legal_submission
    # -----------------------
    cases = [
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], None, REFUSAL_ZERO),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], {1, 2}, REFUSAL_ZERO),
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], set(), ValueError),
        ([[SELECTED, ON_BOARD, ON_BOARD]], {1, 2}, None),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], None, None),
        ([[SELECTED, SELECTED, ON_BOARD, ON_BOARD]], {1, 3, 4}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, TAKEN, ON_BOARD]], {1, 2}, None),
        ([[ON_BOARD, SELECTED, TAKEN, ON_BOARD]], {2, 3}, REFUSAL_DISALLOWED),
        ([[SELECTED, SELECTED, SELECTED, ON_BOARD]], {1, 2}, REFUSAL_DISALLOWED),
        ([[TAKEN, ON_BOARD], [SELECTED, SELECTED, TAKEN]], {1, 2}, None),
        ([[TAKEN, ON_BOARD], [SELECTED, ON_BOARD, TAKEN]], {2, 3}, REFUSAL_DISALLOWED),
    ]

    for starting_board, allowed_takes, expected in cases:
        check_submission(starting_board, allowed_takes, expected)

    # -----------------------
    # Test winner
    # -----------------------
    cases = [
        ([[TAKEN, TAKEN, TAKEN]], 0, False, 0),
        ([[TAKEN, TAKEN, TAKEN]], 1, False, 1),
        ([[TAKEN, TAKEN, TAKEN]], 0, True, 1),
        ([[TAKEN, TAKEN, TAKEN]], 1, True, 0),
        ([[TAKEN, TAKEN, TAKEN]], 2, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN]], 100, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN]], -1, False, ValueError),
        ([[SELECTED, TAKEN, TAKEN]], 0, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN]], 1, False, ValueError),
        ([[TAKEN, TAKEN, TAKEN], [SELECTED, TAKEN, TAKEN], [TAKEN, TAKEN, TAKEN]], 1, False, ValueError),
        ([[TAKEN, TAKEN, ON_BOARD]], 1, False, None),
        ([[TAKEN, TAKEN, ON_BOARD]], 0, True, None),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, False, 0),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, False, 1),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 0, True, 1),
        ([[TAKEN, TAKEN], [TAKEN, TAKEN]], 1, True, 0),
        ([[TAKEN, TAKEN], [ON_BOARD, TAKEN]], 0, False, None),
        ([[TAKEN, ON_BOARD], [TAKEN, TAKEN]], 0, False, None),
    ]

    for starting_board, last_mover, misere, expected in cases:
        check_winner(starting_board, last_mover, misere, expected)

    # -----------------------
    # Check that all refusal codes have a message
    # -----------------------
    for refusal_code in REFUSAL_CODES:
        assert refusal_code in REFUSAL_MESSAGE, f"{refusal_code} not in REFUSAL MESSAGE"
    print("All refusal codes have a corresponding message.")

    # -----------------------
    # Check rules generation is accurate
    # -----------------------
    # Cases are (start_piles, allowed_takes, phrases that must appear, phrases that must not appear).
    # Each case targets one branch of generate_rules_list.
    cases = [
        # Pile count: singular and plural, and the same-pile line only when there are several piles
        ([10], {1, 2}, ["has 1 pile."], ["piles", "one pile"]),
        ([3, 4, 5], {1, 2}, ["has 3 piles.", "one pile"], []),
        ([3, 4, 5], None, ["one pile"], []),

        # Take list: wording, plural only for {1}, sorted order, and the separator for 2 and 3+ numbers
        ([10], {1, 2}, ["1 or 2 counters"], []),
        ([10], {1}, ["1 counter"], ["1 counters"]),
        ([10], {2}, ["2 counters"], ["2 counter "]),
        ([10], {1, 3, 4}, ["1, 3 or 4 counters"], []),
        ([10], {9, 2, 5, 7}, ["2, 5, 7 or 9 counters"], []),
        ([10], None, ["1 or more counters"], ["or 2"]),
    ]

    for start_piles, allowed_takes, present, absent in cases:
        check_rules_text(start_piles, allowed_takes, present, absent)

    # The rules list no longer states who wins; that is the goal text's job
    for start_piles, allowed_takes in [([10], {1, 2}), ([3, 4, 5], None)]:
        check_rules_text(start_piles, allowed_takes, [], ["wins", "loses", "last counter"])

    # -----------------------
    # Check goal text is accurate
    # -----------------------
    # Cases are (misere, phrases that must appear, phrases that must not appear).
    # Normal play: making the last move wins. Misère: the player who makes the last move loses, so the goal is to make
    # the other player move last.
    goal_cases = [
        (False, ["To win:", "Make the last move"], ["other player"]),
        (True, ["To win:", "other player", "move last"], ["Make the last move"]),
    ]

    for misere, present, absent in goal_cases:
        check_goal_text(misere, present, absent)

    # An empty take set is a programming error and must raise, not produce text
    try:
        rules.generate_rules_list([10], set())
    except ValueError as e:
        print(f"{RED}  ** Rules generation error: {e}{RESET}")
    else:
        raise AssertionError("expected ValueError for an empty take set")

    # -----------------------
    # Test GameData
    # -----------------------
    # Cases are (player_names, start_piles, allowed_takes, misere), each handing over a different mix of containers.
    copy_cases = [
        (("A", "B"), (3, 4, 5), frozenset({1, 2}), False),  # All immutable, the way the defaults arrive
        (["A", "B"], [3, 4, 5], {1, 2}, True),  # All mutable, the way live data arrives
        (("A", "B"), (15,), None, False),  # No limit on how many counters may be taken
    ]
    for case in copy_cases:
        check_copies(*case)

    # Cases are (constructor arguments, reset arguments, expected state after the reset).
    # object should hold them after the reset. Write each gameboard out by hand from the pile sizes, using ON_BOARD.
    # Each check_reset call also dirties the board and the turn first, so a stale value shows up as a failure.
    first = (("Player 1", "Player 2"), (3, 2), frozenset({1, 2}), False)
    reset_cases = [
        # The same rules passed again: only the board and the turn are fresh
        (first, first,
         (["Player 1", "Player 2"], [3, 2], {1, 2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]])),
        # Every rule and both names change
        (first, (("Ann", "Raj"), (4,), None, True),
         (["Ann", "Raj"], [4], None, True, [[ON_BOARD, ON_BOARD, ON_BOARD, ON_BOARD]])),
        # No limit on takes changes to a limit (None must not linger)
        ((("Ann", "Raj"), (4,), None, True),
         (("Ann", "Raj"), (2, 2), frozenset({2}), False),
         (["Ann", "Raj"], [2, 2], {2}, False, [[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]])),
        # Names reordered, as when the loser starts the next game
        (first, (("Player 2", "Player 1"), (3, 2), frozenset({1, 2}), False),
         (["Player 2", "Player 1"], [3, 2], {1, 2}, False)),
        # Reset handed mutable containers, as live data will be
        (first, (["Ann", "Raj"], [1, 2, 3], {3}, False),
         (["Ann", "Raj"], [1, 2, 3], {3}, False, [[ON_BOARD], [ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD, ON_BOARD]])),
    ]
    for constructor_args, reset_args, expected in reset_cases:
        check_reset(constructor_args, reset_args, expected)

    # -----------------------
    # Test GameData.new_game_player_list
    # -----------------------
    # Cases are (player_names, winner, forfeited, expected order of names for the next game).
    # The ending is recorded by hand here. After a played game the loser starts. After a forfeit the winner starts,
    # because the forfeiter gives up the right to go first. Player 1 is index 0 ("Ann" in these cases).
    names = ("Ann", "Raj")
    order_cases = [
        # Played game, each player winning
        (names, 0, False, ["Raj", "Ann"]),
        (names, 1, False, ["Ann", "Raj"]),
        # Forfeit, each player winning
        (names, 0, True, ["Ann", "Raj"]),
        (names, 1, True, ["Raj", "Ann"]),
    ]
    for player_names, winner, forfeited, expected in order_cases:
        check_player_order(player_names, winner, forfeited, expected)

    # No record means no order
    check_order_without_ending()

    # -----------------------
    # Test the GameData ending methods
    # -----------------------
    # Cases are (start_piles, allowed_takes, misere, board, current_player, expected).
    # `expected` is the GameEnding the method must record, None when it must record nothing, or an exception class
    # when it must raise. Who is `current_player` depends on the ending:
    #   cleared board: the last mover (the turn is not flipped at game over); the Take's counters are already TAKEN
    #   stuck: the player who is stuck; forfeit: the player who forfeits.
    GameEnding = gamedata.GameEnding

    # Cleared-board Take: ends the game only on an empty board (the last mover wins, or loses under misere)
    cleared_cases = [
        # Empty board, normal play
        ([3], {1, 2}, False, [[TAKEN, TAKEN, TAKEN]], 0, GameEnding(winner=0, forfeited=False)),
        ([3], {1, 2}, False, [[TAKEN, TAKEN, TAKEN]], 1, GameEnding(winner=1, forfeited=False)),
        # Empty board, misere
        ([3], {1, 2}, True, [[TAKEN, TAKEN, TAKEN]], 0, GameEnding(winner=1, forfeited=False)),
        ([3], {1, 2}, True, [[TAKEN, TAKEN, TAKEN]], 1, GameEnding(winner=0, forfeited=False)),
        # Several piles, and No Limit
        ([2, 1, 3], {1, 2, 3}, False, [[TAKEN] * 2, [TAKEN], [TAKEN] * 3], 0, GameEnding(winner=0, forfeited=False)),
        ([3], None, False, [[TAKEN, TAKEN, TAKEN]], 1, GameEnding(winner=1, forfeited=False)),
        # Counters left: the game goes on and nothing is recorded
        ([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, None),
        ([3, 2], {1, 2}, True, [[TAKEN, TAKEN, TAKEN], [ON_BOARD, ON_BOARD]], 1, None),
        # A board left stuck is not a cleared board: nothing is recorded (the stuck ending is a separate method)
        ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, None),
        ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 1, None),
    ]
    for start_piles, allowed_takes, misere, board_to_check, current_player, expected in cleared_cases:
        check_ending("log_cleared_take_ending", start_piles, allowed_takes, misere, board_to_check, current_player,
                     expected)

    # Stuck ending: the stuck player loses under normal play and wins under misere
    stuck_ending_cases = [
        # Normal play, each player stuck
        ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=1, forfeited=False)),
        ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 1, GameEnding(winner=0, forfeited=False)),
        # Misere, each player stuck
        ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=0, forfeited=False)),
        ([3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 1, GameEnding(winner=1, forfeited=False)),
        # Several piles, every pile too small
        ([3, 1], {2}, False, [[TAKEN, TAKEN, ON_BOARD], [ON_BOARD]], 1, GameEnding(winner=0, forfeited=False)),
        # The stuck player has a selection pending (a refused Take with something selected)
        ([3], {2}, False, [[TAKEN, SELECTED, TAKEN]], 0, GameEnding(winner=1, forfeited=False)),
        ([3], {2}, True, [[TAKEN, SELECTED, TAKEN]], 0, GameEnding(winner=0, forfeited=False)),
        # Not a stuck position: the method must raise
        ([3], {2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD]], 0, ValueError),
        ([3], {1, 2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError),
        ([3], None, False, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError),
        ([3], {2}, False, [[TAKEN, TAKEN, TAKEN]], 0, ValueError),
    ]
    for start_piles, allowed_takes, misere, board_to_check, current_player, expected in stuck_ending_cases:
        check_ending("log_stuck_ending", start_piles, allowed_takes, misere, board_to_check, current_player, expected)

    # Forfeit ending: the other player wins, under either ending and at any position
    forfeit_cases = [
        ([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
        ([3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True)),
        ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
        ([3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True)),
        # A pending selection
        ([3, 2], {1, 2}, False, [[SELECTED, ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], 0,
         GameEnding(winner=1, forfeited=True)),
        # Before anyone has taken a counter: legal under the rules (only the interface hides the button)
        ([3], {1, 2}, False, [[ON_BOARD, ON_BOARD, ON_BOARD]], 1, GameEnding(winner=0, forfeited=True)),
        # A board left stuck
        ([3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, GameEnding(winner=1, forfeited=True)),
    ]
    for start_piles, allowed_takes, misere, board_to_check, current_player, expected in forfeit_cases:
        check_ending("log_forfeit_ending", start_piles, allowed_takes, misere, board_to_check, current_player,
                     expected)

    # An ending that is already recorded makes every ending method raise, and the record stays as it was.
    # Each position is one where the method would otherwise record. The cleared-board method also raises on a Take
    # that would end nothing, because it checks first.
    for already in (GameEnding(winner=0, forfeited=False), GameEnding(winner=1, forfeited=True)):
        check_ending("log_cleared_take_ending", [3], {1, 2}, False, [[TAKEN, TAKEN, TAKEN]], 0, ValueError, already)
        check_ending("log_cleared_take_ending", [3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, ValueError,
                     already)
        check_ending("log_stuck_ending", [3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, ValueError, already)
        check_ending("log_forfeit_ending", [3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, ValueError, already)

    # End to end: an ending method records, then new_game_player_list() reads the record.
    # Cases are (method, start_piles, allowed_takes, misere, board, current_player, expected order of names).
    # The loser starts after a played game; after a forfeit the winner starts.
    end_to_end_cases = [
        # Cleared board, normal play (last mover wins) and misere (last mover loses)
        ("log_cleared_take_ending", [3], {1, 2}, False, [[TAKEN] * 3], 0, ["Raj", "Ann"]),
        ("log_cleared_take_ending", [3], {1, 2}, False, [[TAKEN] * 3], 1, ["Ann", "Raj"]),
        ("log_cleared_take_ending", [3], {1, 2}, True, [[TAKEN] * 3], 0, ["Ann", "Raj"]),
        ("log_cleared_take_ending", [3], {1, 2}, True, [[TAKEN] * 3], 1, ["Raj", "Ann"]),
        # Stuck, normal play and misere, each player stuck
        ("log_stuck_ending", [3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 0, ["Ann", "Raj"]),
        ("log_stuck_ending", [3], {2}, False, [[TAKEN, TAKEN, ON_BOARD]], 1, ["Raj", "Ann"]),
        ("log_stuck_ending", [3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 0, ["Raj", "Ann"]),
        ("log_stuck_ending", [3], {2}, True, [[TAKEN, TAKEN, ON_BOARD]], 1, ["Ann", "Raj"]),
        # Forfeit, each player forfeiting, under either ending: the forfeiter does not start
        ("log_forfeit_ending", [3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 0, ["Raj", "Ann"]),
        ("log_forfeit_ending", [3], {1, 2}, False, [[TAKEN, ON_BOARD, ON_BOARD]], 1, ["Ann", "Raj"]),
        ("log_forfeit_ending", [3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 0, ["Raj", "Ann"]),
        ("log_forfeit_ending", [3], {1, 2}, True, [[TAKEN, ON_BOARD, ON_BOARD]], 1, ["Ann", "Raj"]),
    ]
    for method_name, start_piles, allowed_takes, misere, board_to_check, current_player, expected in end_to_end_cases:
        check_ending_then_order(method_name, start_piles, allowed_takes, misere, board_to_check, current_player,
                                expected)


    # -----------------------
    # Test rules.game_started()
    # -----------------------
    # Cases are (board, expected outcome).
    # Board is a test board configuration
    # Expected outcome is a bool for the expected return value of the function
    game_started_cases = [
        ([[ON_BOARD, ON_BOARD, ON_BOARD]], False),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD]], False),
        ([[SELECTED, SELECTED, SELECTED]], False),
        ([[SELECTED, SELECTED], [SELECTED, SELECTED]], False),
        ([[TAKEN, ON_BOARD, ON_BOARD]], True),
        ([[ON_BOARD, ON_BOARD, TAKEN]], True),
        ([[ON_BOARD, TAKEN], [ON_BOARD, ON_BOARD]], True),
        ([[ON_BOARD, ON_BOARD], [TAKEN, ON_BOARD]], True),
        ([[ON_BOARD, SELECTED, TAKEN]], True),
        ([[SELECTED, SELECTED, TAKEN]], True),
        ([[SELECTED, TAKEN], [ON_BOARD, ON_BOARD]], True),
        ([[ON_BOARD, SELECTED], [TAKEN, ON_BOARD]], True),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, ON_BOARD], [TAKEN, ON_BOARD]], True),
        ([[ON_BOARD, ON_BOARD], [ON_BOARD, TAKEN], [SELECTED, ON_BOARD]], True),
    ]

    for board_to_check, expected in game_started_cases:
        print(f"Testing {board_to_check}: | ", end="")
        assert rules.game_started(board_to_check) == expected, f"game_started({board_to_check}) should be {expected}"
        print(f"{BLUE} Result -> {expected}{RESET}")

    # -----------------------
    # Test rules.validate_rules()
    # -----------------------
    # Cases are (start_piles, allowed_takes, misere, expected).
    # Expected is either a list of violation codes or an exception type the call must raise.
    # Codes are compared without regard to order, but each code must appear exactly as many times as listed
    # (a code is reported once however many piles or takes trigger it).
    # The caps are written as literal numbers (6 piles, 40 counters, takes of 9) so that the tests state the
    # spec. If a cap in limits.py changes on purpose, the boundary cases here must change with it.
    validate_rules_cases = [
        # Valid rule sets
        ([15], {1, 2}, False, []),
        ([15], None, False, []),
        ([1], {1}, True, []),  # smallest of everything
        ([40] * 6, set(range(1, 10)), False, []),  # largest of everything
        ([3], {9}, False, []),  # a take larger than every pile is valid by design (no stuck-position rule yet)
        # Pile count: 6 vs 7, and none
        ([5] * 6, {1}, False, []),
        ([5] * 7, {1}, False, [PILE_COUNT_TOO_LARGE]),
        ([], {1}, False, [PILE_COUNT_TOO_SMALL]),
        # Pile size: 40 vs 41, and 1 vs 0
        ([40], None, False, []),
        ([41], None, False, [PILE_SIZE_TOO_LARGE]),
        ([1], None, False, []),
        ([0], None, False, [PILE_SIZE_TOO_SMALL]),
        ([-3], None, False, [PILE_SIZE_TOO_SMALL]),
        ([5, 41, 50], None, False, [PILE_SIZE_TOO_LARGE]),  # reported once
        ([0, 41], None, False, [PILE_SIZE_TOO_SMALL, PILE_SIZE_TOO_LARGE]),
        # Take size: 9 vs 10, and 1 vs 0
        ([15], {9}, False, []),
        ([15], {10}, False, [TAKE_TOO_LARGE]),
        ([15], {1}, False, []),
        ([15], {0}, False, [TAKE_TOO_SMALL]),
        ([15], {-1, 2}, False, [TAKE_TOO_SMALL]),
        ([15], {1, 10, 11}, False, [TAKE_TOO_LARGE]),  # reported once
        ([15], {0, 10}, False, [TAKE_TOO_SMALL, TAKE_TOO_LARGE]),
        # Empty take set (not the same as None, which means no limit)
        ([15], set(), False, [TAKE_SET_EMPTY]),
        # Several kinds of violation at once
        ([], set(), False, [PILE_COUNT_TOO_SMALL, TAKE_SET_EMPTY]),
        ([5, 41, 5, 5, 5, 5, 5], {10}, True, [PILE_COUNT_TOO_LARGE, PILE_SIZE_TOO_LARGE, TAKE_TOO_LARGE]),
        # Wrong types raise (a bool is not accepted as a number)
        ([True], {1}, False, TypeError),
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
        ([15], {1, 2}, "True", TypeError),
        # A wrong type raises even when there are also cap violations
        ([41, "7"], {1}, False, TypeError),
        ([5] * 7, {10, "2"}, False, TypeError),
    ]

    for piles, takes, misere, expected in validate_rules_cases:
        print(f"Testing piles={piles}, takes={takes}, misere={misere!r}: | ", end="")
        if isinstance(expected, type):
            try:
                result = rules.validate_rules(piles, takes, misere)
            except expected as e:
                print(f"{RED} ** {expected.__name__}: {e}{RESET}")
            else:
                raise AssertionError(f"Expected {expected.__name__}, but got {result}")
        else:
            result = rules.validate_rules(piles, takes, misere)
            assert sorted(result) == sorted(expected), f"validate_rules should return {expected}, got {result}"
            print(f"{BLUE} Result -> {result}{RESET}")


    # -----------------------
    # Test controls.matching_preset()
    # -----------------------
    # Cases are (start_piles, allowed_takes, misere, expected).
    # Expected is either a preset string or None.
    matching_preset_cases = [
        # Valid rule set
        ([15], {1, 2}, False, TAKE_1_2),
        ([21], {1, 2, 3}, False, TAKE_1_2_3),
        ([3, 4, 5], None, False, THREE_PILES),
        ([21], {1, 2, 3}, True, LAST_LOSES),

        # Valid rules that are not a preset
        ([10], {1, 2}, False, None),
        ([21], {1, 2}, False, None),
        ([3, 4, 5], None, True, None),
        ([15], {1, 2}, True, None),

        # Near misses: each case is a preset's rules with exactly one thing changed
        ([16], {1, 2}, False, None),                    # pile size
        ([3, 4], None, False, None),                    # fewer piles
        ([3, 4, 5, 6], None, False, None),              # more piles
        ([5, 4, 3], None, False, None),                 # same piles, different order (order matters, decided 11/24)
        ([21], {1, 2, 4}, False, None),                 # one take swapped
        ([3, 4, 5], {1, 2, 3, 4, 5, 6, 7, 8, 9}, False, None),  # every take allowed is not "no limit"
        ([21], None, False, None),                      # "no limit" is not any set of takes

        # The takes may arrive as a frozenset or a set; the rules are the same
        ([15], frozenset({1, 2}), False, TAKE_1_2),

        # CONTRACT CASES: Rule validation should prevent these from getting through,
        # but if they do, they should not match any preset
        ((15,), {1, 2}, False, None),                    # piles passed as a tuple
        ([15], [1, 2], False, None),                     # takes passed as a list
    ]

    for piles, takes, misere, expected in matching_preset_cases:
        print(f"Testing piles={piles}, takes={takes}, misere={misere}: | ", end="")
        if isinstance(expected, type):
            try:
                result = controls.matching_preset(piles, takes, misere)
            except expected as e:
                print(f"{RED} ** {expected.__name__}: {e}{RESET}")
            else:
                raise AssertionError(f"Expected {expected.__name__}, but got {result}")
        else:
            result = controls.matching_preset(piles, takes, misere)
            assert result == expected, f"matching_preset should return {expected}, got {result}"
            print(f"{BLUE} Result -> {result}{RESET}")

    # The preset table itself. The table stores tuples and frozensets, while callers pass lists and sets,
    # so each preset is converted to the form a caller would pass.
    for preset_code, preset in controls.PRESETS.items():
        piles = list(preset.start_piles)
        takes = None if preset.allowed_takes is None else set(preset.allowed_takes)
        print(f"Testing preset {preset_code}: | ", end="")
        # Each preset matches itself
        result = controls.matching_preset(piles, takes, preset.misere)
        assert result == preset_code, f"{preset_code}'s own rules matched {result}"
        # Each preset obeys the caps
        violations = rules.validate_rules(piles, takes, preset.misere)
        assert violations == [], f"{preset_code} breaks the caps: {violations}"
        print(f"{BLUE} OK{RESET}")

    # No two presets have the same rules (the first would always win the match)
    assert len(set(controls.PRESETS.values())) == len(controls.PRESETS), "two presets have identical rules"
    # The default preset exists
    assert controls.DEFAULT_PRESET in controls.PRESETS, f"{controls.DEFAULT_PRESET} is not in PRESETS"

    # -----------------------
    # Test next_take_set()
    # -----------------------
    # Cases are (current, tapped, expected).
    # Expected is either a set of ints or None.

    next_take_set_cases = [
        # Add a size
        ({1, 2}, 3, {1, 2, 3}),
        ({2}, 1, {1, 2}),
        ({1}, 9, {1, 9}),  # top of the range

        # Remove a size, leaving others
        ({1, 2, 3}, 2, {1, 3}),
        ({1, 2}, 1, {2}),
        ({1, 9}, 9, {1}),

        # Remove the last size
        ({2}, 2, None),
        ({9}, 9, None),

        # Tap a number while No limit is on
        (None, 3, {3}),
        (None, 1, {1}),
        (None, 9, {9}),

        # Tap No limit while a set is on
        ({1, 2}, None, None),
        ({2}, None, None),
        (set(range(1, 10)), None, None),

        # Tap No limit while it is already on
        (None, None, None),

        # All nine on, tap one
        (set(range(1, 10)), 5, {1, 2, 3, 4, 6, 7, 8, 9}),
    ]

    for current, tapped, expected in next_take_set_cases:
        previous_set = current.copy() if current is not None else None
        output_set = controls.next_take_set(current, tapped)
        print(f"Testing current: {current}, tapped: {tapped} | ", end="")
        assert output_set == expected, f"next_take_set should return {expected}, got {output_set}"
        print(f"{BLUE} OK{RESET}")
        print(f"Testing mutations in {current} | ", end="")
        assert current == previous_set, f"next_take_set mutates {previous_set} into {current}"
        if output_set is not None:
            assert output_set is not current, "next_take_set returns the unmodified current set"
        print(f"{BLUE} OK{RESET}")

    # Chain tests to toggle a single tile on and off repeatedly
    print("Testing chain toggling None, 5 | ", end="")
    assert controls.next_take_set(controls.next_take_set(controls.next_take_set(None, 5), 5), 5) == {5}, \
        "toggling next_take_set(None, 5) 3 times should return {5} and it does not"
    print(f"{BLUE} OK{RESET}")
    print("Testing chain toggling {8}, 8 | ", end="")
    assert controls.next_take_set(controls.next_take_set(controls.next_take_set({8}, 8), 8), 8) is None, \
        "toggling next_take_set({8}, 8) 3 times should return None and it does not"
    print(f"{BLUE} OK{RESET}")


    # -----------------------
    # Test try_parse_int()
    # -----------------------
    # Cases are (text, expected).
    # Expected is an int or None.

    parse_int_cases = [
        ("3", 3), ("0", 0), ("100", 100), ("007", 7),
        ("-3", -3), ("-1", -1), ("+1", 1), (" 3 ", 3),
        ("", None), ("   ", None), ("abc", None), ("3a", None), ("--3", None),
        ("3.0", None), ("2.5", None), ("1e1", None), ("\u00b2", None),
    ]

    for text, expected in parse_int_cases:
        print(f'Testing "{text}" | ', end='')
        output = controls.try_parse_int(text)
        assert output == expected, f'try_parse_int("{text}") should return {expected}, got {output}'
        print(f"{BLUE} OK{RESET}")



    # -----------------------
    # Test next_pile_list()
    # -----------------------
    # Cases are (current, increment, expected).
    # Expected is a list of ints or an exception.

    next_pile_list_cases = [
        # Growing: new piles are DEFAULT_PILE_SIZE (10) and go at the end; existing piles keep their sizes
        ([3], 2, [3, 10]),
        ([3, 4, 5], 4, [3, 4, 5, 10]),
        ([40, 1], 3, [40, 1, 10]),
        ([3], 4, [3, 10, 10, 10]),
        ([40, 1], 6, [40, 1, 10, 10, 10, 10]),
        ([3, 4, 5, 6, 7], 6, [3, 4, 5, 6, 7, 10]),

        # Shrinking: piles come off the end
        ([3, 4, 5], 2, [3, 4]),
        ([3, 4], 1, [3]),
        ([3, 4, 5, 6, 7, 8], 5, [3, 4, 5, 6, 7]),
        ([3, 4, 5, 6, 7, 8], 3, [3, 4, 5]),
        ([3, 4, 5, 6, 7, 8], 1, [3]),

        # Which pile is removed: first, last, largest and smallest all differ, and duplicates
        ([9, 7, 5, 3], 3, [9, 7, 5]),
        ([1, 9, 2, 8], 3, [1, 9, 2]),
        ([2, 2, 8, 2], 3, [2, 2, 8]),
        ([9, 7, 7, 9], 3, [9, 7, 7]),
        ([9, 7, 5, 3], 2, [9, 7]),

        # Target equals the current count: an equal list comes back
        ([3, 4, 5], 3, [3, 4, 5]),
        ([10], 1, [10]),
        ([3, 4, 5, 6, 7, 8], 6, [3, 4, 5, 6, 7, 8]),

        # Clamp at the top: a target above the cap behaves like the cap
        ([3, 4, 5], 7, [3, 4, 5, 10, 10, 10]),
        ([3, 4, 5], 100, [3, 4, 5, 10, 10, 10]),
        ([3, 4, 5, 6, 7, 8], 7, [3, 4, 5, 6, 7, 8]),
        ([3, 4, 5, 6, 7, 8], 1000, [3, 4, 5, 6, 7, 8]),
        ([3, 4, 5, 6, 7], 9, [3, 4, 5, 6, 7, 10]),

        # Clamp at the bottom: a target below 1 behaves like 1
        ([3, 4, 5], 0, [3]),
        ([3, 4, 5], -1, [3]),
        ([3, 4, 5], -100, [3]),
        ([10], 0, [10]),
        ([10], -5, [10]),

        # Bad target types. A bool is rejected even though True == 1
        ([3, 4, 5], True, TypeError),
        ([3, 4, 5], False, TypeError),
        ([3, 4, 5], 1.0, TypeError),
        ([3, 4, 5], 2.5, TypeError),
        ([3, 4, 5], "3", TypeError),
        ([3, 4, 5], None, TypeError),
    ]

    for current, target, expected in next_pile_list_cases:
        previous_list = current.copy()
        print(f"Testing current: {current}, target: {target} | ", end="")
        if isinstance(expected, type):
            try:
                result = controls.next_pile_list(current, target)
            except expected as e:
                print(f"{RED} ** {expected.__name__}: {e}{RESET}")
            else:
                raise AssertionError(f"Expected {expected.__name__}, but got {result}")
        else:
            output_list = controls.next_pile_list(current, target)
            assert output_list == expected, f"next_pile_list should return {expected}, got {output_list}"
            print(f"{BLUE} OK{RESET}")

            print(f"Testing mutations in {current} | ", end="")
            assert current == previous_list, f"next_pile_list mutates {previous_list} into {current}"
            assert output_list is not current, "next_pile_list returns the original object instead of a new list"
            print(f"{BLUE} OK{RESET}")

    # Test chaining target values incrementally past the clamp values
    print("Testing chain target values past extremes | ", end="")
    min_to_max = [5]
    max_to_min = [9, 8, 7, 6, 5, 4]
    for target in range(1, 11):  # Intentionally going past the extremes more than once
        min_to_max = controls.next_pile_list(min_to_max, target)
        max_to_min = controls.next_pile_list(max_to_min, 7-target)  # Target values will range from 6 down to -3
    assert min_to_max == [5, 10, 10, 10, 10, 10], "Target value past the cap does not clamp properly"
    assert max_to_min == [9], "Target value below 1 pile does not clamp properly"
    print(f"{BLUE} OK{RESET}")

    # Test remove-then-add to ensure new pile is default value of 10
    print("Testing remove-then-add to ensure new pile is default | ", end="")
    test_pile = [3, 4, 5]
    test_pile = controls.next_pile_list(test_pile, 2)
    test_pile = controls.next_pile_list(test_pile, 3)
    assert test_pile == [3, 4, 10], f"Remove-then-add: expected [3, 4, 10], got {test_pile}"
    print(f"{BLUE} OK{RESET}")


    # -----------------------
    # Test replace_pile_size()
    # -----------------------
    # Cases are (current, pile_index, target, expected).
    # Expected is a list of ints or an exception.

    replace_pile_size_cases = [
        # Replacing: only the pile at pile_index changes. First, middle and last are all covered, and the
        # piles have distinct sizes so a pile changed by mistake cannot be mistaken for an untouched one
        ([3, 4, 5], 0, 9, [9, 4, 5]),
        ([3, 4, 5], 1, 9, [3, 9, 5]),
        ([3, 4, 5], 2, 9, [3, 4, 9]),
        ([10], 0, 7, [7]),
        ([3, 4, 5, 6, 7, 8], 4, 1, [3, 4, 5, 6, 1, 8]),
        ([2, 2, 2], 1, 6, [2, 6, 2]),

        # Target equals the current size: an equal list comes back
        ([3, 4, 5], 1, 4, [3, 4, 5]),
        ([10], 0, 10, [10]),

        # Limits: 1 and the cap (40) are valid as they are
        ([3, 4, 5], 1, 1, [3, 1, 5]),
        ([3, 4, 5], 1, 40, [3, 40, 5]),

        # Clamp at the top: a target above the cap behaves like the cap
        ([3, 4, 5], 1, 41, [3, 40, 5]),
        ([3, 4, 5], 1, 1000, [3, 40, 5]),
        ([40, 4, 5], 0, 41, [40, 4, 5]),

        # Clamp at the bottom: a target below 1 behaves like 1
        ([3, 4, 5], 1, 0, [3, 1, 5]),
        ([3, 4, 5], 1, -1, [3, 1, 5]),
        ([3, 4, 5], 1, -100, [3, 1, 5]),
        ([1, 4, 5], 0, 0, [1, 4, 5]),

        # Bad target types. A bool is rejected even though True == 1
        ([3, 4, 5], 1, True, TypeError),
        ([3, 4, 5], 1, False, TypeError),
        ([3, 4, 5], 1, 2.0, TypeError),
        ([3, 4, 5], 1, 2.5, TypeError),
        ([3, 4, 5], 1, "2", TypeError),
        ([3, 4, 5], 1, None, TypeError),

        # Bad index types, with a valid target
        ([3, 4, 5], True, 9, TypeError),
        ([3, 4, 5], False, 9, TypeError),
        ([3, 4, 5], 1.0, 9, TypeError),
        ([3, 4, 5], "1", 9, TypeError),
        ([3, 4, 5], None, 9, TypeError),
    ]

    for current, pile_index, target, expected in replace_pile_size_cases:
        previous_list = current.copy()
        print(f"Testing current: {current}, pile_index: {pile_index}, target: {target} | ", end="")
        if isinstance(expected, type):
            try:
                result = controls.replace_pile_size(current, pile_index, target)
            except expected as e:
                print(f"{RED} ** {expected.__name__}: {e}{RESET}")
            else:
                raise AssertionError(f"Expected {expected.__name__}, but got {result}")
            assert current == previous_list, f"replace_pile_size mutates {previous_list} into {current} before raising"
        else:
            output_list = controls.replace_pile_size(current, pile_index, target)
            assert output_list == expected, f"replace_pile_size should return {expected}, got {output_list}"
            print(f"{BLUE} OK{RESET}")

            print(f"Testing mutations in {current} | ", end="")
            assert current == previous_list, f"replace_pile_size mutates {previous_list} into {current}"
            assert output_list is not current, "replace_pile_size returns the original object instead of a new list"
            print(f"{BLUE} OK{RESET}")

    # Test chaining replacements across piles, including targets past both caps
    print("Testing chain of replacements | ", end="")
    chained = [3, 4, 5]
    chained = controls.replace_pile_size(chained, 0, 100)
    chained = controls.replace_pile_size(chained, 2, -3)
    chained = controls.replace_pile_size(chained, 1, 12)
    assert chained == [40, 12, 1], f"Chain of replacements: expected [40, 12, 1], got {chained}"
    print(f"{BLUE} OK{RESET}")


    # -----------------------
    # Test pile_size_visible()
    # -----------------------
    # Cases are (game_started, panel_open, preset_code, expected).
    # preset_code is a preset's code, or None when the rules match no preset.
    # All eight combinations of the three facts are listed.

    pile_size_visible_cases = [
        # Game in progress: hidden no matter what else is true
        (True, True, TAKE_1_2, False),
        (True, True, None, False),
        (True, False, TAKE_1_2, False),
        (True, False, None, False),

        # No game in progress, panel open: visible whether or not a preset matches
        (False, True, TAKE_1_2, True),
        (False, True, None, True),

        # No game in progress, panel closed: visible only when no preset matches
        (False, False, None, True),
        (False, False, TAKE_1_2, False),
    ]

    for game_started, panel_open, preset_code, expected in pile_size_visible_cases:
        print(f"Testing started: {game_started}, panel open: {panel_open}, preset: {preset_code} | ", end="")
        result = controls.pile_size_visible(game_started, panel_open, preset_code)
        assert result is expected, \
            f"pile_size_visible({game_started}, {panel_open}, {preset_code}) should return {expected}, got {result}"
        print(f"{BLUE} OK{RESET}")


    # -----------------------
    # Test ENDINGS
    # -----------------------
    # Check all values in the constant OrderedDict ENDINGS. All of the following must be true:
    #     - Exactly one False and one True among the bools
    #     - Normal is the first key and has the misere value of False
    #     - Every label contains a non-empty value

    print("Testing ENDINGS | ", end="")
    misere_values = []
    first_ending = next(iter(ENDINGS.keys()))
    empty_labels = []
    for ending_type, ending in ENDINGS.items():
        assert isinstance(ending.label, str), f"Label for ending type {ending_type} is not a string."
        if not ending.label.strip():
            empty_labels.append(ending_type)
        misere_values.append(ending.misere)

    assert len(misere_values) == 2 and misere_values[0] is False and misere_values[1] is True, (
        f"Misere contains unexpected values: {misere_values}")
    assert first_ending == "normal", f"First ending is '{first_ending}', expected 'normal'."
    assert not empty_labels, f"Labels for these endings are empty: {empty_labels}"
    print(f"{BLUE} OK{RESET}")


    # -----------------------
    # Test is_stuck() in GameData
    # -----------------------
    # Check whether is_stuck correctly evaluates whether a specific board position has no legal moves

    # Cases are (start_piles, allowed_takes, board, expected is_stuck()).
    stuck_cases = [
        # Stuck, counters left
        ([3], {5}, [[ON_BOARD, ON_BOARD, ON_BOARD]], True),                          # stuck start
        ([2, 3, 1], {4}, [[ON_BOARD] * 2, [ON_BOARD] * 3, [ON_BOARD]], True),        # stuck start, several piles
        ([3], {2}, [[TAKEN, TAKEN, ON_BOARD]], True),                                # stuck after a move
        ([3, 1], {2}, [[TAKEN, TAKEN, ON_BOARD], [ON_BOARD]], True),                 # every pile too small
        ([4, 4], {2}, [[TAKEN, TAKEN, TAKEN, ON_BOARD], [TAKEN, ON_BOARD, TAKEN, TAKEN]], True),
        ([3], {4, 9}, [[ON_BOARD, ON_BOARD, ON_BOARD]], True),                       # the smallest take is what counts
        # Not stuck: a pile reaches the smallest take
        ([2], {2}, [[ON_BOARD, ON_BOARD]], False),                                   # exactly equal
        ([3, 1], {2}, [[ON_BOARD, ON_BOARD, ON_BOARD], [ON_BOARD]], False),          # one pile is enough
        ([4, 4], {2}, [[TAKEN, TAKEN, TAKEN, ON_BOARD], [TAKEN, ON_BOARD, ON_BOARD, TAKEN]], False),
        ([3], {2, 9}, [[ON_BOARD, ON_BOARD, ON_BOARD]], False),                      # the largest take is too big, the smallest fits
        ([3], {2}, [[TAKEN, ON_BOARD, ON_BOARD]], False),
        # SELECTED counts as on the board
        ([3], {2}, [[TAKEN, SELECTED, TAKEN]], True),                                # one counter left, and it is selected
        ([3], {3}, [[SELECTED, SELECTED, TAKEN]], True),                             # selected, still short of the take
        ([3], {3}, [[SELECTED, SELECTED, ON_BOARD]], False),                         # selected plus on board reach it
        ([3], {2}, [[SELECTED, ON_BOARD, TAKEN]], False),
        # Empty board is game over, not stuck
        ([3], {5}, [[TAKEN, TAKEN, TAKEN]], False),
        ([3, 2], {2, 3}, [[TAKEN, TAKEN, TAKEN], [TAKEN, TAKEN]], False),
        ([3], None, [[TAKEN, TAKEN, TAKEN]], False),
        # No Limit with counters left
        ([3], None, [[ON_BOARD, ON_BOARD, ON_BOARD]], False),
        ([3], None, [[TAKEN, TAKEN, ON_BOARD]], False),
        # A take set containing 1 is never stuck
        ([1], {1, 3}, [[ON_BOARD]], False),
        ([3], {1, 2}, [[TAKEN, TAKEN, ON_BOARD]], False),
        ([3], {1}, [[TAKEN, TAKEN, SELECTED]], False),
    ]

    player_names = ("Player 1", "Player 2")
    misere_value = False
    for stuck_piles, stuck_takes, stuck_board, expected in stuck_cases:
        print(f"Testing stuck case ({stuck_piles}, {stuck_takes}, {stuck_board}) | ", end="")
        test_game = gamedata.GameData(player_names, stuck_piles, stuck_takes, misere_value)
        test_game.gameboard = stuck_board.copy()
        assert test_game.is_stuck() == expected, f"is_stuck() returned {test_game.is_stuck()}, expected {expected}"
        print(f"{BLUE} OK{RESET}")


    # -----------------------
    # End of tests
    # If we arrive here, all tests passed without raising
    # -----------------------
    print("\n***************\nAll tests passed!\n***************")


if __name__ == '__main__':
    main()
