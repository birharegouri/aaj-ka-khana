"""Turns library facts into words people use at home: '1 small onion', 'about 20 minutes', 'salt to taste'. No AI here."""
import re
from .library import _tags, load_ingredients

COUNT = {"Onion": [(50, "small onion"), (100, "medium onion")], "Tomato": [(50, "small tomato"), (90, "medium tomato")], "Potato": [(70, "small potato"), (130, "medium potato")],
         "Carrot": [(60, "medium carrot")], "Cucumber": [(150, "medium cucumber")], "Capsicum": [(100, "medium capsicum")], "Egg": [(50, "egg")], "Banana": [(90, "medium banana")], "Apple": [(140, "medium apple")],
         "Green chilli": [(3, "small green chilli")], "Garlic": [(3.5, "garlic clove")], "White bread": [(30, "slice")], "Brown bread": [(30, "slice")], "Ginger": [(8, "")]}
SPOON = {"Oil": 4.5, "Ghee": 4.5, "Butter": 4.7, "Sugar": 4, "Jaggery": 5, "Red chilli powder": 2.5, "Turmeric": 3, "Cumin seeds": 2, "Mustard seeds": 3, "Coriander seeds": 1.8, "Black pepper": 2.3, "Sesame seeds": 3,
         "Peanuts": 3, "Cashew": 3, "Dry coconut": 1.7, "Fresh coconut": 2, "Besan (gram flour)": 2.4, "Wheat flour (atta)": 2.6, "Refined flour (maida)": 2.6, "Jowar flour": 2.5, "Bajra flour": 2.5, "Ragi flour": 2.5, "Rice flour": 2.7, "Maize flour": 2.5,
         "Semolina (rava/suji)": 3.5, "Rice": 4, "Parboiled rice": 4, "Toor dal": 4.2, "Moong dal": 4.2, "Chana dal": 4.2, "Urad dal": 4.2, "Masoor dal": 4.2, "Moong, whole": 4.2, "Rajma": 4, "Curd": 5, "Milk": 5, "Lemon juice": 5, "Tamarind pulp": 5,
         "Coriander leaves": 1, "Mint leaves": 1, "Green peas": 3, "Sabudana (sago)": 3.3, "Tomato ketchup": 5, "Soy sauce": 5, "Peanut butter": 5.3}
CUP = {"Rice": 190, "Parboiled rice": 190, "Toor dal": 200, "Moong dal": 200, "Chana dal": 200, "Urad dal": 200, "Masoor dal": 200, "Moong, whole": 200, "Rajma": 190, "Besan (gram flour)": 95, "Wheat flour (atta)": 120, "Refined flour (maida)": 120,
       "Jowar flour": 120, "Bajra flour": 120, "Ragi flour": 120, "Rice flour": 130, "Semolina (rava/suji)": 165, "Rice flakes (poha)": 70, "Curd": 245, "Milk": 245, "Green peas": 145, "Sabudana (sago)": 155}
STEPS = [(.25, "¼"), (.5, "½"), (.75, "¾"), *[(n / 2, f"{n // 2}{'½' if n % 2 else ''}") for n in range(2, 13)]]
SMALL = {"Red chilli powder": "¼ teaspoon", "Cumin seeds": "¼ teaspoon", "Garam masala": "¼ teaspoon", "Coriander seeds": "¼ teaspoon", "Black pepper": "¼ teaspoon", "Black cardamom": "1", "Cinnamon": "1 small stick", "Bay leaf": "1", "Cloves": "2",
         **{x: "a little" for x in ("Garlic", "Coriander leaves", "Green chilli", "Ginger", "Fenugreek leaves (methi)", "Milk", "Mint leaves", "Ghee", "Tamarind pulp", "Cashew", "Almond", "Pistachio", "Raisins", "Chana dal", "Red chilli")}}
