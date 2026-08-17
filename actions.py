"""
Action and Completer Registry for Forest Shuffle

This file defines the logic for all card actions and bonuses in the game.

────────────────────────────────────────────────────────────────────────────────

`ACTIONS` are functions that fire when a card is played or a bonus is triggered.
They receive the game state (`room`, `ws`) and the card that caused the action.
An action can:
  - Return `False`: The turn proceeds normally.
  - Return `True`: The current player gets an extra turn.
  - Return a `dict`: This initiates an interactive prompt for the player. The
    turn is paused until the player responds.

`COMPLETERS` are functions that handle the player's response to an interactive
prompt. They receive the player's response data and apply the final effects of
the action (e.g., moving a card to the cave, playing a free card).
"""
from cards import draw_safe

ACTIONS = {}
COMPLETERS = {}

MAX_HAND_SIZE = 10
MAX_DISCARD_SIZE = 10

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── REGISTRATION & EXECUTION ───
# These are the core functions for running actions and completers by name.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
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


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── HELPER FUNCTIONS ───
# Utility functions used by various actions and completers.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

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
        c_type = card.get("type", "")
        if c_type == "tree" or (isinstance(c_type, list) and "tree" in c_type):
            continue
        if _card_has_side_type(card, type_name):
            indices.append(i)
    return indices


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── SIMPLE NON-INTERACTIVE ACTIONS ───
# These actions have an immediate, one-shot effect and do not require player input.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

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


@register("turn_if_bat")
def action_turn_if_bat(room, ws, card):
    """Grant an extra turn if the player has a bat in their forest."""
    if _count_in_forest(room["forests"][ws], "type", "bat") > 0:
        return True
    return False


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


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── CLEARING & CAVE ACTIONS ───
# Actions that interact with the clearing (discard pile) or caves.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@register("empty_clearing")
def action_empty_clearing(room, ws, card):
    """Empty the clearing when placed."""
    room["discard"].clear()
    return False


@register("draw_clearing")
def action_draw_clearing(room, ws, card):
    """Draw 1 card from the clearing."""
    if room["discard"] and len(room["hands"][ws]) < MAX_HAND_SIZE:
        room["hands"][ws].append(room["discard"].pop())
    return False


@register("draw_two_clearing")
def action_draw_two_clearing(room, ws, card):
    """Draw 2 cards from the clearing when placed."""
    for _ in range(2):
        if room["discard"] and len(room["hands"][ws]) < MAX_HAND_SIZE:
            room["hands"][ws].append(room["discard"].pop())
    return False


@register("bats_from_clearing")
def action_bats_from_clearing(room, ws, card):
    """Draw all bats from the clearing to the hand automatically."""
    remaining_discard = []
    for c in room["discard"]:
        if _card_has_side_type(c, "bat") and len(room["hands"][ws]) < MAX_HAND_SIZE:
            room["hands"][ws].append(c)
        else:
            remaining_discard.append(c)
    room["discard"] = remaining_discard
    return False


@register("plant_shrub_tree_to_cave")
def action_plant_shrub_tree_to_cave(room, ws, card):
    """Move all plants, shrubs, and trees from discard/clearing into cave."""
    remaining = []
    for c in room["discard"]:
        c_type = c.get("type", "")
        is_match = False
        if isinstance(c_type, list):
            is_match = any(t in ("tree", "shrub", "plant") for t in c_type)
        else:
            is_match = c_type in ("tree", "shrub", "plant") or _card_has_side_type(c, "plant")

        if is_match:
            room["caves"][ws].append(c)
        else:
            remaining.append(c)
    room["discard"] = remaining
    return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── PASSIVE & CONTINUOUS ACTIONS ───
# These actions serve as markers checked by server.py continuous triggers.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@register("draw_when_top")
@register("draw_when_tree")
@register("draw_when_pawed")
@register("draw_when_alps")
@register("draw_when_plant")
@register("draw_when_bat")
@register("draw_when_butterfly")
@register("stack_butterfly")
@register("share_spot")
@register("toad_sharing")
def action_passives(room, ws, card):
    return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── INTERACTIVE ACTIONS (PROMPT INITIATORS) ───
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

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
_make_place_action("place_bat", "bat")
_make_place_action("place_bats", "bat")
_make_place_action("place_alps", "alps")
_make_place_action("place_plant", "plant")
_make_place_action("place_lizard", "lizard")
_make_place_action("place_butterfly", "butterfly")
_make_place_action("place_squeaker", "squeaker")


