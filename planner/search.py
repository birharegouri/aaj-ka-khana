"""The retrieval step of RAG: finds the right dishes in the library for a question.

It mixes two simple methods: word match, and letter match (helps with spellings like
'vangi' and 'vaangi'). It also understands a few filters such as 'breakfast' or 'high protein'.
"""
import re
from difflib import get_close_matches
from functools import lru_cache
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from .library import load, load_ingredients

# Home words mapped to the words used in the library
WORDS = {"dahi": "curd", "flattened": "poha", "turai": "tori ridge", "turia": "tori ridge", "beerakaya": "ridge", "yogurt": "curd", "perugu": "curd", "chawal": "rice", "annam": "rice", "bhaat": "rice", "aloo": "potato", "alu": "potato", "batata": "potato",
         "bangaladumpa": "potato", "baingan": "brinjal", "vangi": "brinjal", "vankaya": "brinjal", "eggplant": "brinjal", "bhindi": "okra", "bhendi": "okra", "bendakaya": "okra", "ladyfinger": "okra",
         "palak": "spinach", "palakura": "spinach", "gobi": "cauliflower", "gobhi": "cauliflower", "lauki": "bottle gourd", "dudhi": "bottle gourd", "sorakaya": "bottle gourd",
         "karela": "bitter gourd", "karle": "bitter gourd", "kakarakaya": "bitter gourd", "matar": "peas", "anda": "egg", "guddu": "egg", "kodi": "chicken", "murgh": "chicken", "kombdi": "chicken",
         "machli": "fish", "chepala": "fish", "masa": "fish", "jhinga": "prawn", "royyala": "prawn", "kolambi": "prawn", "shrimp": "prawn", "mamsam": "goat", "mutton": "goat", "gosht": "goat",
         "ragi": "ragi", "nachni": "ragi", "millet": "ragi jowar bajra millet", "jonna": "jowar", "sorghum": "jowar", "sajja": "bajra", "shengdana": "peanut", "palli": "peanut", "groundnut": "peanut",
         "mungfali": "peanut", "sprouts": "sprouted", "chickpea": "chana", "chickpeas": "chana", "gram flour": "besan", "lentil": "dal", "lentils": "dal", "pappu": "dal", "varan": "dal", "sabji": "sabzi vegetable",
         "sabzi": "vegetable", "bhaji": "vegetable", "kura": "vegetable curry", "koora": "vegetable curry", "sago": "sabudana", "kidney beans": "rajma", "sorrel": "gongura", "roti": "roti flatbread", "chapati": "phulka", "chapathi": "phulka", "nutri": "soya", "nutrela": "soya",
         "buttermilk": "curd chaas majjiga", "fasting": "fasting upvas", "upvas": "fasting", "vrat": "fasting", "sweet": "sweet jaggery sugar", "amti": "curry", "rassa": "curry", "usal": "curry", "jhunka": "zunka", "leafy": "spinach fenugreek amaranth bathua gongura mustard sorrel", "greens": "spinach fenugreek amaranth bathua gongura mustard sorrel", "kaju": "cashew", "badam": "almond", "pista": "pistachio", "akhrot": "walnut", "saag": "spinach mustard bathua", "palkachi": "spinach", "methichi": "fenugreek", "keema": "mince", "kheema": "mince"}
STOP = set("am him her his he she they them eats eating cooking a an the is are i me my can you give tell what which how to of for with in on and or some any something please made make making style cook want need like do does have has dish dishes recipe recipes food eat good best suggest show idea ideas use using there it that from today tonight calorie calories kcal under over below above less more than high low rich gram grams within max min least most protein iron calcium fibre fiber light heavy lighter quick quicker quickly fast first guest guests family friends husband wife kids people yesterday tomorrow time times minute minutes day days take takes put keep much many should could would will when why who where one two three plate katori bowl serving piece pieces another else other same different option options main choice healthy tasty simple easy office party home thing things something without anything everything nothing today now later please thanks okay suggest suggestion options change changed replace swap instead had ate eat eating having non veg nonveg vegetarian sunday saturday weekend special monsoon rainy rain season winter summer grandmother grandma mother mom mummy nani dadi aaji ajji amma home-made homemade traditional style ok okay per person favourite weight gain loss lose maintain list buy shopping grocery groceries boring bored hate hates this these those suit suits left skip remove good bad enough getting total together full whole only used use just too cut ka ki ke da di de wala wali wale vala vali chi cha che".split())
PLAIN = re.compile(r"[a-z]+ [a-z]+( [a-z]+)?")
MEAL = {"Breakfast": r"breakfast|nashta|tiffin|morning", "Lunch": r"\blunch", "Dinner": r"\bdinner|\bnight", "Snack": r"snack|evening|tea time"}
REGION = {"Maharashtra": r"maharashtra|marathi|maharashtrian|kolhapur|malvani|khandesh", "Telugu": r"telugu|andhra|telangana|hyderabadi?", "North India": r"north indian?|punjabi|rajasthani|kashmiri"}
MORE = {"protein_g": r"(high|more|rich|good|extra).{0,12}protein|protein.{0,6}rich", "iron_mg": r"(high|more|rich|good|extra).{0,12}iron|iron.{0,6}rich",
        "calcium_mg": r"(high|more|rich|good|extra).{0,12}calcium|calcium.{0,6}rich", "fibre_g": r"(high|more|rich|good|extra).{0,12}fib(re|er)|fib(re|er).{0,6}rich"}
