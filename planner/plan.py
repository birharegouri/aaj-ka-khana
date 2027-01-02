"""Builds one day of meals with a solver (integer programming), and finds swaps.

The solver picks whole portions so that calories are within 5%, protein is met, and each
meal looks like a real meal: roti or rice, a dal or main dish, and a sabzi.
"""
import re
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from .library import DIETS, safe_dishes
from .targets import FAT_CAP, FLOOR, MICROS, Profile, target_notes, targets

MEALS = ["Breakfast", "Lunch", "Snack", "Dinner"]
NUTRIENTS = ["kcal", "protein_g", "carbs_g", "fat_g", "fibre_g", *MICROS]
TOLERANCE = 0.05
SHORTLIST = 8
RARE = "kaleji|liver"   # the solver loves liver for its iron, but it is not everyday food and is very high in vitamin A, which we do not track
FIBRE_CAP = 32  # grams per 1,000 kcal. A sudden jump to very high fibre upsets the stomach
SHARES = {"Breakfast": (.15, .32), "Lunch": (.25, .42), "Snack": (.04, .22), "Dinner": (.22, .40)}
ALLOWED = {"Breakfast": {"Staple", "One-pot", "Protein", "Chutney", "Accompaniment", "Fruit", "Vegetable"},
           "Lunch": {"Staple", "One-pot", "Protein", "Vegetable", "Accompaniment", "Salad", "Chutney"},
           "Dinner": {"Staple", "One-pot", "Protein", "Vegetable", "Accompaniment", "Salad", "Chutney"},
           "Snack": {"Snack", "Fruit", "Drink"}}


def _solve(d, t, region, want, seed, shares, short=None):
    rows = [(m, i) for m in MEALS for i in range(len(d))
            if m in d.meals[i].split("|") and d.dish_type[i] in ALLOWED[m]]
    if not rows:
        return None
    meal = np.array([m for m, _ in rows]); idx = np.array([i for _, i in rows])
    f = d.iloc[idx].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    like = rng.uniform(0, .6, len(f)) + np.where(f.region == region, 0, .25) + 2.0 * f.dish.str.contains(RARE, case=False).values     # lower is better. It changes with the seed, so days differ
    if short:                                # a shortlist for each meal and dish type keeps the free server quick
        rich = sum(np.minimum(f[c] / t[c], .5) for c in MICROS).values
        rank = pd.Series(like - rich).groupby([meal, f.dish_type.values, f.diet.values]).rank(method="first").values
        keep = rank <= short
        f, meal, idx, like = f[keep].reset_index(drop=True), meal[keep], idx[keep], like[keep]
    typ = f.dish_type.values
    n, big = len(f), t["kcal"] > 1900
    # variables: y = dish is used, e = a second portion (only where allowed), s = shortfall of each micronutrient (0 to 1)
    two = np.flatnonzero(np.isin(typ, ["Staple"]) | (big & np.isin(typ, ["Protein", "One-pot"])))
    micro = list(MICROS); E = n + len(two); N = E + len(micro)
    Q = lambda v: np.concatenate([v, v[two], np.zeros(len(micro))])
    Y = lambda v: np.concatenate([v, np.zeros(N - n)])
    M = lambda m, *ty: ((meal == m) & np.isin(typ, ty)).astype(float)
    k = f.kcal.values.astype(float); C = []
    add = lambda v, lo, hi: C.append((v, lo, hi))
    add(Q(k), max(t["kcal"] * (1 - TOLERANCE), t["floor"]), t["kcal"] * (1 + TOLERANCE))          # never below the lowest safe day, not even by 5%
    add(Q(f.protein_g.values.astype(float)), t["protein_g"], np.inf)
    add(Q(9 * f.fat_g.values - FAT_CAP * k), -np.inf, 0)
    add(Q(f.carbs_g.values.astype(float)), t["carbs_g"], np.inf)
    if "oil_g" in t:
        add(Q(f.oil_g.values.astype(float)), -np.inf, t["oil_g"])
    add(Q(f.fibre_g.values.astype(float)), -np.inf, FIBRE_CAP * t["kcal"] / 1000)
    if shares:
        for m, (lo, hi) in SHARES.items():
            add(Q(k * (meal == m)), lo * t["kcal"], hi * t["kcal"])
    for a, j in enumerate(two):              # a second portion only if there is a first
        v = np.zeros(N); v[j], v[n + a] = 1, -1; add(v, 0, np.inf)
    curry = f.dish_type.eq("Protein").values & f.portion.str.contains("katori|bowl").values   # usal or dal: needs something to eat it with
    solid = M("Breakfast", "Staple", "One-pot", "Protein") * ~curry
    add(Y(solid), 1, 2 if big else 1)
    add(Y(M("Breakfast", "Protein") * curry - M("Breakfast", "Staple")), -np.inf, 0)
    add(Y(M("Breakfast", "Chutney", "Accompaniment", "Fruit", "Vegetable")), 0, 2)
    add(Y(M("Breakfast", "Chutney", "Accompaniment", "Fruit", "Vegetable") - M("Breakfast", "Staple")), 0, np.inf)  # idli or roti needs a side
    for m in ("Lunch", "Dinner"):
        one, sta = M(m, "One-pot"), M(m, "Staple")
        pro, veg = M(m, "Protein"), M(m, "Vegetable")
        add(Y(one + sta), 1, 1)              # either a rice dish, or roti / plain rice
        add(Y(pro), 0, 1); add(Y(veg), 0, 1)
        add(Y(pro - sta), 0, np.inf)         # roti needs a dal or main dish
        add(Y(veg - sta), 0, np.inf)         # and a sabzi
        add(Y(M(m, "Accompaniment", "Salad")), 0, 1)
        add(Y(M(m, "Chutney")), 0, 1)
    add(Y(M("Lunch", "One-pot") + M("Dinner", "One-pot")), 0, 1)
    add(Y((meal == "Snack").astype(float)), 1, 3 if big else 2)
    for i in np.unique(idx):                 # no dish twice, except roti or rice
        same = idx == i
        if same.sum() > 1 and d.dish_type[i] != "Staple":
            add(Y(same.astype(float)), 0, 1)
    add(Y((f.diet == "Egg").values.astype(float)), int("Egg" in want), 1)           # chosen means it comes at least once a day
    add(Y((f.diet == "Non-veg").values.astype(float)), int("Non-veg" in want), 2)
    add(Y((f.dish_type == "Chutney").values.astype(float)), 0, 2)
    for a, name in enumerate(micro):         # shortfall + what the plan gives >= 1
        v = Q(f[name].values.astype(float) / t[name]); v[E + a] = 1; add(v, 1, np.inf)
    cost = np.concatenate([.02 + like, np.full(len(two), .02), np.full(len(micro), 2.0)])
    cost[E + micro.index("calcium_mg")] = 4.0
    A = np.array([c[0] for c in C]); lo = np.array([c[1] for c in C]); hi = np.array([c[2] for c in C])
    r = milp(cost, constraints=LinearConstraint(A, lo, hi), bounds=Bounds(0, 1),
             integrality=np.concatenate([np.ones(E), np.zeros(len(micro))]),
             options={"time_limit": 6, "mip_rel_gap": .25})
    if r.x is None:
        if r.status == 1:
            raise TimeoutError
        return None
    q = np.round(r.x[:n]).astype(int); q[two] += np.round(r.x[n:E]).astype(int)
    out = f.assign(meal=meal, qty=q)[q > 0]
    return out.sort_values("meal", key=lambda s: s.map(MEALS.index), kind="stable").reset_index(drop=True)


