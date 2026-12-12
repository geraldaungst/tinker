"""Nim: the game's Python.

Game engine for playing Nim in a browser

About this file: written by Gerald Aungst, coached by Claude (an AI model made by Anthropic). It grew from a short
starter file Claude wrote; a few of its lines remain. See "Who wrote the code" in README.md.
"""
# PyScript (the framework that runs MicroPython in the browser) provides these
# two names. `document` is the web page itself; `when` connects a Python function
# to something happening on the page, like a tap.
# noinspection unresolved-references
from pyscript import document, when, window
from collections import namedtuple, OrderedDict
import asyncio

import board
import limits
import rules
import gamedata
import controls

MINUS_SIGN = "\u2212"   # Needed for stepper button labels
ANNOUNCEMENT_PAUSE = 0.5    # Time delay to ensure screen reader does not skip an announcement due to focus change

# Stepper is a namedtuple to hold elements returned by the new_stepper function
Stepper = namedtuple("Stepper", ["element", "input_field", "decrease", "increase"])


# Helper function to catch a missing element id.
def _get_element(element_id: str):
    this_element = document.getElementById(element_id)
    if this_element is None:
        raise ValueError(f"Element with id {element_id} not found.")
    return this_element


# PageElements class to contain web page elements for display and controls
class PageElements:
    def __init__(self) -> None:
        self.status = _get_element("status")
        self.turns = _get_element("turns")
        self.name_panel = _get_element("name-panel")
        self.name_entry = _get_element("name-entry")
        self.board_display = _get_element("board")
        self.take_button = _get_element("take")
        self.new_game_button = _get_element("new-game")
        self.rules_goal = _get_element("rules-goal")
        self.rules_intro = _get_element("rules-intro")
        self.rules_list = _get_element("rules-list")
        self.rules_details = _get_element("rules-details")
        self.announcements = _get_element("accessibility-announcements")
        self.refusal_popup = _get_element("refusal-popup")
        self.forfeit_button = _get_element("forfeit")
        self.forfeit_dialog = _get_element("forfeit-dialog")
        self.forfeit_message = _get_element("forfeit-message")
        self.stuck_dialog = _get_element("stuck-dialog")
        self.stuck_message = _get_element("stuck-message")
        self.rule_settings = _get_element("rule-settings")
        self.rule_presets = _get_element("rule-presets")
        self.custom_rule_controls = _get_element("custom-rule-controls")
        self.misere_switch = _get_element("misere-switch")
        self.take_set = _get_element("take-set")
        self.take_tiles = _get_element("take-tiles")
        self.pile_count = _get_element("pile-count")

        # The attributes below will hold the relevant page elements once they are created
        self.board_piles: list = []
        self.board_buttons: list[list] = []
        self.preset_buttons: list = []
        self.take_checkboxes: dict = {}
        self.pile_count_input = None
        self.pile_count_decrease = None
        self.pile_count_increase = None


def say(message: str, box) -> None:
    """Show a message in the status box."""
    box.textContent = message


def show_refusal(message: str) -> None:
    """Adds a refusal message to the page status so a screen reader will announce it and to a popup so it is
    immediately visible to a user no matter their screen size."""
    say(message, page.status)
    say(message, page.refusal_popup)
    if not page.refusal_popup.matches(":popover-open"):
        page.refusal_popup.showPopover()


def hide_refusal() -> None:
    if page.refusal_popup.matches(":popover-open"):
        page.refusal_popup.hidePopover()


def mark_current_preset_selected() -> None:
    current_preset = controls.matching_preset(game.start_piles, game.allowed_takes, game.misere)

    if current_preset is None:
        selected_value = controls.CUSTOM
    else:
        selected_value = current_preset

    for preset_button in page.preset_buttons:
        preset_button.checked = preset_button.value == selected_value


def mark_take_checkboxes() -> None:
    for take, checkbox in page.take_checkboxes.items():
        if game.allowed_takes is None:
            checkbox.checked = take is None
        else:
            checkbox.checked = take in game.allowed_takes


def sync_pile_count() -> None:
    count = len(game.gameboard)
    page.pile_count_input.value = str(count)
    page.pile_count_input.setAttribute("aria-valuetext", f"{count} {rules.pluralize(count, 'pile')}")
    page.pile_count_decrease.disabled = count == 1
    page.pile_count_increase.disabled = count == limits.PILE_COUNT_MAX


