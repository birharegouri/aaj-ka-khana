"""Phase 5: the chatbot can change the plan, in three steps.

1. The AI picks an action from TOOLS and fills in the details. It cannot change anything itself.
2. Code works out the new day and checks it: allergies, food choice, lowest safe calories, whole meals.
3. The person sees what would change, and says yes or no. Only then does the page change.

Allergies, weight, age and health details are not in the list, so the chatbot can never touch them."""
import re
from dataclasses import replace
import pandas as pd
from . import asks
from .languages import home_words, understand
from .library import DIETS, _tags, ingredient_names, load_ingredients, safe_dishes
from .plan import MEALS, apply_swap, make_plan, serving, totals
from .search import search
from .targets import CEILING, FLOOR, stops, target_notes, targets

WANT = ["lighter", "bigger", "more protein", "quicker", "different"]
TOOLS = [
    {"name": "change_meal", "description": "Change one meal of today's plan. Use it when the person tells you to change, replace or lighten a meal or a dish in it, such as 'make my dinner lighter', 'change breakfast to poha', 'replace the dal at lunch'. Call it once for each meal.",
     "input_schema": {"type": "object", "properties": {"meal": {"type": "string", "enum": MEALS}, "dish_now": {"type": "string", "description": "The exact name of the dish to take out, as written in todays_plan. Leave it out to change the meal as a whole."},
                                                       "want": {"type": "string", "enum": WANT, "description": "How the new meal should differ. Leave it out if they named a food."}, "food": {"type": "string", "description": "The dish or food they want, in English letters. Leave it out if they did not name one."}, "not_food": {"type": "string", "description": "A food they do not want in this meal, such as rice in 'something other than rice at lunch'"}}, "required": ["meal"]}},
    {"name": "leave_out_food", "description": "Leave one food out of the plan from now on, such as 'remove paneer', 'no brinjal please', 'I don't eat mushroom'. Call it once for each food. Not for allergies.", "input_schema": {"type": "object", "properties": {"food": {"type": "string", "description": "One food, in English letters"}}, "required": ["food"]}},
    {"name": "set_calorie_target", "description": "Set the calories for the whole day, such as 'make it 1500 calories a day'. Only when they give the number.", "input_schema": {"type": "object", "properties": {"kcal": {"type": "integer"}}, "required": ["kcal"]}},
    {"name": "set_food_choice", "description": "Change what they eat: vegetarian, egg, non-veg. Only when they clearly say that they now eat it or stopped eating it, such as 'I have started eating eggs'.", "input_schema": {"type": "object", "properties": {"choice": {"type": "string", "enum": list(DIETS)}}, "required": ["choice"]}},
    {"name": "new_day", "description": "Make a completely different plan for the whole day, such as 'show me another day' or 'change everything'.", "input_schema": {"type": "object", "properties": {}}}]
RULES = """- When they name the dish or food they want in a meal, always fill in food. When they give a number of calories for the day, always use set_calorie_target, even if it is very low or high, because the app checks it.
- Tools change the plan. Use them when the person tells you to change today's plan or their settings. If they ask for two changes, call two tools. If they only ask a question, want ideas or a recipe, or ask what they could eat instead, do not use a tool and answer in words. Never say that you changed something: the app shows the change and asks them first.
- You cannot change allergies, age, height, weight or health details. Tell them to change those in the form on the page."""
BREAD = {"Maharashtra": ["Jowar bhakri", "Ghadichi poli"], "Telugu": ["Steamed rice", "Jonna rotte"], "North India": ["Phulka / roti", "Bajra roti"]}          # goes with a dal or sabzi when the meal had a rice dish
# A plain order to change the plan. Then the AI must pick an action and may not answer with a list of ideas
ORDER = re.compile(r"\bmake (?:my|today'?s|this|tomorrow'?s|the whole) (breakfast|lunch|dinner|snack|plan|day)\b|\b(change|replace|swap|switch|cut|set|lighten|update|redo) (?:(?:my|the|today'?s|this|tomorrow'?s|whole|entire|full) )*(breakfast|lunch|dinner|snack|plan|day|calories|calorie|kcal|meals?)\b|^(?:please |and |also |ok |just )*(remove|take out|leave out|drop) (?!(?:my |the )?(?:breakfast|lunch|dinner|snack)\b)[a-z]+|\b(set|make it|cut (?:it|my day)?)\b.{0,20}\b\d{3,4} ?(k?cal|calories)")
ASKS = re.compile(r"\?|\b(what|how|why|which|when|who|can i|could i|should i|is it|are there|ideas?|options?|suggest\w*|recipes?|happens|if i|allerg\w*|weight|height|my age|fasting|upvas|yesterday|guests?|minutes?)\b|\b(under|below|within) \d")