def _prompt_alps_or_insect(room, ws, remaining_types):
    """Find eligible cards for the remaining allowed types and build the pending prompt."""
    eligible = []
    for t in remaining_types:
        eligible.extend(_find_matching_hand_indices(room, ws, t))
    eligible = sorted(set(eligible))

    if not eligible or not remaining_types:
        return None

    types_str = " and/or ".join(remaining_types)
    return {
        "skip_advance": True,
        "pending": {
            "action": "place_alps_and_insect",
            "player": ws,
            "prompt": "play_free_dwelling",
            "message": f"Place a {types_str} card from your hand for free, or skip",
            "skippable": True,
            "remaining_types": remaining_types,
            "eligible": eligible,
        }
    }


@register("place_alps_and_insect")
@register("place_alps_and_insects")
def action_place_alps_and_insect(room, ws, card):
    """Player may place an alps card and/or an insect card for free."""
    prompt_data = _prompt_alps_or_insect(room, ws, ["alps", "insect"])
    return prompt_data if prompt_data else False


@register("additional_tree")
def action_additional_tree(room, ws, card):
    """Player may play an additional tree from hand, paying its cost."""
    tree_indices = [
        i for i, c in enumerate(room["hands"][ws])
        if c.get("type") == "tree" or (isinstance(c.get("type"), list) and "tree" in c.get("type"))
    ]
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