def sync_pile_size() -> None:
    # Loops through all piles to sync pile size stepper inputs
    for pile_index, pile in enumerate(game.gameboard):
        pile = game.gameboard[pile_index]

        pile_size = len(pile)
        mat = page.board_piles[pile_index]
        input_field = mat.querySelector("input")
        input_field.value = str(pile_size)
        input_field.setAttribute("aria-valuetext", f"{pile_size}"
                                                                      f" {rules.pluralize(pile_size, 'counter')}")
        mat.querySelector('[value="-1"]').disabled = pile_size == 1
        mat.querySelector('[value="+1"]').disabled = pile_size == limits.PILE_SIZE_MAX


def sync_misere_switch() -> None:
    misere_tiles = page.misere_switch.querySelectorAll("input")
    for tile in misere_tiles:
        tile.checked = game.misere == controls.ENDINGS[tile.value].misere


def sync_player_names() -> None:
    for player_index, player_name in enumerate(game.player_names):
        list_element = page.name_panel.querySelector(f"#player-name-{player_index}")
        list_element.textContent = player_name
        field_element = page.name_entry.querySelector(f"#name-input-{player_index}")
        field_element.value = player_name


def sync_player_highlights() -> None:
    winner = game.ending.winner if game.ending is not None else None
    for player_index in range(len(game.player_names)):
        name_element = page.name_panel.querySelector(f"#player-name-{player_index}")
        input_element = page.name_entry.querySelector(f"#name-field-{player_index}")

        if winner == player_index:
            name_element.setAttribute("data-highlight", "winner")
            input_element.setAttribute("data-highlight", "winner")
        elif winner is None and game.current_player == player_index:
            name_element.setAttribute("data-highlight", "current-turn")
            input_element.setAttribute("data-highlight", "current-turn")
        else:
            name_element.setAttribute("data-highlight", "none")
            input_element.setAttribute("data-highlight", "none")


def generate_pile_mats() -> list:
    """Generates the page elements necessary to render the pile mats that will contain counters generated by
    generate_pile_counters(). Elements are returned in a list to the caller."""
    page.board_display.replaceChildren()    # Empty the board to prepare for the new display
    piles_to_return = []
    for pile_index in range(len(game.gameboard)):
        this_pile = document.createElement("div")
        this_pile.classList.add("pile")
        this_pile.setAttribute("role", "group")
        this_pile.setAttribute("data-pile-index", str(pile_index))
        piles_to_return.append(this_pile)

        # Add pile heading
        pile_header_group = document.createElement("div")
        pile_header_group.classList.add("pile-label")
        pile_heading = document.createElement("h3")
        pile_id = f"pile-{pile_index + 1}"
        pile_heading.textContent = f"Pile {pile_index + 1}"
        pile_heading.setAttribute("id", f"{pile_id}-heading")
        pile_header_group.appendChild(pile_heading)
        this_pile.appendChild(pile_header_group)

        # Add pile stepper
        pile_stepper = new_stepper(f"Make pile {pile_index + 1} smaller",
                                   f"Make pile {pile_index + 1} bigger",
                                   limits.PILE_SIZE_MAX)
        pile_stepper.input_field.setAttribute("aria-labelledby", f"{pile_id}-heading")
        pile_header_group.appendChild(pile_stepper.element)

        # Add a button group for the counters, which will be filled by generate_pile_counters
        button_group = document.createElement("div")
        button_group.classList.add("counter-cluster")
        this_pile.appendChild(button_group)

        # Add this pile mat to the board
        page.board_display.appendChild(this_pile)
    return piles_to_return


def generate_pile_counters() -> list[list]:
    """Generates the button elements necessary to render the counters within each pile mat. Elements are returned in a
    list to the caller."""
    buttons_to_return = []
    for pile_index, pile in enumerate(game.gameboard):
        buttons_in_pile = []
        # Set accessible label for screen readers
        page.board_piles[pile_index].setAttribute("aria-label", f"Pile {pile_index + 1}. Contains {len(pile)} "
                                                                f"{rules.pluralize(len(pile), 'counter')}.")
        button_group = page.board_piles[pile_index].querySelector(".counter-cluster")
        button_group.replaceChildren()  # Empty any existing counters
        for counter_index in range(len(pile)):
            this_counter = document.createElement("button")
            buttons_in_pile.append(this_counter)
            this_counter.classList.add("counter")
            this_counter.setAttribute("aria-label", f"Counter {counter_index + 1}")
            this_counter.setAttribute("aria-pressed", "false")
            this_counter.setAttribute("data-pile", str(pile_index))
            this_counter.setAttribute("data-counter", str(counter_index))
            button_group.appendChild(this_counter)

        # Add the current group of buttons to the button list
        buttons_to_return.append(buttons_in_pile)
    return buttons_to_return


