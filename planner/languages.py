"""Understands a message before search and the safety rules see it. No AI here.

1. Hindi, Marathi and Telugu letters become English letters: 'पोहे' becomes 'pohe'.
2. Spellings are matched by sound: 'saabudana khichadi' becomes 'sabudana khichdi'.
3. Every ingredient is known by its Hindi, Marathi and Telugu names: 'kathal' is jackfruit."""
import re
from functools import lru_cache

# ---- letters -------------------------------------------------------------------------------------------------
_C = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह", "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l l v sh sh s h".split()))
_V = {"अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ru", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "a", "ॲ": "a"}
_M = {"ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ru", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "a"}
_TC = dict(zip("కఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరఱలళవశషసహ", "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r r l l v sh sh s h".split()))
_TV = {"అ": "a", "ఆ": "a", "ఇ": "i", "ఈ": "i", "ఉ": "u", "ఊ": "u", "ఋ": "ru", "ఎ": "e", "ఏ": "e", "ఐ": "ai", "ఒ": "o", "ఓ": "o", "ఔ": "au"}
_TM = {"ా": "a", "ి": "i", "ీ": "i", "ు": "u", "ూ": "u", "ృ": "ru", "ె": "e", "ే": "e", "ై": "ai", "ొ": "o", "ో": "o", "ౌ": "au"}
INDIC = re.compile(r"[\u0900-\u097F]+|[\u0C00-\u0C7F]+")


def _letters(word, other=False):
    """One word in Devanagari or Telugu, written in English letters. 'other' drops the silent 'a' from the left: solkadhi, not solakdhi."""
    telugu = "\u0C00" <= word[0] <= "\u0C7F"; C, V, M = (_TC, _TV, _TM) if telugu else (_C, _V, _M); out = []          # [consonants, vowel, was the vowel only implied]
    for ch in word.replace("\u093C", "").replace("\u095C", "ड").replace("\u095D", "ढ").replace("\u095B", "ज").replace("\u095E", "फ"):
        if ch in C:
            if out and out[-1][1] == "+": out[-1] = [out[-1][0] + [C[ch]], "a", True]
            else: out.append([[C[ch]], "a", True])
        elif ch in V: out.append([[], V[ch], False])
        elif ch in M and out: out[-1][1:] = [M[ch], False]
        elif ch in "\u094D\u0C4D" and out: out[-1][1:] = ["+", False]
        elif ch in "\u0902\u0901\u0C02" and out: out.append([["N"], "", False])
        elif ch.isdigit(): out.append([[str(int(ch))], "", False])
    if not telugu:                                      # Hindi and Marathi do not say every 'a': 'khichadi' is khichdi
        if out and out[-1][0] == ["N"] and len(out) > 1:          # 'pithlam' is said 'pithla'
            out.pop(); out[-1][2] = False
        said = [bool(x[1]) for x in out]
        for i in (range(len(out) - 1, 0, -1) if not other else [len(out) - 1, *range(1, len(out) - 1)]):
            if i and out[i][2] and (i == len(out) - 1 or (said[i + 1] and len(out[i + 1][0]) == 1 and len(out[i][0]) == 1)) and any(said[:i]) and (i == len(out) - 1 or said[i - 1] or not out[i - 1][1] and out[i - 1][0] == ["N"]):
                out[i][1] = ""; said[i] = False
    text = ""
    for i, (cons, v, _) in enumerate(out):
        if cons == ["N"]:
            nxt = out[i + 1][0][0] if i + 1 < len(out) and out[i + 1][0] else ""; text += "m" if nxt[:1] in ("p", "b", "m") or (telugu and not nxt) else "n"
        else: text += "".join(cons) + ("" if v == "+" else v)
    return text


