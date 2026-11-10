"""Nim: the game's Python.

This file is the starting point. It shows how Python talks to the page,
with one small working example. Replace the example with the real game.
"""
# MicroPython (the small Python that PyScript runs here) provides these two
# names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
from pyscript import document, when

# Find the status box once, up front, and keep it for later.
status = document.getElementById("status")


def say(message):
    """Show a message in the status box."""
    status.innerText = message


# "When a click happens on anything with class 'counter', call this function."
# PyScript passes in `event`; event.target is the exact button that was tapped.
@when("click", ".counter")
def on_counter_click(event):
    say("You tapped " + event.target.getAttribute("aria-label") + ".")


say("Python is running. Tap a counter.")