def new_input(input_code: str, input_class: str, input_type: str, label_text: str) -> tuple:
    """Builds an input and its label and returns the input and label elements."""
    this_input = document.createElement("input")
    this_input.classList.add(input_class)
    this_input.setAttribute("type", input_type)
    this_input.setAttribute("name", input_class)
    input_id = f"{input_class}-{input_code.replace('_', '-')}"
    this_input.setAttribute("id", input_id)

    # Only set the value attribute for inputs that are not text fields
    if input_type != "text":
        this_input.setAttribute("value", input_code)

    input_label = document.createElement("label")
    input_label.setAttribute("for", input_id)
    input_label.textContent = label_text
    return this_input, input_label


def new_stepper(decrease_name: str, increase_name: str, stepper_max: int,
                id_base: str | None = None, label_text: str | None = None) -> Stepper:
    """Builds a stepper: a labeled number input between a decrease and an increase button.

    The input's id and label are only built when sent by the caller. When used, the
    input id is id_base with underscores changed to hyphens followed by "-input", and the
    label points to it. The minimum is always 1 (see limits.py) and the step is 1. This
    function does not add anything to the page; the caller appends the wrapper.

    Parameters:
        decrease_name: The decrease button's accessible name.
        increase_name: The increase button's accessible name.
        stepper_max: The largest value the input allows.
        *Optional parameters:*
           Caller requests no id or label by omitting the parameters, or setting them to None or ""
           id_base: Distinguishes this stepper's input id from every other stepper's.
           label_text: The visible label.

    Returns a tuple, in this order: the wrapper div (which holds the label and the
    other three elements), the input, the decrease button, the increase button. The
    caller may keep the last three if the sync step and the listeners must reach them.
    """
    if not all(param is None or isinstance(param, str) for param in [id_base, label_text]):
        raise TypeError("id_base and label_text must be of type str or None")
    id_base = id_base.strip() if id_base else None
    label_text = label_text.strip() if label_text else None
    if bool(id_base) != bool(label_text):
        raise ValueError("id_base and label_text must both be provided or both be empty")
    if not all(isinstance(param, str) for param in [decrease_name, increase_name]):
        raise TypeError("decrease_name and increase_name must be of type str")
    if not isinstance(stepper_max, int):
        raise TypeError("stepper_max must be an integer")

    # Container for the whole stepper
    this_stepper = document.createElement("div")
    this_stepper.classList.add("stepper")

    # Text input and display to show the current stepper value
    number_input = document.createElement("input")
    number_input.setAttribute("type", "number")
    # Minimum is always 1: see note in limits.py
    number_input.setAttribute("min", "1")
    number_input.setAttribute("max", str(stepper_max))
    number_input.setAttribute("step", "1")
    number_input.setAttribute("inputmode", "numeric")

    # Label element (if requested)
    if id_base and label_text:
        stepper_label = document.createElement("label")
        stepper_id = f"{id_base.replace('_', '-')}-input"
        stepper_label.setAttribute("for", stepper_id)
        stepper_label.textContent = label_text
        number_input.setAttribute("id", stepper_id)
        this_stepper.appendChild(stepper_label)

    # Buttons to decrease or increase the stepper value
    decrease_button = document.createElement("button")
    decrease_button.setAttribute("type", "button")
    decrease_button.setAttribute("aria-label", decrease_name)
    decrease_button.textContent = MINUS_SIGN    # Defined above at \u2212; true mathematical minus
    decrease_button.setAttribute("value", "-1")
    increase_button = document.createElement("button")
    increase_button.setAttribute("type", "button")
    increase_button.setAttribute("aria-label", increase_name)
    increase_button.textContent = "+"
    increase_button.setAttribute("value", "+1")

    # Assemble the whole stepper
    this_stepper.appendChild(decrease_button)
    this_stepper.appendChild(number_input)
    this_stepper.appendChild(increase_button)

    # Return all elements
    return Stepper(
        element=this_stepper,
        input_field=number_input,
        decrease=decrease_button,
        increase=increase_button
    )


def generate_preset_buttons(preset_list: OrderedDict[str, controls.Rules]) -> list:
    # Confirm all presets have a label
    if set(preset_list) != set(controls.PRESET_BUTTON_LABELS):
        raise KeyError("PRESETS and PRESET_BUTTON_LABELS do not match")
    code_label_pairs = [(code, controls.PRESET_BUTTON_LABELS[code]) for code in preset_list]
    code_label_pairs.append((controls.CUSTOM, controls.CUSTOM_LABEL))

    button_list = []
    for code, label_text in code_label_pairs:
        button_element, label_element = new_input(code, "preset", "radio", label_text)
        button_list.append(button_element)
        page.rule_presets.appendChild(button_element)
        page.rule_presets.appendChild(label_element)

    return button_list


