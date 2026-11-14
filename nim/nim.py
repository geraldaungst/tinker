"""Nim: the game's Python.

Game engine for playing Nim in a browser
"""
# PyScript (the framework that runs MicroPython in the browser) provides these
# two names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
from pyscript import document, when
from board import ON_BOARD, SELECTED, TAKEN, LEGAL_STATES
import board


# GLOBAL CONSTANTS
START_PILES = [5, 7, 9]
ALLOWED_TAKES = {1, 2}



# Find the status box, board display area, and take button once,
# up front, and keep it for later.
status = document.getElementById("status")
board_display = document.getElementById("board")
take_button = document.getElementById("take")


def say(message: str) -> None:
    """Show a message in the status box."""
    status.textContent = message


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
def button_clicked(event):
    say("You clicked on the board displayed.")
    click_position = read_click_position(event.target)
    if click_position is None:
        # The click was not on a counter
        return
    # Otherwise, change the counter state
    global gameboard
    pile_index, counter_index = click_position
    if gameboard[pile_index][counter_index] == SELECTED:
        gameboard = board.change_state(gameboard, pile_index, counter_index, ON_BOARD)
    else:
        if board.is_legal_selection(gameboard, pile_index, counter_index, ALLOWED_TAKES):
            gameboard = board.change_state(gameboard, pile_index, counter_index, SELECTED)
            say(f"Button click on ({pile_index}, {counter_index}) registered and state changed.")
        else:
            say("Illegal selection. (This message will change before going live.)")
    sync_buttons(gameboard, board_buttons)


# Build the board
gameboard: list[list[str]] = board.construct_board(START_PILES)
board_buttons = display_board(gameboard)
say(f"{len(START_PILES)}-pile board displayed.")
