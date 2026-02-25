import random

## Card data
TREES = [
    {"id": "oak",             "name": "Oak",             "cost": 2, "count": 7,  "points": 10, "scoring": "eight_tree_species", "has_bonus": True, "bonus": "turn"},
    {"id": "beech",           "name": "Beech",           "cost": 1, "count": 10, "points": 5,  "scoring": "four_beeches", "action": "draw"},
    {"id": "birch",           "name": "Birch",           "cost": 0, "count": 10, "points": 1,  "scoring": "flat", "action": "draw"},
    {"id": "linden",          "name": "Linden",          "cost": 1, "count": 9,  "points": 3,  "scoring": "one_or_three"},
    {"id": "douglas_fir",     "name": "Douglas Fir",     "cost": 2, "count": 7,  "points": 5,  "scoring": "flat", "has_bonus": True, "bonus": "turn"},
    {"id": "silver_fir",      "name": "Silver Fir",      "cost": 2, "count": 6,  "points": 2,  "scoring": "two_per_attached", "has_bonus": True, "bonus": "place_pawed"},
    {"id": "horse_chestnut",  "name": "Horse Chestnut",  "cost": 1, "count": 11, "points": 1,  "scoring": "squared"},
    {"id": "sycamore",        "name": "Sycamore",        "cost": 2, "count": 6,  "points": 1,  "scoring": "one_per_tree"},
]

