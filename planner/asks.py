"""Helps the chat give the right facts for a question: other names of dishes, close stand-ins, light meals, totals, water, shopping. No AI here.

Written after 160 answers were reviewed on 2 January 2027. See MISTAKES.md, numbers 21 to 31."""
import re
import pandas as pd
from .home import COUNT, measure
from .library import TAGS, _tags, load, load_ingredients

# Another name for the same dish. A dict inside means it depends on the person's region.
SAME = {"roti": "Phulka / roti", "chapati": "Phulka / roti", "chapathi": "Phulka / roti", "phulka": "Phulka / roti", "palak bhaji": "Palak patal bhaji", "palkachi bhaji": "Palak patal bhaji", "palakachi bhaji": "Palak patal bhaji",
        "kadhi": {"Maharashtra": "Takachi kadhi", "Telugu": "Majjiga pulusu", "North India": "Kadhi (without pakora)"}, "chicken curry": {"Maharashtra": "Kombdi rassa", "Telugu": "Kodi kura", "North India": "Chicken curry (home style)"},
        "bhagar": "Varai bhagar", **{x: "Goda shira" for x in ("sheera", "shira", "sooji halwa", "suji halwa", "suji ka halwa", "sooji ka halwa", "rava sheera", "rava kesari")},  "punjabi saag": "Sarson ka saag", "saag": "Sarson ka saag", "chawal": "Steamed rice", "bhaat": "Steamed rice", "plain rice": "Steamed rice"}
# We do not have it, but this one is really close.
NEAR = {"bagara baingan": ["Gutti vankaya kura"], "tandoori chicken": ["Tawa chicken tikka", "Grilled chicken breast"], "dal fry": ["Dal tadka"], **{x: ["Veg hakka noodles"] for x in ("maggi", "maggie", "ramen", "noodles?", "chow ?mein", "chowmein")}}
# Two dishes that are eaten together and asked for in one name.
PAIRS = {"varan bhaat": ("Varan", "Steamed rice"), "varan bhat": ("Varan", "Steamed rice"), "dal chawal": ("Dal tadka", "Steamed rice"), "dal rice": ("Dal tadka", "Steamed rice"), "dal bhaat": ("Varan", "Steamed rice"), "pithla bhakri": ("Pithla", "Jowar bhakri"), "pitla bhakri": ("Pithla", "Jowar bhakri"),
         "zunka bhakri": ("Zunka", "Jowar bhakri"), "rajma chawal": ("Rajma masala", "Steamed rice"), "rajma rice": ("Rajma masala", "Steamed rice"), "chole chawal": ("Chole", "Steamed rice"), "kadhi chawal": ("Kadhi (without pakora)", "Steamed rice"), "idli sambar": ("Idli", "Sambar"), "sambar idli": ("Idli", "Sambar"),
         "sambar vada": ("Minapa garelu", "Sambar"), "vada sambar": ("Minapa garelu", "Sambar"), "medu vada sambar": ("Minapa garelu", "Sambar"), "pappu annam": ("Mudda pappu", "Steamed rice"), "sambar rice": ("Sambar", "Steamed rice"), "saag with makki roti": ("Sarson ka saag", "Makki ki roti"), "sarson ka saag makki ki roti": ("Sarson ka saag", "Makki ki roti")}
ASKING = r"\b(recipes?|how (to|do i|can i) (make|cook|prepare)|give me|tell me|show me|please|i want|want|the|a|an|my|some|for|at home|make|cook)\b"
# What kind of food it is, so that a sweet is replaced by a sweet. The first match wins.
KIND = {"sweet": r"\b(ladd?oos?|laddus?|katli|barfi|burfi|halwa|payasam|kheer|shrikhand|modak|basundi|shira|jamun|jalebi|rasgulla|puran poli|gul poli|boorelu|bobbatlu|paramannam|sunnundalu|narali bhaat|chakkera pongali|sweets?(?! (corn|potato|lassi|lime))|dessert|mithai)\b",
        "drink": r"\b(milk(?! gravy)|lassi|shake|milkshake|juice|chaas|buttermilk|java|ambil|drink|sharbat|tea)\b", "soup": r"\b(soup|rasam|charu|shorba)\b", "pancake": r"\b(omelette|chillas?|cheelas?|dhirde|dosas?|pesarattu|uttapam|attu|pancake)\b",
        "grill": r"\b(tikka|kebabs?|kababs?|seekh|cutlets?|tikki|grilled|tandoori|pattice)\b", "fried": r"\b(fry|fried|vepudu|vadas?|wada|vadi|pakoras?|bhajiya|garelu|punugulu|samosas?|fritters?)\b(?! rice)", "rice": r"\b(biryani|pulao|pulihora|khichdi|rice|bhaat|annam)\b",
        "bread": r"\b(parathas?|rotis?|bhakri|rotte|puri|naan|thalipeeth|poli)\b", "chutney": r"\b(chutney|pachadi|podi)\b", "scramble": r"\bbhurji\b", "salad": r"\b(salad|koshimbir|raita)\b", "curry": r"\b(curry|rassa|masala|gravy|pulusu|kura|usal|dal|pappu|makhani|korma)\b"}