def generate_take_checkboxes(max_takes: int) -> dict:
    checkboxes_to_return = {}

    # Generate tiles for each available take up to max_takes
    for take_index in range(1, max_takes + 1):
        take_element, take_label = new_input(str(take_index), "take", "checkbox", str(take_index))
        checkboxes_to_return[take_index] = take_element
        page.take_tiles.appendChild(take_element)
        page.take_tiles.appendChild(take_label)

    # Add the No Limit checkbox to the tiles to allow taking an entire pile
    no_limit_element, no_limit_label = new_input(controls.NO_LIMIT, "take", "checkbox", controls.NO_LIMIT_LABEL)
    checkboxes_to_return[None] = no_limit_element
    page.take_set.appendChild(no_limit_element)
    page.take_set.appendChild(no_limit_label)

    return checkboxes_to_return


def generate_misere_switch(endings: OrderedDict[str, controls.Ending]) -> None:
    """Builds the misere switch, adds its elements to the page."""
    for input_code, ending in endings.items():
        ending_element, ending_label = new_input(input_code, "misere-switch", "radio", ending.label)
        page.misere_switch.appendChild(ending_element)
        page.misere_switch.appendChild(ending_label)


def generate_pile_count_stepper() -> None:
    """Builds the pile-count stepper, adds it to the page, and stores its input and buttons on page."""
    pile_count_stepper = new_stepper(
        "Remove a pile",
        "Add a pile",
        limits.PILE_COUNT_MAX,
        "pile_count",
        "How many piles"
    )
    page.pile_count.appendChild(pile_count_stepper.element)
    page.pile_count_input = pile_count_stepper.input_field
    page.pile_count_decrease = pile_count_stepper.decrease
    page.pile_count_increase = pile_count_stepper.increase


def generate_player_name_inputs(player_names: tuple[str]) -> None:
    """Builds the two player name input fields inside #name-entry."""
    for player_index in range(len(player_names)):
        name_element, name_label = new_input(str(player_index), "name-input", "text", f"Player {player_index + 1} name")
        name_element.setAttribute("maxlength", limits.PLAYER_NAME_LENGTH_MAX)
        name_element.setAttribute("autocomplete", "off")
        name_label.classList.add("screen-reader-only")
        name_field_id = f"#name-field-{player_index}"
        name_field = page.name_entry.querySelector(name_field_id)
        name_field.appendChild(name_element)
        name_field.appendChild(name_label)


def set_pile_size_stepper_visibility() -> None:
    """Determines whether pile size steppers should be visible, then sets data- attribute on #board for css"""
    current_preset = controls.matching_preset(game.start_piles, game.allowed_takes, game.misere)
    if controls.pile_size_visible(rules.game_started(game.gameboard), page.custom_rule_controls.open, current_preset):
        page.board_display.setAttribute("data-size-steppers", "shown")
    else:
        page.board_display.setAttribute("data-size-steppers", "hidden")


def refresh_after_draw() -> None:
    """Refreshes common page elements after a full-page or counter-only redraw:
        1. Clear page status panel
        2. Light correct preset tile or custom tile
        3. Sync pile size steppers from game state
        4. Set pile size stepper visibility based on game state and custom panel visibility
    """
    say("", page.status)   # Clears the page status panel
    mark_current_preset_selected()
    sync_pile_size()
    set_pile_size_stepper_visibility()


def game_setup() -> None:
    """Reads game (instance of GameData) and writes to page (instance of PageElements)."""
    # Generate page elements for the board pile <div>s and board counter buttons
    page.board_piles = generate_pile_mats()
    page.board_buttons = generate_pile_counters()

    # Enable and show the take button and hide the New Game button
    page.take_button.hidden = False
    page.take_button.disabled = False
    page.rule_settings.disabled = False  # enable rule changes once new game is starting
    page.name_entry.hidden = False  # enable name changes once new game is starting
    page.name_panel.hidden = True  # hide static name display while names are editable
    page.new_game_button.hidden = True
    page.board_display.inert = False

    refresh_after_draw()

    # Refresh rules control panel and display the rules for the players
    sync_player_names()
    sync_player_highlights()
    mark_take_checkboxes()
    sync_misere_switch()
    sync_pile_count()
    display_rules(rules.generate_goal_text(game.misere),
                  rules.RULES_INTRO_TEXT,
                  rules.generate_rules_list(game.start_piles, game.allowed_takes))

    # Initiate player tracking
    say(f"{game.whose_turn()} takes the first turn.", page.turns)