ADDED = {"kokum": ("Kokum", "4 to 5 pieces"), "goda masala": ("Goda masala", "½ teaspoon"), "sambar powder": ("Sambar powder", "1 teaspoon")}       # used in the steps, too light to count
SAVOURY = {"Onion", "Garlic", "Green chilli", "Red chilli", "Red chilli powder", "Cumin seeds", "Mustard seeds", "Turmeric", "Black pepper"}
NUTS = {"Peanut": ["Peanuts"], "Tree nuts": ["Cashew", "Almond", "Pistachio", "Walnut"], "Sesame": ["Sesame seeds"], "Onion and garlic": ["Onion", "Garlic"]}        # foods that only garnish a dish, so the dish can be made without them
# kcal, protein, carbs, fat, fibre, iron, calcium, zinc, magnesium, folate, vitamin C in 100 g (Indian Food Composition Tables 2017)
NUT_FACTS = {"Peanuts": [520.1, 23.65, 17.27, 39.63, 10.38, 3.44, 54, 3.18, 197, 90.9, 0], "Cashew": [582.7, 18.78, 25.46, 45.2, 3.86, 5.95, 34, 5.34, 307, 25.2, 0], "Almond": [609.2, 18.41, 3.04, 58.49, 13.06, 4.59, 228, 3.5, 318, 36.5, .74],
             "Pistachio": [539.4, 23.35, 15.82, 42.49, 10.64, 4.5, 135, 2.42, 149, 64.9, 0], "Walnut": [671.4, 14.92, 10.14, 64.27, 5.39, 3.21, 105, 2.94, 180, 58, .88], "Onion": [48, 1.5, 9.56, .24, 2.45, .43, 21, .35, 18, 28.9, 6.7], "Garlic": [123.8, 6.92, 21.93, .16, 5.22, 1.05, 20, .89, 27, 85.8, 12.6], "Sesame seeds": [519.6, 21.7, 10.83, 43.05, 16.99, 15.04, 1283, 7.77, 372, 131, 0]}
ORDER = ["kcal", "protein_g", "carbs_g", "fat_g", "fibre_g", "iron_mg", "calcium_mg", "zinc_mg", "magnesium_mg", "folate_ug", "vitamin_c_mg"]


THIRDS = [(.333, "⅓"), (.667, "⅔")]          # cups only. A third of an onion means little


def _cups(x):
    return min(STEPS + THIRDS, key=lambda s: abs(s[0] - x))


def _near(x):
    return min(STEPS, key=lambda s: abs(s[0] - x))


def measure(food, grams):
    """'25 g onion' is '½ small onion'. Empty when there is no common home measure. Cup means 240 ml."""
    if food == "Curry leaves":
        return f"about {max(5, round(grams * 5 / 5) * 5)} leaves"
    if food in COUNT:
        size, name = min(COUNT[food], key=lambda c: abs(_near(grams / c[0])[0] * c[0] - grams) + (0 if grams / c[0] >= .5 else 5) + (0 if _near(grams / c[0])[0] % 1 == 0 else 8))
        if grams < size * .18:
            return "a little"
        x, word = _near(grams / size)
        if food in ("Green chilli", "Garlic"):       # nobody uses three quarters of a chilli
            x = max(1, round(grams / size)); word = str(x)
        if food == "Ginger":
            return f"{word}-inch piece"
        return f"{word} {name}{'' if x <= 1 else 'es' if name.endswith('o') else 's'}"
    if food in SPOON:
        tsp = grams / SPOON[food]
        if tsp < .2:
            return "a pinch"
        if food in CUP and grams >= CUP[food] * .22:
            x, word = _cups(grams / CUP[food]); return f"{word} cup{'s' if x > 1 else ''}"
        x, word = _near(tsp / 3) if tsp >= 2.8 else _near(tsp)
        return f"{word} {'tablespoon' if tsp >= 2.8 else 'teaspoon'}{'s' if x > 1 else ''}"
    if food in CUP:
        x, word = _cups(grams / CUP[food]); return f"{word} cup{'s' if x > 1 else ''}"
    return ""


def needs_salt(dish_type, foods):
    foods = set(foods)
    return dish_type not in ("Treat", "Fruit") and "Salt" not in foods and bool(foods & SAVOURY)