def is_order(message):
    low = message.lower().strip(); return bool(ORDER.search(low)) and not ASKS.search(low)


MAIN = ("Protein", "One-pot", "Staple", "Vegetable")


class No(Exception):
    """The change cannot be made. The text is shown to the person."""


def _allowed(p):
    return safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, light=p.light)


GROUPS = {"fish": ["Rohu", "Catla", "Pomfret", "Mackerel (bangda)", "Sardine (tarli)", "Surmai / vanjaram", "Bombay duck (bombil)"], "seafood": ["Rohu", "Catla", "Pomfret", "Mackerel (bangda)", "Sardine (tarli)", "Surmai / vanjaram", "Bombay duck (bombil)", "Prawns", "Crab", "Clams (tisrya)"], "nuts": ["Almond", "Cashew", "Pistachio", "Walnut"]}


def foods_named(text):
    """Ingredient names for a word such as 'paneer', 'vangi' or 'chicken'."""
    from .search import _stem
    w = re.sub(r"[^a-z ]", " ", understand(text).lower()); w = re.sub(r"\b(the|all|any|my|from|dishes|dish|food|leaves)\b", " ", w).strip(); every = ingredient_names()
    if not w: return []
    if w in GROUPS: return GROUPS[w]
    low = {n: n.lower() for n in every}; exact = [n for n, x in low.items() if x == w or re.sub(r" \(.*", "", x) == w]
    words = [_stem(x) for x in w.split()]; hit = lambda ws: [n for n, x in low.items() if all(re.search(rf"\b{re.escape(y)}", x) for y in ws)]
    out = hit(words) or hit([_stem(y) for x in w.split() for y in home_words().get(x, x).split()]) or [n for x in w.split() if x in home_words() for n in hit([_stem(y) for y in home_words()[x].split()])]
    return list(dict.fromkeys(exact + ([] if exact and len(w.split()) > 1 else out)))


def _foods(r):
    """The main foods of a dish: besan for zunka and also for pithla."""
    return {x for x in re.sub(r"\d+ g ", "", str(r.uses)).split(" and ") if x} | ({"besan"} if re.search(r"besan|flour curry", r.description.lower()) else set())


def _swap(plan, p, t, row, want="", like=None, skip=""):
    """The best dish for one line, chosen by the same rules as the swap buttons."""
    from . import chat
    low = {"lighter": "lighter", "bigger": "", "more protein": "more protein", "quicker": "quick", "different": "something else", "": ""}[want]
    if skip: low = f"no {skip}"
    got = chat.swap_choices(plan, p, t, row, low, like or [], ["kcal", "protein_g"])
    d = _allowed(p); near = set().union(*[_foods(r) for i, r in zip(plan.index, plan.itertuples()) if i != row and r.meal == plan.meal[row] and r.dish_type in MAIN] or [set()])
    got = [f for f in got if like or not _foods(next(d[d.dish == f["name"]].itertuples())) & near]          # not two besan dishes in one meal
    if want == "quicker":                          # really quicker than what is there now
        by = d.set_index("dish").minutes; got = [f for f in got if by[f["name"]] <= plan.minutes[row] - 5 or (plan.ahead[row] and by[f["name"]] <= plan.minutes[row])]
    if not got: return None
    best = max(got, key=lambda f: f.get("for_all_portions", f)["protein_g"]) if want in ("lighter", "more protein") else got[0]
    new = d[d.dish == best["name"]].iloc[0].copy(); new["meal"], new["qty"] = plan.meal[row], best.get("portions_in_plan", 1); return apply_swap(plan, row, new)


