"""
Action registry for Forest Shuffle.

Actions fire when a card is played (or when a bonus triggers).
Each action receives (room, ws, card) and returns:
  - False          → advance turn normally
  - True           → skip turn advance (extra turn)
  - dict           → {"skip_advance": bool, "pending": {...}} for interactive actions

Completers handle the player's response to an interactive prompt.
"""
from cards import draw_safe

ACTIONS = {}
COMPLETERS = {}

MAX_HAND_SIZE = 10
MAX_DISCARD_SIZE = 10


def _draw_to_hand(room, ws):
    """Draw a card and add to hand, respecting hand limit. Returns the card or None."""
    if len(room["hands"][ws]) >= MAX_HAND_SIZE:
        return None
    drawn = draw_safe(room)
    if drawn:
        room["hands"][ws].append(drawn)
    return drawn


def _check_discard_overflow(room):
    """If the discard pile reaches MAX_DISCARD_SIZE, clear it."""
    if len(room["discard"]) >= MAX_DISCARD_SIZE:
        room["discard"].clear()


def register(name):
    def decorator(fn):
        ACTIONS[name] = fn
        return fn
    return decorator


def register_completer(name):
    def decorator(fn):
        COMPLETERS[name] = fn
        return fn
    return decorator


def execute(action_name, room, ws, card):
    """Run an action by name. Returns True/False or a pending-action dict."""
    fn = ACTIONS.get(action_name)
    if fn is None:
        return False
    return fn(room, ws, card)


def complete_pending(room, ws, pending, response):
    """Run a completer by action name. Returns True to skip turn advance."""
    fn = COMPLETERS.get(pending["action"])
    if fn is None:
        return False
    return fn(room, ws, pending, response)


# ─── Helpers ───

def _count_in_forest(forest, key, value):
    """Count cards with key==value across the forest including attached creatures."""
    count = 0
    for card in forest:
        v = card.get(key)
        if v == value or (isinstance(v, list) and value in v):
            count += 1
        if "attached" in card:
            for pos in ("left", "right", "top", "bottom"):
                for dwelling in card["attached"].get(pos, []):
                    creature = dwelling.get(pos, {})
                    if creature:
                        cv = creature.get(key)
                        if cv == value or (isinstance(cv, list) and value in cv):
                            count += 1
    return count


def _card_has_side_type(card, type_name):
    """Check if any side of a dwelling card has the given type."""
    for pos in ("left", "right", "top", "bottom"):
        side = card.get(pos, {})
        if not side:
            continue
        t = side.get("type", "")
        if t == type_name or (isinstance(t, list) and type_name in t):
            return True
    return False


def _find_matching_hand_indices(room, ws, type_name):
    """Return hand indices of dwelling cards that have a side matching type_name."""
    indices = []
    for i, card in enumerate(room["hands"][ws]):
        if card.get("type") == "tree":
            continue
        if _card_has_side_type(card, type_name):
            indices.append(i)
    return indices


# ─── Simple Non-Interactive Actions ───


@register("draw")
def action_draw(room, ws, card):
    """Draw 1 card from the deck."""
    _draw_to_hand(room, ws)
    return False


@register("draw_two")
def action_draw_two(room, ws, card):
    """Draw 2 cards from the deck."""
    for _ in range(2):
        _draw_to_hand(room, ws)
    return False


@register("turn")
def action_turn(room, ws, card):
    """Grant an extra turn."""
    return True


@register("draw_and_turn")
def action_draw_and_turn(room, ws, card):
    """Draw 1 card and grant an extra turn."""
    _draw_to_hand(room, ws)
    return True


@register("draw_per_hare")
def action_draw_per_hare(room, ws, card):
    """Draw 1 card per hare in the player's forest."""
    count = _count_in_forest(room["forests"][ws], "id", "hare")
    for _ in range(count):
        _draw_to_hand(room, ws)
    return False


@register("draw_per_deer")
def action_draw_per_deer(room, ws, card):
    """Draw 1 card per deer in the player's forest."""
    count = _count_in_forest(room["forests"][ws], "type", "deer")
    for _ in range(count):
        _draw_to_hand(room, ws)
    return False


# ─── Continuous (passive) mushroom effects ───
# These do nothing when played — they set up triggers checked by server.py
# after every card play.