def sync_buttons(board_state: list[list[str]], pile_list: list, button_list: list[list]) -> None:
    # Confirm that the board and button list shapes match
    same_shape = len(board_state) == len(button_list) == len(pile_list) and all(
        len(state) == len(buttons) for state, buttons in zip(board_state, button_list)
    )
    if not same_shape:
        raise ValueError("Board state, pile list, and button lists are different sizes.")

    # Confirm that all states in the board are legal before updating buttons
    counter_states = {counter for pile in board_state for counter in pile}
    unknown_states = counter_states - board.LEGAL_STATES
    if unknown_states:
        raise ValueError(f"Counter states contain illegal values: {unknown_states}.")

    for pile_index in range(len(board_state)):
        remaining = len(board_state[pile_index]) - board_state[pile_index].count(board.TAKEN)
        pile_list[pile_index].setAttribute("aria-label", f"Pile {pile_index + 1}. "
                                                         f"{remaining} {rules.pluralize(remaining, 'counter')} "
                                                         f"remaining.")
        for counter_index, counter in enumerate(board_state[pile_index]):
            # Set the correct button display based on button state
            aria_pressed_value = "true" if counter == board.SELECTED else "false"
            hidden_value = counter == board.TAKEN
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


def display_rules(rules_goal_text: str, rules_intro_text: str, rules_list_text: list[str]) -> None:
    say(rules_goal_text, page.rules_goal)
    say(rules_intro_text, page.rules_intro)
    page.rules_list.replaceChildren()  # Clear any existing list
    # Build the new list
    for rule in rules_list_text:
        this_li = document.createElement("li")
        this_li.textContent = rule
        page.rules_list.appendChild(this_li)


def end_game() -> None:
    page.take_button.hidden = True
    page.forfeit_button.hidden = True
    page.new_game_button.hidden = False
    page.new_game_button.focus()
    page.board_display.inert = True
    sync_player_highlights()


@when("click", "#board")
def counter_button_clicked(event) -> None:
    click_position = read_click_position(event.target)
    if click_position is None:
        # The click was not on a counter
        return
    # Otherwise, change the counter state
    hide_refusal()
    pile_index, counter_index = click_position
    if game.gameboard[pile_index][counter_index] == board.SELECTED:
        game.gameboard = board.change_state(game.gameboard, pile_index, counter_index, board.ON_BOARD)
        say("", page.status)
    else:
        refusal = rules.check_legal_selection(game.gameboard, pile_index, counter_index, game.allowed_takes)
        if refusal is None:
            game.gameboard = board.change_state(game.gameboard, pile_index, counter_index, board.SELECTED)
            say("", page.status)
        else:
            show_refusal(rules.REFUSAL_MESSAGE[refusal])
    sync_buttons(game.gameboard, page.board_piles, page.board_buttons)


@when("click", "#take")
def take_button_clicked() -> None:
    hide_refusal()
    refusal = rules.check_legal_submission(game.gameboard, game.allowed_takes)
    if refusal is None:
        # Refusal check guarantees there is at least one selection in the gameboard
        for index, pile in enumerate(game.gameboard):
            if board.SELECTED in pile:
                counters_taken = pile.count(board.SELECTED)
                if len(game.gameboard) > 1:
                    announce_piles = f" from pile {index + 1}"
                else:
                    announce_piles = ""
                break
        else:
            raise ValueError("Gameboard with no selected counters passed check_legal_submission. "
                             "This should not be possible.")
        # iOS WebKit has no scroll anchoring, so we must correct via code when a redraw might shift the page
        take_pos_before = page.take_button.getBoundingClientRect().top
        # We must show the Forfeit button before the win state is determined so that it's not
        # hidden by end_game() and then reactivated.
        page.forfeit_button.hidden = False
        announce_msg = (f"{game.whose_turn()} took {counters_taken} {rules.pluralize(counters_taken, 'counter')}"
                        f"{announce_piles}.")
        page.rule_settings.disabled = True  # ensure players cannot change rules before new game starts
        page.name_entry.hidden = True   # ensures players cannot change names before new game starts
        page.name_panel.hidden = False  # ensures players can see their names as static text
        game.apply_take()
        if game.ending is not None:
            say(f"{game.player_names[game.ending.winner]} won the game!", page.turns)
            announce_msg += f" {game.player_names[game.ending.winner]} won the game!"
            status_msg = "Game over!"
            end_game()
        else:
            sync_player_highlights()
            say(f"It is {game.whose_turn()}’s turn.", page.turns)
            announce_msg += f" It is now {game.whose_turn()}’s turn."
            status_msg = ""
        set_pile_size_stepper_visibility()
        say(announce_msg, page.announcements)
        say(status_msg, page.status)
        sync_buttons(game.gameboard, page.board_piles, page.board_buttons)
        # Don't reposition if the take button is hidden, since it would return 0 and the correction wouldn't work
        if not page.take_button.hidden:
            window.scrollBy(0, page.take_button.getBoundingClientRect().top - take_pos_before)
    elif game.is_stuck():
        if rules.game_started(game.gameboard):
            stuck_message_text = f"That’s not allowed. {game.whose_turn()}, you have no legal moves."
            say(stuck_message_text, page.stuck_message)
            page.stuck_dialog.showModal()
        else:
            show_refusal(rules.STUCK_START_NOTICE)
    else:
        show_refusal(rules.REFUSAL_MESSAGE[refusal])