LIKE = {"grill": ["scramble"], "scramble": ["grill"], "soup": ["drink"]}
LEFT_OUT = {"Tree nuts": r"\bkaju|cashew|\bbadam|almond|\bpista|pistachio|akhrot|walnut", "Milk": r"paneer|cheese|malai|\bkhoa\b|\bdahi\b|\bcurd\b|lassi|kheer|shrikhand", "Peanut": r"peanut|shengdana|palli\b|groundnut|mungfali", "Shellfish": r"prawn|crab|jhinga|kolambi|royyala|khekda", "Fish": r"\bfish\b|machli|surmai|bangda|chepala", "Egg": r"\beggs?\b|\banda\b|guddu|omelette"}
WORDS_FOR = {"Gluten": r"gluten|wheat|maida|\batta\b", "Milk": r"\bmilk\b|dairy|lactose", "Peanut": r"peanut|groundnut|shengdana", "Tree nuts": r"cashew|almond|tree nut|\bkaju|badam|\bnuts\b", "Egg": r"\beggs?\b", "Soy": r"\bsoya?\b", "Mustard": r"mustard", "Sesame": r"sesame|\btil\b", "Coconut": r"coconut", "Chickpea": r"chickpea|besan|chana"}
WATER = [(r"bhagar|varai|little millet|samalu|korralu", "about 2½ cups of hot water for 1 cup of millet"), (r"brown rice", "about 2½ to 3 cups of water for 1 cup of rice, in a pressure cooker"), (r"khichdi", "about 4 cups of water for 1 cup of rice and dal together"), (r"daliya|broken wheat", "about 3 cups of water for 1 cup of daliya"),
         (r"upma|\brava\b|sooji|suji", "about 2½ to 3 cups of hot water for 1 cup of rava"), (r"poha", "no cooking water. Rinse the poha in a strainer, then rest it for 5 minutes"), (r"sabudana|sago", "just enough water to cover it while soaking, and none while cooking"), (r"\bdal\b|varan|pappu|lentil", "about 3 cups of water for 1 cup of dal, in a pressure cooker"),
         (r"\brice\b|chawal|bhaat|annam", "about 2 cups of water for 1 cup of rice")]
MEAT = {"chicken": r"\bchicken|\bmurgh?\b|\bkombdi|\bkodi\b", "mutton": r"\bmutton|\bgosht|\bgoat|\bmamsam|\blamb", "keema": r"\bkh?eema", "fish": r"\bfish|\bmachh?li|\bchepala|\bsurmai|\bbangda|\bpaplet|\bpomfret|\bbombil", "prawns": r"\bprawns?|\bshrimps?|\bkolambi|\bjhinga|\broyyala", "crab": r"\bcrabs?\b|\bkhekda", "non-veg food": r"\bnon.?veg|\bmeat\b"}
WE_HAVE_NONE = r"\b(beef|pork|bacon|ham|sausages?|salami)\b"
EGG = r"\beggs?\b(?!.?plant)|\banda\b|\bomelette?s?\b|\bguddu\b"
EGGLESS = r"egg.?less|without (any )?eggs?|no eggs?\b"
LABEL = {"Vegetarian": "Veg only", "Vegetarian + egg": "Veg + egg", "Vegetarian + non-veg": "Veg + non-veg, no egg", "Vegetarian + egg + non-veg": "Veg + egg + non-veg"}         # the words on the page
VEG_TWIN = {r"butter": ["Paneer makhani", "Shahi paneer"], r"\bkh?eema": ["Soya keema matar", "Tofu bhurji"], r"tikka|tandoori|kebab|kabab|seekh|grill": ["Paneer tikka (tawa)", "Ragda pattice"], r"biryani": ["Hyderabadi vegetable biryani (light)", "Vegetable biryani", "Mushroom pulao"], r"65|lollipop|nugget|fried": ["Bobbarla vada (shallow fried)", "Kothimbir vadi (shallow fried)"]}
INSTEAD = {"tamarind": [("tomato", ""), ("lemon juice added at the end", ""), ("kokum", ""), ("raw mango", "")], "paneer": [("tofu", "Soy"), ("boiled potato", "")], "curd": [("lemon juice, for the sour taste", ""), ("tamarind", "")], "ghee": [("oil", "")], "butter": [("oil", "")], "jaggery": [("sugar, a little less", "")], "sugar": [("jaggery", "")],
           "onion": [("a pinch of hing", "Gluten"), ("more tomato", "")], "garlic": [("a pinch of hing", "Gluten"), ("ginger", "")], "coconut": [("roasted peanut powder", "Peanut"), ("roasted sesame powder", "Sesame"), ("more coriander", "")], "peanuts?": [("roasted chana", "Chickpea"), ("roasted sesame", "Sesame")], "kokum": [("tamarind", ""), ("lemon juice", "")], "lemon": [("tamarind", ""), ("amchur", "")], "besan": [("moong flour", ""), ("rice flour", "")]}          # common kitchen swaps
