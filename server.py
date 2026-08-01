"""
Forest Shuffle WebSocket Server

This script runs the main game server using Python's asyncio and websockets libraries.
It manages game state, player connections, and the flow of the game according to
the rules of Forest Shuffle.

Architecture:
- A single WebSocket handler (`ws_handler`) manages all client connections.
- Game state is stored in a global `ROOMS` dictionary, keyed by room code.
- Each room contains player data, game state (deck, hands, forests), and turn order.
- Actions from clients are received as JSON messages and processed to update the state.
- State updates are broadcast back to all clients in a room to keep their UIs in sync.
"""
import asyncio
import websockets
import json
import http
import pathlib
import random
from cards import build_deck, draw_card, draw_safe, card_to_client
from scoring import score_forest
from actions import execute as execute_action, complete_pending

STATIC_DIR = pathlib.Path(__file__).parent
ROOMS = {}
MAX_PLAYERS = 4
PORT = 8000


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── BROADCAST HELPERS ───
# These functions are responsible for sending state updates to clients. They ensure
# that all players have a consistent view of the game board, hands, scores, etc.
# Using specific broadcast functions for each piece of state (e.g., `broadcast_turn`,
# `broadcast_discard`) is more efficient than sending the entire game state every time.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def broadcast(room, msg):
    websockets.broadcast(room["players"], msg if isinstance(msg, str) else json.dumps(msg))