@when("click", "#new-game")
def new_game_button_clicked() -> None:
    # Reset the game state with new starting player and current rules settings
    game.new_game_starter()
    game.reset(game.start_piles, game.allowed_takes, game.misere)

    # Set up new game in browser
    game_setup()
    say(f"New game starting. {game.whose_turn()} takes the first turn.", page.announcements)

    # Put focus on first counter. A game must always have at least one pile with one counter
    # Any malformed board that has an empty first pile or no pile at all will get caught before arriving here
    page.board_buttons[0][0].focus()

# Clicking the "read rules" jump link also opens the rules details which are normally hidden
# Both listeners below are also needed so screen readers announce when the How to play section opens via jump link
@when("click", "#read-rules")
def read_rules_link_clicked() -> None:
    if not page.rules_details.open:
        say("How to play is now open.", page.announcements)
    page.rules_details.open = True


@when("toggle", "#rules-details")
def how_to_play_link_clicked() -> None:
    if not page.rules_details.open:
        say("", page.announcements)


@when("toggle", "#custom-rule-controls")
def custom_rules_panel_toggled() -> None:
    set_pile_size_stepper_visibility()


# Closes the refusal popup when clicking directly on it.
@when("click", "#refusal-popup")
def refusal_popup_clicked() -> None:
    hide_refusal()


@when("click", "#forfeit")
def forfeit_button_clicked() -> None:
    hide_refusal()  # Forfeit dialog should not layer on top of a refusal alert
    if game.is_stuck():
        stuck_message_text = f"{game.whose_turn()}, you have no legal moves, so the game ends here."
        say(stuck_message_text, page.stuck_message)
        page.stuck_dialog.showModal()
        return
    page.forfeit_dialog.returnValue = ""    # Clears any leftover return value that may exist
    forfeit_message_text = (f"{game.whose_turn()}, if you forfeit, the game ends and "
                            f"{game.player_names[1 - game.current_player]} wins.")
    say(forfeit_message_text, page.forfeit_message)
    page.forfeit_dialog.showModal()


@when("close", "#forfeit-dialog")
async def forfeit_dialog_closed() -> None:
    return_value = page.forfeit_dialog.returnValue
    if return_value == "" or return_value == "cancel":
        # User clicked "Keep playing" or pressed escape
        return
    if return_value == "forfeit":
        # User clicked the Forfeit button to confirm
        game.log_forfeit_ending()
        end_game()
        sync_buttons(game.gameboard, page.board_piles, page.board_buttons)
        game_over_msg = (f"{game.player_names[game.current_player]} has forfeited. "
                         f"{game.player_names[game.ending.winner]} wins.")
        say(game_over_msg, page.turns)
        await asyncio.sleep(ANNOUNCEMENT_PAUSE)
        say(game_over_msg, page.announcements)
        say("Game over.", page.status)
        return
    raise ValueError("An invalid value was returned from the Forfeit dialog.")


@when("close", "#stuck-dialog")
async def stuck_dialog_closed() -> None:
    game.log_stuck_ending()
    end_game()
    sync_buttons(game.gameboard, page.board_piles, page.board_buttons)
    game_over_msg = f"{game.player_names[game.ending.winner]} won the game!"
    say(game_over_msg, page.turns)
    await asyncio.sleep(ANNOUNCEMENT_PAUSE)
    say(game_over_msg, page.announcements)
    say("Game over!", page.status)


