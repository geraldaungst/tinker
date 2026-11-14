"""Nim: the game's Python.

Game engine for playing Nim in a browser
"""
# PyScript (the framework that runs MicroPython in the browser) provides these
# two names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
from pyscript import document, when

import board
from board import (
    LEGAL_STATES,
    ON_BOARD,
    REFUSAL_CODES,
    REFUSAL_DISALLOWED,
    REFUSAL_TOO_MANY,
    REFUSAL_WRONG_PILE,
    REFUSAL_ZERO,
    SELECTED,
    TAKEN,
)

# GLOBAL CONSTANTS
START_PILES: list[int] = [10]
ALLOWED_TAKES: set[int] = {1, 2}
MISERE: bool = False  # Defines whether taking the last counter wins or loses the game

# REFUSAL MESSAGES
REFUSAL_MESSAGE: dict[str, str] = {
    REFUSAL_TOO_MANY: "Too many counters selected.",
    REFUSAL_WRONG_PILE: "All counters must be selected from the same pile.",
    REFUSAL_ZERO: "You must select at least one counter. You may not skip your turn.",
    REFUSAL_DISALLOWED: "Wrong number of counters. Check the list of allowed counters you may take."
}

# Find the status box, board display area, and take button once,
# up front, and keep it for later.
status = document.getElementById("status")
turns = document.getElementById("turns")
board_display = document.getElementById("board")
take_button = document.getElementById("take")


def say(message: str, box) -> None:
    """Show a message in the status box."""
    box.textContent = message


def display_board(board_to_display: list[list[str]]) -> list[list]:
    """Display the game board on screen. The inner list of the return contains the button elements."""
    buttons_to_return = []
    for pile_index, pile in enumerate(board_to_display):
        this_pile = document.createElement("div")
        this_pile.classList.add("pile")
        this_pile.setAttribute("role", "group")
        this_pile.setAttribute("aria-label", f"Pile {pile_index + 1}")
        buttons_in_pile = []
        for counter_index in range(len(pile)):
            this_counter = document.createElement("button")
            buttons_in_pile.append(this_counter)
            this_counter.classList.add("counter")
            this_counter.setAttribute("aria-label", f"Counter {counter_index + 1}")
            this_counter.setAttribute("aria-pressed", "false")
            this_counter.setAttribute("data-pile", str(pile_index))
            this_counter.setAttribute("data-counter", str(counter_index))
            this_pile.appendChild(this_counter)
        buttons_to_return.append(buttons_in_pile)
        board_display.appendChild(this_pile)
    return buttons_to_return


def sync_buttons(board_state: list[list[str]], button_list: list[list]) -> None:
    # Confirm that the board and button list shapes match
    same_shape = len(board_state) == len(button_list) and all(
        len(state) == len(buttons) for state, buttons in zip(board_state, button_list)
    )
    if not same_shape:
        raise ValueError("Board state and button lists are different sizes.")

    # Confirm that all states in the board are legal before updating buttons
    counter_states = {counter for pile in board_state for counter in pile}
    unknown_states = counter_states - LEGAL_STATES
    if unknown_states:
        raise ValueError(f"Counter states contain illegal values: {unknown_states}.")

    for pile_index in range(len(board_state)):
        for counter_index, counter in enumerate(board_state[pile_index]):
            # Set the correct button display based on button state
            aria_pressed_value = "true" if counter == SELECTED else "false"
            hidden_value = counter == TAKEN
            this_button = button_list[pile_index][counter_index]
            this_button.setAttribute("aria-pressed", aria_pressed_value)
            this_button.hidden = hidden_value
    return None


def read_click_position(element) -> tuple[int, int] | None:
    pile = element.getAttribute("data-pile")
    counter = element.getAttribute("data-counter")
    if pile is None or counter is None:
        return None
    return int(pile), int(counter)


@when("click", "#board")
def counter_button_clicked(event):
    click_position = read_click_position(event.target)
    if click_position is None:
        # The click was not on a counter
        return
    # Otherwise, change the counter state
    global gameboard
    pile_index, counter_index = click_position
    if gameboard[pile_index][counter_index] == SELECTED:
        gameboard = board.change_state(gameboard, pile_index, counter_index, ON_BOARD)
        say("", status)
    else:
        refusal = board.check_legal_selection(gameboard, pile_index, counter_index, ALLOWED_TAKES)
        if refusal is None:
            gameboard = board.change_state(gameboard, pile_index, counter_index, SELECTED)
            say("", status)
        else:
            say(REFUSAL_MESSAGE[refusal], status)
    sync_buttons(gameboard, board_buttons)


@when("click", "#take")
def take_button_clicked():
    global gameboard, current_player
    refusal = board.check_legal_submission(gameboard, ALLOWED_TAKES)
    if refusal is None:
        updated_board = [[TAKEN if counter == SELECTED else counter for counter in pile] for pile in gameboard]
        winning_player = board.winner(updated_board, current_player, MISERE)
        if winning_player is not None:
            take_button.hidden = True
            say(f"{players[winning_player]} won the game!", turns)
            say("Game Over!", status)
        else:
            current_player = 1 - current_player
            say(f"Current player: {players[current_player]}.", turns)
            say("", status)
        gameboard = updated_board
        sync_buttons(gameboard, board_buttons)
    else:
        say(REFUSAL_MESSAGE[refusal], status)


# TODO Verify all refusal codes have message strings
# for code in REFUSAL_CODES:

# Build the board
gameboard: list[list[str]] = board.construct_board(START_PILES)
board_buttons = display_board(gameboard)
take_button.disabled = False
say("", status)

# Initiate player tracking
players = ["Player 1", "Player 2"]  # Default text
current_player = 0
say(f"Current player: {players[current_player]}.", turns)
