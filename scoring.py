SCORING = {}
FOREST_SCORING = {}

# ─── Top-level scoring functions ───
def register(name):
    def decorator(fn):
        SCORING[name] = fn
        return fn
    return decorator

def register_forest(name):
    """Register a scoring function that calculates once per forest, not per card."""
    def decorator(fn):
        FOREST_SCORING[name] = fn
        return fn
    return decorator

def calculate(card, forest, all_forests):
    method = card.get("scoring")
    if method is None:
        return 0
    # Skip forest-level scorers (handled in score_forest)
    if method in FOREST_SCORING:
        return 0
    fn = SCORING.get(method)
    if fn is None:
        return card.get("points", 0)
    return fn(card, forest, all_forests)

def score_forest(forest, all_forests):
    total = 0
    # 1. Score Trees and their attached dwellers
    for card in forest:
        total += calculate(card, forest, all_forests)
        if "attached" in card:
            for pos in ("left", "right", "top", "bottom"):
                for dwelling in card["attached"].get(pos, []):
                    # We only score the side of the card that was actually played in this slot
                    creature = dwelling.get(pos, {})
                    if creature:
                        total += calculate(creature, forest, all_forests)

    # 2. Score stashed cards (1 point each, from mushroom card_above_tree)
    for card in forest:
        if "stashed" in card:
            total += len(card["stashed"])

    # 3. Score Forest-level sets (once per forest, not per card)
    for name, fn in FOREST_SCORING.items():
        total += fn(forest, all_forests)

    return total


# ─── Helper functions ───

def _count_by(forest, key, value):
    """Count cards with key==value across the ENTIRE forest including stacked/attached creatures."""
    count = 0
    for card in forest:
        # Check base tree
        v = card.get(key)
        if v == value or (isinstance(v, list) and value in v):
            count += 1
            
        # Check attached cards
        if "attached" in card:
            for pos in ("left", "right", "top", "bottom"):
                for dwelling in card["attached"].get(pos, []):
                    creature = dwelling.get(pos, {})
                    if creature:
                        cv = creature.get(key)
                        if cv == value or (isinstance(cv, list) and value in cv):
                            count += 1
    return count

def _has(forest, key, value):
    """Check if any card in forest has card[key] == value."""
    return _count_by(forest, key, value) > 0

def _tree_count(forest, tree_id):
    return sum(1 for c in forest if c.get("type") == "tree" and c.get("id") == tree_id)

def _total_trees(forest):
    return sum(1 for c in forest if c.get("type") == "tree")

def _unique_tree_ids(forest):
    return {c["id"] for c in forest if c.get("type") == "tree"}

def _is_fully_occupied(tree_card):
    """Check if a tree has at least one card attached on all four sides."""
    attached = tree_card.get("attached", {})
    return all(len(attached.get(pos, [])) > 0 for pos in ("left", "right", "top", "bottom"))

def _find_host_tree(card, forest):
    """Find the tree card that this specific side-card is attached to."""
    for tree in forest:
        if tree.get("type") != "tree":
            continue
        attached = tree.get("attached", {})
        for pos in ("left", "right", "top", "bottom"):
            for dwelling in attached.get(pos, []):
                # Check if it matches the specific side dictionary
                creature = dwelling.get(pos, {})
                if creature is card:
                    return tree
    return None

def _lookup_score(count, table):
    """Look up score from a count using a threshold table."""
    result = 0
    for min_count, points in table:
        if count >= min_count:
            result = points
        else:
            break
    return result


# ─── Generic per and if factories ───
def _make_per(key, value, name=None):
    @register(name or f"per_{value}")
    def scorer(card, forest, all_forests):
        return _count_by(forest, key, value) * card.get("points", 0)
    return scorer

def _make_if(key, value, name=None):
    @register(name or f"if_{value}")
    def scorer(card, forest, all_forests):
        return card.get("points", 0) if _has(forest, key, value) else 0
    return scorer


# ─── General scoring ───

@register("flat")
def flat(card, forest, all_forests):
    return card.get("points", 0)


# ─── Tree scoring ───

@register("eight_tree_species")
def eight_tree_species(card, forest, all_forests):
    return card.get("points", 10) if len(_unique_tree_ids(forest)) >= 8 else 0

@register("four_beeches")
def four_beeches(card, forest, all_forests):
    return card.get("points", 5) if _tree_count(forest, "beech") >= 4 else 0

@register("one_or_three")
def one_or_three(card, forest, all_forests):
    tree_id = card.get("id")
    my_count = _tree_count(forest, tree_id)
    best_other = max(
        (_tree_count(f, tree_id) for f in all_forests if f is not forest),
        default=0,
    )
    return 3 if my_count >= best_other else 1

@register("two_per_attached")
def two_per_attached(card, forest, all_forests):
    attached = card.get("attached", {})
    count = sum(len(side) for side in attached.values())
    return 2 * count

@register("squared")
def squared(card, forest, all_forests):
    tree_count = _tree_count(forest, card.get("id"))
    return tree_count ** 2 / tree_count