MAIN = ["Protein", "One-pot", "Vegetable"]
ONE_MEAL = .25          # a light dinner is at most this share of the day's calories


def plain(message):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", re.sub(ASKING, " ", message.lower()))).strip()


def _rows(d, names):
    return pd.concat([d[d.dish == n] for n in names]) if names else d.head(0)


def other_name(message, region):
    """The dish they mean by another name, such as 'palkachi bhaji', if the whole message is that name."""
    m = plain(message); x = SAME.get(m)
    if x is None and len(m) > 4:             # 'sol kadhi' is Solkadhi
        x = next((n for n in load().dish if n.lower().split(" (")[0].replace(" ", "") == m.replace(" ", "")), None)
    return x.get(region) if isinstance(x, dict) else x


def pair(message):
    m = plain(message); return next((v for k, v in sorted(PAIRS.items(), key=lambda x: -len(x[0])) if re.search(rf"\b{k}\b", m)), None)


def near(message):
    m = plain(message); return next((v for k, v in NEAR.items() if re.search(rf"\b{k}\b", m)), [])


def kind_of(text, dish_type=""):
    """A sweet, a drink, a pancake and so on. Empty when the words do not say."""
    found = next((k for k, pat in KIND.items() if re.search(pat, text.lower())), None)
    return {"Chutney": "chutney", "Drink": "drink", "Salad": "salad"}.get(dish_type, found)


def _by_words(r):
    """The kind from the description. 'Milk' or 'sweet' in a description does not make a drink or a sweet."""
    k = kind_of(r.description, r.dish_type); return "" if k == "sweet" and r.dish_type != "Treat" or k == "drink" and r.dish_type != "Drink" else k


def _kinds(d):
    return d.assign(kind=[kind_of(r.dish, r.dish_type) or _by_words(r) for r in d.itertuples()])


def stand_ins(text, allowed, region, n=4, protein=None):
    """Dishes of the same kind: a sweet for a sweet, a pancake for an omelette."""
    k = kind_of(text)
    if not k:
        return allowed.head(0)
    every = _kinds(allowed); d = every[every.kind == k]
    if k in LIKE and len(d) < n:         # few tikkas without milk, so a tofu bhurji or a cutlet comes next
        d = every[every.kind.isin([k, *LIKE[k]])]
    d = d[~d.dish_type.isin(["Fruit"])]
    if k == "rice":
        d = d[d.dish_type == "One-pot"]
    if k == "fried":                     # a fish fry is not replaced by a vada, and a vada is not replaced by a bhindi fry
        snack = bool(re.search(r"vada|wada|vadi|pakora|bhajiy|garelu|samosa", text.lower())); d = d[d.dish_type.isin(["Snack", "Treat"]) if snack else d.dish_type.isin(["Protein", "Vegetable"])]
    rank = (d.kind == k) * 4.0 + (d.region == region) * 2.0 + (d.region == "All regions") * 1.0 - (d.region == "World") * .5
    rank += d.protein_g.rank(pct=True) * (1 if k in ("pancake", "grill", "curry", "scramble", "drink") else 0)
    if k == "fried": rank += d.dish.str.contains(r"\bfry\b|vepudu", case=False) * 2.5          # a real fry, not a soft bhaji
    return d.assign(rank=rank).sort_values("rank", ascending=False, kind="stable").drop(columns=["rank", "kind"]).head(n)