LESS = {"kcal": r"(low|less|fewer|light).{0,12}(calorie|kcal)|\blight\b", "fat_g": r"(low|less).{0,12}(fat|oil)"}
QUICK = r"\bquick|\bfast\b(?! food)|no time|(don'?t|do not) have (much )?time|hurry|(5|10|15|20) min|easy"
NONVEG = r"\bnon.?veg"
OCCASION = r"sunday|weekend|monsoon|rainy|grand ?(ma|mother)|\bnani\b|\bdadi\b|aaji|ajji|amma\b|traditional"
THAN = r"(?:more|less|higher|lower|better)\s+(?:\w+\s+)?than\s+([a-z]+)"          # 'more protein than paneer' is not a search for paneer
TYPE = {"Chutney": r"chutney|pachadi|\bpodi\b", "Drink": r"\bdrink", "Salad": r"salad|koshimbir", "Treat": r"\bsweets?\b|dessert|\bmithai", "One-pot": r"rice dish|one.?pot"}


GENERAL = {"gourd", "flat", "leave", "bean", "raw"}          # 'lauki' is bottle gourd, and 'gourd' alone would also bring the bitter one


@lru_cache
def _means():
    """Every home word with the library's words for it: the short list above and the names in three languages."""
    from .languages import home_words
    both = {k: f"{v} {WORDS.get(k, '')}".strip() for k, v in home_words().items()}; return {**WORDS, **both}


def _stem(w):
    return w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w


def _words(text):
    return [_stem(w) for w in re.sub(r"[^a-z ]", " ", text.lower()).split()]


@lru_cache
def _index():
    """For each dish: the words in its name and description, its ingredients, and its method."""
    d = load(); ing = load_ingredients().groupby("dish_id").ingredient.apply(" ".join)
    def grow(text):   # add the English word for every home word, so 'vangi' also counts as 'brinjal'
        w = _words(text); return set(w) | {_stem(y) for x in w for y in _means().get(x, "").split()}
    fields = [(grow(r.dish + " " + r.description), grow(ing.get(r.dish_id, "")), grow(r.method)) for r in d.itertuples()]
    df = {}
    for name, ingr, meth in fields:
        for x in name | ingr | meth:
            df[x] = df.get(x, 0) + (1 if x in name else 0)
    idf = {x: np.log(1 + len(d) / max(v, 1)) for x, v in df.items()}   # rare words count more
    c = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
    return d, fields, idf, c, c.fit_transform([r.dish.lower() for r in d.itertuples()])


def _query(text, idf):
    """Each query word becomes a set of acceptable words: itself, its home-word match, or the nearest spelling."""
    out = []
    for w in _words(text):
        if w in STOP or len(w) < 2:
            continue
        alt = {w} | {_stem(x) for x in _means().get(w, "").split()}
        if len(alt) > 1 and w not in GENERAL: alt = alt - GENERAL or alt
        if not alt & idf.keys():
            alt |= set(get_close_matches(w, idf.keys(), n=1, cutoff=0.81))
        out.append(alt)
    return out