@register("one_per_tree")
def one_per_tree(card, forest, all_forests):
    return _total_trees(forest)


# ─── Animal scoring (generic per/if patterns) ───

_make_per("id", "hare")
_make_per("id", "beech") # Added for Roe Deer
_make_per("type", "bat")
_make_per("type", "plant")
_make_per("type", "cloven")
_make_per("type", "deer")
_make_per("type", "insect")
_make_per("type", "lizard")
_make_per("type", "bird")
_make_per("id", "gnat")
_make_per("type", "pawed")

_make_if("id", "squeaker", name="if_squeaker")
_make_if("id", "roe_deer", name="if_roe_deer")

@register("three_bat")
def three_bat(card, forest, all_forests):
    # If 3 or more bats exist, return the card's points (usually 5), else 0
    return card.get("points", 0) if _count_by(forest, "type", "bat") >= 3 else 0

@register("per_type")
def per_type(card, forest, all_forests):
    return _count_by(forest, "type", card.get("id")) * card.get("points", 0)

@register("per_occupied_tree")
def per_occupied_tree(card, forest, all_forests):
    count = sum(1 for c in forest if c.get("type") == "tree" and _is_fully_occupied(c))
    return count * card.get("points", 0)

@register("if_with_bat")
def if_with_bat(card, forest, all_forests):
    host = _find_host_tree(card, forest)
    if host is None:
        return 0
    attached = host.get("attached", {})
    for pos in ("left", "right", "top", "bottom"):
        for dwelling in attached.get(pos, []):
            creature = dwelling.get(pos, {})
            v = creature.get("type", "")
            if v == "bat" or (isinstance(v, list) and "bat" in v):
                return card.get("points", 0)
    return 0

@register("per_type")
def per_type(card, forest, all_forests):
    tree_type = card.get("tree", "")
    if not tree_type:
        return 0
    count = _tree_count(forest, tree_type)
    for tree in forest:
        if tree.get("type") != "tree":
            continue
        for pos in ("left", "right", "top", "bottom"):
            for dwelling in tree.get("attached", {}).get(pos, []):
                creature = dwelling.get(pos, {})
                if creature and creature.get("tree") == tree_type:
                    count += 1
    return count * card.get("points", 0)

@register("most_trees")
def most_trees(card, forest, all_forests):
    return card.get("points", 0) if _total_trees(forest) >= max(_total_trees(f) for f in all_forests) else 0

@register("if_on_beech")
def if_on_beech(card, forest, all_forests):
    host = _find_host_tree(card, forest)
    return card.get("points", 0) if host and host.get("id") == "beech" else 0

@register("if_on_oak")
def if_on_oak(card, forest, all_forests):
    host = _find_host_tree(card, forest)
    return card.get("points", 0) if host and host.get("id") == "oak" else 0

@register("if_all_trees")
def if_all_trees(card, forest, all_forests):
    return card.get("points", 0) if len(_unique_tree_ids(forest)) >= 8 else 0

@register("if_toad_sharing")
def if_toad_sharing(card, forest, all_forests):
    host = _find_host_tree(card, forest)
    if host is None:
        return 0
    
    # Check if any slot on this tree has 2 Toads
    attached = host.get("attached", {})
    for pos in ("top", "bottom", "left", "right"):
        slot_occupants = attached.get(pos, [])
        toads_in_slot = sum(1 for dw in slot_occupants if dw.get(pos, {}).get("id") == "common_toad")
        if toads_in_slot >= 2:
            return card.get("points", 0)
            
    return 0

@register("ten_trees")
def ten_trees(card, forest, all_forests):
    return card.get("points", 0) if _total_trees(forest) >= 10 else 0

@register("per_below_tree")
def per_below_tree(card, forest, all_forests):
    bottom = 0
    for c in forest:
        if c.get("type") == "tree":
            bottom += len(c.get("attached", {}).get("bottom", []))
    return bottom * card.get("points", 0)


# ─── Forest-level scoring (calculated once per forest) ───

_FIREFLY_TABLE = [(1, 0), (2, 10), (3, 15), (4, 20)]
_BUTTERFLY_TABLE = [(1, 0), (2, 3), (3, 6), (4, 12), (5, 20)]
_SALAMANDER_TABLE = [(1, 5), (2, 15), (3, 25)]

@register_forest("fireflies")
def fireflies(forest, all_forests):
    count = _count_by(forest, "id", "fireflies")
    return _lookup_score(count, _FIREFLY_TABLE)

@register_forest("per_butterfly")
def per_butterfly(forest, all_forests):
    # Check for the type "butterfly", not the ID
    count = _count_by(forest, "type", "butterfly")
    return _lookup_score(count, _BUTTERFLY_TABLE)

@register_forest("salamander")
def salamander(forest, all_forests):
    # Check for the specific salamander ID
    count = _count_by(forest, "id", "fire_salamander")
    return _lookup_score(count, _SALAMANDER_TABLE)