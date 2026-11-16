"""Nim: the game's Python.

Game engine for playing Nim in a browser
"""
# PyScript (the framework that runs MicroPython in the browser) provides these
# two names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
from pyscript import document, when

import board
import defaults
import rules
import gamedata     # temporary for testing
from board import LEGAL_STATES, ON_BOARD, SELECTED, TAKEN

# Gather the relevant HTML elements once, up front, and keep them for later.
status = document.getElementById("status")
turns = document.getElementById("turns")
board_display = document.getElementById("board")
take_button = document.getElementById("take")
rules_intro = document.getElementById("rules-intro")
rules_list = document.getElementById("rules-list")
announcements = document.getElementById("accessibility-announcements")


def say(message: str, box) -> None:
    """Show a message in the status box."""
    box.textContent = message


def display_board(board_to_display: list[list[str]]) -> tuple[list, list[list]]:
    """Display the game board on screen. The return contains a list of the pile elements and a list of button
    elements grouped by pile.
    """
    piles_to_return = []
    buttons_to_return = []
    for pile_index, pile in enumerate(board_to_display):
        this_pile = document.createElement("div")
        this_pile.classList.add("pile")
        this_pile.setAttribute("role", "group")
        this_pile.setAttribute("aria-label", f"Pile {pile_index + 1}. Contains {len(pile)} counter"
                                             f"{'' if len(pile) == 1 else 's'}.")
        piles_to_return.append(this_pile)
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
    return piles_to_return, buttons_to_return


def sync_buttons(board_state: list[list[str]], pile_list: list, button_list: list[list]) -> None:
    # Confirm that the board and button list shapes match
    same_shape = len(board_state) == len(button_list) == len(pile_list) and all(
        len(state) == len(buttons) for state, buttons in zip(board_state, button_list)
    )
    if not same_shape:
        raise ValueError("Board state, pile list, and button lists are different sizes.")

    # Confirm that all states in the board are legal before updating buttons
    counter_states = {counter for pile in board_state for counter in pile}
    unknown_states = counter_states - LEGAL_STATES
    if unknown_states:
        raise ValueError(f"Counter states contain illegal values: {unknown_states}.")

    for pile_index in range(len(board_state)):
        remaining = len(board_state[pile_index]) - board_state[pile_index].count(TAKEN)
        pile_list[pile_index].setAttribute("aria-label", f"Pile {pile_index + 1}. "
                                                         f"{remaining} counter"
                                                         f"{'' if remaining == 1 else 's'} remaining.")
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


def display_rules(rules_intro_text: str, rules_list_text: list[str]) -> None:
    say(rules_intro_text, rules_intro)
    rules_list.textContent = ""  # Clear any existing list
    # Build the new list
    for rule in rules_list_text:
        this_li = document.createElement("li")
        this_li.textContent = rule
        rules_list.appendChild(this_li)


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
        refusal = rules.check_legal_selection(gameboard, pile_index, counter_index, set(defaults.ALLOWED_TAKES))
        if refusal is None:
            gameboard = board.change_state(gameboard, pile_index, counter_index, SELECTED)
            say("", status)
        else:
            say(rules.REFUSAL_MESSAGE[refusal], status)
    sync_buttons(gameboard, board_piles, board_buttons)


@when("click", "#take")
def take_button_clicked():
    global gameboard, current_player
    refusal = rules.check_legal_submission(gameboard, set(defaults.ALLOWED_TAKES))
    if refusal is None:
        # Refusal check guarantees there is at least one selection in the gameboard
        for index, pile in enumerate(gameboard):
            if SELECTED in pile:
                counters_taken = pile.count(SELECTED)
                if len(gameboard) > 1:
                    announce_piles = f" from pile {index + 1}"
                else:
                    announce_piles = ""
                break
        announce_msg = (f"{players[current_player]} took {counters_taken} counter{'' if counters_taken == 1 else 's'}"
                        f"{announce_piles}.")
        updated_board = [[TAKEN if counter == SELECTED else counter for counter in pile] for pile in gameboard]
        winning_player = rules.winner(updated_board, current_player, defaults.MISERE)
        if winning_player is not None:
            take_button.disabled = True
            say(f"{players[winning_player]} won the game!", turns)
            announce_msg += f" {players[winning_player]} won the game!"
            status_msg = "Game over!"
        else:
            current_player = 1 - current_player
            say(f"Current player: {players[current_player]}.", turns)
            announce_msg += f" It is now {players[current_player]}'s turn."
            status_msg = ""
        gameboard = updated_board
        say(announce_msg, announcements)
        say(status_msg, status)
        sync_buttons(gameboard, board_piles, board_buttons)
    else:
        say(rules.REFUSAL_MESSAGE[refusal], status)


# Build the board
gameboard: list[list[str]] = board.construct_board(list(defaults.START_PILES))
board_piles, board_buttons = display_board(gameboard)
take_button.disabled = False
say("", status)

# Display the rules
display_rules(rules.RULES_INTRO_TEXT, rules.generate_rules_list(list(defaults.START_PILES),
                                                          set(defaults.ALLOWED_TAKES),
                                                          defaults.MISERE))

# Initiate player tracking
players = list(defaults.PLAYER_NAMES)
current_player = 0
say(f"Current player: {players[current_player]}.", turns)