@when("change", "#rule-presets")
def preset_changed(event) -> None:
    preset_id = event.target.value
    if rules.game_started(game.gameboard):
        # Click on rules panel should not do anything mid-game
        # Panel should be disabled midgame, but this guard is insurance
        # Resets the controls and returns without changing anything
        mark_current_preset_selected()
        return

    if preset_id == controls.CUSTOM:
        # Custom opens the Build your own rules section
        page.custom_rule_controls.open = True
        mark_current_preset_selected()
        return

    page.custom_rule_controls.open = False  # Close the custom panel details if a preset is in effect
    start_piles, allowed_takes, misere = controls.PRESETS[preset_id]
    # iOS WebKit has no scroll anchoring, so we must correct via code when a redraw might shift the page
    # Since the radio button is hidden, we measure the position of the label which is used to display the tile
    # We can use nextElementSibling here because the label is always attached immediately after the radio button
    label_pos_before = event.target.nextElementSibling.getBoundingClientRect().top
    game.reset(start_piles, allowed_takes, misere)
    game_setup()
    window.scrollBy(0, event.target.nextElementSibling.getBoundingClientRect().top - label_pos_before)

    which_preset = controls.PRESET_INDICES.get(preset_id)
    if which_preset is not None:
        say(f"Game reset to match preset {which_preset}.", page.announcements)


@when("change", "#take-set")
def take_set_changed(event) -> None:
    # iOS WebKit has no scroll anchoring, so we must correct via code when a redraw might shift the page
    # Since the checkbox is hidden, we measure the position of the label which is used to display the tile
    # We can use nextElementSibling here because the label is always attached immediately after the checkbox
    label_pos_before = event.target.nextElementSibling.getBoundingClientRect().top
    tapped = event.target.value
    tapped = None if tapped == controls.NO_LIMIT else int(tapped)
    if rules.game_started(game.gameboard):
        # Like in preset_changed, click on rules panel should not do anything mid-game
        mark_take_checkboxes()
        return

    take_set = controls.next_take_set(game.allowed_takes, tapped)

    cap_violations = rules.validate_rules(game.start_piles, take_set, game.misere)
    if not cap_violations:
        game.reset(game.start_piles, take_set, game.misere)
        game_setup()
        if game.allowed_takes is None:
            say("You may now take any number of counters, up to a whole pile.", page.announcements)
        else:
            say(f"You must now take {rules.format_with_or(game.allowed_takes, ' ')} "
                f"{rules.pluralize(sum(game.allowed_takes), "counter")} on your turn.", page.announcements)
        window.scrollBy(0, event.target.nextElementSibling.getBoundingClientRect().top - label_pos_before)
    else:
        formatted_error = ", ".join(map(str, cap_violations))
        raise ValueError(f"validate_rules returned the following errors: {formatted_error}.")


@when("click", "#take-set")
def take_set_clicked(event) -> None:
    """Check for a click on the No Limit tile when game.allowed_takes is already at No limit.
    In this instance, the click is canceled to prevent toggling the checkbox. Game state
    is left alone. All other clicks are ignored."""
    if event.target == page.take_checkboxes[None] and game.allowed_takes is None:
        # Cancel the click
        event.preventDefault()
        # Let the user know what happened
        say("Tap a number to set a specific take limit.", page.status)


def update_pile_list(target: int) -> None:
    new_pile_list = controls.next_pile_list(game.start_piles, target)
    cap_violations = rules.validate_rules(new_pile_list, game.allowed_takes, game.misere)
    if not cap_violations:
        game.reset(new_pile_list, game.allowed_takes, game.misere)
        game_setup()
        count = len(game.start_piles)
        say(f"Now playing with {count} {rules.pluralize(count, 'pile')}.", page.announcements)
    else:
        formatted_error = ", ".join(map(str, cap_violations))
        raise ValueError(f"validate_rules returned the following errors: {formatted_error}.")


@when("click", "#pile-count")
def pile_count_clicked(event) -> None:
    # Do not modify pile count after the game starts
    if rules.game_started(game.gameboard):
        sync_pile_count()
        return

    # Only act on a click if the click is one of the two buttons in the stepper
    if event.target.matches("button"):
        # Button value will be either +1 or -1
        # iOS WebKit has no scroll anchoring, so we must correct via code when a redraw might shift the page
        # When a user taps the stepper, it should stay in place to facilitate repeated taps
        stepper_pos_before = event.target.getBoundingClientRect().top
        target = len(game.start_piles) + int(event.target.value)
        update_pile_list(target)
        window.scrollBy(0, event.target.getBoundingClientRect().top - stepper_pos_before)