def make_plan(p: Profile, seed=0):
    """Returns plan, targets and honest notes. plan is None if nothing safe fits."""
    t = targets(p); notes = target_notes(p, t)
    args = dict(diet=p.diet, allergies=p.allergies, avoid=p.avoid, no_onion_garlic=p.no_onion_garlic, light=p.light)
    own, every = safe_dishes(region=p.region, **args), safe_dishes(world=False, **args)
    want = {x for x in DIETS[p.diet] if x != "Veg"}      # egg, non-veg or both
    late = False

    def attempt(d, want, shares, short=None):
        nonlocal late
        if not want <= set(d.diet):
            return None
        try:
            return _solve(d, t, p.region, want, seed, shares, short)
        except TimeoutError:
            late = True
    tries = [(own, want, True, SHORTLIST), (own, want, True, None), (own, want, False, None), (every, want, True, SHORTLIST), (every, want, True, None), (every, want, False, None)]
    for w in [{x} for x in sorted(want)] * (len(want) > 1) + [set()] * bool(want):     # better a plan with a note than no plan
        tries += [(own, w, True, SHORTLIST), (own, w, False, None), (every, w, True, None), (every, w, False, None)]
    for d, w, shares, short in tries:
        plan = attempt(d, w, shares, short)
        if plan is None:
            continue
        if d is every and not plan.region.isin([p.region, "All regions"]).all():
            notes.append(f"Only {(own.region == p.region).sum()} {p.region} dishes fit your needs, so some dishes come from other regions.")
        for x in sorted(want - set(plan.diet)):
            notes.append(f"No {x.lower()} dish fits your allergies and limits, so this day has none.")
        return plan, t, notes
    # running out of time is not the same as "nothing fits"
    return None, t, ["The planner ran out of time. Please try again in a minute." if late else
                     "No safe plan fits all your limits. Try removing a food from the avoid list. Never remove a real allergy."]


def serving(qty, portion):
    """'1 katori' twice is '2 katori', and '2 medium' twice is '4 medium'."""
    m = re.match(r"(\d+) (?!to\b)(.+)", portion)
    if qty == 1 or not m:
        return portion if qty == 1 else f"{qty} x {portion}"
    return f"{int(m[1]) * qty} " + re.sub(r"\b(bowl|plate|piece|glass)$", lambda w: w[0] + ("es" if w[0] == "glass" else "s"), m[2])