@register("cards_as_sapling")
def action_cards_as_sapling(room, ws, card):
    """Player may play any number of cards from hand as saplings (no costs). Repeating prompt."""
    if not room["hands"][ws]:
        return False
    return {
        "skip_advance": True,
        "pending": {
            "action": "cards_as_sapling",
            "player": ws,
            "prompt": "select_from_hand",
            "message": "Select a card from your hand to play as a sapling (no cost), or skip",
            "skippable": True,
        }
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── COMPLETERS (PROMPT HANDLERS) ───
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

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

    if card_idx < 0 or card_idx >= len(hand) or tree_idx < 0 or tree_idx >= len(forest):
        return False
    if pos not in ("top", "bottom", "left", "right"):
        return False

    card = hand[card_idx]
    side_data = card.get(pos, {})
    if not side_data:
        return False

    filter_type = pending.get("filter_type")
    if filter_type:
        t = side_data.get("type", "")
        if not (t == filter_type or (isinstance(t, list) and filter_type in t)):
            return False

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
    room["_last_completed_play"] = {
        "card": played_card,
        "type": "dwelling",
        "pos": pos,
        "side_data": side_data,
        "paid_cards": [],
    }
    return False


@register_completer("place_alps_and_insect")
def complete_place_alps_and_insect(room, ws, pending, response):
    if response.get("skipped"):
        return False

    card_idx = response.get("card_index", -1)
    tree_idx = response.get("tree_index", -1)
    pos = response.get("position", "")

    hand = room["hands"][ws]
    forest = room["forests"][ws]
    remaining_types = list(pending.get("remaining_types", []))

    if card_idx < 0 or card_idx >= len(hand) or tree_idx < 0 or tree_idx >= len(forest):
        return False
    if pos not in ("top", "bottom", "left", "right"):
        return False

    card = hand[card_idx]
    side_data = card.get(pos, {})
    if not side_data:
        return False

    side_type = side_data.get("type", "")
    matched_type = None
    for t in remaining_types:
        if side_type == t or (isinstance(side_type, list) and t in side_type):
            matched_type = t
            break

    if not matched_type:
        return False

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
    room["_last_completed_play"] = {
        "card": played_card,
        "type": "dwelling",
        "pos": pos,
        "side_data": side_data,
        "paid_cards": [],
    }

    # Consume the matched type and prompt for the remaining type if eligible cards remain
    remaining_types.remove(matched_type)
    next_prompt = _prompt_alps_or_insect(room, ws, remaining_types)
    if next_prompt:
        room["pending_action"] = next_prompt["pending"]
        return True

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
    is_tree = card.get("type") == "tree" or (isinstance(card.get("type"), list) and "tree" in card.get("type"))
    if not is_tree:
        return False
    if len(payment) != card.get("cost", 0):
        return False
    if idx in payment or len(set(payment)) != len(payment):
        return False
    if any(p < 0 or p >= len(hand) for p in payment):
        return False

    all_remove = sorted(set(payment) | {idx}, reverse=True)
    played = None
    paid_cards = []
    for ri in all_remove:
        removed = hand.pop(ri)
        if ri == idx:
            played = removed
        else:
            paid_cards.append(removed)
            room["discard"].append(removed)
    room["forests"][ws].append(played)
    _check_discard_overflow(room)

    room["_last_completed_play"] = {
        "card": played,
        "type": "tree",
        "paid_cards": paid_cards,
    }
    return False


@register_completer("play_cards")
def complete_play_cards(room, ws, pending, response):
    if response.get("skipped"):
        return False

    play_type = response.get("play_type")
    hand = room["hands"][ws]
    if not hand:
        return False

    if play_type == "tree":
        idx = response.get("index", -1)
        payment = response.get("payment", [])
        if idx < 0 or idx >= len(hand):
            return False
        card = hand[idx]
        is_tree = card.get("type") == "tree" or (isinstance(card.get("type"), list) and "tree" in card.get("type"))
        if not is_tree:
            return False
        if len(payment) != card.get("cost", 0) or idx in payment or len(set(payment)) != len(payment):
            return False
        if any(p < 0 or p >= len(room["hands"][ws]) for p in payment):
            return False
        all_remove = sorted(set(payment) | {idx}, reverse=True)
        played = None
        paid_cards = []
        for ri in all_remove:
            removed = hand.pop(ri)
            if ri == idx:
                played = removed
            else:
                paid_cards.append(removed)
                room["discard"].append(removed)
        room["forests"][ws].append(played)
        _check_discard_overflow(room)

        room["_last_completed_play"] = {
            "card": played,
            "type": "tree",
            "paid_cards": paid_cards,
        }

    elif play_type == "dwelling":
        idx = response.get("index", -1)
        tree_idx = response.get("tree_index", -1)
        pos = response.get("position", "")
        payment = response.get("payment", [])
        forest = room["forests"][ws]
        if idx < 0 or idx >= len(hand) or tree_idx < 0 or tree_idx >= len(forest):
            return False
        if pos not in ("top", "bottom", "left", "right"):
            return False
        side_data = hand[idx].get(pos, {})
        card_cost = side_data.get("cost", 0)
        if len(payment) != card_cost or idx in payment or len(set(payment)) != len(payment):
            return False
        if any(p < 0 or p >= len(room["hands"][ws]) for p in payment):
            return False
        all_remove = sorted(set(payment) | {idx}, reverse=True)
        played = None
        paid_cards = []
        for ri in all_remove:
            removed = hand.pop(ri)
            if ri == idx:
                played = removed
            else:
                paid_cards.append(removed)
                room["discard"].append(removed)
        forest[tree_idx]["attached"][pos].append(played)
        _check_discard_overflow(room)

        room["_last_completed_play"] = {
            "card": played,
            "type": "dwelling",
            "pos": pos,
            "side_data": side_data,
            "paid_cards": paid_cards,
        }
    else:
        return False

    if room["hands"][ws]:
        room["pending_action"] = {
            "action": "play_cards",
            "player": ws,
            "prompt": "play_any_card",
            "message": "Play another card (paying its cost), or skip to end",
            "skippable": True,
        }
        return True

    return False


@register_completer("cards_as_sapling")
def complete_cards_as_sapling(room, ws, pending, response):
    if response.get("skipped"):
        return False
    idx = response.get("index", -1)
    hand = room["hands"][ws]
    if 0 <= idx < len(hand):
        hand.pop(idx)
        sapling = {
            "id": "sapling",
            "name": "Sapling",
            "type": "tree",
            "cost": 0,
            "points": 0,
            "image": "t_birch",
            "attached": {"left": [], "right": [], "top": [], "bottom": []},
            "stashed": [],
        }
        room["forests"][ws].append(sapling)

    if room["hands"][ws]:
        room["pending_action"] = {
            "action": "cards_as_sapling",
            "player": ws,
            "prompt": "select_from_hand",
            "message": "Select another card to play as a sapling, or skip to end",
            "skippable": True,
        }
        return True
    return False