@register("draw_when_top")
def action_draw_when_top(room, ws, card):
    """Continuous: draw when a card is played on top of a tree. (Passive)"""
    return False


@register("draw_when_tree")
def action_draw_when_tree(room, ws, card):
    """Continuous: draw when a tree card is played. (Passive)"""
    return False


@register("draw_when_pawed")
def action_draw_when_pawed(room, ws, card):
    """Continuous: draw when a pawed type is played. (Passive)"""
    return False


@register("share_spot")
def action_share_spot(room, ws, card):
    """Hare sharing — handled by slot validation in server.py."""
    return False


@register("toad_sharing")
def action_toad_sharing(room, ws, card):
    """Toad sharing — handled by slot validation in server.py."""
    return False


# ─── Interactive Actions (return pending dicts) ───


@register("hand_to_cave")
def action_hand_to_cave(room, ws, card):
    """Player selects a card from hand to move to cave."""
    if not room["hands"][ws]:
        return False
    return {
        "skip_advance": True,
        "pending": {
            "action": "hand_to_cave",
            "player": ws,
            "prompt": "select_from_hand",
            "message": "Select a card from your hand to place in your cave, or skip",
            "skippable": True,
        }
    }


@register("clearing_to_cave")
def action_clearing_to_cave(room, ws, card):
    """Player selects a card from discard to move to cave."""
    if not room["discard"]:
        return False
    return {
        "skip_advance": True,
        "pending": {
            "action": "clearing_to_cave",
            "player": ws,
            "prompt": "select_from_discard",
            "message": "Select a card from the discard to place in your cave, or skip",
            "skippable": True,
        }
    }


def _make_place_action(action_name, filter_type):
    @register(action_name)
    def action_place(room, ws, card):
        indices = _find_matching_hand_indices(room, ws, filter_type)
        if not indices:
            return False
        return {
            "skip_advance": True,
            "pending": {
                "action": "place_free_dwelling",
                "player": ws,
                "prompt": "play_free_dwelling",
                "message": f"Place a {filter_type} card from your hand for free, or skip",
                "skippable": True,
                "filter_type": filter_type,
                "eligible": indices,
            }
        }
    return action_place

_make_place_action("place_pawed", "pawed")
_make_place_action("place_cloven", "cloven")
_make_place_action("place_bird", "bird")
_make_place_action("place_bats", "bat")


@register("additional_tree")
def action_additional_tree(room, ws, card):
    """Player may play an additional tree from hand, paying its cost."""
    tree_indices = [i for i, c in enumerate(room["hands"][ws]) if c.get("type") == "tree"]
    if not tree_indices:
        return False
    return {
        "skip_advance": True,
        "pending": {
            "action": "additional_tree",
            "player": ws,
            "prompt": "play_tree_with_cost",
            "message": "Play an additional tree from your hand (paying its cost), or skip",
            "skippable": True,
            "eligible": tree_indices,
        }
    }


@register("play_cards")
def action_play_cards(room, ws, card):
    """Player may play any number of cards from hand (paying costs). Repeating prompt."""
    if not room["hands"][ws]:
        return False
    return {
        "skip_advance": True,
        "pending": {
            "action": "play_cards",
            "player": ws,
            "prompt": "play_any_card",
            "message": "Play a card from your hand (paying its cost), or skip to end",
            "skippable": True,
        }
    }


# ─── Completers (handle action_response from client) ───


@register_completer("hand_to_cave")
def complete_hand_to_cave(room, ws, pending, response):
    if response.get("skipped"):
        return False
    idx = response.get("index", -1)
    hand = room["hands"][ws]
    if 0 <= idx < len(hand):
        card = hand.pop(idx)
        room["caves"][ws].append(card)
    return False


@register_completer("clearing_to_cave")
def complete_clearing_to_cave(room, ws, pending, response):
    if response.get("skipped"):
        return False
    idx = response.get("index", -1)
    if 0 <= idx < len(room["discard"]):
        card = room["discard"].pop(idx)
        room["caves"][ws].append(card)
    return False