def has_their_allergen(message, allergies):
    """'kaju katli' for someone with a tree nut allergy, even when we do not have that dish."""
    hit = [(a, m[0].strip()) for a in allergies if a in LEFT_OUT and (m := re.search(LEFT_OUT[a] + r"\w*", message.lower()))]
    return [f"{w.capitalize()} is left out for you because of your {a.lower().rstrip('s')} allergy." for a, w in hit]


def outside_diet(message, p):
    """A vegetarian asks for chicken, fish or egg. Food choice is a preference, so the recipe is given with a note. An allergy is about safety, so it is never given. Says what they asked for, what they chose, and which choice on the page would show such dishes.
    It never suggests changing anything when they are allergic to that food."""
    low = re.sub(r"\b(soya|soy|veg|vegetarian|paneer|mock|tofu)\s+(keema|kheema|chicken|meat|omelette)", " ", message.lower()); low = re.sub(EGGLESS, " ", low)
    if m := re.search(WE_HAVE_NONE, low):
        return {"asked_for": m[1], "say": f"We don't have any {m[1]} dishes."}
    diet = p.diet; meat = next((k for k, v in MEAT.items() if re.search(v, low)), None) if "non-veg" not in diet else None; egg = "egg" not in diet and bool(re.search(EGG, low)) and not re.search(EGGLESS, message.lower())
    if not meat and not egg:
        return None
    what = meat or "egg"
    if {"fish": "Fish", "prawns": "Shellfish", "crab": "Shellfish", "egg": "Egg"}.get(what) in p.allergies:
        return None                                # the allergy is the reason, and it is already given
    need = "Vegetarian" + (" + egg" if egg or "egg" in diet else "") + (" + non-veg" if meat or "non-veg" in diet else ""); eat = "eat non-veg" if what == "non-veg food" else f"eat {what}"
    return {"asked_for": what, "diet": need, "note": f"**Please note:** this {'is non-veg' if what == 'non-veg food' else 'has egg' if what == 'egg' else f'is non-veg ({what})'}, and you chose \"{LABEL[diet]}\". It will not come into your plan unless you change \"What do you eat?\" to \"{LABEL[need]}\".",
            "say": f"You chose \"{LABEL[diet]}\", so {'non-veg dishes' if what == 'non-veg food' else what.rstrip('s') + ' dishes'} are left out. If you do {eat}, or are cooking for someone who does, change \"What do you eat?\" to \"{LABEL[need]}\"."}


def without_meat(message):
    """'gongura mutton' becomes 'gongura', so that gongura pappu can be offered."""
    return re.sub("|".join([*(v + r"\w*" for v in MEAT.values()), WE_HAVE_NONE, EGG]), " ", message.lower())


def veg_twins(message, allowed):
    names = next((v for k, v in VEG_TWIN.items() if re.search(k, message.lower())), []); return _rows(allowed, names)


def light_meals(allowed, region, kcal, n=4):
    """Whole light dinners: a dal or main dish with one roti, bhakri or rice, or a rice dish, with the total worked out here."""
    own = allowed[allowed.region.isin([region, "All regions"])]; d = own[own.meals.str.contains("Dinner")]
    bread = d[(d.dish_type == "Staple") & d.dish.str.contains(r"bhakri|rotte|roti|phulka|Steamed rice|sangati", case=False)]
    bread = bread[bread.kcal <= max(200, kcal * .55)].sort_values("kcal").head(4); bowl = d.portion.str.contains("katori|bowl"); out = []
    for r in d[d.dish_type.eq("Protein") & bowl].itertuples():
        for i, b in enumerate(bread.itertuples()):
            if r.kcal + b.kcal <= kcal:
                out.append((r.protein_g + b.protein_g - i * .3, r, b))
    for r in d[d.dish_type.eq("One-pot") & (d.kcal <= kcal)].itertuples():
        out.append((r.protein_g - 1, r, None))
    picked, used, breads = [], set(), {}
    for s, r, b in sorted(out, key=lambda x: -x[0]):
        food = r.uses.split(" g ")[-1]
        if r.dish in used or food in used or (b is not None and breads.get(b.dish, 0) >= 2):
            continue
        used |= {r.dish, food}
        if b is not None: breads[b.dish] = breads.get(b.dish, 0) + 1
        both = [r] + ([b] if b is not None else [])
        picked.append({"name": " with ".join(x.dish for x in both), "serving": " and ".join(f"{x.portion} {x.dish}" for x in both), "kcal": int(round(sum(x.kcal for x in both))), "protein_g": round(sum(x.protein_g for x in both), 1), "minutes": int(max(x.minutes for x in both))})
        if len(picked) == n: break
    return picked


