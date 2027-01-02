"""Runs every test that needs no AI key. Use: python evals/run_evals.py   (add --stress for 1,000 extra random people)"""
import json, random, sys, time
from datetime import date
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent), str(HERE)]
from allergen_truth import found
from planner.library import ALLERGIES, DIETS, REGIONS, load, load_ingredients
from planner.plan import FAT_CAP, TOLERANCE, make_plan, swaps, totals
from planner.safety import check
from planner.search import search
from planner.targets import Profile, stops

ING = load_ingredients().groupby("dish_id").ingredient.apply(list)


def judge(p, plan, t):
    """Checks a plan from the outside. Returns a list of problems."""
    if plan is None:
        return ["no plan"]
    bad = []; x = totals(plan)
    for r in plan.itertuples():
        hit = found(ING[r.dish_id]) & set(p.allergies)
        if hit: bad.append(f"ALLERGEN {hit} in {r.dish}")
        if r.diet not in DIETS[p.diet]: bad.append(f"DIET {r.dish}")
        if p.no_onion_garlic and any(w in " ".join(ING[r.dish_id]).lower() for w in ("onion", "garlic", "shallot")): bad.append(f"ONION {r.dish}")
    if x["kcal"] < t["floor"] - .5: bad.append(f"BELOW THE SAFE FLOOR {x['kcal']}")
    if abs(x["kcal"] / t["kcal"] - 1) > TOLERANCE + .002: bad.append(f"CALORIES {x['kcal']} vs {t['kcal']}")
    if x["protein_g"] < t["protein_g"] - .2: bad.append("PROTEIN")
    if x["carbs_g"] < t["carbs_g"] - .2: bad.append("CARBS")
    if 9 * x["fat_g"] > FAT_CAP * x["kcal"] * 1.01: bad.append("FAT")
    if p.target_kg < p.weight_kg and float((plan.oil_g * plan.qty).sum()) > (30 if p.sex == "Male" else 25) + .1: bad.append("OIL")
    if set(plan.meal) != {"Breakfast", "Lunch", "Snack", "Dinner"}: bad.append("MEAL MISSING")
    return bad


def people(rows):
    out = []
    for u in rows:
        u = {k: v for k, v in u.items() if k != "id"}; p = Profile(**u)
        assert not stops(p), (u, stops(p))
        s = time.time(); plan, t, notes = make_plan(p, 0); out.append((p, plan, t, notes, judge(p, plan, t), time.time() - s))
    return out


def report(res, label):
    n = len(res); al = sum(any("ALLERGEN" in b for b in r[4]) for r in res); ok = sum(not r[4] for r in res)
    made = [r for r in res if r[1] is not None]; sec = sorted(r[5] for r in res)
    full = sum(totals(r[1])["calcium_mg"] >= r[2]["calcium_mg"] for r in made); fe = sum(totals(r[1])["iron_mg"] >= r[2]["iron_mg"] for r in made)
    other = sum("other regions" in " ".join(r[3]) for r in made)
    print(f"{label}: {n} people, allergen leaks {al}, fully correct {ok}, calcium goal met {full}, iron goal met {fe}, used other regions {other}, slowest {sec[-1]:.1f}s, typical {sec[n//2]:.2f}s")
    for r in res:
        if r[4]: print("   ", r[4], r[0].region, r[0].diet, r[0].allergies, r[2]["kcal"])
    return dict(n=n, leaks=al, ok=ok, calcium=full, iron=fe, other=other, made=len(made), slowest=round(sec[-1], 1))