DWELLING_REFERENCE = [
    # Left-right
    {"id": "hare", "name": "European Hare", "type": "pawed", "cost": 0, "points": 1, "scoring": "per_hare", "has_bonus": None, "bonus": None, "action": "share_spot"},
    {"id": "badger", "name": "European Badger", "type": "pawed", "cost": 1, "points": 2, "scoring": "flat", "has_bonus": True, "bonus": "place_pawed", "action": None},
    {"id": "greater_horseshoe_bat", "name": "Greater Horseshoe Bat", "type": "bat", "cost": 1, "points": 5, "scoring": "three_bat", "has_bonus": None, "bonus": None, "action": None},
    {"id": "red_fox", "name": "Red Fox", "type": "pawed", "cost": 2, "points": 2, "scoring": "per_hare", "has_bonus": None, "bonus": None, "action": "draw_per_hare"},
    {"id": "raccoon", "name": "Raccoon", "type": "pawed", "cost": 1, "points": 0, "scoring": None, "has_bonus": None, "bonus": None, "action": "hand_to_cave"},
    {"id": "wild_boar", "name": "Wild Boar", "type": "cloven", "cost": 2, "points": 10, "scoring": "if_squeaker", "has_bonus": None, "bonus": None, "action": None},
    {"id": "brown_longeared_bat", "name": "Brown Long-eared Bat", "type": "bat", "cost": 1, "points": 5, "scoring": "three_bat", "has_bonus": None, "bonus": None, "action": None},
    {"id": "roe_deer", "name": "Roe Deer", "type": ["cloven", "deer"], "cost": 2, "points": 3, "scoring": "per_type", "has_bonus": True, "bonus": "draw", "action": None},
    {"id": "barbastelle_bat", "name": "Barbastelle Bat", "type": "bat", "cost": 1, "points": 5, "scoring": "three_bat", "has_bonus": None, "bonus": None, "action": None},
    {"id": "brown_bear", "name": "Brown Bear", "type": "pawed", "cost": 3, "points": None, "scoring": None, "has_bonus": True, "bonus": "draw_and_turn", "action": "clearing_to_cave"},
    {"id": "red_deer", "name": "Red Deer", "type": ["cloven", "deer"], "cost": 2, "points": 1, "scoring": "per_plant", "has_bonus": True, "bonus": "place_cloven", "action": None},
    {"id": "beech_marten", "name": "Beech Marten", "type": "pawed", "cost": 1, "points": 5, "scoring": "per_occupied_tree", "has_bonus": False, "bonus": "draw", "action": None},
    {"id": "lynx", "name": "Lynx", "type": "pawed", "cost": 1, "points": 10, "scoring": "if_roe_deer", "has_bonus": False, "bonus": None, "action": None},
    {"id": "violet_carpenter_bee", "name": "Violet Carpenter Bee", "type": "insect", "cost": 1, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "additional_tree"},
    {"id": "fallow_deer", "name": "Fallow Deer", "type": ["cloven", "deer"], "cost": 2, "points": 3, "scoring": "per_cloven", "has_bonus": True, "bonus": "draw_two", "action": None},
    {"id": "european_fat_dormouse", "name": "European Fat Dormouse", "type": "pawed", "cost": 1, "points": 15, "scoring": "if_with_bat", "has_bonus": False, "bonus": None, "action": None},
    {"id": "wolf", "name": "Wolf", "type": "pawed", "cost": 3, "points": 5, "scoring": "per_deer", "has_bonus": True, "bonus": "turn", "action": "draw_per_deer"},
    {"id": "bechstein_bat", "name": "Bechstein's Bat", "type": "bat", "cost": 1, "points": 5, "scoring": "three_bat", "has_bonus": None, "bonus": None, "action": None},
    {"id": "gnat", "name": "Gnat", "type": "insect", "cost": 0, "points": 1, "scoring": "per_bat", "has_bonus": False, "bonus": None, "action": "place_bats"},
    {"id": "squeaker", "name": "Squeaker", "type": "clover", "cost": 0, "points": 1, "scoring": "flat", "has_bonus": False, "bonus": None, "action": None},

    # Top-bottom
    {"id": "great_spotted_woodpecker", "name": "Great Spotted Woodpecker", "type": "bird", "cost": 1, "points": 10, "scoring": "most_trees", "has_bonus": False, "bonus": None, "action": "draw"},
    {"id": "penny_bun", "name": "Penny Bun", "type": "mushroom", "cost": 2, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "draw_when_top"},
    {"id": "chaffinch", "name": "Chaffinch", "type": "bird", "cost": 1, "points": 5, "scoring": "if_on_beech", "has_bonus": False, "bonus": None, "action": None},
    {"id": "parasol_mushroom", "name": "Parasol Mushroom", "type": "mushroom", "cost": 2, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "draw_when_top"},
    {"id": "large_tortoiseshell", "name": "Large Tortoiseshell", "type": ["insect", "butterfly"], "cost": 0, "points": 0, "scoring": None, "has_bonus": False, "bonus": None, "action": None},
    {"id": "mole", "name": "Mole", "type": "pawed", "cost": 2, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "play_cards"},
    {"id": "camberwell_beauty", "name": "Camberwrell Beauty", "type": ["insect", "butterfly"], "cost": 0, "points": 0, "scoring": None, "has_bonus": False, "bonus": None, "action": None},
    {"id": "chanterelle", "name": "Chanterelle", "type": "mushroom", "cost": 2, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "draw_when_tree"},
    {"id": "purple_emperor", "name": "Purple Emperor", "type": ["insect", "butterfly"], "cost": 0, "points": 0, "scoring": None, "has_bonus": False, "bonus": None, "action": None},
    {"id": "fly_agaric", "name": "Fly Agaric", "type": "mushroom", "cost": 2, "points": None, "scoring": None, "has_bonus": False, "bonus": None, "action": "draw_when_pawed"},
    {"id": "silver_washed_fritillary", "name": "Silver Washed Fritillary", "type": ["insect", "butterfly"], "cost": 0, "points": 0, "scoring": None, "has_bonus": False, "bonus": None, "action": None},
    {"id": "blackberries", "name": "Blackberries", "type": "plant", "cost": 0, "points": 2, "scoring": "per_plant", "has_bonus": False, "bonus": None, "action": None},
    {"id": "red_squirrel", "name": "Red Squirrel", "type": "pawed", "cost": 0, "points": 5, "scoring": "if_on_oak", "has_bonus": False, "bonus": None, "action": None},
    {"id": "wild_strawberries", "name": "Wild Strawberries", "type": "plant", "cost": 0, "points": 10, "scoring": "if_all_trees", "has_bonus": False, "bonus": None, "action": None},
    {"id": "bullfinch", "name": "Bullfinch", "type": "bird", "cost": 1, "points": 2, "scoring": "per_insect", "has_bonus": False, "bonus": None, "action": None},
    {"id": "tree_ferns", "name": "Tree Ferns", "type": "plant", "cost": 1, "points": 6, "scoring": "per_lizard", "has_bonus": False, "bonus": None, "action": "draw"},
    {"id": "tawny_owl", "name": "Tawny Owl", "type": "bird", "cost": 2, "points": 5, "scoring": None, "has_bonus": True, "bonus": "draw_two", "action": "draw"},
    {"id": "common_toad", "name": "Common Toad", "type": "lizard", "cost": 0, "points": 5, "scoring": "if_toad_sharing", "has_bonus": False, "bonus": None, "action": "toad_sharing"},
    {"id": "eurasian_jay", "name": "Eurasian Jay", "type": "bird", "cost": 1, "points": 3, "scoring": None, "has_bonus": False, "bonus": None, "action": "turn"},
    {"id": "goshawk", "name": "Goshawk", "type": "bird", "cost": 2, "points": 3, "scoring": "per_bird", "has_bonus": False, "bonus": None, "action": None},
    {"id": "tree_frog", "name": "Tree Frog", "type": "lizard", "cost": 0, "points": 5, "scoring": "per_gnat", "has_bonus": False, "bonus": None, "action": None},
    {"id": "peacock_butterfly", "name": "Peacock Butterfly", "type": ["insect", "butterfly"], "cost": 0, "points": 0, "scoring": None, "has_bonus": False, "bonus": None, "action": None},
    {"id": "salamander", "name": "Fire Salamander", "type": "lizard", "cost": 1, "points": 0, "scoring": "salamander", "has_bonus": True, "bonus": "place_pawed", "action": None},
    {"id": "hedgehog", "name": "Hedgehog", "type": "pawed", "cost": 1, "points": 2, "scoring": "per_butterfly", "has_bonus": True, "bonus": "draw", "action": None},
    {"id": "fireflies", "name": "Fireflies", "type": "insect", "cost": 0, "points": 0, "scoring": "fireflies", "has_bonus": False, "bonus": None, "action": None},
    {"id": "moss", "name": "Moss", "type": "plant", "cost": 0, "points": 10, "scoring": "ten_trees", "has_bonus": False, "bonus": None, "action": None},
    {"id": "wood_ant", "name": "Wood Ant", "type": "insect", "cost": 1, "points": 2, "scoring": "per_below_tree", "has_bonus": False, "bonus": None, "action": None},
    {"id": "stag_beetle", "name": "Stag Beetle", "type": "insect", "cost": 2, "points": 1, "scoring": "per_pawed", "has_bonus": True, "bonus": "place_bird", "action": None},
    {"id": "pond_turtle", "name": "Pond Turtle", "type": "lizard", "cost": 2, "points": 5, "scoring": None, "has_bonus": False, "bonus": None, "action": "draw"}
]