# ---- sound ---------------------------------------------------------------------------------------------------
_SAME = [("iy", "y"), ("ck", "k"), ("chh", "c"), ("ch", "c"), ("sh", "s"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("kh", "k"), ("gh", "g"), ("ph", "p"), ("jh", "j"), ("f", "p"), ("w", "v"), ("z", "j"), ("q", "k"),
         ("aya", "e"), ("aa", "a"), ("ee", "i"), ("oo", "u"), ("ou", "u"), ("ai", "e"), ("ei", "e"), ("au", "o")]


@lru_cache(maxsize=20000)
def sound(word):
    """Two spellings of one word get the same key: 'vangi' and 'wangi', 'chole' and 'choley'."""
    w = word.lower()
    for a, b in _SAME: w = w.replace(a, b)
    w = re.sub(r"(.)\1+", r"\1", w); w = re.sub(r"[ea]y$", "e", w); w = re.sub(r"y$", "i", w); return re.sub(r"(?<=.)h$", "", w)


# ---- names of every ingredient in Hindi, Marathi and Telugu, as the words used in the library -------------------
NAMES = {
    "spinach": "palak palakura palkachi", "amaranth": "chaulai chavlai thotakura math lalmath rajgiraleaves", "bathua": "chakvat bathuva", "fenugreek": "methi menthi menthikura methichi", "sorrel": "gongura ambadi ambada pitwa", "mustard": "sarson sarso mohri rai avalu aava", "colocasia": "arbi arvi chamadumpa chamadumpala arum taro",
    "drumstick": "shevga shevgyachi sahjan saijan moringa mulakkada munagaku munaga saragva", "potato": "aloo batata bangaladumpa urlagadda alugadda", "sweet potato": "ratale ratalu shakarkandi shakarkand chilagadadumpa", "brinjal": "baingan vangi vankaya eggplant aubergine vangyache", "okra": "bhindi bhendi bendakaya ladyfinger bhendichi",
    "cauliflower": "gobi gobhi phulkobi phoolgobi fulkobi flower", "cabbage": "pattagobhi pattagobi bandgobhi kobi kobichi gobikura", "capsicum": "shimla simla bell dhobli bhopli", "carrot": "gajar gajjara", "beetroot": "beet chukandar", "radish": "mooli mula mulyachi mullangi", "cucumber": "kakdi kheera khira dosakaya keera", "bottle": "lauki dudhi sorakaya anapakaya ghiya doodhi lauka",
    "bitter": "karela karle karlyachi kakarakaya karli", "ridge": "tori turai dodka dodkyachi beerakaya turiya", "snake": "padwal padval potlakaya chichinda", "ivy": "tendli tondli tindora kundru dondakaya kunduru", "pointed": "parwal parval", "round": "tinda dhemase", "pumpkin": "kaddu bhopla bhoplyachi gummadikaya sitaphalsabzi kashiphal lalbhopla",
    "cluster": "gavar gavarichi gvar guar goruchikkudu", "field": "vaal dalimbi ghevda sem chikkudukaya", "french": "farasbi fansi", "elephant": "suran jimikand yam", "lotus": "kamal nadru bhee", "jackfruit": "phanas phanasachi kathal panasa fanas", "raw banana": "aratikaya kachyakeli", "corn": "makai bhutta makka corn mokkajonna", "mushroom": "khumbi alambi puttagodugulu",
    "onion": "kanda pyaaz pyaz ulli ullipaya ulligadda", "tomato": "tamatar tamata tamaatar", "garlic": "lasun lahsun lehsun vellulli", "ginger": "adrak ale allam", "coriander": "kothimbir dhaniya kothimeera kothmir kothambari cilantro", "mint": "pudina", "curry leaf": "karivepaku kadipatta kadhipatta", "coconut": "naral nariyal khobra kobbari", "peanut": "shengdana shengdane mungfali moongfali palli pallilu groundnut verusenaga", "sesame": "til teel tilachi nuvvula nuvvulu", "flaxseed": "javas alsi avisa flax", "niger": "karale", "tamarind": "chinch imli chintapandu", "raw mango": "kairi mamidikaya",
    "jaggery": "gul gud gur bellam", "curd": "dahi perugu yogurt yoghurt", "buttermilk": "chaas chaach chhach tak taak majjiga mattha", "milk": "doodh dudh palu", "paneer": "panneer chenna", "ghee": "toop tup neyyi",
    "toor": "tur tuvar arhar kandi kandipappu", "moong": "mung mug mugachi pesara pesala greengram", "chana": "harbhara harbharyachi senaga gram chickpea", "chickpea": "chole chhole chola kabuli", "urad": "udid minapa minapappu", "masoor": "masur", "kidney": "rajma", "eyed": "chavli chawli lobia lobhia alasandala alasandalu bobbarla chawla rongi", "moth": "matki moth", "horse": "kulith hulga kulthi ulava ulavala ulavalu", "pea": "matar vatana vatanyachi batani peas", "soya": "nutri nutrela soyabean soybean", "besan": "pith senagapindi",
    "rice": "chawal tandul bhaat biyyam annam tandalachi", "poha": "pohe chivda atukulu atukula aval", "sabudana": "sago saggubiyyam", "semolina": "rava sooji suji bombairava", "vermicelli": "semiya sevai shevaya seviyan semya", "wheat": "gehu gahu godhuma atta poli", "jowar": "jwari jvari jonna jonnalu sorghum", "bajra": "bajri sajja sajjalu", "ragi": "nachni nagli mandua ragulu", "maize": "makki makka", "broken": "daliya dalia lapsi", "little": "varai bhagar vari samalu sama samo", "puffed": "murmura kurmura churmure murmure maramaralu borugulu", "makhana": "makhana makhane phoolmakhana",
    "chicken": "murgh murg kodi kombdi kombadi kukkad", "goat": "mutton gosht mamsam bakra matan", "liver": "kaleji kaleja liver", "mince": "keema kheema kima qeema", "fish": "machli machhli machhi machi masa mase chepala chepalu chepa maas", "prawn": "jhinga kolambi royyala royyalu shrimp zinga", "crab": "khekda kekda peethala peetala kurlya", "mackerel": "bangda bangdyache ayala", "pomfret": "paplet pamphlet chanduva", "sardine": "tarli mathi", "clams": "tisrya shimplya", "surmai seer": "surmai vanjaram", "bombay": "bombil", "egg": "anda ande andi guddu guddlu kodiguddu",
    "guava": "peru amrud jama jamapandu", "custard": "sitaphal sharifa seetaphalam", "papaya": "papita papai boppayi", "pomegranate": "anar dalimb danimma", "watermelon": "tarbuj kalingad tarbooj puchakaya", "pineapple": "ananas", "orange": "santra santre narangi kamala", "apple": "seb safarchand", "banana": "kela keli aratipandu", "pear": "nashpati", "dates": "khajur kharjuram", "amla": "avla usirikaya gooseberry", "chikoo": "sapota chiku", "mosambi": "mausambi sweetlime", "mango": "aam amba mamidi", "walnut": "akhrot", "almond": "badam", "cashew": "kaju jeedipappu",
    "stuffed": "bharli bharleli bharwa bharva gutti filled filling", "curry": "rassa usal kura koora kari sabji salan gravy tarkari", "chutney": "pachadi", "fasting": "upvas upvasache vrat ekadashi navratri vratam", "lemon": "nimbu limbu nimmakaya", "pancake": "dhirde cheela", "sprouted": "sprouts ankurit molakalu"}
# dishes people call by another name
DISHES = {"vadapav": "vada pav", "panha": "panna", "panhe": "panna", "murabba": "murabba", "kurma": "korma", "fulka": "phulka", "chapathi": "chapati", "pongal": "pongali", "sambhar": "sambar", "rotla": "bhakri", "halva": "halwa", "laddu": "ladoo", "ladu": "ladoo", "lassi": "lassi", "rasam": "charu rasam", "kaali": "black", "kali": "black", "hara": "green", "hari": "green", "malt": "java ambil malt", "creamy": "cream creamy", "flour": "flour", "butter": "makhani butter"}
# everyday words in the three languages, in English letters. Only what the rules and filters need.
COMMON = {**dict.fromkeys("chikan chikken chikn".split(), "chicken"), **dict.fromkeys("batar makkhan loni".split(), "butter"), "resipi": "recipe", "reshipi": "recipe", "resipee": "recipe", "kari": "curry", "sup": "soup", "sadi": "plain", "protin": "protein", "kalori": "calorie", "kelori": "calorie", "kailori": "calorie", "omlet": "omelette", "amlet": "omelette", "noodals": "noodles", "pijja": "pizza", "pasta": "pasta",
          **dict.fromkeys("nashta nasta nashtyala nashtya alpaharam breakfast".split(), "breakfast"), **dict.fromkeys("lanch dopahar dupari duparche madhyahnam lunch".split(), "lunch"), **dict.fromkeys("dinar raat ratri ratriche dinner".split(), "dinner"), **dict.fromkeys("snaks sandhyakal sayantram shaam".split(), "snack"),
          **dict.fromkeys("kaise kase kashi kasa kashe ela kaisa kaisi".split(), "how"), **dict.fromkeys("banaye banaen banau banavu banate banana banaya banvaycha karaycha karaychi karayche cheyali cheyyali cheyadam banao".split(), "make"), **dict.fromkeys("kitna kitni kitne kiti enta entha".split(), "how much"), **dict.fromkeys("badal badla badlo badala marchandi marchu".split(), "change"), **dict.fromkeys("banae banau banaun banayen kartat karu karne banta bante vandali".split(), "make"), **dict.fromkeys("rat ratrisathi dinnar".split(), "dinner"), **dict.fromkeys("nashte nashtyasathi tiphin tifin".split(), "breakfast"), **dict.fromkeys("dupar duparcha".split(), "lunch"), **dict.fromkeys("aj ivala".split(), "today"),
          **dict.fromkeys("bina shivay".split(), "without"), **dict.fromkeys("god goad mitha tiyya tiyyani".split(), "sweet"), **dict.fromkeys("halka halke halki telikaina".split(), "light"), **dict.fromkeys("padarth vantalu vantakalu pakvan vyanjan".split(), "dishes"), **dict.fromkeys("patkan jhatpat jaldi tvaraga lavkar".split(), "quick"), **dict.fromkeys("ekkuva jyada jast adhik".split(), "high"), **dict.fromkeys("kam kami takkuva".split(), "low"), **dict.fromkeys("tel nune nuna".split(), "oil"), **dict.fromkeys("vej shakahari".split(), "veg"), **dict.fromkeys("bhuk bhukh akali lagli lagi mehmano pahunyansathi lie chahie emiti unna ja jaun rahna yah gai ghol hava havi me".split(), ""),
          **dict.fromkeys("aaj aajcha aajche eeroju iroju".split(), "today"),
          **dict.fromkeys("mujhe mala naaku naku main mai mi nenu hai hain aahe ahe undi unnadi chahiye pahije kavali kya kay kaay emi em ka ki ke ko ko cha chi che chya la ne se mein madhe lo sathi kosam aur ani mariyu batao batayein sanga sangaa cheppandi cheppu hoon hun ho hoti tha thi the wala wali vala vali raha rahi kar karo kara khana khane khanyat khau khaun khao khayche kuch kuchh kahi kahitari edaina konchem dya ivvandi aivaj tinali tinalani jevan bhojanam swayampak".split(), "")}


# English words that sound like a food, such as free and fry
ENGLISH = set("free feel feeling puri path chat seek floor poly vary fees leap filed bail fatal pres sake coord fear suff andy wall varray handy mass pasting bell shar shalt tour ghost aalam plen bombe pitt bale ball fare fair pale pair dale backing sick tack".split())


@lru_cache
def _vocab():
    """Sound of a word -> the word the library uses. Names of dishes win over other words."""
    from .library import load, load_ingredients
    from .search import WORDS
    out = {}
    def add(words):
        for w in words:
            if len(w) >= 3: out.setdefault(sound(w), w)
    add(x for n in load().dish for x in re.findall(r"[a-z]+", n.split(" (")[0].lower()))
    add(w for v in NAMES.values() for w in v.split()); add(WORDS); add(x for n in load_ingredients().ingredient.unique() for x in re.findall(r"[a-z]+", n.lower())); add(DISHES)
    return out


@lru_cache
def _known():
    from .library import load, load_ingredients
    from .search import STOP, WORDS
    text = " ".join([*load().dish, *load().description, *load().method, *load_ingredients().ingredient.unique(), *NAMES, *NAMES.values(), *DISHES]).lower(); return set(re.findall(r"[a-z]+", text)) | STOP | set(WORDS)


@lru_cache
def _dish_words():
    from .library import load
    from .search import STOP
    return {x for n in load().dish for x in re.findall(r"[a-z]+", n.lower())} | STOP


@lru_cache
def _dish_sounds():
    from .library import load
    out = {}
    for n in load().dish:
        for x in re.findall(r"[a-z]+", n.split(" (")[0].lower()):
            if len(x) > 3: out.setdefault(sound(x), x)
    return out


@lru_cache
def _joined():
    """'puranpoli' and 'pesara attu': the same dish with the space in another place."""
    from .library import load
    out = {}
    for n in load().dish:
        w = re.findall(r"[a-z]+", n.split(" (")[0].lower())
        for i in range(len(w) - 1): out.setdefault(sound("".join(w[i:i + 2])), " ".join(w[i:i + 2]))
    return out


def _fix(word, script=False):
    """One word in the library's spelling. A word we do not know stays as it is."""
    if script and word in COMMON: return COMMON[word]
    if len(word) < 4 or word in _dish_words() or word in ENGLISH: return word
    k = sound(word)
    if k in _dish_sounds(): return _dish_sounds()[k]          # 'chhole' is how some people write Chole
    if word in _known(): return word
    if k in _vocab(): return _vocab()[k]
    if k in _joined(): return _joined()[k]
    for end in ("chya", "chi", "cha", "che"):           # Marathi: 'jwarichi' is 'of jowar'
        if word.endswith(end) and len(word) > len(end) + 3 and (y := _vocab().get(sound(word[:-len(end)]))): return y
    return word


def _script_word(word):
    a, b = _letters(word), _letters(word, True); x = _fix(a, True)
    return x if x != a or a in _known() or b == a else _fix(b, True)


# When someone types Hindi, Marathi or Telugu in English letters, one of these words is nearly always there
MARKERS = re.compile(r"\b(hai|hain|kya|kaise|kaisa|kitna|kitni|kitne|mujhe|banaye|banau|banao|chahiye|khau|khaun|aahe|ahe|kashi|kasa|kase|kay|kaay|mala|sanga|aivaji|aivji|karaychi|karaycha|karu|nako|pahije|ela|cheyali|cheyyali|naaku|naku|tinali|cheppandi|kavali|ledu|batao|mein|ke liye|badulu|raat|dopahar|kuch|kuchh)\b")
NUMBERS = {"ek": "one", "don": "two", "do": "two", "dona": "two", "tin": "three", "teen": "three", "char": "four", "chaar": "four", "pach": "five", "paanch": "five", "panch": "five", "oka": "one", "okati": "one", "rendu": "two", "mudu": "three", "moodu": "three", "nalugu": "four", "aidu": "five"}
PHRASES = [(r"\b(ek|don|do|dona|tin|teen|char|chaar|pach|paanch|panch|oka|okati|rendu|mudu|moodu|nalugu|aidu) (?=(roti|chapati|phulka|bhakri|idli|dosa|dose|paratha|parathe|ande|anda|poli|rotte)\w*)", lambda m: NUMBERS[m[1]] + " "), (r"\b(rotiyan|rotiya|rotya|roteela|roteelu)\b", "roti"), (r"(\w+) (?:avdat nahi\w*|pasand nahi\w*|ishtam ledu)", r"don't like \1"), (r"(\w+) (?:badulu|badle|aivaji|aivji|ki jagah|ke badle|jagah)\b", r"instead of \1"), (r"(\w+)aivji\b", r"instead of \1")]


@lru_cache(maxsize=5000)
def understand(message):
    """The message in English letters, with food words in the library's spelling. An English message with known words comes back unchanged."""
    had = bool(INDIC.search(message)); mixed = not had and bool(MARKERS.search(message.lower()))
    if mixed:                                           # the same everyday words, typed in English letters
        message = re.sub(r"[A-Za-z]+", lambda m: COMMON.get(m[0].lower(), m[0]) if m[0].lower() not in ("do", "me", "the", "he", "on", "to", "hot", "low", "high", "pasta") else m[0], message)
    text = INDIC.sub(lambda m: " " + " ".join(x for x in [_script_word(m[0])]) + " ", message)
    if had or mixed:
        text = re.sub(r"[।॥]", ". ", re.sub(r" +", " ", text)).strip()
        for pat, new in PHRASES: text = re.sub(pat, new, text)
    parts = re.split(r"([A-Za-z]+)", text); words = [i for i, x in enumerate(parts) if i % 2]
    for a, b in zip(words, words[1:]):                  # two words that are one: 'sunni undalu'
        w, v = parts[a].lower(), parts[b].lower()
        if parts[a + 1] == " " and not (w in _known() and v in _known()) and len(w + v) >= 6 and (y := _vocab().get(sound(w + v))) and len(y) >= 6: parts[a], parts[a + 1], parts[b] = y, "", ""
    for i in words:
        if parts[i] and (new := _fix(parts[i].lower())) != parts[i].lower(): parts[i] = new
    return re.sub(r"  +", " ", "".join(parts)).strip() or message


def raw(message):
    """Only the letters changed, every word kept. The safety rules read this."""
    return re.sub(r" +", " ", INDIC.sub(lambda m: f" {_letters(m[0])} ", message)).strip()


@lru_cache
def home_words():
    """Local name -> words in the library, for the search."""
    out = {}
    for lib, names in NAMES.items():
        for n in names.split(): out.setdefault(n, "");  out[n] = f"{out[n]} {lib}".strip()
    return {**out, **DISHES}
