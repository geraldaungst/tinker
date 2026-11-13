"""Nim: the game's Python.

Game engine for playing Nim in a browser
"""
# PyScript (the framework that runs MicroPython in the browser) provides these
# two names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
from pyscript import document, when
import board


# Find the status box, board display area, and take button once,
# up front, and keep it for later.
status = document.getElementById("status")
board_display = document.getElementById("board")
take_button = document.getElementById("take")


def say(message: str) -> None:
    """Show a message in the status box."""
    status.textContent = message


def display_board(board: list[list[str]]) -> list[list]:
    """Display the game board on screen. The inner list of the return contains the button elements."""
    buttons_to_return = []
    for pile_index, pile in enumerate(board):
        this_pile = document.createElement("div")
        this_pile.classList.add("pile")
        this_pile.setAttribute("role", "group")
        this_pile.setAttribute("aria-label", f"Pile {pile_index + 1}")
        buttons_in_pile = []
        for counter_index, counter in enumerate(pile):
            this_counter = document.createElement("button")
            buttons_in_pile.append(this_counter)
            this_counter.setAttribute("class", "counter")
            this_counter.setAttribute("aria-label", f"Counter {counter_index + 1}")
            this_counter.setAttribute("aria-pressed", "false")
            this_counter.setAttribute("data-pile", f"{pile_index}")
            this_counter.setAttribute("data-counter", f"{counter_index}")
            this_pile.appendChild(this_counter)
        buttons_to_return.append(buttons_in_pile)
        board_display.appendChild(this_pile)
    return buttons_to_return


# Build the board
default_board = [5, 7, 9]
gameboard = board.construct_board(default_board)
board_buttons = display_board(gameboard)
say(f"{len(default_board)}-pile board displayed.")