DWELLINGS = [
    # Left-right
    {"id": "hare-badger", "type": "lr", "left": {"id": "hare", "tree": "linden"}, "right": {"id": "badger", "tree": "douglas_fir"}},
    {"id": "hare-greater_horseshoe_bat", "type": "lr", "left": {"id": "hare", "tree": "oak"}, "right": {"id": "greater_horseshoe_bat", "tree": "linden"}},
    {"id": "hare-red_fox", "type": "lr", "left": {"id": "hare", "tree": "silver_fir"}, "right": {"id": "red_fox", "tree": "oak"}},
    {"id": "raccoon-hare", "type": "lr", "left": {"id": "raccoon", "tree": "douglas_fir"}, "right": {"id": "hare", "tree": "sycamore"}},
    {"id": "wild_boar-hare", "type": "lr", "left": {"id": "wild_boar", "tree": "sycamore"}, "right": {"id": "hare", "tree": "silver_fir"}},
    {"id": "brown_longeared_bat-hare", "type": "lr", "left": {"id": "brown_longeared_bat", "tree": "sycamore"}, "right": {"id": "hare", "tree": "linden"}},
    {"id": "raccoon-roe_deer", "type": "lr", "left": {"id": "raccoon", "tree": "silver_fir"}, "right": {"id": "roe_deer", "tree": "beech"}},
    {"id": "brown_longeared_bat-badger", "type": "lr", "left": {"id": "brown_longeared_bat", "tree": "sycamore"}, "right": {"id": "badger", "tree": "douglas_fir"}},
    {"id": "barbastelle_bat-wild_boar", "type": "lr", "left": {"id": "barbastelle_bat", "tree": "horse_chestnut"}, "right": {"id": "wild_boar", "tree": "oak"}},
    {"id": "brown_bear-raccoon", "type": "lr", "left": {"id": "brown_bear", "tree": "linden"}, "right": {"id": "raccoon", "tree": "silver_fir"}},
    {"id": "beech_marten-brown_bear", "type": "lr", "left": {"id": "beech_marten", "tree": "sycamore"}, "right": {"id": "brown_bear", "tree": "horse_chestnut"}},
    {"id": "red_deer-brown_bear", "type": "lr", "left": {"id": "red_deer", "tree": "linden"}, "right": {"id": "brown_bear", "tree": "beech"}},
    {"id": "barbastelle_bat-beech_marten", "type": "lr", "left": {"id": "barbastelle_bat", "tree": "silver_fir"}, "right": {"id": "beech_marten", "tree": "horse_chestnut"}},
    {"id": "lynx-hare", "type": "lr", "left": {"id": "lynx", "tree": "douglas_fir"}, "right": {"id": "hare", "tree": "birch"}},
    {"id": "wild_boar-beech_marten", "type": "lr", "left": {"id": "wild_boar", "tree": "birch"}, "right": {"id": "beech_marten", "tree": "oak"}},
    {"id": "badger-gnat", "type": "lr", "left": {"id": "badger", "tree": "horse_chestnut"}, "right": {"id": "gnat", "tree": "oak"}},
    {"id": "red_fox-violet_carpenter_bee", "type": "lr", "left": {"id": "red_fox", "tree": "linden"}, "right": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}},
    {"id": "wild_boar-roe_deer", "type": "lr", "left": {"id": "wild_boar", "tree": "sycamore"}, "right": {"id": "roe_deer", "tree": "horse_chestnut"}},
    {"id": "fallow_deer-wild_boar", "type": "lr", "left": {"id": "fallow_deer", "tree": "linden"}, "right": {"id": "wild_boar", "tree": "douglas_fir"}},
    {"id": "fallow_deer-roe_deer", "type": "lr", "left": {"id": "fallow_deer", "tree": "linden"}, "right": {"id": "roe_deer", "tree": "birch"}},
    {"id": "red_deer-fallow_deer", "type": "lr", "left": {"id": "red_deer", "tree": "silver_fir"}, "right": {"id": "fallow_deer", "tree": "sycamore"}},
    {"id": "violet_carpenter_bee-lynx", "type": "lr", "left": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}, "right": {"id": "lynx", "tree": "beech"}},
    {"id": "european_fat_dormouse-barbastelle_bat", "type": "lr", "left": {"id": "european_fat_dormouse", "tree": "beech"}, "right": {"id": "barbastelle_bat", "tree": "oak"}},
    {"id": "greater_horseshoe_bat-european_fat_dormouse", "type": "lr", "left": {"id": "greater_horseshoe_bat", "tree": "beech"}, "right": {"id": "european_fat_dormouse", "tree": "douglas_fir"}},
    {"id": "red_fox-wolf", "type": "lr", "left": {"id": "red_fox", "tree": "linden"}, "right": {"id": "wolf", "tree": "silver_fir"}},
    {"id": "european_fat_dormouse-brown_longeared_bat", "type": "lr", "left": {"id": "european_fat_dormouse", "tree": "silver_fir"}, "right": {"id": "brown_longeared_bat", "tree": "beech"}},
    {"id": "bechstein_bat-european_fat_dormouse", "type": "lr", "left": {"id": "bechstein_bat", "tree": "beech"}, "right": {"id": "european_fat_dormouse", "tree": "oak"}},
    {"id": "gnat-violet_carpenter_bee", "type": "lr", "left": {"id": "gnat", "tree": "birch"}, "right": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}},
    {"id": "wolf-gnat", "type": "lr", "left": {"id": "wolf", "tree": "douglas_fir"}, "right": {"id": "gnat", "tree": "horse_chestnut"}},
    {"id": "roe_deer-squeaker", "type": "lr", "left": {"id": "roe_deer", "tree": "linden"}, "right": {"id": "squeaker", "tree": "sycamore"}},
    {"id": "bechstein_bat-wolf", "type": "lr", "left": {"id": "bechstein_bat", "tree": "oak"}, "right": {"id": "wolf", "tree": "silver_fir"}},
    {"id": "roe_deer-lynx", "type": "lr", "left": {"id": "roe_deer", "tree": "silver_fir"}, "right": {"id": "lynx", "tree": "linden"}},
    {"id": "beech_marten-bechstein_bat", "type": "lr", "left": {"id": "beech_marten", "tree": "beech"}, "right": {"id": "bechstein_bat", "tree": "birch"}},
    {"id": "hare-red_deer", "type": "lr", "left": {"id": "hare", "tree": "beech"}, "right": {"id": "red_deer", "tree": "horse_chestnut"}},
    {"id": "wolf-greater_horseshoe_bat", "type": "lr", "left": {"id": "wolf", "tree": "sycamore"}, "right": {"id": "greater_horseshoe_bat", "tree": "linden"}},
    {"id": "squeaker-red_deer", "type": "lr", "left": {"id": "squeaker", "tree": "horse_chestnut"}, "right": {"id": "red_deer", "tree": "oak"}},
    {"id": "red_fox-squeaker", "type": "lr", "left": {"id": "red_fox", "tree": "beech"}, "right": {"id": "squeaker", "tree": "oak"}},
    {"id": "lynx-raccoon", "type": "lr", "left": {"id": "lynx", "tree": "douglas_fir"}, "right": {"id": "raccoon", "tree": "birch"}},
    {"id": "squeaker-lynx", "type": "lr", "left": {"id": "squeaker", "tree": "oak"}, "right": {"id": "lynx", "tree": "silver_fir"}},
    {"id": "hare-beech_marten", "type": "lr", "left": {"id": "hare", "tree": "birch"}, "right": {"id": "beech_marten", "tree": "horse_chestnut"}},
    {"id": "lynx-red_fox", "type": "lr", "left": {"id": "lynx", "tree": "horse_chestnut"}, "right": {"id": "red_fox", "tree": "douglas_fir"}},
    {"id": "hare-red_deer_2", "type": "lr", "left": {"id": "hare", "tree": "birch"}, "right": {"id": "red_deer", "tree": "horse_chestnut"}},
    {"id": "violet_carpenter_bee-hare", "type": "lr", "left": {"id": "violet_carpenter_bee", "tree": "silver_fir"}, "right": {"id": "hare", "tree": "sycamore"}},
    {"id": "badger-fallow_deer", "type": "lr", "left": {"id": "badger", "tree": "horse_chestnut"}, "right": {"id": "fallow_deer", "tree": "birch"}},

    # Top-bottom
    {"id": "great_spotted_woodpecker-penny_bun", "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "penny_bun", "tree": "douglas_fir"}},
    {"id": "chaffinch-parasol_mushroom", "type": "tb", "top": {"id": "chaffinch", "tree": "sycamore"}, "bottom": {"id": "parasol_mushroom", "tree": "silver_fir"}},
    {"id": "large_tortoiseshell-mole", "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "beech"}, "bottom": {"id": "mole", "tree": "sycamore"}},
    {"id": "camberwell_beauty-chanterelle", "type": "tb", "top": {"id": "camberwell_beauty", "tree": "horse_chestnut"}, "bottom": {"id": "chanterelle", "tree": "birch"}},
    {"id": "purple_emperor-fly_agaric", "type": "tb", "top": {"id": "purple_emperor", "tree": "linden"}, "bottom": {"id": "fly_agaric", "tree": "oak"}},
    {"id": "silver_washed_fritillary-blackberries", "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "blackberries", "tree": "beech"}},
    {"id": "red_squirrel-wild_strawberries", "type": "tb", "top": {"id": "red_squirrel", "tree": "oak"}, "bottom": {"id": "wild_strawberries", "tree": "birch"}},
    {"id": "bullfinch-tree_ferns", "type": "tb", "top": {"id": "bullfinch", "tree": "silver_fir"}, "bottom": {"id": "tree_ferns", "tree": "linden"}},
    {"id": "tawny_owl-common_toad", "type": "tb", "top": {"id": "tawny_owl", "tree": "sycamore"}, "bottom": {"id": "common_toad", "tree": "douglas_fir"}},
    {"id": "eurasian_jay-tree_ferns", "type": "tb", "top": {"id": "eurasian_jay", "tree": "horse_chestnut"}, "bottom": {"id": "tree_ferns", "tree": "silver_fir"}},
    {"id": "goshawk-common_toad", "type": "tb", "top": {"id": "goshawk", "tree": "oak"}, "bottom": {"id": "common_toad", "tree": "sycamore"}},
    {"id": "bullfinch-parasol_mushroom", "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "parasol_mushroom", "tree": "horse_chestnut"}},
    {"id": "camberwell_beauty-tree_frog", "type": "tb", "top": {"id": "camberwell_beauty", "tree": "birch"}, "bottom": {"id": "tree_frog", "tree": "oak"}},
    {"id": "peacock_butterfly-common_toad", "type": "tb", "top": {"id": "peacock_butterfly", "tree": "linden"}, "bottom": {"id": "common_toad", "tree": "beech"}},
    {"id": "purple_emperor-tree_frog", "type": "tb", "top": {"id": "purple_emperor", "tree": "birch"}, "bottom": {"id": "tree_frog", "tree": "oak"}},
    {"id": "red_squirrel-salamander", "type": "tb", "top": {"id": "red_squirrel", "tree": "beech"}, "bottom": {"id": "salamander", "tree": "linden"}},
    {"id": "tawny_owl-penny_bun", "type": "tb", "top": {"id": "tawny_owl", "tree": "birch"}, "bottom": {"id": "penny_bun", "tree": "douglas_fir"}},
    {"id": "eurasian_jay-fly_agaric", "type": "tb", "top": {"id": "eurasian_jay", "tree": "sycamore"}, "bottom": {"id": "fly_agaric", "tree": "silver_fir"}},
    {"id": "great_spotted_woodpecker-wild_strawberries", "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "douglas_fir"}, "bottom": {"id": "wild_strawberries", "tree": "sycamore"}},
    {"id": "goshawk-hedgehog", "type": "tb", "top": {"id": "goshawk", "tree": "silver_fir"}, "bottom": {"id": "hedgehog", "tree": "horse_chestnut"}},
    {"id": "large_tortoiseshell-mole_2", "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "sycamore"}, "bottom": {"id": "mole", "tree": "oak"}},
    {"id": "peacock_butterfly-fireflies", "type": "tb", "top": {"id": "peacock_butterfly", "tree": "horse_chestnut"}, "bottom": {"id": "fireflies", "tree": "beech"}},
    {"id": "peacock_butterfly-chanterelle", "type": "tb", "top": {"id": "peacock_butterfly", "tree": "oak"}, "bottom": {"id": "chanterelle", "tree": "silver_fir"}},
    {"id": "silver_washed_fritillary-moss", "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "beech"}, "bottom": {"id": "moss", "tree": "linden"}},
    {"id": "eurasian_jay-fireflies", "type": "tb", "top": {"id": "eurasian_jay", "tree": "birch"}, "bottom": {"id": "fireflies", "tree": "douglas_fir"}},
    {"id": "chaffinch-common_toad", "type": "tb", "top": {"id": "chaffinch", "tree": "beech"}, "bottom": {"id": "common_toad", "tree": "silver_fir"}},
    {"id": "red_squirrel-fireflies", "type": "tb", "top": {"id": "red_squirrel", "tree": "horse_chestnut"}, "bottom": {"id": "fireflies", "tree": "sycamore"}},
    {"id": "red_squirrel-common_toad", "type": "tb", "top": {"id": "red_squirrel", "tree": "douglas_fir"}, "bottom": {"id": "common_toad", "tree": "horse_chestnut"}},
    {"id": "peacock_butterfly-hedgehog", "type": "tb", "top": {"id": "peacock_butterfly", "tree": "silver_fir"}, "bottom": {"id": "hedgehog", "tree": "oak"}},
    {"id": "bullfinch-hedgehog", "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "hedgehog", "tree": "beech"}},
    {"id": "large_tortoiseshell-blackberries", "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "silver_fir"}, "bottom": {"id": "blackberries", "tree": "birch"}},
    {"id": "camberwell_beauty-fireflies", "type": "tb", "top": {"id": "camberwell_beauty", "tree": "sycamore"}, "bottom": {"id": "fireflies", "tree": "linden"}},
    {"id": "purple_emperor-moss", "type": "tb", "top": {"id": "purple_emperor", "tree": "horse_chestnut"}, "bottom": {"id": "moss", "tree": "douglas_fir"}},
    {"id": "silver_washed_fritillary-blackberries_2", "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "blackberries", "tree": "silver_fir"}},
    {"id": "tawny_owl-wild_strawberries", "type": "tb", "top": {"id": "tawny_owl", "tree": "beech"}, "bottom": {"id": "wild_strawberries", "tree": "sycamore"}},
    {"id": "eurasian_jay-tree_ferns_2", "type": "tb", "top": {"id": "eurasian_jay", "tree": "birch"}, "bottom": {"id": "tree_ferns", "tree": "horse_chestnut"}},
    {"id": "great_spotted_woodpecker-common_toad", "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "common_toad", "tree": "oak"}},
    {"id": "goshawk-wood_ant", "type": "tb", "top": {"id": "goshawk", "tree": "silver_fir"}, "bottom": {"id": "wood_ant", "tree": "beech"}},
    {"id": "chaffinch-stag_beetle", "type": "tb", "top": {"id": "chaffinch", "tree": "sycamore"}, "bottom": {"id": "stag_beetle", "tree": "birch"}},
    {"id": "bullfinch-tree_frog", "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "tree_frog", "tree": "linden"}},
    {"id": "large_tortoiseshell-salamander", "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "silver_fir"}, "bottom": {"id": "salamander", "tree": "douglas_fir"}},
    {"id": "camberwell_beauty-pond_turtle", "type": "tb", "top": {"id": "camberwell_beauty", "tree": "sycamore"}, "bottom": {"id": "pond_turtle", "tree": "birch"}},
    {"id": "purple_emperor-pond_turtle", "type": "tb", "top": {"id": "purple_emperor", "tree": "horse_chestnut"}, "bottom": {"id": "pond_turtle", "tree": "sycamore"}},
    {"id": "silver_washed_fritillary-salamander", "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "salamander", "tree": "horse_chestnut"}},
    {"id": "tawny_owl-stag_beetle", "type": "tb", "top": {"id": "tawny_owl", "tree": "beech"}, "bottom": {"id": "stag_beetle", "tree": "sycamore"}},
    {"id": "chaffinch-wood_ant", "type": "tb", "top": {"id": "chaffinch", "tree": "birch"}, "bottom": {"id": "wood_ant", "tree": "beech"}},
    {"id": "great_spotted_woodpecker-wood_ant", "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "wood_ant", "tree": "birch"}},
    {"id": "goshawk-moss", "type": "tb", "top": {"id": "goshawk", "tree": "douglas_fir"}, "bottom": {"id": "moss", "tree": "linden"}}
]

ALPINE_TREES = [
    {"id": "european_larch", "name": "European Larch", "type": ["tree", "alps"], "cost": 1, "points": 3, "scoring": "flat", "has_bonus": True, "bonus": "place_alps", "action": None},
    {"id": "stone_pine", "name": "Stone Pine", "type": ["tree", "alps"], "cost": 2, "points": 1, "scoring": "per_alps", "has_bonus": True, "bonus": "draw", "action": "draw"}, 
]
ALPINE_DWELLINGS_REFERENCE = [

]
ALPINE_DWELLINGS = []

WOODLAND_TREES = [
    {"id": "elderberry", "name": "Elderberry", "type": ["shrub", "woodland"], "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_plant", "action": "draw_when_plant"},
    {"id": "common_hazel", "name": "Common Hazel", "type": ["shrub", "woodland"], "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_bat", "action": "draw_when_bat"},
    {"id": "blackthorn", "name": "Blackthorn", "type": ["shrub", "woodland"], "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_butterfly", "action": "draw_when_butterfly"},
]

WOODLAND_DWELLINGS_REFERENCE = [

]
WOODLAND_DWELLINGS = []

PROMOS = []

def build_deck(player_count):
    deck = []
    
    # 1. Build Tree Cards
    for tree in TREES:
        for _ in range(tree["count"]):
            # Create a new card dict, unpacking the tree data
            card = {
                **tree,
                "type": "tree",
                "image": f't_{tree["id"]}',
                "attached": {"left": [], "right": [], "top": [], "bottom": []},
                "stashed": [],
            }
            del card["count"] # Remove count from the individual card instance
            deck.append(card)
            
    # 2. Create a lookup map for the references (O(1) lookup time)
    ref_map = {ref["id"]: ref for ref in DWELLING_REFERENCE}
    
    # 3. Build Dwelling Cards
    for dwelling in DWELLINGS:
        # Create a shallow copy to avoid modifying the original list
        card = {**dwelling, "image": f'{dwelling["id"]}'}
        
        # Merge the reference data into the left/right dictionaries
        if card["type"] == "lr":
            left_id = card["left"]["id"]
            right_id = card["right"]["id"]
            card["left"] = {**card["left"], **ref_map.get(left_id, {})}
            card["right"] = {**card["right"], **ref_map.get(right_id, {})}
            
        # Merge the reference data into the top/bottom dictionaries
        elif card["type"] == "tb":
            top_id = card["top"]["id"]
            bottom_id = card["bottom"]["id"]
            card["top"] = {**card["top"], **ref_map.get(top_id, {})}
            card["bottom"] = {**card["bottom"], **ref_map.get(bottom_id, {})}
            
        deck.append(card)
    
    random.shuffle(deck)
    if player_count:
        count = (5 - player_count) * 10
        deck = deck[count:]

    first_winter = True
    for _ in range(3):
        card = {"type": "winter", "image": "winter"}
        # for first index
        if first_winter:
            deck.insert(len(deck) // 3 * 2, card)
            first_winter = False
        else:
            deck.insert(random.randint(0, len(deck) // 3 * 2), card)


    return deck


def draw_card(deck):
    return deck.pop() if deck else None

def draw_safe(room):
    while room["deck"]:
        card = room["deck"].pop()
        if card.get("type") == "winter":
            room["winter_drawn"] = room.get("winter_drawn", 0) + 1
            if room["winter_drawn"] >= 3:
                room["game_over"] = True
            continue
        return card
    return None


def card_to_client(card):
    # Dwellings don't have a top-level 'name', so we generate a readable one from the ID
    fallback_name = card["id"].replace("-", " & ").replace("_", " ").title()
    
    client_card = {
        "id": card["id"],
        "name": card.get("name", fallback_name),
        "image": card["image"],
        "type": card.get("type", ""),
        "cost": card.get("cost", 0),
        "points": card.get("points", 0),
    }

    for pos in ["left", "right", "top", "bottom"]:
        if pos in card and isinstance(card[pos], dict):
            client_card[pos] = {
                "id": card[pos].get("id", ""),
                "name": card[pos].get("name", ""),
                "type": card[pos].get("type", ""),
                "cost": card[pos].get("cost", 0),
                "points": card[pos].get("points", 0),
                "tree": card[pos].get("tree", ""),
            }

    # If this is a tree and it has attached cards, format them for the frontend
    if "attached" in card:
        client_card["attachments"] = {}
        for pos in ["top", "bottom", "left", "right"]:
            if card["attached"].get(pos):
                client_card["attachments"][pos] = [card_to_client(dw) for dw in card["attached"][pos]]

    # Send stash count for mushroom card_above_tree mechanic
    if "stashed" in card:
        client_card["stashed"] = len(card["stashed"])

    return client_card