def shopping(plan):
    """Every ingredient in the day's plan, added up."""
    total, small = {}, set()
    for r in plan.itertuples():
        g = load_ingredients(bool(r.light)); g = g[g.dish_id == r.dish_id]
        for x in g.itertuples():
            if x.ingredient in ("Salt",) or x.grams < 1: small.add(x.ingredient)
            else: total[x.ingredient] = total.get(x.ingredient, 0) + x.grams * r.qty
    return {"buy": [f"{k} {round(v):g} g" + (f" ({measure(k, v)})" if k in COUNT and k != "Ginger" and measure(k, v) not in ("", "a little") else "") for k, v in sorted(total.items(), key=lambda x: -x[1])], "a_little_of": sorted(small - set(total))}


def in_plan(message, plan):
    """Which dishes in today's plan have gluten, milk and so on, when they ask about that."""
    out = {}
    for a, pat in WORDS_FOR.items():
        if re.search(pat, message.lower()):
            tags = TAGS.get(a, {a}); real = [r.dish for r in plan.itertuples() if _tags(r) & (tags - {"Hing"})]; hing = [r.dish for r in plan.itertuples() if "Hing" in _tags(r) and a == "Gluten" and r.dish not in real]
            out[a] = {"dishes_with_it": real or "No dish in today's plan has it in its ingredients. Packets should still be checked.", **({"has_hing_which_often_has_wheat_mixed_in": hing} if hing else {})}
    return out


def water(message, dishes):
    if not re.search(r"\bwater\b", message.lower()):
        return None
    text = message.lower() + " " + " ".join(dishes).lower(); return next((v for where in (message.lower(), text) for k, v in WATER if re.search(k, where)), None)


def instead_of(message, allergies):
    """'What can I use in place of tamarind'. Foods they are allergic to are not named."""
    m = re.search(r"(?:in place of|instead of|substitute for|replacement for|don'?t have|no) (?:the |any )?([a-z]+)", message.lower())
    if not m or not re.search(r"\buse\b|substitute|replacement|don'?t have", message.lower()):
        return None
    return next(([x for x, a in v if a not in allergies] for k, v in INSTEAD.items() if re.fullmatch(k, m[1])), None)


def amount_asked(message, allowed):
    """'2 roti' is 160 kcal. Works for things that are counted in pieces."""
    m = re.search(r"\b(\d{1,2}|one|two|three|four|five)\s+(?:small |medium |large )?(roti|rotis|chapati|chapatis|phulka|phulkas|bhakri|bhakris|idli|idlis|dosa|dosas|eggs?|parathas?)\b", message.lower())
    if not m:
        return None
    n = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}.get(m[1]) or int(m[1]); w = m[2].rstrip("s")
    name = {"roti": "Phulka / roti", "chapati": "Phulka / roti", "phulka": "Phulka / roti", "bhakri": "Jowar bhakri", "idli": "Idli", "dosa": "Plain dosa", "egg": "Boiled eggs", "paratha": "Aloo paratha"}[w]; r = allowed[allowed.dish == name]
    if r.empty or not (k := re.match(r"(\d+) ", r.portion.iat[0])) or not 1 <= n <= 10:
        return None
    one = n / int(k[1]); g = load_ingredients(); g = g[(g.dish_id == r.dish_id.iat[0]) & (g.grams >= 5)]
    return {"raw_for_all": {x.ingredient: f"{x.grams * one:g} g" + (f" ({measure(x.ingredient, x.grams * one)})" if measure(x.ingredient, x.grams * one) else "") for x in g.itertuples()}, "name": name, "pieces": n, "kcal": int(round(float(r.kcal.iat[0]) * one)), "protein_g": round(float(r.protein_g.iat[0]) * one, 1)}


# Plain food people name without saying which dish. Each region has its own plain dal.
PLAIN = {r"dal|daal|dhal|varan|pappu": {"Maharashtra": "Varan", "Telugu": "Mudda pappu", "North India": "Dal tadka"}, r"sambar": "Sambar", r"rice|chawal|bhaat|bhat|annam": "Steamed rice", r"curd|dahi|perugu": "Plain curd", r"buttermilk|chaas|taak": "Buttermilk (chaas)", r"salad": "Green salad", r"milk": "Milk (cow)"}
HOW_MANY = {"a": 1, "an": 1, "one": 1, "ek": 1, "two": 2, "do": 2, "don": 2, "three": 3, "teen": 3, "tin": 3, "four": 4, "char": 4, "five": 5, "half": .5, "½": .5}
MANY = r"(\d{1,2}(?:\.5)?|" + "|".join(HOW_MANY) + ")"