def _put(plan, p, t, meal, dish):
    """Puts a dish they named into a meal, in place of the dish of the same kind. A rice dish replaces the whole plate."""
    bread = None; here = [i for i in plan.index if plan.meal[i] == meal]; same = [i for i in here if plan.dish_type[i] == dish.dish_type]; big = [i for i in here if plan.dish_type[i] in MAIN]
    if dish.dish_type == "One-pot" or (meal == "Breakfast" and dish.dish_type in ("Protein", "Staple") and not re.search("katori|bowl", dish.portion)):
        out = big or here
    elif same: out = same[:1]
    elif dish.dish_type in ("Protein", "Vegetable") and any(plan.dish_type[i] == "Staple" for i in here): out = []
    elif dish.dish_type in ("Snack", "Fruit", "Drink", "Treat") and meal == "Snack": out = here[:1]
    elif dish.dish_type in ("Snack", "Fruit", "Drink", "Treat", "Salad", "Chutney", "Accompaniment"): out = []
    else: out, bread = big, next((r for n in BREAD[p.region] for r in [_allowed(p)[lambda d: d.dish == n]] if len(r)), None)          # a paneer dish in place of khichdi needs a roti
    new = dish.copy(); new["meal"], new["qty"] = meal, 1; kept = plan.drop(index=out)
    if dish.dish_type in ("Protein", "Vegetable") and meal in ("Lunch", "Dinner") and not kept[kept.meal == meal].dish_type.eq("Staple").any():
        if bread is None: raise No(f"{dish.dish} needs roti or rice with it, and none fits your {meal.lower()}.")
        kept = pd.concat([kept, bread.iloc[:1].assign(meal=meal, qty=1)], ignore_index=True)
    if dish.dish_id in set(kept.dish_id): raise No(f"{dish.dish} is already in today's plan.")
    rest = float((kept.kcal * kept.qty).sum())
    if rest + 2 * new.kcal <= t["kcal"] * 1.05 and rest + new.kcal < t["kcal"] * .9 and dish.dish_type in MAIN: new["qty"] = 2
    return _sorted(pd.concat([kept, new.to_frame().T.astype(plan.dtypes.to_dict())], ignore_index=True))


def _sorted(plan):
    return plan.sort_values("meal", key=lambda s: s.map(MEALS.index), kind="stable").reset_index(drop=True)


def _kcal(plan, meal=None):
    x = plan if meal is None else plan[plan.meal == meal]; return float((x.kcal * x.qty).sum())


