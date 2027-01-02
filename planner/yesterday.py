"""When someone says they ate something yesterday, the app asks what it was, then avoids repeating it. No AI here.

Nothing is saved. The answer travels with the chat in the browser and is forgotten when the page is closed."""
import re
from .library import load
from .search import _index, _query, english_name, names_food, search

WHEN = r"\b(yesterday|last night|day before)\b"
GENERIC = r"\b(sabzi|sabji|bhaji|vegetables?|dal|daal|curry|rassa|dish|dishes|meal|food|thing|same|breakfast|lunch|dinner|snack|rice|roti|bhakri|chapati|non.?veg|veg)\b"
ASK = "I don't save what you eat, so I can't see it."
SKIP = r"^\W*(no|nothing|skip|(i )?(don'?t|do not|can'?t) (remember|know|recall)|not sure|forgot|never ?mind)\b"
NEW = r"^(?!.*\b(had|ate)\b).*\?|^\W*(how|what|which|why|who|can|could|is|are|do|does|give|show|suggest|tell|change|replace|swap)\b"
COMMON = set("leaves leaf flour whole skinless flakes fresh sprouted root green white brown dry dried small large raw beans sweet black".split()) | {"dal", "rice", "curd", "milk", "onion", "tomato"}


NOT_EATEN = r"^\W*(who|where|when)\b|\b(match|won|score|news|weather|rain(ed)?|movie|film)\b"          # 'who won the match yesterday' is not about a meal


def clause(message):
    """The part of the message that is about yesterday: 'I had the same sabzi yesterday'."""
    return next((x for x in re.split(r"[,.;!?\n]|\bso\b|\bbut\b", message.lower()) if re.search(WHEN, x) and not re.search(NOT_EATEN, x)), "")


def rest(message):
    """The message without the part about yesterday."""
    return message.lower().replace(clause(message), " ").strip(" ,.;")


def eaten(text):
    """What they ate, as dish ids, names and main foods. Empty when no food is named."""
    ids, names, foods = set(), [], set()
    d = load().set_index("dish_id", drop=False)
    for part in re.split(r",|\band\b|&|\bwith\b|\+|\n|\balso\b", text.lower()):
        part = re.sub(WHEN, " ", part)
        whole = [r.dish_id for r in d.itertuples() if re.search(rf"\b{re.escape(r.dish.lower().split(' (')[0])}\b", part) or ((e := english_name(r.dish_id)) and re.search(rf"\b{re.escape(e)}\b", part))]
        plain = re.sub(GENERIC + r"|\b(had|ate|eaten|eat|have|was|were|it|for|in|at|my|some)\b", " ", part)
        if not whole and not names_food(plain):
            continue
        hit = whole or search(part, None, 1).dish_id.tolist()
        foods |= {w for alt in _query(plain, _index()[2]) for w in alt if len(w) > 3 and w not in COMMON}
        if whole or len(plain.split()) > 1:
            ids |= set(hit); foods |= {w for i in hit for w in _food(d.loc[i]) & set(re.findall(r"[a-z]{4,}", (d.loc[i].dish + " " + d.loc[i].description).lower()))}        # the food the dish is known for, not each thing in it
        names.append(re.sub(r"\s+", " ", re.sub(r"\b(i|had|ate|have|the|a|some|was|it|same)\b", " ", part)).strip(" .!"))
    return {"ids": ids, "names": list(dict.fromkeys(n for n in names if n)), "foods": foods}


def _food(r):
    return {w for w in re.findall(r"[a-z]{4,}", re.sub(r"\d+ g ", "", r.uses.lower()))} - COMMON


def repeats(r, ate):
    """True if this dish is what they ate, or is made from the same main food. Roti and rice may repeat."""
    return r.dish_id in ate["ids"] or (r.dish_type not in ("Staple", "Drink", "Accompaniment") and bool(ate["foods"] & (_food(r) | set(re.findall(r"[a-z]{4,}", r.dish.lower())))))


def question(message):
    """The follow-up question, or None if it is not needed."""
    part = clause(message)
    if not part or re.search(r"\d+ ?k?cal|calorie|protein", part) or eaten(part)["names"]:
        return None
    kind = re.search(r"\b(sabzi|sabji|bhaji|dal|curry|rassa|roti|bhakri|rice|breakfast|lunch|dinner|snack)\b", part)
    ask = f"Which {kind[1]} did you have yesterday?" if kind and kind[1] not in ("breakfast", "lunch", "dinner", "snack") else f"What did you have for {kind[1]} yesterday?" if kind else "What did you eat yesterday?"
    return f"{ask} You can tell me the other dishes too, and I will avoid repeating them. {ASK}"


def resume(message, history):
    """If the last thing the app said was the follow-up question, returns (first question, what they ate). Otherwise None."""
    h = list(history)
    if len(h) < 2 or ASK not in h[-1][1] or h[-2][0] != "user":
        return None
    if not re.search(SKIP, message.lower()):
        if re.search(NEW, message.lower()):              # they moved on to another question
            return None
        ate = eaten(message)
        if ate["names"]:
            return h[-2][1], ate
    return h[-2][1], {"ids": set(), "names": [], "foods": set()}