def broadcast_player_list(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        names = list(room["players"].values())
        host_name = room["players"].get(room["host"], "")
        broadcast(room, {"type": "player_list", "players": names, "host": host_name})

def broadcast_turn(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        current_ws = room["turn_order"][room["turn_index"]]
        current_name = room["players"][current_ws]

        for ws in room["players"]:
            msg = {
                "type": "turn_update",
                "current_player": current_name,
                "is_your_turn": (ws == current_ws),
                "phase": room["phase"],
                "draws_remaining": room.get("draws_this_turn", 0),
            }
            asyncio.create_task(ws.send(json.dumps(msg)))

def broadcast_discard(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        broadcast(room, {
            "type": "discard_update",
            "discard": [card_to_client(c) for c in room["discard"]],
        })

def broadcast_forest(room_name, ws):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        name = room["players"][ws]
        broadcast(room, {
            "type": "forest_update",
            "player": name,
            "forest": [card_to_client(c) for c in room["forests"][ws]],
        })

def broadcast_scores(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        all_forests = list(room["forests"].values())
        scores = {}
        for ws, name in room["players"].items():
            base = score_forest(room["forests"][ws], all_forests)
            cave_points = len(room.get("caves", {}).get(ws, []))
            scores[name] = base + cave_points
        broadcast(room, {"type": "score_update", "scores": scores})

def broadcast_cave_counts(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        counts = {}
        for ws, name in room["players"].items():
            counts[name] = len(room.get("caves", {}).get(ws, []))
        broadcast(room, {"type": "cave_update", "counts": counts})

def broadcast_deck_count(room_name):
    if room_name in ROOMS:
        room = ROOMS[room_name]
        winter_left = sum(1 for c in room["deck"] if c.get("type") == "winter")
        broadcast(room, {"type": "deck_update", "count": len(room["deck"]), "winter_left": winter_left})

async def send_hand(room, ws):
    hand = room["hands"].get(ws, [])
    await ws.send(json.dumps({
        "type": "hand_update",
        "hand": [card_to_client(c) for c in hand],
    }))

def get_final_scores(room):
    all_forests = list(room["forests"].values())
    scores = {}
    for ws, name in room["players"].items():
        base = score_forest(room["forests"][ws], all_forests)
        cave_points = len(room.get("caves", {}).get(ws, []))
        scores[name] = base + cave_points
    return scores

def broadcast_game_over(room_name):
    if room_name not in ROOMS:
        return
    room = ROOMS[room_name]
    room["phase"] = "game_over"
    scores = get_final_scores(room)
    winner = max(scores, key=scores.get) if scores else ""
    broadcast(room, {
        "type": "game_over",
        "scores": scores,
        "winner": winner,
    })
    print(f"Game over in room {room_name}! Winner: {winner} with {scores.get(winner, 0)} pts")

def advance_turn(room_name):
    room = ROOMS[room_name]
    room["turn_index"] = (room["turn_index"] + 1) % len(room["turn_order"])
    room["draws_this_turn"] = 0

def begin_main_phase(room_name):
    room = ROOMS[room_name]
    room["phase"] = "main_game"
    room["turn_index"] = 0
    room["draws_this_turn"] = 0
    broadcast_turn(room_name)
    print(f"Main game phase started in room: {room_name}")


MAX_HAND_SIZE = 10
MAX_DISCARD_SIZE = 10


def check_discard_overflow(room, room_name):
    """If the discard pile reaches MAX_DISCARD_SIZE, clear it."""
    if len(room["discard"]) >= MAX_DISCARD_SIZE:
        room["discard"].clear()
        broadcast_discard(room_name)
        print(f"  Discard cleared (reached {MAX_DISCARD_SIZE} cards)")


def add_to_hand(room, ws, card):
    """Add a card to a player's hand, respecting MAX_HAND_SIZE.
    Returns True if the card was added, False if hand is full."""
    if len(room["hands"][ws]) >= MAX_HAND_SIZE:
        return False
    room["hands"][ws].append(card)
    return True


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── ACTION & EFFECT PROCESSING ───
# These functions handle the consequences of playing cards. This includes immediate
# bonuses, interactive actions that require player input (like choosing a card to
# cave), and continuous effects from cards like mushrooms.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def handle_action_result(result, room, room_name, ws, skip_advance, extra_turn=False):
    """Process an action/bonus result. Returns (skip_advance, extra_turn)."""
    if isinstance(result, dict):
        pending = result.get("pending")
        if pending:
            # Only carry forward genuine extra turns, not pending-action holds
            if extra_turn:
                pending["skip_advance_after"] = True
            room["pending_action"] = pending
            skip_advance = True  # hold turn during prompt
            await ws.send(json.dumps({
                "type": "action_prompt",
                "action": pending["action"],
                "prompt": pending["prompt"],
                "message": pending.get("message", ""),
                "skippable": pending.get("skippable", True),
                "filter_type": pending.get("filter_type"),
                "eligible": pending.get("eligible"),
                "step": pending.get("step"),
            }))
    elif result:
        skip_advance = True
        extra_turn = True
    return skip_advance, extra_turn


def check_continuous_effects(room, ws, event, played_type=None):
    """Check mushroom continuous triggers after a card is played.

    event: "tree" (a tree was played), "dwelling_top" (a card was placed on top),
           or "dwelling" (a dwelling was placed, check its type).
    played_type: the type of the played card/side (for pawed check).
    """
    # Map mushroom IDs to what event triggers them
    # draw_when_top: triggers when a card is played on top of a tree
    # draw_when_tree: triggers when a tree card is played
    # draw_when_pawed: triggers when a pawed type is played
    TRIGGERS = {
        "draw_when_top": lambda e, t: e == "dwelling_top",
        "draw_when_tree": lambda e, t: e == "tree",
        "draw_when_pawed": lambda e, t: _type_matches(t, "pawed"),
    }

    forest = room["forests"][ws]
    draws = 0
    for tree in forest:
        if tree.get("type") != "tree":
            continue
        for pos in ("left", "right", "top", "bottom"):
            for dwelling in tree.get("attached", {}).get(pos, []):
                creature = dwelling.get(pos, {})
                action = creature.get("action", "")
                trigger_fn = TRIGGERS.get(action)
                if trigger_fn and trigger_fn(event, played_type):
                    draws += 1

    for _ in range(draws):
        if len(room["hands"][ws]) >= MAX_HAND_SIZE:
            break
        drawn = draw_safe(room)
        if drawn:
            room["hands"][ws].append(drawn)
    if draws > 0:
        print(f"  Continuous effect: drew {draws} card(s) from {event}")


def _type_matches(card_type, target):
    """Check if a type string or list contains the target."""
    if not card_type:
        return False
    return card_type == target or (isinstance(card_type, list) and target in card_type)


def _paid_tree_types(paid_cards):
    """Collect all tree types from payment cards.

    For tree cards: uses the card's 'id' (e.g. "beech").
    For dwelling cards: uses the 'tree' field from each side (left/right/top/bottom).
    """
    types = set()
    for c in paid_cards:
        if c.get("type") == "tree":
            types.add(c["id"])
        else:
            # Dwelling card — check each side's tree field
            for pos in ("left", "right", "top", "bottom"):
                side = c.get(pos)
                if isinstance(side, dict) and side.get("tree"):
                    types.add(side["tree"])
    return types


# ─── Static file handler ───

async def http_handler(path, request_headers):
    if request_headers.get("Upgrade", "").lower() == "websocket":
        return None
    if path == "/":
        path = "/index.html"
    file_path = STATIC_DIR / path.lstrip("/")
    try:
        file_path = file_path.resolve()
        file_path.relative_to(STATIC_DIR.resolve())
    except (ValueError, OSError):
        return http.HTTPStatus.NOT_FOUND, [], b"Not Found"
    if not file_path.is_file():
        return http.HTTPStatus.NOT_FOUND, [], b"Not Found"
    content_types = {
        ".html": "text/html", ".css": "text/css", ".js": "application/javascript",
        ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
    }
    body = file_path.read_bytes()
    headers = [("Content-Type", content_types.get(file_path.suffix, "application/octet-stream"))]
    return http.HTTPStatus.OK, headers, body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── MAIN WEBSOCKET HANDLER ───
# The `ws_handler` is the core of the server. It's an async function that runs
# for the entire duration of a client's connection. It listens for incoming
# messages in a loop and dispatches them to the appropriate logic based on the
# message `type`. This is where all player actions are received and processed,
# from joining a room to playing a card.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def ws_handler(websocket):
    current_room = None

    try:
        async for message in websocket:
            data = json.loads(message)
            action = data.get("type")

            # ── Join ──
            if action == "join":
                room_name = data.get("room")
                player_name = data.get("name", "???")
                is_host = False
                if room_name not in ROOMS:
                    ROOMS[room_name] = {"players": {}, "host": websocket, "started": False}
                    is_host = True
                room = ROOMS[room_name]
                if room["started"] or len(room["players"]) >= MAX_PLAYERS:
                    await websocket.send(json.dumps({"type": "error", "message": "Room is full or already started"}))
                    continue
                current_room = room_name
                room["players"][websocket] = player_name
                await websocket.send(json.dumps({"type": "joined", "host": is_host}))
                print(f"{player_name} joined room: {room_name} ({'host' if is_host else 'guest'})")
                broadcast_player_list(room_name)

            # ── Start Game ──
            elif action == "start_game":
                if current_room and current_room in ROOMS:
                    room = ROOMS[current_room]
                    if websocket == room["host"] and len(room["players"]) >= 2:
                        expansions = data.get("expansions", [])
                        room["started"] = True
                        room["deck"] = build_deck(len(room["players"]), expansions)
                        room["hands"] = {ws: [] for ws in room["players"]}
                        room["forests"] = {ws: [] for ws in room["players"]}
                        room["caves"] = {ws: [] for ws in room["players"]}
                        room["discard"] = []
                        room["turn_order"] = list(room["players"].keys())
                        room["turn_index"] = 0
                        room["phase"] = "initial_draw"
                        room["draws_this_turn"] = 0
                        room["initial_draws_done"] = set()
                        room["pending_action"] = None
                        room["winter_drawn"] = 0
                        room["game_over"] = False
                        names = list(room["players"].values())
                        broadcast(room, {"type": "game_started", "players": names})
                        broadcast_turn(current_room)
                        broadcast_cave_counts(current_room)
                        broadcast_deck_count(current_room)                        
                        print(f"Game started in room: {current_room}")

            # ── Initial Draw (6 cards) ──
            elif action == "draw_cards":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "initial_draw":
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "It's not your turn"}))
                    continue
                hand = room["hands"][websocket]
                for _ in range(6):
                    card = draw_safe(room) # Use draw_safe to handle winter cards
                    if card:
                        hand.append(card)
                await send_hand(room, websocket)
                broadcast_deck_count(current_room)
                print(f"{room['players'][websocket]} drew 6 cards ({len(room['deck'])} left)")

                # Check if hand has at least one tree
                has_tree = any(
                    "tree" in c.get("type")
                    if isinstance(c.get("type"), (list, set, tuple))
                    else c.get("type") == "tree"
                    for c in hand
                )
                if not has_tree:
                    # Offer redraw
                    await websocket.send(json.dumps({
                        "type": "redraw_offer",
                        "message": "You have no trees in your hand. You may redraw.",
                    }))
                else:
                    room["initial_draws_done"].add(websocket)
                    advance_turn(current_room)
                    if len(room["initial_draws_done"]) >= len(room["turn_order"]):
                        begin_main_phase(current_room)
                    else:
                        broadcast_turn(current_room)

            # ── Redraw (no trees in initial hand) ──
            elif action == "redraw":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "initial_draw":
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    continue
                hand = room["hands"][websocket]
                accept = data.get("accept", False)

                if accept:
                    # Simplified redraw logic:
                    # 1. Separate winter cards from the main deck.
                    winter_cards = [c for c in room["deck"] if c.get("type") == "winter"]
                    non_winter_deck = []
                    non_winter_deck = [c for c in room["deck"] if c.get("type") != "winter"]

                    # 2. Add the player's hand back to the non-winter cards and shuffle.
                    returned = hand[:]
                    hand.clear()
                    non_winter_deck.extend(returned)
                    random.shuffle(non_winter_deck)

                    # 3. Re-insert winter cards at their proportional positions.
                    for i, winter_card in enumerate(winter_cards):
                        non_winter_deck.insert(len(non_winter_deck) // (len(winter_cards) + 1) * (i + 1), winter_card)
                    room["deck"] = non_winter_deck

                    # 4. Draw 6 new cards
                    for _ in range(6):
                        card = draw_card(room["deck"])
                        if card:
                            hand.append(card)
                    await send_hand(room, websocket)
                    broadcast_deck_count(current_room)
                    print(f"{room['players'][websocket]} redrew 6 cards ({len(room['deck'])} left)")

                    # Check again — if still no trees, offer another redraw
                    has_tree = any(c.get("type") == "tree" for c in hand)
                    if not has_tree:
                        await websocket.send(json.dumps({
                            "type": "redraw_offer",
                            "message": "Still no trees in your hand. You may redraw again.",
                        }))
                        continue

                # Whether they accepted redraw or declined, advance
                room["initial_draws_done"].add(websocket)
                advance_turn(current_room)
                if len(room["initial_draws_done"]) >= len(room["turn_order"]):
                    begin_main_phase(current_room)
                else:
                    broadcast_turn(current_room)

            # ── Draw One (from deck, main phase) ──
            elif action == "draw_one":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "main_game":
                    continue
                if room.get("pending_action"):
                    await websocket.send(json.dumps({"type": "error", "message": "Complete the pending action first"}))
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "It's not your turn"}))
                    continue
                if len(room["hands"][websocket]) >= MAX_HAND_SIZE:
                    await websocket.send(json.dumps({"type": "error", "message": f"Hand limit reached ({MAX_HAND_SIZE} cards)"}))
                    continue
                card = draw_safe(room)
                if card:
                    room["hands"][websocket].append(card)
                    await send_hand(room, websocket)
                room["draws_this_turn"] += 1
                broadcast_deck_count(current_room)
                print(f"{room['players'][websocket]} drew from deck ({room['draws_this_turn']}/2)")
                if room.get("game_over"):
                    broadcast_game_over(current_room)
                    continue
                if room["draws_this_turn"] >= 2:
                    advance_turn(current_room)
                broadcast_turn(current_room)

            # ── Draw from Discard (main phase) ──
            elif action == "draw_discard":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "main_game":
                    continue
                if room.get("pending_action"):
                    await websocket.send(json.dumps({"type": "error", "message": "Complete the pending action first"}))
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "It's not your turn"}))
                    continue
                if len(room["hands"][websocket]) >= MAX_HAND_SIZE:
                    await websocket.send(json.dumps({"type": "error", "message": f"Hand limit reached ({MAX_HAND_SIZE} cards)"}))
                    continue
                idx = data.get("index", -1)
                if idx < 0 or idx >= len(room["discard"]):
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid discard slot"}))
                    continue
                card = room["discard"].pop(idx)
                room["hands"][websocket].append(card)
                await send_hand(room, websocket)
                broadcast_discard(current_room)
                room["draws_this_turn"] += 1
                print(f"{room['players'][websocket]} drew from discard ({room['draws_this_turn']}/2)")
                if room["draws_this_turn"] >= 2:
                    advance_turn(current_room)
                broadcast_turn(current_room)

            # ── Play a Card (Tree, main phase) ──
            elif action == "play_card":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "main_game":
                    continue
                if room.get("pending_action"):
                    await websocket.send(json.dumps({"type": "error", "message": "Complete the pending action first"}))
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "It's not your turn"}))
                    continue
                if room["draws_this_turn"] > 0:
                    await websocket.send(json.dumps({"type": "error", "message": "Finish drawing first"}))
                    continue
                idx = data.get("index", -1)
                payment = data.get("payment", [])
                hand = room["hands"][websocket]
                if idx < 0 or idx >= len(hand):
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid card"}))
                    continue

                card_cost = hand[idx].get("cost", 0)
                # Validate payment
                if len(payment) != card_cost:
                    await websocket.send(json.dumps({"type": "error", "message": f"Must discard exactly {card_cost} card(s)"}))
                    continue
                if idx in payment:
                    await websocket.send(json.dumps({"type": "error", "message": "Cannot discard the card being played"}))
                    continue
                if len(set(payment)) != len(payment) or any(p < 0 or p >= len(hand) for p in payment):
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid payment cards"}))
                    continue

                # Collect all indices to remove (played card + payment), remove highest first
                all_remove = sorted(set(payment) | {idx}, reverse=True)
                played_card = None
                paid_cards = []
                for ri in all_remove:
                    removed = hand.pop(ri)
                    if ri == idx:
                        played_card = removed
                    else:
                        paid_cards.append(removed)
                        room["discard"].append(removed)

                room["forests"][websocket].append(played_card)

                check_discard_overflow(room, current_room)

                # Check tree bonus (matching tree type in payment)
                skip_advance = False
                extra_turn = False
                if played_card.get("has_bonus") and paid_cards:
                    paid_trees = _paid_tree_types(paid_cards)
                    if played_card["id"] in paid_trees:
                        bonus_name = played_card.get("bonus")
                        if bonus_name:
                            bonus_result = execute_action(bonus_name, room, websocket, played_card)
                            skip_advance, extra_turn = await handle_action_result(bonus_result, room, current_room, websocket, skip_advance, extra_turn)
                        print(f"  Tree bonus '{bonus_name}' triggered for {played_card.get('name')}")

                # Execute on-play action (if any)
                action_name = played_card.get("action")
                if action_name:
                    result = execute_action(action_name, room, websocket, played_card)
                    skip_advance, extra_turn = await handle_action_result(result, room, current_room, websocket, skip_advance, extra_turn)

                # Check continuous mushroom effects (a tree was played)
                check_continuous_effects(room, websocket, "tree")

                await send_hand(room, websocket)
                broadcast_forest(current_room, websocket)
                broadcast_discard(current_room)
                broadcast_scores(current_room)
                broadcast_cave_counts(current_room)
                broadcast_deck_count(current_room)
                print(f"{room['players'][websocket]} played {played_card.get('name', 'Card')} (paid {card_cost})")
                if room.get("game_over"):
                    broadcast_game_over(current_room)
                    continue
                if not skip_advance:
                    advance_turn(current_room)
                broadcast_turn(current_room)

            # ── Play a Dwelling (main phase) ──
            elif action == "play_dwelling":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]

                if room["phase"] != "main_game":
                    continue
                if room.get("pending_action"):
                    await websocket.send(json.dumps({"type": "error", "message": "Complete the pending action first"}))
                    continue
                if room["turn_order"][room["turn_index"]] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "It's not your turn"}))
                    continue
                if room["draws_this_turn"] > 0:
                    await websocket.send(json.dumps({"type": "error", "message": "Finish drawing first"}))
                    continue

                idx = data.get("index", -1)
                tree_idx = data.get("tree_index", -1)
                pos = data.get("position", "")
                payment = data.get("payment", [])

                hand = room["hands"][websocket]
                forest = room["forests"][websocket]

                # Validate indices and position
                if idx < 0 or idx >= len(hand) or tree_idx < 0 or tree_idx >= len(forest) or pos not in ["top", "bottom", "left", "right"]:
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid dwelling play"}))
                    continue

                # Enforce slot sharing rules
                occupants = forest[tree_idx]["attached"][pos]
                playing_side_data = hand[idx].get(pos, {})
                playing_id = playing_side_data.get("id")
                
                if len(occupants) > 0:
                    occupant_side_data = occupants[0].get(pos, {})
                    occupant_id = occupant_side_data.get("id")

                    if playing_id == "common_toad" and occupant_id == "common_toad":
                        if len(occupants) >= 2:
                            await websocket.send(json.dumps({"type": "error", "message": "Maximum 2 Common Toads allowed per slot"}))
                            continue
                    elif playing_id == "hare" and occupant_id == "hare":
                        pass # Allowed: Unlimited hares
                    else:
                        await websocket.send(json.dumps({"type": "error", "message": "Slot is already occupied and cannot be shared"}))
                        continue

                side_data = hand[idx].get(pos, {})
                card_cost = side_data.get("cost", 0)
                # Validate payment
                if len(payment) != card_cost:
                    await websocket.send(json.dumps({"type": "error", "message": f"Must discard exactly {card_cost} card(s)"}))
                    continue
                if idx in payment:
                    await websocket.send(json.dumps({"type": "error", "message": "Cannot discard the card being played"}))
                    continue
                if len(set(payment)) != len(payment) or any(p < 0 or p >= len(hand) for p in payment):
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid payment cards"}))
                    continue

                # Collect all indices to remove (played card + payment), remove highest first
                all_remove = sorted(set(payment) | {idx}, reverse=True)
                played_card = None
                paid_cards = []
                for ri in all_remove:
                    removed = hand.pop(ri)
                    if ri == idx:
                        played_card = removed
                    else:
                        paid_cards.append(removed)
                        room["discard"].append(removed)

                forest[tree_idx]["attached"][pos].append(played_card)

                check_discard_overflow(room, current_room)

                # Get the played side's data (left/right/top/bottom)
                side_data = played_card.get(pos, {})

                # Execute on-play action and unconditional bonuses first
                skip_advance = False
                extra_turn = False
                for bonus_key in ["action", "unconditional_bonus"]:
                    bonus_name = side_data.get(bonus_key)
                    if bonus_name and not room.get("pending_action"):
                        result = execute_action(bonus_name, room, websocket, played_card)
                        skip_advance, extra_turn = await handle_action_result(result, room, current_room, websocket, skip_advance, extra_turn)

                # Then check conditional dwelling bonus (matching tree type in payment)
                bonus_name = side_data.get("bonus")
                if bonus_name and side_data.get("has_bonus") is True and not room.get("pending_action"):
                    trigger = False
                    if paid_cards:
                        # Conditional bonus requires a matching tree in the payment
                        tree_requirement = side_data.get("tree")
                        paid_trees = _paid_tree_types(paid_cards)
                        trigger = tree_requirement in paid_trees
                    if trigger:
                        bonus_result = execute_action(bonus_name, room, websocket, played_card)
                        skip_advance, extra_turn = await handle_action_result(bonus_result, room, current_room, websocket, skip_advance, extra_turn)
                        print(f"  Dwelling bonus '{bonus_name}' triggered for {side_data.get('name')}")

                # Check continuous mushroom effects
                played_type = side_data.get("type", "")
                event = "dwelling_top" if pos == "top" else "dwelling"
                check_continuous_effects(room, websocket, event, played_type)

                await send_hand(room, websocket)
                broadcast_forest(current_room, websocket)
                broadcast_discard(current_room)
                broadcast_scores(current_room)
                broadcast_cave_counts(current_room)
                broadcast_deck_count(current_room)

                print(f"{room['players'][websocket]} played dwelling {played_card.get('id')} on tree {tree_idx} at {pos} (paid {card_cost})")

                if room.get("game_over"):
                    broadcast_game_over(current_room)
                    continue
                if not skip_advance:
                    advance_turn(current_room)
                broadcast_turn(current_room)

            # ── Action Response (pending action completion) ──
            elif action == "action_response":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                pending = room.get("pending_action")
                if not pending or pending["player"] != websocket:
                    await websocket.send(json.dumps({"type": "error", "message": "No pending action for you"}))
                    continue

                response_data = data.get("response", {})
                room["pending_action"] = None
                skip_advance = complete_pending(room, websocket, pending, response_data)
                # Restore extra-turn flag from bonus that fired before the pending action
                if pending.get("skip_advance_after"):
                    skip_advance = True

                # Send all updates
                await send_hand(room, websocket)
                broadcast_forest(current_room, websocket)
                broadcast_discard(current_room)
                broadcast_scores(current_room)
                broadcast_cave_counts(current_room)
                broadcast_deck_count(current_room)

                if room.get("game_over"):
                    broadcast_game_over(current_room)
                    continue

                # If completer set up a new pending action, send the prompt
                new_pending = room.get("pending_action")
                if new_pending:
                    await websocket.send(json.dumps({
                        "type": "action_prompt",
                        "action": new_pending["action"],
                        "prompt": new_pending["prompt"],
                        "message": new_pending.get("message", ""),
                        "skippable": new_pending.get("skippable", True),
                        "filter_type": new_pending.get("filter_type"),
                        "eligible": new_pending.get("eligible"),
                        "step": new_pending.get("step"),
                    }))
                else:
                    if not skip_advance:
                        advance_turn(current_room)
                    broadcast_turn(current_room)

            # ── Play Again (restart game in same room) ──
            elif action == "play_again":
                if not current_room or current_room not in ROOMS:
                    continue
                room = ROOMS[current_room]
                if room["phase"] != "game_over":
                    continue
                if websocket != room["host"]:
                    await websocket.send(json.dumps({"type": "error", "message": "Only the host can restart"}))
                    continue
                # Restart with the same expansions as the previous game
                room["deck"] = build_deck(len(room["players"]), room.get("expansions", []))
                room["hands"] = {ws: [] for ws in room["players"]}
                room["forests"] = {ws: [] for ws in room["players"]}
                room["caves"] = {ws: [] for ws in room["players"]}
                room["discard"] = []
                room["turn_order"] = list(room["players"].keys())
                room["turn_index"] = 0
                room["phase"] = "initial_draw"
                room["draws_this_turn"] = 0
                room["initial_draws_done"] = set()
                room["pending_action"] = None
                room["winter_drawn"] = 0
                room["game_over"] = False
                names = list(room["players"].values())
                broadcast(room, {"type": "game_started", "players": names})
                broadcast_turn(current_room)
                broadcast_cave_counts(current_room)
                broadcast_deck_count(current_room)
                print(f"Game restarted in room: {current_room}")

    except websockets.exceptions.ConnectionClosed:
        pass

    finally:
        if current_room and current_room in ROOMS:
            room = ROOMS[current_room]
            player_name = room["players"].get(websocket, "A player")
            room["players"].pop(websocket, None)

            # If the game has started, handle the disconnection more gracefully
            if room.get("started", False):
                # Remove player from turn order
                if websocket in room.get("turn_order", []):
                    # If it was their turn, advance to the next player
                    is_their_turn = room["turn_order"][room["turn_index"]] == websocket
                    room["turn_order"].remove(websocket)
                    if is_their_turn:
                        # The turn index might now be out of bounds, so modulo is important
                        room["turn_index"] = room["turn_index"] % len(room["turn_order"]) if room["turn_order"] else 0
                        if room["turn_order"]:
                            broadcast_turn(current_room)

                # Clear pending action if it belonged to the disconnected player
                pending = room.get("pending_action")
                if pending and pending.get("player") == websocket:
                    room["pending_action"] = None

            if len(room["players"]) == 0:
                print(f"Room {current_room} is now empty and has been closed.")
                del ROOMS[current_room]
            else:
                print(f"{player_name} disconnected from room {current_room}.")
                broadcast_player_list(current_room)


async def main():
    async with websockets.serve(ws_handler, "0.0.0.0", PORT, process_request=http_handler):
        print(f"Server started on http://0.0.0.0:{PORT}")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())