def change_meal(plan, p, t, meal, dish_now="", want="", food="", not_food="", rebuilt=False):
    if meal not in MEALS: raise No("I could not work out which meal to change. Please name breakfast, lunch, snack or dinner.")
    want = want if want in WANT else ""; here = [i for i in plan.index if plan.meal[i] == meal]
    one = [i for i in here if dish_now and dish_now.lower().split(" (")[0].strip() in plan.dish[i].lower()]
    if dish_now and not one and not rebuilt: raise No(f"{dish_now} is not in today's {meal.lower()}.")
    if food:
        text = understand(food); other = asks.outside_diet(text, p)
        if other: raise No(other["say"])
        d = _allowed(p); why = asks.has_their_allergen(text, p.allergies)
        from .chat import _named, hidden_note, why_hidden
        full = asks.other_name(text, p.region); hit = [n for n in d.dish if n.lower().split(" (")[0] == text.lower().strip()] or ([full] if full in set(d.dish) else [])
        gone = hidden_note(text, d)
        if not hit and len(gone): raise No(why_hidden(next(gone.itertuples()), p, True))
        if why and not hit: raise No(why[0])
        if hit: return _put(plan.drop(index=one).reset_index(drop=True) if one and plan.dish_type[one[0]] != d[d.dish == hit[0]].dish_type.iat[0] and len(here) > 1 else plan, p, t, meal, d[d.dish == hit[0]].iloc[0])
        found = search(text, d, 60, light=p.light, region=p.region); like = list(found.dish_id)
        lines = one or sorted((i for i in here if plan.dish_type[i] in MAIN), key=lambda i: ("Protein", "One-pot", "Vegetable", "Staple").index(plan.dish_type[i])) or here
        named = [r.dish_id for r in found.itertuples() if set(re.findall("[a-z]{4,}", text.lower())) & set(re.findall("[a-z]{4,}", f"{r.dish} {r.uses}".lower()))]
        for ids in (named, like):                  # first the dishes that are really about this food
            for i in lines:
                if ids and (new := _swap(plan, p, t, i, want, ids)) is not None: return new
            for r in found[found.dish_id.isin(ids)].itertuples():
                if not one and meal in r.meals.split("|") and r.dish_type in (*MAIN[:2], "Vegetable", "Snack"):
                    try:
                        new = _put(plan, p, t, meal, d[d.dish_id == r.dish_id].iloc[0]); check_day(new, p, t); return new
                    except No: continue
        raise No(f"I could not find a dish with {food} that fits your {meal.lower()} and your day.")
    if not_food and not food:                      # 'not rice at lunch'
        w = understand(not_food).lower().split()[0] if not_food.strip() else ""; w = {"chawal": "rice", "annam": "rice", "bhaat": "rice"}.get(w, w)
        rows = one or [i for i in here if re.search(chat_food(w), f"{plan.dish[i]} {plan.uses[i]} {plan.description[i]}".lower())]
        if not rows: raise No(f"Your {meal.lower()} has no {not_food} today.")
        for i in rows:
            new = _swap(plan, p, t, i, "different", None, w)
            if new is None: raise No(f"No dish without {not_food} fits in place of {plan.dish[i]} today.")
            plan = new
        return plan
    if one:
        new = _swap(plan, p, t, one[0], want or "different")
        if new is None: new = _swap(plan, p, t, one[0], "") if not want or want == "different" else None
        if new is None: raise No(f"No other dish fits in place of {plan.dish[one[0]]} today" + (f" and is {want}" if want in ("lighter", "quicker") else "") + ".")
        return new
    if want == "bigger":                           # a second serving of the main dish, if the day has room
        for i in sorted((i for i in here if plan.qty[i] == 1 and plan.dish_type[i] in MAIN), key=lambda i: (plan.dish_type[i] == "Staple", plan.kcal[i])):
            more = plan.copy(); more.at[i, "qty"] = 2
            if _kcal(more) <= 1.12 * t["kcal"]: return more
        raise No(f"A bigger {meal.lower()} would take your day well above your target of {t['kcal']:,} kcal. To eat more, set a higher daily target.")
    want = want or "different"; old = _kcal(plan, meal); now = plan
    for i in sorted(here, key=lambda i: -plan.kcal[i] * plan.qty[i]):
        if want == "lighter" and _kcal(now, meal) <= .8 * old: break
        if plan.dish_type[i] not in (*MAIN, "Snack", "Fruit", "Drink"): continue          # a chutney or raita makes little difference
        if plan.dish_type[i] == "Staple" and len(here) > 1: continue          # the roti or rice stays
        new = _swap(now, p, t, i, want)
        if new is not None:
            now = new
            if want == "more protein": break
    if want == "lighter" and _kcal(now, meal) > .9 * old:          # no lighter dish, so a smaller portion
        for i in sorted((i for i in now.index if now.meal[i] == meal and now.qty[i] > 1), key=lambda i: -now.kcal[i]):
            less = now.copy(); less.at[i, "qty"] = 1
            if _kcal(less) >= max(FLOOR[p.sex], .75 * t["kcal"]): now = less; break
    if now is plan or (want == "lighter" and _kcal(now, meal) >= old): raise No({"lighter": f"I could not make your {meal.lower()} lighter and still give you enough food for the day.", "quicker": f"No quicker dish fits your {meal.lower()} today."}.get(want, f"Nothing else fits your {meal.lower()} today. You can press \"Show a different day\"."))
    return now


def chat_food(word):
    """The food as a pattern: rice is also bhaat, annam and khichdi."""
    from .chat import FOODS
    return FOODS.get(word, rf"\b{re.escape(word)}")