def plate_total(message, allowed, region):
    """'2 roti and 1 katori dal is how many calories': every food on the plate, then the sum. None when a food on the plate is not known, so no total is ever short."""
    low = message.lower()
    if not re.search(r"calor|kcal|protein|total|kitn|kiti|how much|how many", low):
        return None
    from .search import english_name, names_food
    if any(" " in e and re.search(rf"\b{re.escape(e)}\b", low) for i in allowed.dish_id if (e := english_name(i))):          # 'curd rice' is one dish, not curd and rice
        return None
    got, rest = [], low
    if m := re.search(rf"\b{MANY}\s+(?:small |medium |large )?(rotis?|chapatis?|phulkas?|bhakris?|idlis?|dosas?|eggs?|parathas?)\b", low):
        n = HOW_MANY.get(m[1]) or float(m[1]); a = amount_asked(f"{int(n)} {m[2]}", allowed) if n == int(n) else None
        if not a:
            return None
        got.append({"food": f"{a['pieces']} {a['name'].split(' / ')[-1].lower()}", "kcal": a["kcal"], "protein_g": a["protein_g"]}); rest = rest.replace(m[0], " ")
    for words, name in PLAIN.items():
        m = re.search(rf"\b(?:{MANY}\s+)?(?:(?:small|medium|large|full)\s+)?(?:(?:katoris?|bowls?|cups?|plates?|glass(?:es)?|servings?)\s+(?:of\s+)?)?(?:plain |steamed |white )?(?:{words})\b", rest)
        if not m:
            continue
        name = name[region] if isinstance(name, dict) else name; r = allowed[allowed.dish == name]; n = (HOW_MANY.get(m[1]) or float(m[1])) if m[1] else 1
        if r.empty or not 0 < n <= 6:
            return None
        r = r.iloc[0]; much = r.portion if n == 1 else f"{n:g} x {r.portion}"; got.append({"food": f"{much} {name.lower()} ({r.uses} in each)" if n != 1 else f"{much} {name.lower()} ({r.uses})", "kcal": int(round(float(r.kcal) * n)), "protein_g": round(float(r.protein_g) * n, 1)}); rest = rest.replace(m[0], " ")
    if len(got) < 2 or names_food(re.sub(r"[^a-z ]|\b(and|with|plus|aur|ani|calories?|kcal|protein|total|how|many|much|is|are|in|of|have|has|had|ate|eat|i|if|the|what|lunch|dinner|breakfast|my|for|katori|plate|bowl|kitni|kitna|kiti|hoti|hai|ahe)\b", " ", rest)):
        return None
    kcal, protein = sum(x["kcal"] for x in got), round(sum(x["protein_g"] for x in got), 1)
    return {"foods": got, "total_kcal": kcal, "total_protein_g": protein,
            "answer": f"About {kcal} kcal and {protein:g} g protein in all. " + "; ".join(f"{x['food']}: {x['kcal']} kcal, {x['protein_g']:g} g protein" for x in got) + ". A bigger serving or more ghee will add to this."}