@when("change", "#pile-count")
def pile_count_changed(event) -> None:
    target = controls.try_parse_int(event.target.value)
    # If not a valid integer, or game has already started, don't change the pile count
    # Otherwise, pile count is valid, so proceed with updating the board
    if target is None or rules.game_started(game.gameboard):
        sync_pile_count()
        return

    # iOS WebKit has no scroll anchoring, so we must correct via code when a redraw might shift the page
    # When a user changes the stepper value, it should stay in place
    stepper_pos_before = event.target.getBoundingClientRect().top
    update_pile_list(target)
    window.scrollBy(0, event.target.getBoundingClientRect().top - stepper_pos_before)


def update_pile_size(which_pile: int, target: int) -> None:
    updated_piles = controls.replace_pile_size(game.start_piles, which_pile, target)
    cap_violations = rules.validate_rules(updated_piles, game.allowed_takes, game.misere)
    if not cap_violations:
        game.reset(updated_piles, game.allowed_takes, game.misere)
        page.custom_rule_controls.open = True
        page.board_buttons = generate_pile_counters()
        refresh_after_draw()
        count = game.start_piles[which_pile]
        say(f"Pile {which_pile + 1} now has {count} {rules.pluralize(count, 'counter')}.", page.announcements)
    else:
        formatted_error = ", ".join(map(str, cap_violations))
        raise ValueError(f"validate_rules returned the following errors: {formatted_error}.")


@when("click", "#board")
def pile_size_clicked(event) -> None:
    # Only act on a click if the click is on a stepper button
    if not event.target.matches(".stepper button"):
        return

    # Do not modify pile sizes after the game starts
    if rules.game_started(game.gameboard):
        sync_pile_size()
        return

    mat = event.target.closest("[data-pile-index]")
    pile_index = int(mat.getAttribute("data-pile-index"))
    target = len(game.gameboard[pile_index]) + int(event.target.value)
    update_pile_size(pile_index, target)


@when("change", "#board")
def pile_size_changed(event) -> None:
    target = controls.try_parse_int(event.target.value)
    # If not a valid integer, or game has already started, don't change the pile count
    if target is None or rules.game_started(game.gameboard):
        sync_pile_size()
        return

    # Pile size is valid so update the board
    mat = event.target.closest("[data-pile-index]")
    pile_index = int(mat.getAttribute("data-pile-index"))
    update_pile_size(pile_index, target)


@when("change", "#misere-switch")
def misere_switch_changed(event) -> None:
    # As with other rule controls, the misere rule cannot be changed mid-game
    if rules.game_started(game.gameboard):
        sync_misere_switch()
        return
    game_ending = controls.ENDINGS[event.target.value]
    game.reset(game.start_piles, game.allowed_takes, game_ending.misere)
    game_setup()
    say(f"Now the {game_ending.label}.", page.announcements)


@when("change", "#name-fields")
def name_fields_changed(event) -> None:
    # Names cannot be changed mid-game
    if rules.game_started(game.gameboard):
        sync_player_names()
        sync_player_highlights()
        return
    player_index = int(event.target.id[-1])    # Get the index from the last character of the field id
    name_text = controls.clean_player_name(player_index, event.target.value)
    game.set_player_name(player_index, name_text)
    sync_player_names()
    say(f"{game.whose_turn()} takes the first turn.", page.turns)


# Build the board
initial_piles, initial_takes, initial_misere = controls.PRESETS[controls.DEFAULT_PRESET]
initial_piles = list(initial_piles)
initial_takes = set(initial_takes) if initial_takes is not None else None

# Default presets are valid and tested, but this would catch a corrupted file or unexpected file edit
rules_errors = rules.validate_rules(initial_piles, initial_takes, initial_misere)
if not rules_errors:
    game = gamedata.GameData(controls.PLAYER_NAMES, initial_piles, initial_takes, initial_misere)
    page = PageElements()

    # Generate and display the rules control panel
    page.preset_buttons = generate_preset_buttons(controls.PRESETS)
    page.take_checkboxes = generate_take_checkboxes(limits.TAKE_SIZE_MAX)
    generate_player_name_inputs(controls.PLAYER_NAMES)
    generate_misere_switch(controls.ENDINGS)
    generate_pile_count_stepper()

    game_setup()
else:
    formatted_errors = ', '.join(map(str, rules_errors))
    raise ValueError(f"Default preset {controls.DEFAULT_PRESET} has the following errors: {formatted_errors}")