def ingredient_rows(r):
    """Each ingredient as [name, grams, home measure]. Foods under 1 g, such as turmeric and hing, are shown as 'a pinch', because the steps use them.
    Salt is always 'to taste'. Kokum has almost no nutrition, so it has no weight in the library, but the cook needs it."""
    g = load_ingredients(bool(r.light)); g = g[g.dish_id == r.dish_id]; names = list(g.ingredient)
    rows = [[x.ingredient, f"{x.grams:g}", measure(x.ingredient, x.grams)] for x in g.itertuples() if x.grams >= 1 and x.ingredient != "Salt"]
    rows += [[x.ingredient, "", SMALL.get(x.ingredient, "a pinch")] for x in g.itertuples() if x.grams < 1 and x.ingredient != "Salt"]
    rows += [[name, "", much] for word, (name, much) in ADDED.items() if re.search(word, r.method.lower()) and not any(re.search(word, n.lower()) for n in names)]
    return rows + ([["Salt", "", "to taste"]] if "Salt" in names or needs_salt(r.dish_type, names) else [])


def ingredient_text(rows):
    return ", ".join(f"{n} {g} g" + (f" ({m})" if m else "") if g else f"{n} {m}" if n == "Salt" else f"{n} ({m})" for n, g, m in rows)


def time_text(r):
    return f"about {int(r.minutes)} minutes" + (f", plus {r.ahead} time before that" if r.ahead else "")


def without_fat(r):
    """Calories if the dish is made with no oil, ghee or butter at all."""
    g = load_ingredients(bool(r.light)); g = g[(g.dish_id == r.dish_id) & g.ingredient.isin(["Oil", "Ghee", "Butter"])]
    cut = sum(x.grams * {"Oil": 9, "Ghee": 9, "Butter": 7.2}[x.ingredient] for x in g.itertuples())
    return round(float(r.kcal) - cut) if cut else None


def fried(r):
    return bool(re.search(r"shallow fr|deep fr|fry till|hot oil\b|, fry\.|batter, fry|fry in", r.method.lower()))


def without_onion_garlic(r):
    """A dal with a little onion and garlic can be made without them. Returns the changed dish, or None when they are a main part of it."""
    rows = ingredient_rows(r); out = {n: float(g or 0) for n, g, _ in rows}; leave = [x for x in NUTS["Onion and garlic"] if x in out]
    other = [n for n in out if n not in leave and re.search(r"onion|garlic|curry spices", n.lower())]
    if not leave or other or out.get("Onion", 0) > 30 or r.dish_type not in ("Protein", "Vegetable") or re.search(r"kanda|onion|ulli|lasun|garlic|vellulli", (r.dish + r.description).lower()) or re.search(r"grind|paste|masala", r.method.lower()):
        return None
    less = {c: sum(out[f] * NUT_FACTS[f][i] / 100 for f in leave) for i, c in enumerate(ORDER)}
    return {"leave_out": leave, "rows": [x for x in rows if x[0] not in leave], **{c: max(0, round(float(getattr(r, c)) - less[c], 1)) for c in ORDER}}


def made_without(r, allergies, blocked):
    """A dish hidden only for a garnish nut can be made without it, such as kanda poha without peanuts.
    Returns the changed dish, or None. 'blocked' is the set of tags this person must avoid."""
    bad = _tags(r) & blocked
    hidden = set(filter(None, r.other_triggers.split("|")))            # a spice mix may contain it, so it cannot be left out by hand
    rows = ingredient_rows(r); out, leave = {n: float(g) for n, g, _ in rows if g}, []
    for tag in bad:
        foods = [n for n in NUTS.get(tag, []) if n in out]
        if not foods or (tag in hidden and tag != "Sesame") or sum(out[f] for f in foods) > 12 or any(f.split()[0].lower().rstrip("s") in r.dish.lower() for f in foods) or re.search(r"goda masala|podi|powder|grind", r.method.lower()):
            return None
        leave += foods
    if not leave:
        return None
    if sum(out[f] * NUT_FACTS[f][0] / 100 for f in leave) > .2 * r.kcal:        # more than a garnish: the dish would not be the same
        return None
    less = {c: sum(out[f] * NUT_FACTS[f][i] / 100 for f in leave) for i, c in enumerate(ORDER)}
    return {"leave_out": leave, "rows": [x for x in rows if x[0] not in leave], **{c: max(0, round(float(getattr(r, c)) - less[c], 1)) for c in ORDER}}