def grams_for(qty, uses):
    """'60 g jowar flour' twice is '120 g jowar flour'."""
    return uses if qty == 1 else re.sub(r"(\d+) g", lambda m: f"{int(m[1]) * qty} g", uses)


def totals(plan: pd.DataFrame):
    return {c: round(float((plan[c] * plan.qty).sum()), 1) for c in NUTRIENTS}


def swaps(plan, p: Profile, t, row, n=3):
    """Dishes that can replace one line of the plan and still keep the day on target."""
    old = plan.loc[row]; rest = totals(plan.drop(index=row))
    d = safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, p.region, p.light)
    d = d[(d.dish_type == old.dish_type) & d.meals.str.split("|").map(lambda m: old.meal in m) & ~d.dish_id.isin(plan.dish_id)].copy()
    is_curry = lambda x: bool(re.search("katori|bowl", x))
    if old.meal == "Breakfast" and old.dish_type == "Protein":
        d = d[d.portion.map(is_curry) == is_curry(old.portion)]
    out = []
    for qty in range(1, int(old.qty) + 1):
        c = d.assign(qty=qty, meal=old.meal)
        kc = rest["kcal"] + c.kcal * qty
        ok = kc.between(max(t["kcal"] * (1 - TOLERANCE), t["floor"]), t["kcal"] * (1 + TOLERANCE)) & (rest["protein_g"] + c.protein_g * qty >= t["protein_g"])
        if "oil_g" in t:
            ok &= c.oil_g * qty <= max(t["oil_g"] - float((plan.oil_g * plan.qty).drop(index=row).sum()), 0) + 0.05
        out.append(c[ok])
    c = pd.concat(out)
    if c.empty:
        return c
    c["gap"] = (c.kcal * c.qty - old.kcal * old.qty).abs() + (c.region != p.region) * 30
    return c.sort_values("gap").drop_duplicates("dish_id").head(n).reset_index(drop=True)


def more_swaps(plan, p: Profile, t, row, n=3, lighter=False, spread=.12, different=True, types=None, world=False):
    """Wider choice for when few dishes keep the day exactly on target. Calories may move up to 12% and protein may fall 10% short, and oil may go 4 g (less than a teaspoon) over,
    so each one carries the new day total. Different from the old dish and from each other. When someone names the food they want, or wants a lighter
    meal, the calories may move further ('spread'), but the day never goes below the lowest safe target."""
    old = plan.loc[row]; rest = totals(plan.drop(index=row)); main = ["One-pot", "Protein", "Staple"]
    d = safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, light=p.light, world=world)
    curry = d.portion.str.contains("katori|bowl") & (d.dish_type == "Protein")
    if old.meal == "Snack":
        ok_type = d.dish_type.isin(["Snack", "Fruit", "Drink"])
    elif old.meal == "Breakfast" and old.dish_type in main:
        side = plan[(plan.meal == "Breakfast") & ~plan.dish_type.isin(main)]
        ok_type = d.dish_type.isin(["One-pot", "Protein"]) & ~curry | ((d.dish_type == "Staple") & (len(side) > 0))
    else:
        ok_type = d.dish_type == old.dish_type
    if types:
        ok_type = ok_type | d.dish_type.isin(types)
    d = d[ok_type & d.meals.str.split("|").map(lambda m: old.meal in m) & ~d.dish_id.isin(plan.dish_id)].copy()
    out = []
    for qty in range(1, int(old.qty) + 1):
        c = d.assign(qty=qty, meal=old.meal); c["day_kcal"] = (rest["kcal"] + c.kcal * qty).round()
        ok = c.day_kcal.between(max(t["kcal"] * (1 - spread), FLOOR[p.sex]), t["kcal"] * 1.12) & (rest["protein_g"] + c.protein_g * qty >= (.9 if spread <= .12 else .75) * t["protein_g"])
        if "oil_g" in t:
            ok &= c.oil_g * qty <= t["oil_g"] + 4 - float((plan.oil_g * plan.qty).drop(index=row).sum()) + 0.05
        if lighter:
            ok &= c.kcal * qty <= .8 * old.kcal * old.qty
        out.append(c[ok])
    c = pd.concat(out)
    if c.empty:
        return c
    c["gap"] = (c.day_kcal - t["kcal"]).abs() + (~c.region.isin([p.region, "All regions"])) * 400 + (c.region == "All regions") * 15
    if not different:
        return c.sort_values("gap").drop_duplicates("dish_id").head(n).reset_index(drop=True)
    food = lambda u: re.sub(r"\d+ g ", "", u).split(" and ")[0]
    c = c.sort_values("gap").drop_duplicates("dish_id"); seen, keep = {food(old.uses)}, []
    for i, r in c.iterrows():
        if food(r.uses) not in seen:
            seen.add(food(r.uses)); keep.append(i)
    return c[~c.index.duplicated()].loc[[i for i in dict.fromkeys(keep)]].head(n).reset_index(drop=True)


def apply_swap(plan, row, new):
    plan = plan.copy()
    for c in plan.columns:
        plan.at[row, c] = new[c]
    return plan
