"""The person searches for any dish and puts it in place of one dish of the plan. No AI here.

Allergies, food choice and foods left out are kept: such a dish is never shown, and the reason is given. Calories are the person's choice,
so a dish that moves the day away from the target is shown with the new total. Only a day below the lowest safe calories is not allowed."""
import re
import pandas as pd
from . import asks, chat
from .languages import understand
from .plan import totals
from .search import search


def _match(text, d, p, meal):
    """Dishes whose name starts with the typed letters first, then the normal search."""
    words = re.findall(r"[a-z]+", text.lower()); name = lambda n: re.findall(r"[a-z]+", n.lower())
    if not words: return d.head(0)
    plain = " ".join(words); first = [n for n in d.dish if n.lower().split(" (")[0] == plain]
    start = [n for n in d.dish if all(any(w.startswith(x) for w in name(n)) for x in words)]
    row = d.set_index("dish"); usual = lambda n: meal in row.meals[n].split("|"); mine = lambda n: row.region[n] in (p.region, "All regions")
    start.sort(key=lambda n: (not all(x in name(n) for x in words), not usual(n), not mine(n), not n.lower().startswith(plain), len(n)))          # whole words first: 'dosa' before 'dosakaya'
    other = asks.other_name(text, p.region); near = [n for n in asks.near(text) if n in set(d.dish)]; found = search(text, d, 12, light=p.light, region=p.region) if len(plain) > 2 else d.head(0)
    order = list(dict.fromkeys([*first, *([other] if other in set(d.dish) else []), *near, *start, *found.dish])); return d.set_index("dish", drop=False).loc[order]


def find(typed, p, plan, t, row, n=8):
    """Up to n dishes for one line of the plan, each with the day it would give, and one note if the dish they want is left out."""
    from .actions import _allowed
    text = understand(typed.strip()[:60]); d = _allowed(p); old = plan.loc[row]; rest = plan.drop(index=row); base = totals(rest); others = rest[rest.meal == old.meal]; out, note = [], ""
    hits = _match(text, d, p, old.meal)
    gone = chat.hidden_note(text, d); other = asks.outside_diet(text, p); theirs = asks.has_their_allergen(text, p.allergies)
    if len(gone): note = chat.why_hidden(next(gone.itertuples()), p, True)
    elif theirs: note = theirs[0]
    elif other: note = other["say"]
    if other and not len(gone) or theirs: hits = hits[[any(w in r.dish.lower() for w in re.findall(r"[a-z]{4,}", text.lower())) for r in hits.itertuples()]] if len(hits) else hits
    for r in hits.itertuples():
        if r.dish_id == old.dish_id: continue
        if r.dish_type != "Staple" and r.dish_id in set(rest.dish_id): note = note or (f"{r.dish} is already in today's plan." if text.lower().strip() in r.dish.lower().split(" (")[0] and len(text) > 3 else ""); continue
        qty = 2 if r.dish_type in ("Protein", "One-pot", "Staple", "Vegetable") and old.kcal * old.qty >= 1.6 * r.kcal and base["kcal"] + 2 * r.kcal <= 1.05 * t["kcal"] else 1
        if qty == 1 and base["kcal"] + r.kcal < t["floor"] <= base["kcal"] + 2 * r.kcal <= 1.12 * t["kcal"] and r.dish_type in ("Protein", "One-pot", "Staple", "Vegetable"): qty = 2          # one serving is too little food for the day
        day = base["kcal"] + float(r.kcal) * qty; say = []
        if day < t["floor"] and day < base["kcal"] + float(old.kcal * old.qty): say.append(f"Not enough food: your day would be {round(day):,} kcal, and the lowest safe day is {t['floor']:,}")
        blocked = bool(say)
        if not blocked:
            if abs(day - t["kcal"]) > .05 * t["kcal"]: say.append(f"{round(abs(day - t['kcal'])):,} kcal {'above' if day > t['kcal'] else 'below'} your goal")
            if old.meal not in r.meals.split("|"): say.append("usually for " + " or ".join(m.lower() for m in r.meals.split("|")))
            if old.meal in ("Lunch", "Dinner") and r.dish_type not in ("Staple", "One-pot") and not others.dish_type.isin(["Staple", "One-pot"]).any(): say.append(f"leaves {old.meal.lower()} without roti or rice")
        out.append((blocked, {"row": r, "qty": qty, "day_kcal": round(day), "day_protein_g": round(base["protein_g"] + float(r.protein_g) * qty), "say": ", ".join(say), "blocked": blocked}))
        if len(out) >= n: break
    if not out and not note: note = f"We don't have \"{typed.strip()[:40]}\" yet. Try another name or an ingredient, such as palak."
    return [x for _, x in sorted(out, key=lambda x: x[0])], note
