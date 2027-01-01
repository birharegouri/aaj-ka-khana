"""Loads the dish library and removes dishes a person cannot eat."""
from functools import lru_cache
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
REGIONS = ["Maharashtra", "Telugu", "North India"]
DIETS = {"Vegetarian": ["Veg"], "Vegetarian + egg": ["Veg", "Egg"], "Vegetarian + non-veg": ["Veg", "Non-veg"], "Vegetarian + egg + non-veg": ["Veg", "Egg", "Non-veg"]}
ALLERGIES = ["Milk", "Gluten", "Peanut", "Tree nuts", "Egg", "Fish", "Shellfish", "Soy", "Chickpea", "Mustard", "Sesame", "Coconut"]
# One choice on screen can cover more than one tag in the library.
TAGS = {"Gluten": {"Gluten", "Hing"}, "Shellfish": {"Crustacean", "Shellfish (mollusc)"}}


@lru_cache
def load():
    dishes = pd.read_csv(DATA / "dishes.csv", keep_default_na=False)
    return dishes


@lru_cache
def load_ingredients():
    return pd.read_csv(DATA / "ingredients.csv")


@lru_cache
def ingredient_names():
    return sorted(load_ingredients().ingredient.unique())


def _tags(row):
    return set(filter(None, (row.allergens + "|" + row.other_triggers).split("|")))


def safe_dishes(diet, allergies=(), avoid=(), no_onion_garlic=False, region=None):
    """Every dish this person may eat. This is the ONLY door to the library for plans, swaps and chat."""
    unknown = set(allergies) - set(ALLERGIES)
    if unknown:  # never ignore an allergy silently
        raise ValueError(f"Unknown allergy: {sorted(unknown)}")
    d = load()
    d = d[d.diet.isin(DIETS[diet])]
    if "Egg" not in DIETS[diet]:             # a chicken dish made with egg is not for someone who skips egg
        d = d[~d.allergens.str.split("|").map(lambda a: "Egg" in a)]
    blocked = set().union(*[TAGS.get(a, {a}) for a in allergies]) if allergies else set()
    if blocked:
        d = d[[not (_tags(r) & blocked) for r in d.itertuples()]]
    if avoid:
        ing = load_ingredients()
        bad = set(ing[ing.ingredient.isin(list(avoid))].dish_id)
        d = d[~d.dish_id.isin(bad)]
    if no_onion_garlic:
        d = d[d.onion_garlic == "No"]
    if region:
        d = d[d.region.isin([region, "All regions"])]
    return d.reset_index(drop=True)
