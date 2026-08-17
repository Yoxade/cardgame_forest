"""
Card Data and Deck Construction for Forest Shuffle.

This file contains all the static data for the game's cards, including Trees and
Dwellings. It defines their costs, points, actions, and other attributes.

The main function, `build_deck`, is responsible for:
1. Assembling the full deck of cards based on the defined data.
2. Merging the detailed `DWELLING_REFERENCE` data into the double-sided
   `DWELLINGS` cards.
3. Shuffling the deck and adjusting its size based on the number of players.
4. Strategically inserting the three "Winter" cards to act as the game's timer.
"""
import random
import math

## Card data
TREES = [
    {"id": "oak",             "name": "Oak",             "type": "tree", "cost": 2, "count": 7,  "points": 10, "scoring": "eight_tree_species", "has_bonus": True, "bonus": "turn"},
    {"id": "beech",           "name": "Beech",           "type": "tree", "cost": 1, "count": 10, "points": 5,  "scoring": "four_beeches", "action": "draw"},
    {"id": "birch",           "name": "Birch",           "type": "tree", "cost": 0, "count": 10, "points": 1,  "scoring": "flat", "action": "draw"},
    {"id": "linden",          "name": "Linden",          "type": "tree", "cost": 1, "count": 9,  "points": 3,  "scoring": "one_or_three"},
    {"id": "douglas_fir",     "name": "Douglas Fir",     "type": "tree", "cost": 2, "count": 7,  "points": 5,  "scoring": "flat", "has_bonus": True, "bonus": "turn"},
    {"id": "silver_fir",      "name": "Silver Fir",      "type": "tree", "cost": 2, "count": 6,  "points": 2,  "scoring": "two_per_attached", "has_bonus": True, "bonus": "place_pawed"},
    {"id": "horse_chestnut",  "name": "Horse Chestnut",  "type": "tree", "cost": 1, "count": 11, "points": 1,  "scoring": "squared"},
    {"id": "sycamore",        "name": "Sycamore",        "type": "tree", "cost": 2, "count": 6,  "points": 1,  "scoring": "one_per_tree"},
]
DWELLING_REFERENCE = [
    # Left-right
    {"id": "hare",                      "name": "European Hare",           "type": "pawed",                 "cost": 0, "points": 1,  "scoring": "per_hare",            "has_bonus": None,  "bonus": None,            "action": "share_spot"},
    {"id": "badger",                    "name": "European Badger",         "type": "pawed",                 "cost": 1, "points": 2,  "scoring": "flat",                "has_bonus": True,  "bonus": "place_pawed",   "action": None},
    {"id": "greater_horseshoe_bat",     "name": "Greater Horseshoe Bat",   "type": "bat",                   "cost": 1, "points": 5,  "scoring": "three_bat",           "has_bonus": None,  "bonus": None,            "action": None},
    {"id": "red_fox",                   "name": "Red Fox",                 "type": "pawed",                 "cost": 2, "points": 2,  "scoring": "per_hare",            "has_bonus": None,  "bonus": None,            "action": "draw_per_hare"},
    {"id": "raccoon",                   "name": "Raccoon",                 "type": "pawed",                 "cost": 1, "points": 0,  "scoring": None,                  "has_bonus": None,  "bonus": None,            "action": "hand_to_cave"},
    {"id": "wild_boar",                 "name": "Wild Boar",               "type": "cloven",                "cost": 2, "points": 10, "scoring": "if_squeaker",         "has_bonus": None,  "bonus": None,            "action": None},
    {"id": "brown_longeared_bat",       "name": "Brown Long-eared Bat",    "type": "bat",                   "cost": 1, "points": 5,  "scoring": "three_bat",           "has_bonus": None,  "bonus": None,            "action": None},
    {"id": "roe_deer",                  "name": "Roe Deer",                "type": ["cloven", "deer"],      "cost": 2, "points": 3,  "scoring": "per_type",            "has_bonus": True,  "bonus": "draw",            "action": None},
    {"id": "barbastelle_bat",           "name": "Barbastelle Bat",         "type": "bat",                   "cost": 1, "points": 5,  "scoring": "three_bat",           "has_bonus": None,  "bonus": None,            "action": None},
    {"id": "brown_bear",                "name": "Brown Bear",              "type": "pawed",                 "cost": 3, "points": None, "scoring": None,                  "has_bonus": True,  "bonus": "draw_and_turn", "action": "clearing_to_cave"},
    {"id": "red_deer",                  "name": "Red Deer",                "type": ["cloven", "deer"],      "cost": 2, "points": 1,  "scoring": "per_plant",           "has_bonus": True,  "bonus": "place_cloven",  "action": None},
    {"id": "beech_marten",              "name": "Beech Marten",            "type": "pawed",                 "cost": 1, "points": 5,  "scoring": "per_occupied_tree",   "has_bonus": False, "bonus": "draw",            "action": None},
    {"id": "lynx",                      "name": "Lynx",                    "type": "pawed",                 "cost": 1, "points": 10, "scoring": "if_roe_deer",         "has_bonus": False, "bonus": None,            "action": None},
    {"id": "violet_carpenter_bee",      "name": "Violet Carpenter Bee",    "type": "insect",                "cost": 1, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "additional_tree"},
    {"id": "fallow_deer",               "name": "Fallow Deer",             "type": ["cloven", "deer"],      "cost": 2, "points": 3,  "scoring": "per_cloven",          "has_bonus": True,  "bonus": "draw_two",        "action": None},
    {"id": "european_fat_dormouse",     "name": "European Fat Dormouse",   "type": "pawed",                 "cost": 1, "points": 15, "scoring": "if_with_bat",         "has_bonus": False, "bonus": None,            "action": None},
    {"id": "wolf",                      "name": "Wolf",                    "type": "pawed",                 "cost": 3, "points": 5,  "scoring": "per_deer",            "has_bonus": True,  "bonus": "turn",            "action": "draw_per_deer"},
    {"id": "bechstein_bat",             "name": "Bechstein's Bat",         "type": "bat",                   "cost": 1, "points": 5,  "scoring": "three_bat",           "has_bonus": None,  "bonus": None,            "action": None},
    {"id": "gnat",                      "name": "Gnat",                    "type": "insect",                "cost": 0, "points": 1,  "scoring": "per_bat",             "has_bonus": False, "bonus": None,            "action": "place_bats"},
    {"id": "squeaker",                  "name": "Squeaker",                "type": "cloven",                "cost": 0, "points": 1,  "scoring": "flat",                "has_bonus": False, "bonus": None,            "action": None},

    # Top-bottom
    {"id": "great_spotted_woodpecker",  "name": "Great Spotted Woodpecker","type": "bird",                  "cost": 1, "points": 10, "scoring": "most_trees",        "has_bonus": False, "bonus": None,            "action": "draw"},
    {"id": "penny_bun",                 "name": "Penny Bun",               "type": "mushroom",              "cost": 2, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "draw_when_top"},
    {"id": "chaffinch",                 "name": "Chaffinch",               "type": "bird",                  "cost": 1, "points": 5,  "scoring": "if_on_beech",         "has_bonus": False, "bonus": None,            "action": None},
    {"id": "parasol_mushroom",          "name": "Parasol Mushroom",        "type": "mushroom",              "cost": 2, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "draw_when_top"},
    {"id": "large_tortoiseshell",       "name": "Large Tortoiseshell",     "type": ["insect", "butterfly"], "cost": 0, "points": 0,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": None},
    {"id": "mole",                      "name": "Mole",                    "type": "pawed",                 "cost": 2, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "play_cards"},
    {"id": "camberwell_beauty",         "name": "Camberwrell Beauty",      "type": ["insect", "butterfly"], "cost": 0, "points": 0,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": None},
    {"id": "chanterelle",               "name": "Chanterelle",             "type": "mushroom",              "cost": 2, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "draw_when_tree"},
    {"id": "purple_emperor",            "name": "Purple Emperor",          "type": ["insect", "butterfly"], "cost": 0, "points": 0,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": None},
    {"id": "fly_agaric",                "name": "Fly Agaric",              "type": "mushroom",              "cost": 2, "points": None, "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "draw_when_pawed"},
    {"id": "silver_washed_fritillary",  "name": "Silver Washed Fritillary","type": ["insect", "butterfly"], "cost": 0, "points": 0,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": None},
    {"id": "blackberries",              "name": "Blackberries",            "type": "plant",                 "cost": 0, "points": 2,  "scoring": "per_plant",           "has_bonus": False, "bonus": None,            "action": None},
    {"id": "red_squirrel",              "name": "Red Squirrel",            "type": "pawed",                 "cost": 0, "points": 5,  "scoring": "if_on_oak",           "has_bonus": False, "bonus": None,            "action": None},
    {"id": "wild_strawberries",         "name": "Wild Strawberries",       "type": "plant",                 "cost": 0, "points": 10, "scoring": "if_all_trees",        "has_bonus": False, "bonus": None,            "action": None},
    {"id": "bullfinch",                 "name": "Bullfinch",               "type": "bird",                  "cost": 1, "points": 2,  "scoring": "per_insect",          "has_bonus": False, "bonus": None,            "action": None},
    {"id": "tree_ferns",                "name": "Tree Ferns",              "type": "plant",                 "cost": 1, "points": 6,  "scoring": "per_lizard",          "has_bonus": False, "bonus": None,            "action": "draw"},
    {"id": "tawny_owl",                 "name": "Tawny Owl",               "type": "bird",                  "cost": 2, "points": 5,  "scoring": None,                  "has_bonus": True,  "bonus": "draw_two",        "action": "draw"},
    {"id": "common_toad",               "name": "Common Toad",             "type": "lizard",                "cost": 0, "points": 5,  "scoring": "if_toad_sharing",     "has_bonus": False, "bonus": None,            "action": "toad_sharing"},
    {"id": "eurasian_jay",              "name": "Eurasian Jay",            "type": "bird",                  "cost": 1, "points": 3,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "turn"},
    {"id": "goshawk",                   "name": "Goshawk",                 "type": "bird",                  "cost": 2, "points": 3,  "scoring": "per_bird",            "has_bonus": False, "bonus": None,            "action": None},
    {"id": "tree_frog",                 "name": "Tree Frog",               "type": "lizard",                "cost": 0, "points": 5,  "scoring": "per_gnat",            "has_bonus": False, "bonus": None,            "action": None},
    {"id": "peacock_butterfly",         "name": "Peacock Butterfly",       "type": ["insect", "butterfly"], "cost": 0, "points": 0,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": None},
    {"id": "salamander",                "name": "Fire Salamander",         "type": "lizard",                "cost": 1, "points": 0,  "scoring": "salamander",          "has_bonus": True,  "bonus": "place_pawed",   "action": None},
    {"id": "hedgehog",                  "name": "Hedgehog",                "type": "pawed",                 "cost": 1, "points": 2,  "scoring": "per_butterfly",       "has_bonus": True,  "bonus": "draw",            "action": None},
    {"id": "fireflies",                 "name": "Fireflies",               "type": "insect",                "cost": 0, "points": 0,  "scoring": "fireflies",           "has_bonus": False, "bonus": None,            "action": None},
    {"id": "moss",                      "name": "Moss",                    "type": "plant",                 "cost": 0, "points": 10, "scoring": "ten_trees",           "has_bonus": False, "bonus": None,            "action": None},
    {"id": "wood_ant",                  "name": "Wood Ant",                "type": "insect",                "cost": 1, "points": 2,  "scoring": "per_below_tree",      "has_bonus": False, "bonus": None,            "action": None},
    {"id": "stag_beetle",               "name": "Stag Beetle",             "type": "insect",                "cost": 2, "points": 1,  "scoring": "per_pawed",           "has_bonus": True,  "bonus": "place_bird",      "action": None},
    {"id": "pond_turtle",               "name": "Pond Turtle",             "type": "lizard",                "cost": 2, "points": 5,  "scoring": None,                  "has_bonus": False, "bonus": None,            "action": "draw"}
]
DWELLINGS = [
    # Left-right
    {"id": "hare-badger",                                 "type": "lr", "left": {"id": "hare", "tree": "linden"},                      "right": {"id": "badger", "tree": "douglas_fir"}},
    {"id": "hare-greater_horseshoe_bat",                  "type": "lr", "left": {"id": "hare", "tree": "oak"},                         "right": {"id": "greater_horseshoe_bat", "tree": "linden"}},
    {"id": "hare-red_fox",                                "type": "lr", "left": {"id": "hare", "tree": "silver_fir"},                  "right": {"id": "red_fox", "tree": "oak"}},
    {"id": "raccoon-hare",                                "type": "lr", "left": {"id": "raccoon", "tree": "douglas_fir"},              "right": {"id": "hare", "tree": "sycamore"}},
    {"id": "wild_boar-hare",                              "type": "lr", "left": {"id": "wild_boar", "tree": "sycamore"},               "right": {"id": "hare", "tree": "silver_fir"}},
    {"id": "brown_longeared_bat-hare",                    "type": "lr", "left": {"id": "brown_longeared_bat", "tree": "sycamore"},     "right": {"id": "hare", "tree": "linden"}},
    {"id": "raccoon-roe_deer",                            "type": "lr", "left": {"id": "raccoon", "tree": "silver_fir"},               "right": {"id": "roe_deer", "tree": "beech"}},
    {"id": "brown_longeared_bat-badger",                  "type": "lr", "left": {"id": "brown_longeared_bat", "tree": "sycamore"},     "right": {"id": "badger", "tree": "douglas_fir"}},
    {"id": "barbastelle_bat-wild_boar",                   "type": "lr", "left": {"id": "barbastelle_bat", "tree": "horse_chestnut"},   "right": {"id": "wild_boar", "tree": "oak"}},
    {"id": "brown_bear-raccoon",                          "type": "lr", "left": {"id": "brown_bear", "tree": "linden"},                "right": {"id": "raccoon", "tree": "silver_fir"}},
    {"id": "beech_marten-brown_bear",                     "type": "lr", "left": {"id": "beech_marten", "tree": "sycamore"},            "right": {"id": "brown_bear", "tree": "horse_chestnut"}},
    {"id": "red_deer-brown_bear",                         "type": "lr", "left": {"id": "red_deer", "tree": "linden"},                  "right": {"id": "brown_bear", "tree": "beech"}},
    {"id": "barbastelle_bat-beech_marten",                "type": "lr", "left": {"id": "barbastelle_bat", "tree": "silver_fir"},       "right": {"id": "beech_marten", "tree": "horse_chestnut"}},
    {"id": "lynx-hare",                                   "type": "lr", "left": {"id": "lynx", "tree": "douglas_fir"},                 "right": {"id": "hare", "tree": "birch"}},
    {"id": "wild_boar-beech_marten",                      "type": "lr", "left": {"id": "wild_boar", "tree": "birch"},                  "right": {"id": "beech_marten", "tree": "oak"}},
    {"id": "badger-gnat",                                 "type": "lr", "left": {"id": "badger", "tree": "horse_chestnut"},            "right": {"id": "gnat", "tree": "oak"}},
    {"id": "red_fox-violet_carpenter_bee",                "type": "lr", "left": {"id": "red_fox", "tree": "linden"},                   "right": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}},
    {"id": "wild_boar-roe_deer",                          "type": "lr", "left": {"id": "wild_boar", "tree": "sycamore"},               "right": {"id": "roe_deer", "tree": "horse_chestnut"}},
    {"id": "fallow_deer-wild_boar",                       "type": "lr", "left": {"id": "fallow_deer", "tree": "linden"},               "right": {"id": "wild_boar", "tree": "douglas_fir"}},
    {"id": "fallow_deer-roe_deer",                        "type": "lr", "left": {"id": "fallow_deer", "tree": "linden"},               "right": {"id": "roe_deer", "tree": "birch"}},
    {"id": "red_deer-fallow_deer",                        "type": "lr", "left": {"id": "red_deer", "tree": "silver_fir"},              "right": {"id": "fallow_deer", "tree": "sycamore"}},
    {"id": "violet_carpenter_bee-lynx",                   "type": "lr", "left": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}, "right": {"id": "lynx", "tree": "beech"}},
    {"id": "european_fat_dormouse-barbastelle_bat",       "type": "lr", "left": {"id": "european_fat_dormouse", "tree": "beech"},      "right": {"id": "barbastelle_bat", "tree": "oak"}},
    {"id": "greater_horseshoe_bat-european_fat_dormouse", "type": "lr", "left": {"id": "greater_horseshoe_bat", "tree": "beech"},      "right": {"id": "european_fat_dormouse", "tree": "douglas_fir"}},
    {"id": "red_fox-wolf",                                "type": "lr", "left": {"id": "red_fox", "tree": "linden"},                   "right": {"id": "wolf", "tree": "silver_fir"}},
    {"id": "european_fat_dormouse-brown_longeared_bat",   "type": "lr", "left": {"id": "european_fat_dormouse", "tree": "silver_fir"}, "right": {"id": "brown_longeared_bat", "tree": "beech"}},
    {"id": "bechstein_bat-european_fat_dormouse",         "type": "lr", "left": {"id": "bechstein_bat", "tree": "beech"},              "right": {"id": "european_fat_dormouse", "tree": "oak"}},
    {"id": "gnat-violet_carpenter_bee",                   "type": "lr", "left": {"id": "gnat", "tree": "birch"},                       "right": {"id": "violet_carpenter_bee", "tree": "douglas_fir"}},
    {"id": "wolf-gnat",                                   "type": "lr", "left": {"id": "wolf", "tree": "douglas_fir"},                 "right": {"id": "gnat", "tree": "horse_chestnut"}},
    {"id": "roe_deer-squeaker",                           "type": "lr", "left": {"id": "roe_deer", "tree": "linden"},                  "right": {"id": "squeaker", "tree": "sycamore"}},
    {"id": "bechstein_bat-wolf",                          "type": "lr", "left": {"id": "bechstein_bat", "tree": "oak"},                "right": {"id": "wolf", "tree": "silver_fir"}},
    {"id": "roe_deer-lynx",                               "type": "lr", "left": {"id": "roe_deer", "tree": "silver_fir"},              "right": {"id": "lynx", "tree": "linden"}},
    {"id": "beech_marten-bechstein_bat",                  "type": "lr", "left": {"id": "beech_marten", "tree": "beech"},               "right": {"id": "bechstein_bat", "tree": "birch"}},
    {"id": "hare-red_deer",                               "type": "lr", "left": {"id": "hare", "tree": "beech"},                       "right": {"id": "red_deer", "tree": "horse_chestnut"}},
    {"id": "wolf-greater_horseshoe_bat",                  "type": "lr", "left": {"id": "wolf", "tree": "sycamore"},                    "right": {"id": "greater_horseshoe_bat", "tree": "linden"}},
    {"id": "squeaker-red_deer",                           "type": "lr", "left": {"id": "squeaker", "tree": "horse_chestnut"},          "right": {"id": "red_deer", "tree": "oak"}},
    {"id": "red_fox-squeaker",                            "type": "lr", "left": {"id": "red_fox", "tree": "beech"},                    "right": {"id": "squeaker", "tree": "oak"}},
    {"id": "lynx-raccoon",                                "type": "lr", "left": {"id": "lynx", "tree": "douglas_fir"},                 "right": {"id": "raccoon", "tree": "birch"}},
    {"id": "squeaker-lynx",                               "type": "lr", "left": {"id": "squeaker", "tree": "oak"},                     "right": {"id": "lynx", "tree": "silver_fir"}},
    {"id": "hare-beech_marten",                           "type": "lr", "left": {"id": "hare", "tree": "birch"},                       "right": {"id": "beech_marten", "tree": "horse_chestnut"}},
    {"id": "lynx-red_fox",                                "type": "lr", "left": {"id": "lynx", "tree": "horse_chestnut"},              "right": {"id": "red_fox", "tree": "douglas_fir"}},
    {"id": "hare-red_deer_2",                             "type": "lr", "left": {"id": "hare", "tree": "birch"},                       "right": {"id": "red_deer", "tree": "horse_chestnut"}},
    {"id": "violet_carpenter_bee-hare",                   "type": "lr", "left": {"id": "violet_carpenter_bee", "tree": "silver_fir"},  "right": {"id": "hare", "tree": "sycamore"}},
    {"id": "badger-fallow_deer",                          "type": "lr", "left": {"id": "badger", "tree": "horse_chestnut"},            "right": {"id": "fallow_deer", "tree": "birch"}},

    # Top-bottom
    {"id": "great_spotted_woodpecker-penny_bun",          "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "penny_bun", "tree": "douglas_fir"}},
    {"id": "chaffinch-parasol_mushroom",                  "type": "tb", "top": {"id": "chaffinch", "tree": "sycamore"}, "bottom": {"id": "parasol_mushroom", "tree": "silver_fir"}},
    {"id": "large_tortoiseshell-mole",                    "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "beech"}, "bottom": {"id": "mole", "tree": "sycamore"}},
    {"id": "camberwell_beauty-chanterelle",               "type": "tb", "top": {"id": "camberwell_beauty", "tree": "horse_chestnut"}, "bottom": {"id": "chanterelle", "tree": "birch"}},
    {"id": "purple_emperor-fly_agaric",                   "type": "tb", "top": {"id": "purple_emperor", "tree": "linden"}, "bottom": {"id": "fly_agaric", "tree": "oak"}},
    {"id": "silver_washed_fritillary-blackberries",       "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "blackberries", "tree": "beech"}},
    {"id": "red_squirrel-wild_strawberries",              "type": "tb", "top": {"id": "red_squirrel", "tree": "oak"}, "bottom": {"id": "wild_strawberries", "tree": "birch"}},
    {"id": "bullfinch-tree_ferns",                        "type": "tb", "top": {"id": "bullfinch", "tree": "silver_fir"}, "bottom": {"id": "tree_ferns", "tree": "linden"}},
    {"id": "tawny_owl-common_toad",                       "type": "tb", "top": {"id": "tawny_owl", "tree": "sycamore"}, "bottom": {"id": "common_toad", "tree": "douglas_fir"}},
    {"id": "eurasian_jay-tree_ferns",                     "type": "tb", "top": {"id": "eurasian_jay", "tree": "horse_chestnut"}, "bottom": {"id": "tree_ferns", "tree": "silver_fir"}},
    {"id": "goshawk-common_toad",                         "type": "tb", "top": {"id": "goshawk", "tree": "oak"}, "bottom": {"id": "common_toad", "tree": "sycamore"}},
    {"id": "bullfinch-parasol_mushroom",                  "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "parasol_mushroom", "tree": "horse_chestnut"}},
    {"id": "camberwell_beauty-tree_frog",                 "type": "tb", "top": {"id": "camberwell_beauty", "tree": "birch"}, "bottom": {"id": "tree_frog", "tree": "oak"}},
    {"id": "peacock_butterfly-common_toad",               "type": "tb", "top": {"id": "peacock_butterfly", "tree": "linden"}, "bottom": {"id": "common_toad", "tree": "beech"}},
    {"id": "purple_emperor-tree_frog",                    "type": "tb", "top": {"id": "purple_emperor", "tree": "birch"}, "bottom": {"id": "tree_frog", "tree": "oak"}},
    {"id": "red_squirrel-salamander",                     "type": "tb", "top": {"id": "red_squirrel", "tree": "beech"}, "bottom": {"id": "salamander", "tree": "linden"}},
    {"id": "tawny_owl-penny_bun",                         "type": "tb", "top": {"id": "tawny_owl", "tree": "birch"}, "bottom": {"id": "penny_bun", "tree": "douglas_fir"}},
    {"id": "eurasian_jay-fly_agaric",                     "type": "tb", "top": {"id": "eurasian_jay", "tree": "sycamore"}, "bottom": {"id": "fly_agaric", "tree": "silver_fir"}},
    {"id": "great_spotted_woodpecker-wild_strawberries",  "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "douglas_fir"}, "bottom": {"id": "wild_strawberries", "tree": "sycamore"}},
    {"id": "goshawk-hedgehog",                            "type": "tb", "top": {"id": "goshawk", "tree": "silver_fir"}, "bottom": {"id": "hedgehog", "tree": "horse_chestnut"}},
    {"id": "large_tortoiseshell-mole_2",                  "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "sycamore"}, "bottom": {"id": "mole", "tree": "oak"}},
    {"id": "peacock_butterfly-fireflies",                 "type": "tb", "top": {"id": "peacock_butterfly", "tree": "horse_chestnut"}, "bottom": {"id": "fireflies", "tree": "beech"}},
    {"id": "peacock_butterfly-chanterelle",               "type": "tb", "top": {"id": "peacock_butterfly", "tree": "oak"}, "bottom": {"id": "chanterelle", "tree": "silver_fir"}},
    {"id": "silver_washed_fritillary-moss",               "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "beech"}, "bottom": {"id": "moss", "tree": "linden"}},
    {"id": "eurasian_jay-fireflies",                      "type": "tb", "top": {"id": "eurasian_jay", "tree": "birch"}, "bottom": {"id": "fireflies", "tree": "douglas_fir"}},
    {"id": "chaffinch-common_toad",                       "type": "tb", "top": {"id": "chaffinch", "tree": "beech"}, "bottom": {"id": "common_toad", "tree": "silver_fir"}},
    {"id": "red_squirrel-fireflies",                      "type": "tb", "top": {"id": "red_squirrel", "tree": "horse_chestnut"}, "bottom": {"id": "fireflies", "tree": "sycamore"}},
    {"id": "red_squirrel-common_toad",                    "type": "tb", "top": {"id": "red_squirrel", "tree": "douglas_fir"}, "bottom": {"id": "common_toad", "tree": "horse_chestnut"}},
    {"id": "peacock_butterfly-hedgehog",                  "type": "tb", "top": {"id": "peacock_butterfly", "tree": "silver_fir"}, "bottom": {"id": "hedgehog", "tree": "oak"}},
    {"id": "bullfinch-hedgehog",                          "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "hedgehog", "tree": "beech"}},
    {"id": "large_tortoiseshell-blackberries",            "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "silver_fir"}, "bottom": {"id": "blackberries", "tree": "birch"}},
    {"id": "camberwell_beauty-fireflies",                 "type": "tb", "top": {"id": "camberwell_beauty", "tree": "sycamore"}, "bottom": {"id": "fireflies", "tree": "linden"}},
    {"id": "purple_emperor-moss",                         "type": "tb", "top": {"id": "purple_emperor", "tree": "horse_chestnut"}, "bottom": {"id": "moss", "tree": "douglas_fir"}},
    {"id": "silver_washed_fritillary-blackberries_2",     "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "blackberries", "tree": "silver_fir"}},
    {"id": "tawny_owl-wild_strawberries",                 "type": "tb", "top": {"id": "tawny_owl", "tree": "beech"}, "bottom": {"id": "wild_strawberries", "tree": "sycamore"}},
    {"id": "eurasian_jay-tree_ferns_2",                   "type": "tb", "top": {"id": "eurasian_jay", "tree": "birch"}, "bottom": {"id": "tree_ferns", "tree": "horse_chestnut"}},
    {"id": "great_spotted_woodpecker-common_toad",        "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "common_toad", "tree": "oak"}},
    {"id": "goshawk-wood_ant",                            "type": "tb", "top": {"id": "goshawk", "tree": "silver_fir"}, "bottom": {"id": "wood_ant", "tree": "beech"}},
    {"id": "chaffinch-stag_beetle",                       "type": "tb", "top": {"id": "chaffinch", "tree": "sycamore"}, "bottom": {"id": "stag_beetle", "tree": "birch"}},
    {"id": "bullfinch-tree_frog",                         "type": "tb", "top": {"id": "bullfinch", "tree": "douglas_fir"}, "bottom": {"id": "tree_frog", "tree": "linden"}},
    {"id": "large_tortoiseshell-salamander",              "type": "tb", "top": {"id": "large_tortoiseshell", "tree": "silver_fir"}, "bottom": {"id": "salamander", "tree": "douglas_fir"}},
    {"id": "camberwell_beauty-pond_turtle",               "type": "tb", "top": {"id": "camberwell_beauty", "tree": "sycamore"}, "bottom": {"id": "pond_turtle", "tree": "birch"}},
    {"id": "purple_emperor-pond_turtle",                  "type": "tb", "top": {"id": "purple_emperor", "tree": "horse_chestnut"}, "bottom": {"id": "pond_turtle", "tree": "sycamore"}},
    {"id": "silver_washed_fritillary-salamander",         "type": "tb", "top": {"id": "silver_washed_fritillary", "tree": "oak"}, "bottom": {"id": "salamander", "tree": "horse_chestnut"}},
    {"id": "tawny_owl-stag_beetle",                       "type": "tb", "top": {"id": "tawny_owl", "tree": "beech"}, "bottom": {"id": "stag_beetle", "tree": "sycamore"}},
    {"id": "chaffinch-wood_ant",                          "type": "tb", "top": {"id": "chaffinch", "tree": "birch"}, "bottom": {"id": "wood_ant", "tree": "beech"}},
    {"id": "great_spotted_woodpecker-wood_ant",           "type": "tb", "top": {"id": "great_spotted_woodpecker", "tree": "linden"}, "bottom": {"id": "wood_ant", "tree": "birch"}},
    {"id": "goshawk-moss",                                "type": "tb", "top": {"id": "goshawk", "tree": "douglas_fir"}, "bottom": {"id": "moss", "tree": "linden"}}
]

ALPINE_TREES = [
    {"id": "european_larch", "name": "European Larch", "type": ["tree", "alps"], "cost": 1, "count":7, "points": 3, "scoring": "flat",     "has_bonus": True, "bonus": "place_alps", "action": None},
    {"id": "stone_pine",     "name": "Stone Pine",     "type": ["tree", "alps"], "cost": 2, "count":7, "points": 1, "scoring": "per_alps", "has_bonus": True, "bonus": "draw",       "action": "draw"}, 
]
ALPINE_DWELLINGS_REFERENCE = [
    {"id": "alpine_marmot",     "name": "Alpine Marmot",      "type": ["alps", "pawed"],              "cost": 1, "points": 3,  "scoring": "per_plant",              "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "chamois",           "name": "Chamois",            "type": ["alps", "cloven"],             "cost": 1, "points": 3,  "scoring": "per_type",               "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "capercaillie",      "name": "Capercaillie",       "type": ["alps", "bird"],               "cost": 1, "points": 1,  "scoring": "per_plant",              "has_bonus": False, "bonus": None,                    "action": "place_plant"},
    {"id": "mountain_hare",     "name": "Mountain Hare",      "type": ["alps", "pawed"],              "cost": 0, "points": 1,  "scoring": "per_hare",               "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "steinbock",         "name": "Steinbock",          "type": ["alps", "cloven"],             "cost": 3, "points": 10, "scoring": "flat",                   "has_bonus": False, "bonus": None,                    "action": "turn"},
    {"id": "savis_pipistrelle", "name": "Savi's Pipistrelle", "type": ["alps", "bat"],                "cost": 1, "points": 5,  "scoring": "three_bat",              "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "phoebus_apollo",    "name": "Phoebus Apollo",     "type": ["alps", "insect", "butterfly"],"cost": 0, "points": 0,  "scoring": "butterfly",              "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "black_trumpet",     "name": "Black Trumpet",      "type": ["alps", "mushroom"],           "cost": 2, "points": 0,  "scoring": None,                     "has_bonus": False, "bonus": "draw_when_alps",        "action": None},
    {"id": "edelweiss",         "name": "Edelweiss",          "type": ["alps", "plant"],              "cost": 1, "points": 3,  "scoring": "flat",                   "has_bonus": True,  "bonus": "draw",                  "action": "draw"},
    {"id": "blueberry",         "name": "Blueberry",          "type": ["alps", "plant"],              "cost": 1, "points": 2,  "scoring": "per_different_bird",     "has_bonus": False, "bonus": None,                    "action": "place_lizard"},
    {"id": "alpine_newt",       "name": "Alpine Newt",        "type": ["alps", "lizard"],             "cost": 1, "points": 2,  "scoring": "per_insect",             "has_bonus": True,  "bonus": "place_alps_and_insect", "action": None},
    {"id": "golden_eagle",      "name": "Golden Eagle",       "type": ["alps", "bird"],               "cost": 1, "points": 1,  "scoring": "per_pawed_and_lizard",   "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "bearded_vulture",   "name": "Bearded Vulture",    "type": ["alps", "bird"],               "cost": 1, "points": 1,  "scoring": "per_cave",               "has_bonus": False, "bonus": None,                    "action": None},
    {"id": "gentian",           "name": "Gentian",            "type": ["alps", "plant"],              "cost": 0, "points": 3,  "scoring": "per_butterfly",          "has_bonus": False, "bonus": None,                    "action": "place_butterfly"},
    {"id": "common_raven",      "name": "Common Raven",       "type": ["alps", "bird"],               "cost": 1, "points": 5,  "scoring": "flat",                   "has_bonus": False, "bonus": None,                    "action": "draw"},
]
ALPINE_DWELLINGS = [
    {"id": "alpine_marmot-chamois",               "type": "lr", "left": {"id": "alpine_marmot", "tree": "beech"},             "right": {"id": "chamois", "tree": "stone_pine"}},
    {"id": "alpine_marmot-capercaillie",          "type": "lr", "left": {"id": "alpine_marmot", "tree": "european_larch"},    "right": {"id": "capercaillie", "tree": "douglas_fir"}},
    {"id": "mountain_hare-alpine_marmot",         "type": "lr", "left": {"id": "mountain_hare", "tree": "silver_fir"},        "right": {"id": "alpine_marmot", "tree": "stone_pine"}},
    {"id": "steinbock-alpine_marmot",             "type": "lr", "left": {"id": "steinbock", "tree": "european_larch"},        "right": {"id": "alpine_marmot", "tree": "birch"}},
    {"id": "chamois-capercaillie",                "type": "lr", "left": {"id": "chamois", "tree": "european_larch"},          "right": {"id": "capercaillie", "tree": "beech"}},
    {"id": "mountain_hare-chamois",               "type": "lr", "left": {"id": "mountain_hare", "tree": "european_larch"},    "right": {"id": "chamois", "tree": "douglas_fir"}},
    {"id": "savis_pipistrelle-steinbock",         "type": "lr", "left": {"id": "savis_pipistrelle", "tree": "silver_fir"},    "right": {"id": "steinbock", "tree": "stone_pine"}},
    {"id": "capercaillie-savis_pipistrelle",      "type": "lr", "left": {"id": "capercaillie", "tree": "european_larch"},     "right": {"id": "savis_pipistrelle", "tree": "stone_pine"}},
    {"id": "capercaillie-steinbock",              "type": "lr", "left": {"id": "capercaillie", "tree": "stone_pine"},         "right": {"id": "steinbock", "tree": "douglas_fir"}},
    {"id": "phoebus_apollo-black_trumpet",        "type": "tb", "top": {"id": "phoebus_apollo", "tree": "stone_pine"},        "bottom": {"id": "black_trumpet", "tree": "european_larch"}},
    {"id": "phoebus_apollo-edelweiss",            "type": "tb", "top": {"id": "phoebus_apollo", "tree": "douglas_fir"},       "bottom": {"id": "edelweiss", "tree": "stone_pine"}},
    {"id": "phoebus_apollo-blueberry",            "type": "tb", "top": {"id": "phoebus_apollo", "tree": "european_larch"},    "bottom": {"id": "blueberry", "tree": "birch"}},
    {"id": "phoebus_apollo-alpine_newt",          "type": "tb", "top": {"id": "phoebus_apollo", "tree": "silver_fir"},        "bottom": {"id": "alpine_newt", "tree": "stone_pine"}},
    {"id": "golden_eagle-black_trumpet",          "type": "tb", "top": {"id": "golden_eagle", "tree": "beech"},               "bottom": {"id": "black_trumpet", "tree": "stone_pine"}},
    {"id": "bearded_vulture-gentian",             "type": "tb", "top": {"id": "bearded_vulture", "tree": "silver_fir"},       "bottom": {"id": "gentian", "tree": "european_larch"}},
    {"id": "golden_eagle-alpine_newt",            "type": "tb", "top": {"id": "golden_eagle", "tree": "european_larch"},      "bottom": {"id": "alpine_newt", "tree": "douglas_fir"}},
    {"id": "common_raven-gentian",                "type": "tb", "top": {"id": "common_raven", "tree": "european_larch"},      "bottom": {"id": "gentian", "tree": "beech"}},
    {"id": "common_raven-blueberry",              "type": "tb", "top": {"id": "common_raven", "tree": "douglas_fir"},         "bottom": {"id": "blueberry", "tree": "stone_pine"}},
    {"id": "bearded_vulture-alpine_newt",         "type": "tb", "top": {"id": "bearded_vulture", "tree": "european_larch"},   "bottom": {"id": "alpine_newt", "tree": "silver_fir"}},
    {"id": "bearded_vulture-edelweiss",           "type": "tb", "top": {"id": "bearded_vulture", "tree": "stone_pine"},       "bottom": {"id": "edelweiss", "tree": "european_larch"}},
    {"id": "golden_eagle-gentian",                "type": "tb", "top": {"id": "golden_eagle", "tree": "silver_fir"},          "bottom": {"id": "gentian", "tree": "stone_pine"}},
    {"id": "savis_pipistrelle-mountain_hare",     "type": "tb", "top": {"id": "savis_pipistrelle", "tree": "european_larch"}, "bottom": {"id": "mountain_hare", "tree": "stone_pine"}}
]

WOODLAND_TREES = [
    {"id": "elderberry_linden",           "name": "Elderberry",   "type": ["shrub", "woodland", "linden"],         "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_plant",     "action": "draw_when_plant"},
    {"id": "elderberry_sycamore",         "name": "Elderberry",   "type": ["shrub", "woodland", "sycamore"],       "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_plant",     "action": "draw_when_plant"},
    {"id": "elderberry_birch",            "name": "Elderberry",   "type": ["shrub", "woodland", "birch"],          "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_plant",     "action": "draw_when_plant"},
    {"id": "elderberry_oak",              "name": "Elderberry",   "type": ["shrub", "woodland", "oak"],            "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_plant",     "action": "draw_when_plant"},
    {"id": "common_hazel_horse_chestnut", "name": "Common Hazel", "type": ["shrub", "woodland", "horse_chestnut"], "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_bats",       "action": "draw_when_bat"},
    {"id": "common_hazel_oak",            "name": "Common Hazel", "type": ["shrub", "woodland", "oak"],            "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_bats",       "action": "draw_when_bat"},
    {"id": "common_hazel_beech",          "name": "Common Hazel", "type": ["shrub", "woodland", "beech"],          "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_bats",       "action": "draw_when_bat"},
    {"id": "common_hazel_birch",          "name": "Common Hazel", "type": ["shrub", "woodland", "birch"],          "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_bats",       "action": "draw_when_bat"},
    {"id": "blackthorn_douglas_fir",      "name": "Blackthorn",   "type": ["shrub", "woodland", "douglas_fir"],    "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_butterfly", "action": "draw_when_butterfly"},
    {"id": "blackthorn_birch",            "name": "Blackthorn",   "type": ["shrub", "woodland", "birch"],          "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_butterfly", "action": "draw_when_butterfly"},
    {"id": "blackthorn_silver_fir",       "name": "Blackthorn",   "type": ["shrub", "woodland", "silver_fir"],     "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_butterfly", "action": "draw_when_butterfly"},
    {"id": "blackthorn_sycamore",         "name": "Blackthorn",   "type": ["shrub", "woodland", "sycamore"],       "cost": 2, "points": 0, "scoring": None, "has_bonus": True, "bonus": "place_butterfly", "action": "draw_when_butterfly"},
]
WOODLAND_DWELLINGS_REFERENCE = [
    {"id": "map_butterfly",            "name": "Map Butterfly",            "type": ["woodland", "insect", "butterfly"],"cost": 0, "points": 0,  "scoring": "butterfly",                "has_bonus": False, "bonus": None,                 "action": None},
    {"id": "digitalis",                "name": "Digitalis",                "type": ["woodland", "plant"],              "cost": 0, "points": 1,  "scoring": "factorial_plant",          "has_bonus": False, "bonus": None,                 "action": None},
    {"id": "stinging_nettle",          "name": "Stinging Nettle",          "type": ["woodland", "plant"],              "cost": 0, "points": 2,  "scoring": "per_butterfly",            "has_bonus": False, "bonus": None,                 "action": "stack_butterfly"},
    {"id": "great_green_bush_cricket", "name": "Great Green Bush Cricket", "type": ["woodland", "insect"],             "cost": 1, "points": 1,  "scoring": "per_insect",               "has_bonus": False, "bonus": None,                 "action": "place_bird"},
    {"id": "water_vole",               "name": "Water Vole",               "type": ["woodland", "pawed"],              "cost": 2, "points": 0,  "scoring": None,                       "has_bonus": True,  "bonus": "turn",               "action": "cards_as_sapling"},
    {"id": "eurasian_magpie",          "name": "Eurasian Magpie",          "type": ["woodland", "bird"],               "cost": 3, "points": 1,  "scoring": "flat",                     "has_bonus": True,  "bonus": "draw_two_clearing",  "action": "draw"},
    {"id": "nightingale",              "name": "Nightingale",              "type": ["woodland", "bird"],               "cost": 1, "points": 5,  "scoring": "if_on_shrub",              "has_bonus": True,  "bonus": "turn",               "action": None},
    {"id": "barn_owl",                 "name": "Barn Owl",                 "type": ["woodland", "bird"],               "cost": 2, "points": 3,  "scoring": "per_bat",                  "has_bonus": False, "bonus": None,                 "action": "turn_if_bat"},
    {"id": "wild_boar_female",         "name": "Wild Boar Female",         "type": ["woodland", "cloven"],             "cost": 2, "points": 10, "scoring": "per_squeaker",             "has_bonus": True,  "bonus": "place_squeaker",     "action": "empty_clearing"},
    {"id": "bee_swarm",                "name": "Bee Swarm",                "type": ["woodland", "insect"],             "cost": 1, "points": 1,  "scoring": "per_plant",                "has_bonus": False, "bonus": None,                 "action": "plant_shrub_tree_to_cave"},
    {"id": "european_bison",           "name": "European Bison",           "type": ["woodland", "cloven"],             "cost": 3, "points": 2,  "scoring": "per_birch_and_oak",        "has_bonus": False, "bonus": None,                 "action": "turn"},
    {"id": "european_wildcat",         "name": "European Wildcat",         "type": ["woodland", "pawed"],              "cost": 1, "points": 1,  "scoring": "per_woodland",             "has_bonus": False, "bonus": None,                 "action": "draw_clearing"},
    {"id": "common_pipistrelle",       "name": "Common Pipistrelle",       "type": ["woodland", "bat"],                "cost": 1, "points": 5,  "scoring": "three_bat",                "has_bonus": False, "bonus": None,                 "action": None},
    {"id": "crane_fly",                "name": "Crane Fly",                "type": ["woodland", "insect"],             "cost": 1, "points": 1,  "scoring": "per_bat",                  "has_bonus": True,  "bonus": "bats_from_clearing", "action": "place_bats"},
    {"id": "european_polecat",         "name": "European Polecat",         "type": ["woodland", "pawed"],              "cost": 2, "points": 10, "scoring": "alone_on_shrub_or_tree",   "has_bonus": True,  "bonus": "turn",               "action": None},
    {"id": "squeaker",                 "name": "Squeaker",                 "type": ["woodland", "cloven"],             "cost": 0, "points": 1,  "scoring": "flat",                     "has_bonus": False, "bonus": None,                 "action": None}
]
WOODLAND_DWELLINGS = [
    {"id": "map_butterfly-digitalis",                   "type": "lr", "left": {"id": "map_butterfly", "tree": "linden"},       "right": {"id": "digitalis", "tree": "douglas_fir"}},
    {"id": "map_butterfly-stinging_nettle",             "type": "lr", "left": {"id": "map_butterfly", "tree": "sycamore"},     "right": {"id": "stinging_nettle", "tree": "birch"}},
    {"id": "map_butterfly-great_green_bush_cricket",    "type": "lr", "left": {"id": "map_butterfly", "tree": "oak"},          "right": {"id": "great_green_bush_cricket", "tree": "silver_fir"}},
    {"id": "map_butterfly-water_vole",                  "type": "lr", "left": {"id": "map_butterfly", "tree": "silver_fir"},   "right": {"id": "water_vole", "tree": "sycamore"}},
    {"id": "eurasian_magpie-digitalis",                 "type": "lr", "left": {"id": "eurasian_magpie", "tree": "beech"},      "right": {"id": "digitalis", "tree": "birch"}},
    {"id": "eurasian_magpie-stinging_nettle",           "type": "lr", "left": {"id": "eurasian_magpie", "tree": "silver_fir"}, "right": {"id": "stinging_nettle", "tree": "horse_chestnut"}},
    {"id": "eurasian_magpie-great_green_bush_cricket",  "type": "lr", "left": {"id": "eurasian_magpie", "tree": "birch"},      "right": {"id": "great_green_bush_cricket", "tree": "beech"}},
    {"id": "nightingale-digitalis",                     "type": "lr", "left": {"id": "nightingale", "tree": "beech"},          "right": {"id": "digitalis", "tree": "sycamore"}},
    {"id": "nightingale-stinging_nettle",               "type": "lr", "left": {"id": "nightingale", "tree": "oak"},            "right": {"id": "stinging_nettle", "tree": "sycamore"}},
    {"id": "nightingale-water_vole",                    "type": "lr", "left": {"id": "nightingale", "tree": "horse_chestnut"}, "right": {"id": "water_vole", "tree": "beech"}},
    {"id": "barn_owl-digitalis",                        "type": "lr", "left": {"id": "barn_owl", "tree": "birch"},             "right": {"id": "digitalis", "tree": "oak"}},
    {"id": "barn_owl-great_green_bush_cricket",         "type": "lr", "left": {"id": "barn_owl", "tree": "sycamore"},          "right": {"id": "great_green_bush_cricket", "tree": "oak"}},
    {"id": "wild_boar_female-bee_swarm",                "type": "tb", "top": {"id": "wild_boar_female", "tree": "birch"},      "bottom": {"id": "bee_swarm", "tree": "sycamore"}},
    {"id": "european_bison-wild_boar_female",           "type": "tb", "top": {"id": "european_bison", "tree": "oak"},          "bottom": {"id": "wild_boar_female", "tree": "sycamore"}},
    {"id": "wild_boar_female-european_wildcat",         "type": "tb", "top": {"id": "wild_boar_female", "tree": "silver_fir"}, "bottom": {"id": "european_wildcat", "tree": "horse_chestnut"}},
    {"id": "common_pipistrelle-squeaker",               "type": "tb", "top": {"id": "common_pipistrelle", "tree": "linden"},   "bottom": {"id": "squeaker", "tree": "silver_fir"}},
    {"id": "squeaker-crane_fly",                        "type": "tb", "top": {"id": "squeaker", "tree": "horse_chestnut"},     "bottom": {"id": "crane_fly", "tree": "beech"}},
    {"id": "european_polecat-squeaker",                 "type": "tb", "top": {"id": "european_polecat", "tree": "silver_fir"}, "bottom": {"id": "squeaker", "tree": "douglas_fir"}},
    {"id": "bee_swarm-common_pipistrelle",              "type": "tb", "top": {"id": "bee_swarm", "tree": "beech"},             "bottom": {"id": "common_pipistrelle", "tree": "sycamore"}},
    {"id": "european_wildcat-bee_swarm",                "type": "tb", "top": {"id": "european_wildcat", "tree": "oak"},        "bottom": {"id": "bee_swarm", "tree": "birch"}},
    {"id": "common_pipistrelle-european_bison",         "type": "tb", "top": {"id": "common_pipistrelle", "tree": "birch"},    "bottom": {"id": "european_bison", "tree": "beech"}},
    {"id": "european_bison-european_polecat",           "type": "tb", "top": {"id": "european_bison", "tree": "beech"},        "bottom": {"id": "european_polecat", "tree": "sycamore"}},
    {"id": "crane_fly-european_polecat",                "type": "tb", "top": {"id": "crane_fly", "tree": "birch"},             "bottom": {"id": "european_polecat", "tree": "oak"}},
    {"id": "european_wildcat-crane_fly",                "type": "tb", "top": {"id": "european_wildcat", "tree": "sycamore"},   "bottom": {"id": "crane_fly", "tree": "oak"}}
]

PROMOS = []

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ─── DECK BUILDING AND DRAWING ───
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_deck(player_count, expansions=[]):
    """
    Constructs, shuffles, and prepares the main game deck.
    """
    deck = []
    
    # --- Helper to process a set of cards and tag them with their expansion ---
    def process_card_set(expansion_name, tree_list, dwelling_list, ref_list):
        # 1. Build Tree Cards
        for tree_data in tree_list:
            for _ in range(tree_data.get("count", 1)):
                image_id = tree_data["id"]
                card_type = tree_data.get("type", [])

                card = {
                    **tree_data,
                    "type": card_type,
                    "image": f't_{image_id}',
                    "expansion": expansion_name,
                    "attached": {"left": [], "right": [], "top": [], "bottom": []},
                    "stashed": [],
                }
                if "count" in card: del card["count"]
                deck.append(card)

        # 2. Build Dwelling Cards
        ref_map = {ref["id"]: ref for ref in ref_list}
        for dwelling_data in dwelling_list:
            card = {
                **dwelling_data,
                "image": f'{dwelling_data["id"]}',
                "expansion": expansion_name,
            }
            if card["type"] == "lr":
                left_id = card["left"]["id"]
                right_id = card["right"]["id"]
                card["left"] = {**card["left"], **ref_map.get(left_id, {})}
                card["right"] = {**card["right"], **ref_map.get(right_id, {})}
            elif card["type"] == "tb":
                top_id = card["top"]["id"]
                bottom_id = card["bottom"]["id"]
                card["top"] = {**card["top"], **ref_map.get(top_id, {})}
                card["bottom"] = {**card["bottom"], **ref_map.get(bottom_id, {})}
            deck.append(card)

    # --- Process all selected card sets ---
    process_card_set("base", TREES, DWELLINGS, DWELLING_REFERENCE)

    if 'alpine' in expansions:
        process_card_set("alpine", ALPINE_TREES, ALPINE_DWELLINGS, ALPINE_DWELLINGS_REFERENCE)
        print("Including Alpine expansion cards.")

    if 'woodland' in expansions:
        process_card_set("woodland", WOODLAND_TREES, WOODLAND_DWELLINGS, WOODLAND_DWELLINGS_REFERENCE)
        print("Including Woodland expansion cards.")

    # 4. Shuffle and adjust for player count
    random.shuffle(deck)
    if player_count:
        count = (5 - player_count) * 10
        deck = deck[count:]

    # 5. Insert Winter cards
    # The goal is to have one winter card in each third of the deck to ensure
    # a paced game. We split the deck into three parts, add a winter card to
    # each, shuffle the parts, and then recombine them.
    num_cards = len(deck) # This line is now correctly indented
    split2 = math.ceil(num_cards * 2 / 3)

    part1 = deck[:split2]
    part2 = deck[split2:]

    winter_card = {"type": "winter", "image": "winter"}

    # Add a winter card to each part, shuffle, and combine
    part1.append(winter_card)
    part1.append(winter_card)
    random.shuffle(part1)
    part1.append(winter_card)
    random.shuffle(part2)
    deck = part1 + part2
    return deck


def draw_card(deck):
    return deck.pop() if deck else None

def draw_safe(room):
    """
    Draws a card from the deck, correctly handling Winter cards.
    If a Winter card is drawn, it's not given to the player; instead, the winter counter is incremented and another card is drawn.
    """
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
    """
    Strips down a full server-side card object to only the data needed by the client.
    This reduces payload size and hides server-internal data.
    """
    # Dwellings don't have a top-level 'name', so we generate a readable one from the ID
    fallback_name = card["id"].replace("-", " & ").replace("_", " ").title()

    client_card = {
        "id": card["id"],
        "name": card.get("name", fallback_name),
        "image": card.get("image", card["id"]),
        "type": card.get("type", ""),
        "cost": card.get("cost", 0),
        "points": card.get("points", 0),
        "expansion": card.get("expansion", "base"),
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
                "image": card.get("image", card["id"]),
                "expansion": card.get("expansion", "base"),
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