def leave_out(plan, p, t, food, seed):
    names = foods_named(food)
    if not names:                                  # 'remove idli' is a dish and not an ingredient, so only today changes
        w = understand(food).lower().strip(); rows = [i for i in plan.index if len(w) > 2 and w in plan.dish[i].lower()]; now = plan
        for i in rows: now = _swap(now, p, t, i, "different") if now is not None else None
        if rows and now is not None: return now, p, []
    if not names: raise No(f"No dish here uses \"{food}\" by that name.")
    if len(names) > 12: raise No(f"\"{food}\" covers too many foods. Please name one, such as toor dal or brinjal.")
    fresh = [n for n in names if n not in p.avoid]
    if not fresh: raise No(f"{names[0]} is already left out of your plan.")
    q = replace(p, avoid=[*p.avoid, *fresh]); ok = set(_allowed(q).dish_id); bad = [i for i in plan.index if plan.dish_id[i] not in ok]; now = plan
    for i in bad:
        new = _swap(now, q, t, i, "different") if now is not None else None; new = new if new is not None or now is None else _swap(now, q, t, i, ""); now = new
    if now is None: now = _new_plan(q, seed)
    return now, q, fresh


def _new_plan(p, seed):
    plan, _, notes = make_plan(p, seed)
    if plan is None: raise No(notes[-1])
    return plan


def check_day(plan, p, t, old=None):
    """The last gate. Whatever the steps before did, a day that fails here is never offered. 'old' is the day before the change: what the person chose by hand there is not held against a new change."""
    bare = lambda m: old is not None and not old[old.meal == m].dish_type.isin(["Staple", "One-pot"]).any()
    ok = set(_allowed(p).dish_id); lost = [n for n, i in zip(plan.dish, plan.dish_id) if i not in ok]
    if lost: raise No(f"{lost[0]} does not fit your details.")
    day = _kcal(plan)
    if day < FLOOR[p.sex]: raise No(f"Your day would fall to {round(day):,} kcal. The lowest safe day here is {FLOOR[p.sex]:,} kcal.")
    if day < .74 * t["kcal"] and (old is None or day < _kcal(old)): raise No(f"Your day would fall to {round(day):,} kcal, which is too far below your target of {t['kcal']:,} kcal.")
    if day > 1.15 * t["kcal"] and (old is None or day > _kcal(old)): raise No(f"Your day would become {round(day):,} kcal, which is well above your target of {t['kcal']:,} kcal.")
    if set(plan.meal) != set(MEALS): raise No("A meal would be empty.")
    for m in ("Lunch", "Dinner"):
        if not plan[plan.meal == m].dish_type.isin(["Staple", "One-pot"]).any() and not bare(m): raise No(f"Your {m.lower()} would have no roti or rice.")
    if plan.dish_id[plan.dish_type != "Staple"].duplicated().any(): raise No("The same dish would come twice in the day.")