# Added after 100 fresh questions were marked on 2 January 2027. See MISTAKES.md, number 39.
CRUNCHY = ["Bhajka poha chivda", "Roasted chana", "Makhana, roasted", "Roasted peanuts", "Sukhi bhel", "Kothimbir vadi (shallow fried)", "Alu vadi"]
DRY_SNACK = r"office|work|carry|travel|bag"
COMPARE = r"\b(better|healthier|good|more)\b.*\b(than|or)\b|\bvs\b|\bversus\b|\bcompare|which (has|is|one).*\bor\b"
# protein in 100 g of the raw or dry food, worked out from our own ingredient numbers (Indian Food Composition Tables 2017)
PROTEIN = {"egg": 13.3, "paneer": 18.9, "chicken": 21.8, "soya": 52, "tofu": 8.1, "curd": 3.3, "milk": 3.3, "rajma": 19.9, "peanut": 23.6, "almond": 18.6, "fish": 19.7, "mutton": 20.4, "moong": 23.9, "toor": 21.7}
WEIGHED_DRY = {"soya": "dry soya chunks", "rajma": "dry rajma", "moong": "dry moong dal", "toor": "dry toor dal", "chicken": "raw chicken", "fish": "raw fish", "mutton": "raw mutton"}
THALI = {"Maharashtra": (["Amti", "Varan", "Matki usal"], ["Bharli vangi", "Batata bhaji", "Bhendichi bhaji", "Kobi vatana bhaji"], ["Ghadichi poli", "Jowar bhakri"], ["Gajar koshimbir", "Kakdi koshimbir", "Kobichi pachadi"], ["Shrikhand", "Goda shira", "Tilgul ladoo", "Nachni ladoo"]),
         "Telugu": (["Gongura pappu", "Tomato pappu", "Mudda pappu"], ["Gutti vankaya kura", "Bendakaya vepudu", "Aratikaya vepudu"], ["Jonna rotte", "Sajja rotte"], ["Tomato charu", "Perugu pachadi", "Kosambari"], ["Semiya payasam", "Pesara pappu payasam", "Boorelu"]),
         "North India": (["Dal tadka", "Rajma masala", "Chana dal"], ["Aloo gobi", "Bhindi masala", "Lauki sabzi"], ["Phulka / roti", "Bajra roti"], ["Cucumber raita", "Pudina raita", "Green salad"], ["Gajar halwa", "Rice kheer", "Tilgul ladoo"])}


def thali(message, allowed, region):
    """A full plate for guests: dal, sabzi, roti, rice, a side and a sweet, with the raw amounts for all of them."""
    if not re.search(r"\bthali\b|full (meal|menu)|\bmenu\b", message.lower()):
        return None
    m = re.search(r"\b(\d{1,2})\s*(?:guests?|people|persons?|members?)|for (\d{1,2})\b", message.lower()); n = min(20, int(m[1] or m[2])) if m else 1
    pick = [next((r for name in names for r in allowed[allowed.dish == name].itertuples()), None) for names in THALI[region]]
    near = allowed[allowed.region.isin([region, "All regions"])]; near = near.assign(own=near.region != region).sort_values("own", kind="stable").drop(columns="own"); types = ("Protein", "Vegetable", "Staple", "Salad", "Treat")          # an allergy can leave a gap, so the next dish of that kind is used
    pick = [r if r is not None else next((x for x in near[(near.dish_type == k) & (near.diet == "Veg")].itertuples() if k != "Protein" or re.search("katori|bowl", x.portion)), None) for r, k in zip(pick, types)]; rice = next(allowed[allowed.dish == "Steamed rice"].itertuples(), None)
    got = [r for r in (*pick[:3], rice, *pick[3:]) if r is not None]
    def times(r):                              # everything that has to be bought, not only the main food
        g = load_ingredients(bool(r.light)); g = g[(g.dish_id == r.dish_id) & (g.grams >= 5) & ~g.ingredient.isin(["Oil", "Ghee", "Salt"])]; return ", ".join(f"{round(x.grams * n):g} g {x.ingredient.split(' (')[0].lower()}" for x in g.itertuples())
    return {"people": n, "dishes": [{"name": r.dish, "serving_for_one": r.portion, "raw_amount_for_everyone": times(r), "kcal": int(round(r.kcal)), "protein_g": round(float(r.protein_g), 1)} for r in got],
            "one_plate": {"kcal": int(round(sum(r.kcal for r in got))), "protein_g": round(float(sum(r.protein_g for r in got)), 1)}}


def made_easy(message, allowed, region):
    """Dishes for 'crunchy', 'a 5 minute snack' and 'no oil'. Empty when the message asks for none of them."""
    low = message.lower(); d = allowed
    if re.search(r"crunch|crisp", low):
        return _rows(d, CRUNCHY).head(5)
    m = re.search(r"\b(\d{1,2}) ?(?:-| )?min", low)
    if m and re.search(r"snack", low):
        d = d[(d.minutes <= int(m[1])) & d.dish_type.isin(["Snack", "Fruit"]) & (d.ahead == "")]; d = d[~d.dish.str.contains("curd|drink|java", case=False)] if re.search(DRY_SNACK, low) else d; return d.assign(s=(d.dish_type == "Snack") * 5 + d.protein_g).sort_values("s", ascending=False, kind="stable").drop(columns="s").head(5)
    if re.search(r"\b(zero|no|without|0) (any )?(oil|ghee)\b", low) and not re.search(r"\b(fry|fried|make|bhaji|sabzi|dal|curry|paratha|dosa)\b", low):
        g = load_ingredients(True); fat = set(g[g.ingredient.isin(["Oil", "Ghee", "Butter"])].dish_id); d = d[~d.dish_id.isin(fat) & ~d.dish_type.isin(["Treat", "Fruit", "Drink", "Chutney"]) & (d.kcal >= 60)]
        d = d.assign(s=(d.region == region) * 3 + d.region.isin(["All regions"]) * 1 + d.protein_g / 6).sort_values("s", ascending=False, kind="stable").drop(columns="s"); order = ["One-pot", "Protein", "Snack", "Salad", "Staple"]; d = d[d.dish_type.isin(order)].groupby("dish_type", sort=False).head(2); return d.assign(o=d.dish_type.map(order.index)).sort_values("o", kind="stable").drop(columns="o").head(6)
    return allowed.head(0)


