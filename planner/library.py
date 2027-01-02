"""Loads the dish library and removes dishes a person cannot eat.

The library has two versions. The normal one, and a less-oil one for people who want to lose weight.
"""
import re
from functools import lru_cache
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
REGIONS = ["Maharashtra", "Telugu", "North India"]      # the library also has "All regions" and "World" (western and quick dishes)
DIETS = {"Vegetarian": ["Veg"], "Vegetarian + egg": ["Veg", "Egg"], "Vegetarian + non-veg": ["Veg", "Non-veg"], "Vegetarian + egg + non-veg": ["Veg", "Egg", "Non-veg"]}
ALLERGIES = ["Milk", "Gluten", "Peanut", "Tree nuts", "Egg", "Fish", "Shellfish", "Soy", "Chickpea", "Mustard", "Sesame", "Coconut"]
# One choice on screen can cover more than one tag in the library.
TAGS = {"Gluten": {"Gluten", "Hing"}, "Shellfish": {"Crustacean", "Shellfish (mollusc)"}}


SAME_FOOD = {"Tomato": {"Tomato puree", "Tomato sauce, homemade"}, "Egg": {"Egg white"}}      # leaving out tomato also leaves out its puree
FATS = {"Oil": (9.0, 1.0), "Ghee": (9.0, 1.0), "Butter": (7.2, 0.81)}      # kcal and grams of fat in 1 g
ONE_TEASPOON = 4.5                                                       # grams of oil
FRIED = r"fry till golden|hot oil\b"                                     # a deep fried dish cannot be made with one teaspoon
MINOR = set("Onion|Tomato|Salt|Oil|Ghee|Butter|Sugar|Icing sugar|Jaggery|Ginger|Garlic|Green chilli|Red chilli|Red chilli powder|Lemon juice|Tamarind pulp|Coriander leaves|Curry leaves|Mint leaves|Milk|Curd|Cream|Fresh coconut|Dry coconut".split("|"))


def _main_food(g, portion):
    """The one or two foods that make up the dish, with grams, such as '150 g tinda'. Weights are raw weights."""
    if re.search(r"egg", portion):
        return ""
    big = g[~g.ingredient.isin(MINOR)]
    big = big if len(big) and big.grams.max() >= 8 else g[~g.ingredient.isin(["Salt"])]
    big = big.sort_values("grams", ascending=False, kind="stable")
    big = big[big.grams >= 0.4 * big.grams.max()].head(2)
    return " and ".join(f"{round(x.grams):g} g {x.ingredient.split(' (')[0].split(' / ')[0].split(',')[0].lower()}" for x in big.itertuples())


@lru_cache
def _both():
    """The normal library and the less-oil library, each as dishes and ingredients."""
    d = pd.read_csv(DATA / "dishes.csv", keep_default_na=False); g = pd.read_csv(DATA / "ingredients.csv")
    groups = dict(list(g.groupby("dish_id")))
    d["uses"] = [_main_food(groups[r.dish_id], r.portion) for r in d.itertuples()]; d["light"] = False; d["less_oil"] = False
    fat = g[g.ingredient.isin(FATS)].groupby("dish_id").grams.sum()
    can = d[(d.dish_type != "Treat") & ~d.method.str.contains(FRIED, case=False)].dish_id
    part = (ONE_TEASPOON / fat[fat.index.isin(can) & (fat > ONE_TEASPOON)])          # 0.75 means use three quarters of the oil
    lg = g.copy(); hit = lg.ingredient.isin(FATS) & lg.dish_id.isin(part.index)
    less = lg[hit].grams * (1 - lg[hit].dish_id.map(part)); lg.loc[hit, "grams"] = (lg[hit].grams - less).round(1)
    cut = pd.DataFrame({"dish_id": lg[hit].dish_id, "kcal": less * lg[hit].ingredient.map(lambda x: FATS[x][0]), "fat": less * lg[hit].ingredient.map(lambda x: FATS[x][1])}).groupby("dish_id").sum()
    ld = d.copy(); ld["light"] = True; ld["less_oil"] = ld.dish_id.isin(part.index)
    ld["kcal"] = (ld.kcal - ld.dish_id.map(cut.kcal).fillna(0)).round(0); ld["fat_g"] = (ld.fat_g - ld.dish_id.map(cut.fat).fillna(0)).clip(lower=0).round(1)
    for x, y in ((d, g), (ld, lg)):                          # oil and ghee in each dish, used for the daily limit
        x["oil_g"] = x.dish_id.map(y[y.ingredient.isin(FATS)].groupby("dish_id").grams.sum()).fillna(0).round(1)
    return (d, g), (ld, lg)


def load(light=False):
    return _both()[light][0]


def load_ingredients(light=False):
    return _both()[light][1]


@lru_cache
def ingredient_names():
    return sorted(load_ingredients().ingredient.unique())


def _tags(row):
    return set(filter(None, (row.allergens + "|" + row.other_triggers).split("|")))


def safe_dishes(diet, allergies=(), avoid=(), no_onion_garlic=False, region=None, light=False, world=True):
    """Every dish this person may eat. This is the ONLY door to the library for plans, swaps and chat."""
    unknown = set(allergies) - set(ALLERGIES)
    if unknown:  # never ignore an allergy silently
        raise ValueError(f"Unknown allergy: {sorted(unknown)}")
    d = load(light)
    d = d[d.diet.isin(DIETS[diet])]
    if "Egg" not in DIETS[diet]:             # a chicken dish made with egg is not for someone who skips egg
        d = d[~d.allergens.str.split("|").map(lambda a: "Egg" in a)]
    blocked = set().union(*[TAGS.get(a, {a}) for a in allergies]) if allergies else set()
    if blocked:
        d = d[[not (_tags(r) & blocked) for r in d.itertuples()]]
    if avoid:
        ing = load_ingredients()
        bad = set(ing[ing.ingredient.isin(set(avoid).union(*[SAME_FOOD.get(x, set()) for x in avoid]))].dish_id)
        d = d[~d.dish_id.isin(bad)]
    if no_onion_garlic:
        d = d[d.onion_garlic == "No"]
    if not world:                                # western dishes come up in questions, never by themselves in a regional plan
        d = d[d.region != "World"]
    if region:
        d = d[d.region.isin([region, "All regions"])]
    return d.reset_index(drop=True)