def propose(calls, p, plan, t, seed=1):
    """Turns the AI's tool calls into one proposal: the new day, what changes, and plain notes. Raises No with a reason. Nothing is changed here."""
    old, q, now, said, rebuilt = plan.reset_index(drop=True), p, plan.reset_index(drop=True), [], False
    order = {"set_food_choice": 0, "set_calorie_target": 1, "new_day": 2, "leave_out_food": 3, "change_meal": 4}; calls = sorted([c for c in calls if c[0] in order][:5], key=lambda c: order[c[0]])
    if not calls: raise No("I could not work out what to change. Please say it in another way.")
    problems = []
    for name, a in calls:
        try:
            if name == "set_food_choice":
                if a.get("choice") not in DIETS: raise No("I could not work out what you eat. Please pick it in the form.")
                if a["choice"] == q.diet: raise No(f"Your choice is already \"{asks.LABEL[q.diet]}\".")
                said.append(f"What you eat: {asks.LABEL[q.diet]} → {asks.LABEL[a['choice']]}"); q = replace(q, diet=a["choice"]); now = _new_plan(q, seed); rebuilt = True
            elif name == "set_calorie_target":
                k = a.get("kcal"); k = int(k) if isinstance(k, (int, float)) and not isinstance(k, bool) else 0; x = replace(q, own_kcal=k)
                if stops(x): raise No(stops(x)[0])
                said.append(f"Daily calories: {t['kcal']:,} → {k:,} kcal"); q = x; t = targets(q); now = _new_plan(q, seed); rebuilt = True
            elif name == "new_day":
                now = _new_plan(q, seed); rebuilt = True
            elif name == "leave_out_food":
                now, q, names = leave_out(now, q, t, str(a.get("food", ""))[:60], seed); said += ["Left out from now on: " + ", ".join(names)] if names else []
            else:
                new = change_meal(now, q, t, a.get("meal"), str(a.get("dish_now") or "")[:80], a.get("want") or "", str(a.get("food") or "")[:80], str(a.get("not_food") or "")[:40], rebuilt); check_day(new, q, t, old); now = new
        except No as e:
            problems.append(str(e))
    if len(problems) == len(calls): raise No(" ".join(dict.fromkeys(problems)))
    check_day(now, q, t, old)
    changes = []
    for m in MEALS:
        a, b = old[old.meal == m], now[now.meal == m]; key = lambda d: {(r.dish_id, int(r.qty)) for r in d.itertuples()}
        if key(a) == key(b): continue
        line = lambda r: {"dish": r.dish, "serving": serving(int(r.qty), r.portion), "kcal": int(round(r.kcal * r.qty))}
        changes.append({"meal": m, "out": [line(r) for r in a.itertuples() if (r.dish_id, int(r.qty)) not in key(b)], "in": [line(r) for r in b.itertuples() if (r.dish_id, int(r.qty)) not in key(a)], "kcal_before": int(round(_kcal(a))), "kcal_after": int(round(_kcal(b)))})
    x, y = totals(old), totals(now); notes = [*problems, *target_notes(q, t)]
    if y["protein_g"] < .97 * t["protein_g"]: notes.append(f"Protein will be {round(t['protein_g'] - y['protein_g'])} g below your goal of {t['protein_g']} g.")
    if abs(y["kcal"] - t["kcal"]) > .05 * t["kcal"]: notes.append(f"The day will be {abs(round(y['kcal'] - t['kcal'])):,} kcal {'below' if y['kcal'] < t['kcal'] else 'above'} your target of {t['kcal']:,} kcal.")
    if said and not changes and any(x.startswith("Left out") for x in said): notes.append("Today's plan does not have it, so today stays the same. New plans will leave it out.")
    if not changes and not said: raise No("That would not change anything in today's plan.")
    return {"settings": said, "changes": changes, "before": {"kcal": round(x["kcal"]), "protein_g": round(x["protein_g"])}, "after": {"kcal": round(y["kcal"]), "protein_g": round(y["protein_g"])}, "target_kcal": t["kcal"], "notes": notes, "new_day": rebuilt,
            "person": {"diet": q.diet, "avoid": list(q.avoid), "own_kcal": q.own_kcal}, "items": [{"id": r.dish_id, "meal": r.meal, "qty": int(r.qty)} for r in now.itertuples()]}


def words(x):
    """The proposal in plain words. Written by code, so the numbers are always right."""
    out = ["Here is the change. **Nothing has changed yet.** Say yes if you want it."]
    out += [f"**{s}**" for s in x["settings"]]
    for c in x["changes"]:
        new = ", ".join(f"{d['dish']} ({d['serving']}, {d['kcal']} kcal)" for d in c["in"]); gone = ", ".join(d["dish"] for d in c["out"])
        out.append(f"**{c['meal']}:** " + (f"{new} in place of {gone}" if new and gone else f"add {new}" if new else f"take out {gone}") + f". The meal goes from {c['kcal_before']} to {c['kcal_after']} kcal.")
    out.append(f"**Whole day:** {x['before']['kcal']:,} → {x['after']['kcal']:,} kcal, protein {x['before']['protein_g']} → {x['after']['protein_g']} g.")
    return "\n\n".join(out + x["notes"])