def compared(message):
    return [k for k in PROTEIN if re.search(rf"\b{k}", message.lower())]


def same_weight(message):
    """'Is egg better than paneer for protein': both foods for the same 100 g, so a big plate does not win."""
    low = message.lower()
    both = [(m.start(), k) for k in PROTEIN if (m := re.search(rf"\b{k}", low))]
    if len(both) == 1 and re.search(r"(how much|how many|kitna|kiti)\b.*protein.*\b(in|is)\b|protein (in|of)\b|how much protein", low) and not re.search(r"\b(my|plan|today|lunch|dinner|breakfast|snack|dish|recipe|curry|sabzi|masala|biryani|egg ?plant)\b", low) and len(compared(message)) == 1:
        k = both[0][1]
        left = re.sub(rf"[^a-z ]|\b{k}\w*|\b(how|much|many|kitna|kiti|protein|is|are|there|in|of|the|a|an|does|do|have|has|contain|contains|hai|ahe|hota|aste|mein|me|madhe|gram|grams|gm|per|each|one|dal|daal|chunks?|raw|dry|cooked|boiled|whole|plain|fresh|cow|please|tell|what|about|also|and|i|get|from)\b", " ", low)
        if [w for w in left.split() if len(w) > 1] or re.search(r"\b\d+ eggs?\b", low):          # 'protein in moong chilla' asks about a dish, not about 100 g of moong
            return None
        f = WEIGHED_DRY.get(k, k); return {"protein_g_in_100_g": {"protein_g": PROTEIN[k]}, "answer": f"100 g of {f} has about {PROTEIN[k]:g} g protein."}
    if len(both) < 2 or not re.search(COMPARE, low) or not re.search(r"protein|better|healthier|vs|versus|compare", low):
        return None
    x = {WEIGHED_DRY.get(k, k): PROTEIN[k] for _, k in sorted(both)[:3]}; top = max(x, key=x.get)
    return {"in_100_g": {k: {"protein_g": v} for k, v in x.items()}, "answer": f"For the same weight, {top} has the most protein. In 100 g: " + ", ".join(f"{k} {v:g} g protein" for k, v in x.items()) + "."}


def cup_weight(message):
    """'1 cup rice is how many grams'."""
    from .home import CUP
    low = message.lower(); m = re.search(r"(\d+(?:\.\d+)?|half|one|a|quarter)\s*cups?\s+(?:of\s+)?([a-z]+(?: [a-z]+)?)", low)
    if not m or not re.search(r"gram|\bgms?\b|\bg\b|weigh|how much", low): return None
    n = {"half": .5, "one": 1, "a": 1, "quarter": .25}.get(m[1]) or float(m[1]); word = m[2].split()[0]
    food = next((f for f in CUP if word in f.lower()), None)
    return {"food": food, "cups": n, "grams": int(round(CUP[food] * n)), "note": "A cup here is 240 ml, filled level, and not cooked."} if food else None


def soaking(plan):
    """Which dishes of the plan on the page need work the night before."""
    need = {}
    for r in plan.itertuples():
        if r.ahead:
            g = load_ingredients(); g = g[(g.dish_id == r.dish_id) & g.ingredient.str.contains(r"dal\b|whole|rajma|chana|bean|matki|moong|urad|masoor|rice$|sabudana|horse gram|millet|peas, dry|lobia|chickpea", case=False, regex=True) & ~g.ingredient.str.contains("flour")]
            need[r.dish] = f"{r.ahead}: " + (" and ".join(f"{x.grams * r.qty:g} g {x.ingredient.lower()}" for x in g.itertuples()) or "see the steps")
    return {"note": "Only the plan on the page is known. If they will cook this same plan tomorrow, this is what to do tonight.", "do_tonight": need or "No dish in this plan needs soaking, sprouting or fermenting."}