@register_completer("place_free_dwelling")
def complete_place_free_dwelling(room, ws, pending, response):
    if response.get("skipped"):
        return False
    card_idx = response.get("card_index", -1)
    tree_idx = response.get("tree_index", -1)
    pos = response.get("position", "")

    hand = room["hands"][ws]
    forest = room["forests"][ws]

    if card_idx < 0 or card_idx >= len(hand):
        return False
    if tree_idx < 0 or tree_idx >= len(forest):
        return False
    if pos not in ("top", "bottom", "left", "right"):
        return False

    card = hand[card_idx]
    side_data = card.get(pos, {})
    if not side_data:
        return False

    # Verify type matches filter
    filter_type = pending.get("filter_type")
    if filter_type:
        t = side_data.get("type", "")
        if not (t == filter_type or (isinstance(t, list) and filter_type in t)):
            return False

    # Verify slot is available (basic check)
    tree = forest[tree_idx]
    occupants = tree["attached"][pos]
    playing_id = side_data.get("id")
    if len(occupants) > 0:
        occupant_id = occupants[0].get(pos, {}).get("id")
        if playing_id == "common_toad" and occupant_id == "common_toad":
            if len(occupants) >= 2:
                return False
        elif playing_id == "hare" and occupant_id == "hare":
            pass
        else:
            return False

    played_card = hand.pop(card_idx)
    tree["attached"][pos].append(played_card)
    return False


@register_completer("additional_tree")
def complete_additional_tree(room, ws, pending, response):
    if response.get("skipped"):
        return False
    idx = response.get("index", -1)
    payment = response.get("payment", [])
    hand = room["hands"][ws]

    if idx < 0 or idx >= len(hand):
        return False
    card = hand[idx]
    if card.get("type") != "tree":
        return False
    if len(payment) != card.get("cost", 0):
        return False
    if idx in payment:
        return False
    if len(set(payment)) != len(payment) or any(p < 0 or p >= len(hand) for p in payment):
        return False

    all_remove = sorted(set(payment) | {idx}, reverse=True)
    played = None
    for ri in all_remove:
        removed = hand.pop(ri)
        if ri == idx:
            played = removed
        else:
            room["discard"].append(removed)
    room["forests"][ws].append(played)
    _check_discard_overflow(room)
    return False


@register_completer("play_cards")
def complete_play_cards(room, ws, pending, response):
    if response.get("skipped"):
        return False

    play_type = response.get("play_type")
    hand = room["hands"][ws]

    if play_type == "tree":
        idx = response.get("index", -1)
        payment = response.get("payment", [])
        if idx < 0 or idx >= len(hand):
            return False
        card = hand[idx]
        if card.get("type") != "tree":
            return False
        if len(payment) != card.get("cost", 0):
            return False
        if idx in payment or len(set(payment)) != len(payment):
            return False
        if any(p < 0 or p >= len(hand) for p in payment):
            return False
        all_remove = sorted(set(payment) | {idx}, reverse=True)
        played = None
        for ri in all_remove:
            removed = hand.pop(ri)
            if ri == idx:
                played = removed
            else:
                room["discard"].append(removed)
        room["forests"][ws].append(played)
        _check_discard_overflow(room)

    elif play_type == "dwelling":
        idx = response.get("index", -1)
        tree_idx = response.get("tree_index", -1)
        pos = response.get("position", "")
        payment = response.get("payment", [])
        forest = room["forests"][ws]
        if idx < 0 or idx >= len(hand):
            return False
        if tree_idx < 0 or tree_idx >= len(forest):
            return False
        if pos not in ("top", "bottom", "left", "right"):
            return False
        side_data = hand[idx].get(pos, {})
        card_cost = side_data.get("cost", 0)
        if len(payment) != card_cost:
            return False
        if idx in payment or len(set(payment)) != len(payment):
            return False
        if any(p < 0 or p >= len(hand) for p in payment):
            return False
        all_remove = sorted(set(payment) | {idx}, reverse=True)
        played = None
        for ri in all_remove:
            removed = hand.pop(ri)
            if ri == idx:
                played = removed
            else:
                room["discard"].append(removed)
        forest[tree_idx]["attached"][pos].append(played)
        _check_discard_overflow(room)
    else:
        return False

    # Re-prompt if player has cards left
    if room["hands"][ws]:
        room["pending_action"] = {
            "action": "play_cards",
            "player": ws,
            "prompt": "play_any_card",
            "message": "Play another card (paying its cost), or skip to end",
            "skippable": True,
        }
        return True  # stay on this turn

    return False