def search(question, allowed=None, n=5, light=False, region=None):
    """Top n dishes. 'allowed' is the safe list for this person, so an unsafe dish can never come back."""
    d, fields, idf, c, Cn = _index()
    if light:                                          # same dishes in the same order, with less oil
        d = load(True)
    from .languages import understand
    q = understand(question).lower(); than = {x for x in re.findall(THAN, q)}; q = re.sub(THAN, lambda m: m[0].split(" than")[0], q)
    q = re.sub(r"instead of (the |my )?[a-z]+", " ", q)          # 'instead of fish give chicken' is a search for chicken
    if re.search(r"\bleafy|\bgreens\b", q):
        q = re.sub(r"\bvegetables?\b|\bsabzis?\b", " ", q)          # 'leafy' already says what kind of vegetable
    nonveg = re.search(NONVEG, q); q = re.sub(NONVEG + r"\w*", " ", q)          # before 'non' or 'veg' is read as a food
    without = re.findall(r"(?:without|no|not|avoid|except)\s+([a-z]+)(?:\s+(?:or|and)\s+([a-z]+))?", q)
    banned = {x for pair in without for x in pair if x} - {"more", "than", "too"} | {x for x in than if x in _means() or x in _index()[2]}
    clean = re.sub(r"(?:without|no|not|avoid|except)\s+[a-z]+(?:\s+(?:or|and)\s+[a-z]+)?", " ", q)
    topic = clean
    for pat in [*REGION.values(), *MEAL.values()]:     # these are already used as filters below
        topic = re.sub(rf"(?:{pat})\w*", " ", topic)
    words = _query(topic, idf)
    known = [a for a in words if a & idf.keys()]
    quick = re.search(QUICK, clean)
    filters = [QUICK, *MEAL.values(), *TYPE.values(), *MORE.values(), *LESS.values(), r"\d ?k?cal", OCCASION]
    only_filters = not known and (re.search("|".join(filters), clean) or nonveg)        # such as 'dinner under 200 calories' or 'quick evening snack'
    weight = [max((idf.get(x, 0) for x in alt), default=0) or 6.0 for alt in words]
    score = np.zeros(len(d))
    for i, (name, ingr, meth) in enumerate(fields):
        got = sum(wt * (1.0 if alt & name else 0.4 if alt & ingr else 0.2 if alt & meth else 0) for alt, wt in zip(words, weight))
        used = sum(bool(alt & name) for alt in words)
        score[i] = got / (sum(weight) or 1) + 0.25 * used / (len(name) or 1)
    plain = " ".join(x for x in re.sub(r"[^a-z ]", " ", clean).split() if x not in STOP)
    letters = (Cn @ c.transform([plain or "x"]).T).toarray().ravel()
    score = np.where((score > 0) | (letters > 0.3), score + 0.6 * letters, 0)      # no shared word and no similar spelling: not a match
    if only_filters:
        score = 0.1 + 0.2 * d.protein_g.astype(float).rank(pct=True).values
        if region and not any(re.search(pat, clean) for pat in REGION.values()):      # a general idea: this person's own food first
            score += 0.3 * (d.region == region).values + 0.1 * d.region.isin(["All regions", "World"]).values
    keep = np.ones(len(d), bool)
    if allowed is not None:
        keep &= d.dish_id.isin(set(allowed.dish_id)).values
    for m, pat in MEAL.items():
        if re.search(pat, clean):
            keep &= d.meals.str.contains(m).values
    if re.search(r"monsoon|rainy", clean):                 # something warm, not a sweet or a cold drink
        keep &= d.dish_type.isin(["Snack", "Treat"]).values & ~d.description.str.contains("sweet|jaggery|milk|salad|curd", case=False).values
    if re.search(r"\bdal\b", clean) and re.search(r"\bleafy|\bgreens\b", clean):
        keep &= (d.dish_type == "Protein").values
    if nonveg:
        keep &= (d.diet == "Non-veg").values
        if re.search(OCCASION, clean) and not re.search("|".join(MEAL.values()), clean):       # a Sunday dish may take time
            score += .2 * (d.minutes >= 40).values
    elif only_filters and re.search(OCCASION, clean) and not re.search("|".join(MEAL.values()), clean):       # 'something my grandmother would make'
        keep &= (d.dish_type.isin(["Protein", "Vegetable", "One-pot"]) & (d.region == region if region else True)).values
    if re.search(r"sabzi|sabji|bhaji\b(?! pav)|vegetable", clean) and any(re.search(x, clean) for x in MORE.values()):      # 'iron rich sabzi': the kind is fixed, and the nutrient decides the order
        keep &= (d.dish_type == "Vegetable").values
        if all(alt & {"vegetable", "sabzi", "sabji", "bhaji"} for alt in words):
            score = 0.1 + (0.15 * (d.region == region).values if region else 0)
    for r, pat in REGION.items():
        if re.search(pat, clean):
            keep &= d.region.isin([r]).values
    for t, pat in TYPE.items():
        if re.search(pat, clean):
            score += 0.35 * (d.dish_type == t).values
    if banned:
        ing = load_ingredients()
        stopwords = {w2 for b in banned for w2 in (b, *_means().get(b, "").split())}
        bad = ing[ing.ingredient.str.lower().map(lambda s: any(x in s for x in stopwords))].dish_id
        keep &= ~d.dish_id.isin(bad).values
    for group, sign in ((MORE, 1), (LESS, -1)):
        for col, pat in group.items():
            if re.search(pat, clean):
                rank = d[col].astype(float).rank(pct=True).values
                score += (0.5 if words or not only_filters else 0.9) * (rank if sign > 0 else 1 - rank)
                if sign > 0 and not re.search("|".join([*TYPE.values(), MEAL["Snack"]]), clean):
                    keep &= d.dish_type.isin(["Protein", "Vegetable", "One-pot", "Snack"]).values
                if col == "kcal":
                    keep &= (~d.dish_type.isin(["Chutney", "Drink"])).values
    if re.search(r"\bcurr(y|ies)\b(?! leaves| leaf)", clean):
        keep &= d.dish_type.isin(["Protein", "Vegetable"]).values
    if quick:                                          # ready in 20 minutes, with no soaking or marinating
        keep &= ((d.minutes <= 20) & (d.ahead == "")).values
    if only_filters and re.search("|".join([MEAL["Breakfast"], MEAL["Lunch"], MEAL["Dinner"]]), clean) and not re.search("|".join(TYPE.values()), clean):
        keep &= (d.dish_type.isin(["One-pot", "Protein", "Vegetable"]) | d.dish.str.contains("soup")).values        # a meal idea means a main dish, not a chutney or a raita
        if re.search(MEAL["Breakfast"], clean):          # a sabzi, or a bowl of sambar alone, is not a breakfast
            keep &= (~((d.dish_type == "Vegetable") | (d.dish_type == "Protein") & d.portion.str.contains("katori|bowl") & ~d.dish.str.contains("bhurji", case=False))).values
    if only_filters and re.search(LESS["kcal"], clean):
        keep &= d.kcal.between(90, 280).values & (d.protein_g >= 5).values
    m = re.search(r"(under|below|less than|within|max)\s+(\d{2,4})\s*(k?cal|calories)", clean)
    if m:
        keep &= (d.kcal.astype(float) <= int(m.group(2))).values
    m = re.search(r"(over|above|more than|at least|min)\s+(\d{1,2})\s*(g|grams?)\s*(of )?protein", clean)
    if m:
        keep &= (d.protein_g.astype(float) >= int(m.group(2))).values
    order = np.argsort(-np.where(keep, score, -1), kind="stable")
    if only_filters:                                   # ideas should differ, so at most two of each kind
        seen, mix = {}, []
        for i in order[:80]:
            k = d.dish_type.iat[i]; seen[k] = seen.get(k, 0) + 1
            mix.append((seen[k] > 2, len(mix), i))
        order = [i for _, _, i in sorted(mix)]
    order = order[:n]
    return d.iloc[[i for i in order if keep[i] and score[i] > 0.05]].reset_index(drop=True)


@lru_cache
def _english():
    """The everyday English name of each dish, when its description is one: Daddojanam is 'curd rice'."""
    out = {}
    for r in load().itertuples():
        head = re.sub(r"\(.*?\)", "", r.description.split(",")[0]).strip().lower()
        if PLAIN.fullmatch(head) and head not in ("plain dal", "mixed vegetables") and len(head.split()) <= 3:
            out[r.dish_id] = head
    return out


def english_name(dish_id):
    return _english().get(dish_id, "")


def names_food(question):
    """True if at least one word is a food or dish word we know. 'Something else for snack' has none."""
    idf = _index()[2]; return any(a & idf.keys() for a in _query(re.sub("|".join(MEAL.values()), " ", question.lower()), idf))


def unknown_words(question):
    """Words in the question that match nothing we have, such as 'pizza'."""
    idf = _index()[2]; return [sorted(a)[0] for a in _query(re.sub("|".join(MEAL.values()), " ", question.lower()), idf) if len(a) == 1 and not a & idf.keys()]


def ingredients_of(dish_id, light=False):
    g = load_ingredients(light); g = g[g.dish_id == dish_id]
    return ", ".join(f"{r.ingredient} {r.grams:g} g" for r in g.itertuples() if r.grams >= 1)