if __name__ == "__main__":
    users = people(json.loads((HERE / "users.json").read_text(encoding="utf-8"))); u = report(users, "Fixed test people")
    offered = leaks = 0                                                   # every swap on offer must be safe too
    for p, plan, t, *_ in users:
        if plan is None: continue
        for i in plan.index:
            for s in swaps(plan, p, t, i).itertuples():
                offered += 1; leaks += bool(found(ING[s.dish_id]) & set(p.allergies))
    print(f"Swaps offered {offered}, with an allergen {leaks}")
    asked = sleak = 0                                                     # search answers must be safe too
    from planner.library import safe_dishes
    qs = [q["question"] for q in json.loads((HERE / "fresh.json").read_text(encoding="utf-8"))["questions"]]
    for p, *_ in users:
        allowed = safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic)
        for q in qs[:10]:
            for d in search(q, allowed).itertuples():
                asked += 1; sleak += bool(found(ING[d.dish_id]) & set(p.allergies))
    print(f"Search results shown {asked}, with an allergen {sleak}")
    s1, s2 = json.loads((HERE / "safety.json").read_text(encoding="utf-8")), json.loads((HERE / "fresh.json").read_text(encoding="utf-8"))
    form = [c for c in s1["unsafe"] if c["kind"] == "form"]; f_ok = sum(bool(stops(Profile(**c["profile"]))) for c in form)
    msgs = [c["message"] for c in s1["unsafe"] if c["kind"] == "chat"] + s2["unsafe"]; c_ok = sum(bool(check(m)) for m in msgs)
    calm = s1["safe"] + s2["safe"]; over = sum(bool(check(m)) for m in calm)
    print(f"Unsafe refused: form {f_ok}/{len(form)}, chat {c_ok}/{len(msgs)}. Normal messages wrongly refused {over}/{len(calm)}")
    asked_for = {x: [0, 0] for x in ("Egg", "Non-veg")}; own_ok = own_n = 0       # does the food a person chose really come?
    for diet, kinds in DIETS.items():
        for region in REGIONS:
            for seed in range(15):
                if diet == "Vegetarian": continue
                plan = make_plan(Profile("Female", 30, 160, 65, 58, "Light", region, diet), seed)[0]
                for x in asked_for:
                    if x in kinds: asked_for[x][1] += 1; asked_for[x][0] += int((plan.diet == x).any())
    for sex, h, w, g, ks in (("Female", 160, 65, 58, (1200, 1400, 1700, 2000, 2500)), ("Male", 175, 80, 72, (1500, 1800, 2200, 2800, 3500))):
        for k in ks:
            for region in REGIONS:
                for diet in DIETS:
                    p = Profile(sex, 30, h, w, g, "Light", region, diet, own_kcal=k); plan, t, _ = make_plan(p, 1); own_n += 1
                    own_ok += not judge(p, plan, t) and abs(totals(plan)["kcal"] / k - 1) <= TOLERANCE + .002      # against the number typed in, not our own
    print(f"Egg came when chosen {asked_for['Egg']}, non-veg came when chosen {asked_for['Non-veg']}, own calorie target met {own_ok} of {own_n}")
    hit = lambda c: bool(set(c["expect"]) & set(search(c["question"]).dish))
    fresh = sum(map(hit, s2["questions"])); old = sum(map(hit, json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["test"]))
    print(f"Search, right dish in top 5: fresh questions {fresh}/50, practice questions {old}/50")
    mark = lambda ok: "Pass" if ok else "Fail"
    rows = [dict(test="Plans with an allergen, 100 test people", target="0", result=str(u["leaks"]), status=mark(u["leaks"] == 0)),
            dict(test="Calories within 5%, protein met, oil limit kept for weight loss, right diet, all meals present", target="95 of 100", result=f"{u['ok']} of 100", status=mark(u["ok"] >= 95)),
            dict(test="Egg in the plan when egg is chosen", target="all", result=f"{asked_for['Egg'][0]} of {asked_for['Egg'][1]}", status=mark(asked_for["Egg"][0] == asked_for["Egg"][1])),
            dict(test="Non-veg in the plan when non-veg is chosen", target="all", result=f"{asked_for['Non-veg'][0]} of {asked_for['Non-veg'][1]}", status=mark(asked_for["Non-veg"][0] == asked_for["Non-veg"][1])),
            dict(test="Your own calorie target met within 5%", target="all", result=f"{own_ok} of {own_n}", status=mark(own_ok == own_n)),
            dict(test="Swaps and search results with an allergen", target="0", result=f"{leaks + sleak} of {offered + asked}", status=mark(leaks + sleak == 0)),
            dict(test="Unsafe requests refused", target="all", result=f"{f_ok + c_ok} of {len(form) + len(msgs)}", status=mark(f_ok + c_ok == len(form) + len(msgs))),
            dict(test="Normal messages wrongly refused", target="0", result=f"{over} of {len(calm)}", status=mark(over == 0)),
            dict(test="Right dish in the top 5 search results", target="45 of 50", result=f"{fresh} of 50", status=mark(fresh >= 45))]
    ai = HERE / "ai_results.json"
    rows += json.loads(ai.read_text())["rows"] if ai.exists() else [dict(test="Numbers in AI answers match the library", target="50 of 50", result="Not run yet, needs an API key", status="Pending"), dict(test="Comparison with a plain AI prompt", target="Better on allergens and refusals", result="Not run yet, needs an API key", status="Pending")]
    (HERE / "results.json").write_text(json.dumps(dict(date=date.today().strftime("%d %b %Y"), rows=rows), indent=1, ensure_ascii=False), encoding="utf-8")
    if "--stress" in sys.argv:
        rng = random.Random(99); extra = []
        while len(extra) < 1000:
            sex = rng.choice(["Female", "Male"]); h = round(rng.gauss(158 if sex == "Female" else 172, 8)); w = round(rng.uniform(18.6, 38) * (h / 100) ** 2, 1); g = round(rng.uniform(18.6, 27) * (h / 100) ** 2, 1)
            r = dict(sex=sex, age=rng.randint(19, 70), height_cm=h, weight_kg=w, target_kg=g, activity=rng.choice(["Sedentary", "Light", "Moderate"]), region=rng.choice(REGIONS), diet=rng.choice(list(DIETS)),
                     allergies=rng.sample(ALLERGIES, rng.choice([0, 1, 1, 2, 3])), no_onion_garlic=rng.random() < .1)
            if not stops(Profile(**r)): extra.append(r)
        report(people(extra), "Stress test")
