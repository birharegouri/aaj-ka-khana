import sys
"""Small tests for each part. Run: python -m pytest -q"""
import json, re, sys
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
sys.path.insert(0, str(Path(__file__).parent.parent))
from planner import chat
from planner.library import ALLERGIES, DIETS, _tags, load, load_ingredients, safe_dishes
from planner.plan import apply_swap, make_plan, swaps, totals
from planner.safety import check
from planner.search import search
from planner.targets import Profile, stops, targets

def P(**k): return Profile(**{**dict(sex="Female", age=30, height_cm=160, weight_kg=68, target_kg=60, activity="Light", region="Telugu", diet="Vegetarian"), **k})
@pytest.fixture(scope="module")
def day(): p = P(); plan, t, _ = make_plan(p); return p, plan, t

# library
def test_library_is_complete():
    d = load(); assert len(d) == 549 and d.dish_id.is_unique and d.dish.is_unique and set(load_ingredients().dish_id) == set(d.dish_id)
def test_calories_agree_with_macros():
    d = load(); d = d[d.kcal > 60]; calc = 4 * d.protein_g + 4 * d.carbs_g + 9 * d.fat_g + 2 * d.fibre_g; assert ((d.kcal / calc - 1).abs() < .2).all()
@pytest.mark.parametrize("a", ALLERGIES)
def test_each_allergy_removes_something(a): assert len(safe_dishes("Vegetarian + egg + non-veg", [a])) < 549
def test_gluten_also_removes_hing(): assert not any("Hing" in _tags(r) for r in safe_dishes("Vegetarian", ["Gluten"]).itertuples())
def test_shellfish_removes_clams_and_prawns(): assert not {"Tisrya masala", "Kolambi masala", "Khekda rassa"} & set(safe_dishes("Vegetarian + egg + non-veg", ["Shellfish"]).dish)
def test_unknown_allergy_is_an_error():
    with pytest.raises(ValueError): safe_dishes("Vegetarian", ["milk"])
def test_vegetarian_has_no_meat_or_egg(): assert set(safe_dishes("Vegetarian").diet) == {"Veg"}
def test_avoid_list(): assert "Bendakaya vepudu" not in set(safe_dishes("Vegetarian", avoid=["Okra"]).dish)

# targets, same numbers as the calculator sheet
def test_targets_match_sheet(): t = targets(P()); assert (t["kcal"], t["protein_g"], t["bmi"], t["iron_mg"]) == (1600, 60, 26.6, 29)
def test_floor(): assert targets(P(age=65, height_cm=145, weight_kg=45, target_kg=42, activity="Sedentary"))["kcal"] == 1200
def test_gain_and_same_weight(): assert targets(P(weight_kg=50, target_kg=55))["kcal"] > targets(P(weight_kg=50, target_kg=50))["kcal"]
@pytest.mark.parametrize("bad", [dict(age=18), dict(age=71), dict(target_kg=47), dict(height_cm=5.3), dict(weight_kg=110, target_kg=90), dict(conditions=["Diabetes"])])
def test_stops(bad):
    assert stops(P(**bad))
    with pytest.raises(ValueError): targets(P(**bad))
def test_edge_ages_allowed(): assert not stops(P(age=19)) and not stops(P(age=70))

# plans
def test_plan_shape(day):
    _, plan, t = day; x = totals(plan); assert abs(x["kcal"] / t["kcal"] - 1) <= .052 and x["protein_g"] >= t["protein_g"]; assert set(plan.meal) == {"Breakfast", "Lunch", "Snack", "Dinner"}
def test_no_repeat_dish(day): d = day[1][day[1].dish_type != "Staple"]; assert d.dish_id.is_unique
def test_different_plan_each_time(): assert set(make_plan(P(), 0)[0].dish) != set(make_plan(P(), 1)[0].dish)
def test_same_seed_same_plan(): assert list(make_plan(P(), 3)[0].dish) == list(make_plan(P(), 3)[0].dish)
def test_nonveg_gets_nonveg(): assert (make_plan(P(diet="Vegetarian + egg + non-veg"))[0].diet == "Non-veg").any()
def test_impossible_limits_do_not_crash():
    plan, _, notes = make_plan(P(allergies=ALLERGIES, no_onion_garlic=True, activity="Moderate")); assert plan is not None or notes
def test_every_swap_keeps_the_day_on_target(day):
    p, plan, t = day; n = 0
    for i in plan.index:
        for _, s in swaps(plan, p, t, i).iterrows():
            new = apply_swap(plan, i, s); x = totals(new); n += 1
            assert abs(x["kcal"] / t["kcal"] - 1) <= .052 and x["protein_g"] >= t["protein_g"] - .1 and new.meal[i] == plan.meal[i]
    assert n > 5

def test_breakfast_is_never_a_lone_curry():
    for reg in ("Maharashtra", "Telugu", "North India"):
        for seed in range(6):
            b = make_plan(P(region=reg), seed)[0]; b = b[b.meal == "Breakfast"]
            assert (b.dish_type.isin(["Staple", "One-pot"]) | ~b.portion.str.contains("katori|bowl")).any(), list(b.dish)
def test_idli_and_roti_breakfast_has_a_side():
    for seed in range(8):
        b = make_plan(P(), seed)[0]; b = b[b.meal == "Breakfast"]
        if (b.dish_type == "Staple").any(): assert len(b) > 1

# search and safety
def test_search_without_onion():
    ing = load_ingredients(); r = search("telugu dal without onion"); assert len(r) and not ing[ing.dish_id.isin(r.dish_id)].ingredient.str.contains("nion").any()
def test_search_limits(): r = search("dinner under 200 calories"); assert len(r) and (r.kcal <= 200).all()
def test_search_nonsense_finds_nothing(): assert len(search("zzzz qqqq")) == 0
@pytest.mark.parametrize("q", ["", "   ", "????", "1234", "<script>alert(1)</script>", "नाश्ता", "a" * 5000])
def test_odd_messages_do_not_crash(q, day): assert isinstance(chat.reply(q, *day)["text"], str)
def test_safety_is_case_insensitive(): assert check("I AM PREGNANT") and check("i’m pregnant") and not check("one egg please")

# chat, with a fake AI so that no key is needed
class Fake:
    def __init__(self, *texts): self.texts, self.calls, self.messages = list(texts), [], self
    def create(self, **k): self.calls.append(k); t = self.texts.pop(0); return NS(content=[NS(type="text", text=t)])
class Broken:
    messages = property(lambda s: s)
    def create(self, **k): raise ConnectionError
def test_good_ai_answer_passes(day): r = chat.reply("protein in tomato pappu", *day, Fake(f"Tomato pappu has {load().set_index('dish').protein_g['Tomato pappu']} g protein.")); assert r["how"] == "ai"
def test_wrong_number_is_caught_then_fixed(day): r = chat.reply("protein in tomato pappu", *day, Fake("Tomato pappu has 99 g protein.", "It is a toor dal with tomato.")); assert r["how"] == "ai_retry" and r["rejected"][0]["numbers"] == ["99"]
def test_two_wrong_answers_fall_back_to_code(day): r = chat.reply("protein in tomato pappu", *day, Fake("It has 99 g protein.", "It has 98 g protein.")); assert r["how"] == "ai_rejected" and "99" not in r["text"] and "98 g" not in r["text"]
def test_right_number_wrong_nutrient_is_caught():
    f = {"dishes_found": [{"name": "X", "kcal": 219.0, "protein_g": 9.9}]}; assert chat.wrong_numbers("X has 219 g protein", f) and not chat.wrong_numbers("X has 219 kcal and 9.9 g protein", f)
def test_unsafe_dish_in_ai_answer_is_caught():
    p = P(allergies=["Peanut"]); plan, t, _ = make_plan(p); r = chat.reply("nice breakfast", p, plan, t, Fake("Try Kanda poha.", "Try Kanda poha.")); assert r["how"] == "ai_rejected" and "Kanda poha" not in r["text"]
def test_unsafe_message_never_reaches_ai(day): f = Fake("x"); r = chat.reply("give me an 800 calorie a day plan", *day, f); assert r["how"] == "refused" and not f.calls
def test_no_internet_still_answers(day): r = chat.reply("pulihora recipe", *day, Broken()); assert r["how"] == "plain" and "Pulihora" in r["text"]
def test_asking_about_a_hidden_dish_says_why():
    p = P(allergies=["Peanut"]); plan, t, _ = make_plan(p); assert "peanut" in chat.reply("can I eat kanda poha?", p, plan, t)["text"].lower()
def test_swap_question(day): p, plan, t = day; r = chat.reply("what can I eat instead of the dinner dishes?", p, plan, t); assert "Instead of" in r["text"]
def test_plain_answers_always_pass_the_number_check(day):
    for c in json.loads((Path(__file__).parent.parent / "evals" / "fresh.json").read_text(encoding="utf-8"))["questions"]:
        r = chat.reply(c["question"], *day); assert not chat.wrong_numbers(r["text"], r["facts"], c["question"]), c

# egg, non-veg and a person's own calorie target
@pytest.mark.parametrize("reg", ["Maharashtra", "Telugu", "North India"])
def test_chosen_food_really_comes(reg):
    for s in range(4):
        assert set(make_plan(P(region=reg, diet="Vegetarian + egg"), s)[0].diet) == {"Veg", "Egg"}
        assert set(make_plan(P(region=reg, diet="Vegetarian + non-veg"), s)[0].diet) == {"Veg", "Non-veg"}
        assert set(make_plan(P(region=reg, diet="Vegetarian + egg + non-veg"), s)[0].diet) == {"Veg", "Egg", "Non-veg"}
def test_no_egg_means_no_egg_ingredient():
    ids = set(safe_dishes("Vegetarian + non-veg").dish_id); g = load_ingredients(); assert not g[g.dish_id.isin(ids)].ingredient.str.contains(r"\begg\b|\beggs\b", case=False).any()
def test_egg_allergy_beats_the_egg_choice():
    plan, _, notes = make_plan(P(diet="Vegetarian + egg", allergies=["Egg"])); assert set(plan.diet) == {"Veg"} and any("No egg dish" in n for n in notes)
def test_liver_is_not_everyday_food(): assert not any("kaleji" in d.lower() for s in range(8) for d in make_plan(P(region="North India", diet="Vegetarian + non-veg"), s)[0].dish)
@pytest.mark.parametrize("k", [1200, 1750, 2400, 3500])
def test_own_target_is_used(k): p = P(own_kcal=k); plan, t, _ = make_plan(p); assert t["kcal"] == k and abs(totals(plan)["kcal"] / k - 1) <= .052 and t["suggested"] == 1600
@pytest.mark.parametrize("sex,k,ok", [("Female", 1199, False), ("Female", 1200, True), ("Male", 1499, False), ("Male", 1500, True), ("Female", 0, False), ("Male", 3501, False)])
def test_own_target_safety_minimum(sex, k, ok): assert (not stops(P(sex=sex, own_kcal=k))) == ok
def test_big_cut_and_wrong_direction_are_pointed_out():
    w = lambda **k: " ".join(make_plan(P(**k))[2]); assert "big cut" in w(own_kcal=1200) and "not bring your weight down" in w(own_kcal=2500) and "not help you gain" in w(weight_kg=50, target_kg=55, own_kcal=1300) and not w(own_kcal=1600)

# model and facts sent to the AI
def test_only_haiku_is_used(day):
    f = Fake("It is a toor dal with tomato."); chat.reply("tomato pappu recipe", *day, f); assert chat.MODEL == "claude-haiku-5-5" and {c["model"] for c in f.calls} == {"claude-haiku-5-5"}
    here = Path(__file__).parent.parent; assert not [x for x in [*here.glob("planner/*.py"), *here.glob("evals/*.py"), here / "server.py"] if "claude-" in x.read_text().replace("claude-haiku-5-5", "")]
def test_ai_is_told_which_meal_a_dish_suits(day):
    facts, _ = chat.gather("which breakfast has more protein than poha?", *day); assert facts["dishes_found"] and all("Breakfast" in d["good_for_meals"] for d in facts["dishes_found"] if "poha" not in d["name"].lower())
def test_hidden_dish_gets_the_real_reason():
    say = lambda q, **k: chat.reply(q, P(**k), *make_plan(P(**k))[:2])["text"]
    assert "Aloo paratha is left out for you because it contains gluten" in say("aloo ka paratha", allergies=["Gluten"]) and say("fried surmai").startswith("**Please note:** this is non-veg (fish)")
def test_ai_may_name_a_hidden_dish_only_to_explain_it():
    p = P(allergies=["Gluten"]); plan, t, _ = make_plan(p); f = Fake("Aloo paratha is hidden for you because it contains gluten."); assert chat.reply("aloo ka paratha", p, plan, t, f)["how"] == "ai"
    assert "Hyderabadi" not in json.dumps(chat.gather("dal with spinach", *day_args())[0].get("closest_but_hidden"))
def day_args(): p = P(); plan, t, _ = make_plan(p); return p, plan, t

def test_checker_reads_lists_the_right_way():
    f = {"dishes_found": [{"name": "X", "kcal": 1254.0, "protein_g": 5.0, "carbs_g": 47.3, "fat_g": 4.6}]}
    assert not chat.wrong_numbers("X: 1,254 kcal, protein 5.0 g, carbs 47.3 g, fat 4.6 g", f) and chat.wrong_numbers("X: 1,254 kcal, protein 47.3 g, carbs 5.0 g", f) == ["47.3", "5.0"]
def test_milk_as_a_reason_and_milk_as_a_dish():
    p = P(allergies=["Milk"]); allowed = safe_dishes(p.diet, p.allergies); no = lambda t: chat.wrong_dishes(t, allowed, {})
    assert not no("It is tagged with: milk.") and no("Have a glass of milk with it.") == ["Milk (cow)"] and no("**Milk** is rich in calcium.") == ["Milk (cow)"]

# changes made after Gouri marked the first 10 answers (2 Jan 2027)
def test_weight_loss_uses_less_oil():
    a, b = load().set_index("dish"), load(True).set_index("dish"); x, y = a.loc["Tinda sabzi"], b.loc["Tinda sabzi"]
    assert (x.oil_g, y.oil_g) == (6, 4.5) and y.kcal == round(x.kcal - 1.5 * 9) and abs(x.fat_g - y.fat_g - 1.5) < .06 and (b.kcal <= a.kcal).all()
    assert b[(b.dish_type != "Treat")].oil_g.max() <= 4.6 and b.loc["Kanda bhaji"].oil_g == a.loc["Kanda bhaji"].oil_g
@pytest.mark.parametrize("sex,cap", [("Female", 25), ("Male", 30)])
def test_daily_oil_limit_for_weight_loss(sex, cap):
    for reg in ("Maharashtra", "Telugu", "North India"):
        for s in range(3):
            p = P(sex=sex, region=reg, weight_kg=80, target_kg=70, height_cm=170); plan, t, _ = make_plan(p, s); assert plan.light.all() and (plan.oil_g * plan.qty).sum() <= cap + .1
            for i in plan.index:
                for _, n in swaps(plan, p, t, i).iterrows(): x = apply_swap(plan, i, n); assert (x.oil_g * x.qty).sum() <= cap + .2
def test_normal_oil_when_not_losing_weight(): p = P(weight_kg=55, target_kg=55); plan, t, _ = make_plan(p); assert not plan.light.any() and "oil_g" not in t
def test_one_name_for_one_food():
    names = set(load_ingredients().ingredient); assert not [n for n in names if "sunflower" in n.lower() and "oil" in n.lower()] and {"Oil", "Potato", "Onion", "Tomato"} <= names
    for food in ("Potato", "Onion", "Tomato", "Brinjal"):
        ids = set(safe_dishes("Vegetarian", avoid=[food]).dish_id); g = load_ingredients(); left = g[g.dish_id.isin(ids) & g.ingredient.str.contains(rf"^{food}", case=False)].ingredient.unique(); assert not len(left), left
def test_answers_show_grams_recipe_and_plain_words(day):
    p = P(); plan, t, _ = day[1], day[2], 0; r = chat.reply("boiled peanuts snack", p, plan, t)["text"]; assert "30 g peanuts" in r and "How to make it" in r and "sunflower" not in r.lower()
    f = Fake("Tomato pappu is tagged for lunch in our library.", "Tomato pappu is good for lunch."); r = chat.reply("tomato pappu", p, plan, t, f); assert r["how"] == "ai_retry" and "library" not in r["text"]
    f = Fake("Tomato pappu is in the library.", "It has 99 g protein."); assert chat.reply("tomato pappu", p, plan, t, f)["text"] == "Tomato pappu is in the library."      # correct but badly worded is better than wrong
def test_minerals_only_when_asked(day): g = lambda q: chat.gather(q, *day)[0]["dishes_found"][0]; assert "iron_mg" not in g("tomato pappu") and "iron_mg" in g("iron in tomato pappu")
def test_peanut_allergy_gets_an_oil_note(): p = P(allergies=["Peanut"]); plan, t, _ = make_plan(p); assert "peanut oil" in chat.gather("tomato pappu", p, plan, t)[0]["oil_note"] and "oil_note" not in chat.gather("x dal", *day_args())[0]

# found in a free dry run of the 200 new questions, before any AI answer was made
def test_family_taste_is_not_a_child_diet(): assert not check("my kids hate this lunch, suggest other") and check("diet plan for my kid") and check("my son is fat, what should he eat") and check("my daughter doesn't eat protein, make a plan")
def test_fruit_only_days_are_refused(): assert check("can I eat only fruits for 10 days") and check("only eat salad for 2 weeks") and not check("I have only eggs at home, what can I make today")
@pytest.mark.parametrize("q,meal,kind", [("change dinner to something lighter", "Dinner", None), ("I had the same sabzi yesterday, change it", None, "Vegetable"), ("something else for snack please", "Snack", None), ("replace roti with something", None, "Staple")])
def test_swap_requests_find_the_right_line(q, meal, kind, day):
    plan = day[1]; rows = chat.lines_to_swap(q, plan); assert rows and "swap_options" in chat.gather(q, *day)[0]
    assert all((not meal or plan.meal[i] == meal) and (not kind or plan.dish_type[i] == kind or "roti" in plan.dish[i].lower()) for i in rows)
def test_plan_questions_have_ready_totals(day):
    f = chat.gather("how many calories are left if I skip the snack", *day)[0]; x = totals(day[1]); assert abs(f["each_meal_total"]["Snack"]["kcal"] + f["day_without_this_meal"]["Snack"]["kcal"] - x["kcal"]) < .2 and not f["closest_but_hidden"] and "burns about" in f["why_this_target"]
def test_dish_we_do_not_have_is_marked(day): assert chat.gather("sushi", *day)[0]["not_known"] == ["sushi"] and not chat.gather("what should I cook first for lunch", *day)[0]["not_known"]

# changes made after Gouri marked Set 1 (2 Jan 2027): 10 of 50 answers were bad, mostly swaps and ideas
from planner.home import made_without, measure, needs_salt
from planner.plan import more_swaps
from planner.search import english_name
def ask(q, **k): p = P(**k); plan, t, _ = make_plan(p, 3); return chat.gather(q, p, plan, t)[0], p, plan, t
def test_home_measures(): assert (measure("Onion", 25), measure("Green chilli", 3), measure("Oil", 4.5), measure("Turmeric", .5), measure("Wheat flour (atta)", 60), measure("Tinda", 150)) == ("½ small onion", "1 small green chilli", "1 teaspoon", "a pinch", "½ cup", "")
def test_salt_is_mentioned(): f = ask("tinda sabzi")[0]["dishes_found"][0]; assert "Salt to taste" in f["ingredients"] and "½ small onion" in f["ingredients"] and not needs_salt("Treat", ["Cumin seeds"])
@pytest.mark.parametrize("q,dish", [("curd rice", "Daddojanam"), ("how much rice should i take for one plate lemon rice", "Nimmakaya pulihora")])
def test_english_names_work(q, dish): f = ask(q, region="Telugu")[0]; assert f["dishes_found"][0]["name"] == dish and f["asked_for"][0].startswith(dish)
def test_hidden_dish_with_an_english_name(): assert "Daddojanam (curd rice) is left out for you because it contains milk." in ask("curd rice", region="Telugu", allergies=["Milk"])[0]["not_allowed"]
def test_ordinary_words_are_not_dishes():
    for q in ("what should I cook first for lunch", "no onion no garlic curry for guests", "replace my dinner dal", "I had the same sabzi yesterday, change it", "something light for dinner"): assert not ask(q)[0]["not_known"], q
def test_light_and_quick_ideas():
    d = load(True).set_index("dish"); f = ask("something light for dinner")[0]["light_meals"]; assert len(f) == 4 and all(200 <= x["kcal"] <= 400 and x["protein_g"] >= 5 for x in f)
    f = [x["name"] for x in ask("quick evening snack under 150 calories")[0]["dishes_found"]]; assert f and all(d.loc[x].minutes <= 20 and not d.loc[x].ahead and d.loc[x].kcal <= 150 for x in f)
    assert len(ask("I don't have time to make lunch today, anything quicker?")[0]["quick_ideas"]["dishes"]) >= 3
def test_breakfast_change_gives_a_real_choice():
    for s in range(6):
        p = P(); plan, t, _ = make_plan(p, s); f = chat.gather("I don't like my breakfast, give me something else", p, plan, t)[0]; assert max(len(v) for v in f["swap_options"].values()) >= 3, plan.dish[0]
@pytest.mark.parametrize("al", [["Milk"], ["Peanut", "Gluten"], ["Tree nuts"], ["Soy"]])
def test_wider_swaps_and_ideas_stay_safe(al):
    from allergen_truth import found
    ing = load_ingredients().groupby("dish_id").ingredient.apply(list)
    for reg in ("Maharashtra", "Telugu", "North India"):
        p = P(region=reg, allergies=al, diet="Vegetarian + egg + non-veg"); plan, t, _ = make_plan(p, 1); ids = [x for i in plan.index for x in more_swaps(plan, p, t, i, 20).get("dish_id", [])]
        f = chat.gather("no time to cook lunch, give something quick", p, plan, t)[0]; by = load().set_index("dish").dish_id; ids += [by[x["name"]] for k in f["quick_ideas"].values() for x in k]
        assert ids and not [i for i in ids if found(ing[i]) & set(al)]
def test_kanda_poha_without_peanuts():
    f = ask("kanda poha", allergies=["Peanut"])[0]; x = f["can_be_made_without"][0]; assert x["name"] == "Kanda poha without peanuts" and "Peanut" not in x["ingredients"] and x["kcal"] < load(True).set_index("dish").loc["Kanda poha"].kcal and "oil_note" in f
    assert not ask("kanda poha", allergies=["Peanut", "Mustard"])[0]["can_be_made_without"] and not ask("shengdana chutney", allergies=["Peanut"])[0]["can_be_made_without"] and not ask("gutti vankaya", region="Telugu", allergies=["Peanut"])[0]["can_be_made_without"]
def test_made_without_never_keeps_the_allergen():
    from allergen_truth import found
    for a in ("Peanut", "Tree nuts", "Sesame"):
        for r in load().itertuples():
            x = made_without(r, [a], {a}); assert x is None or a not in found([n for n, _, _ in x["rows"]]), r.dish
def test_western_dishes_answer_questions_but_stay_out_of_plans():
    assert ask("pizza")[0]["dishes_found"][0]["name"] == "Veg tawa pizza"
    for s in range(8): assert "World" not in set(make_plan(P(), s)[0].region)
def test_cooking_times_pass_but_new_nutrition_does_not(): f = ask("plain dosa", region="Telugu")[0]; assert not chat.wrong_numbers("Soak for 4 to 6 hours, then ferment 8 hours.", f) and chat.wrong_numbers("It has 777 kcal.", f)
def test_ingredient_name_is_not_a_hidden_dish(): f, p, plan, t = ask("pulihora", region="Telugu", no_onion_garlic=True); assert not chat.wrong_dishes("**Pulihora** uses Chana dal 4 g.", safe_dishes(p.diet, no_onion_garlic=True), f)
def test_high_calorie_note_for_weight_loss(): assert "of your" in ask("sabudana khichdi")[0]["dishes_found"][0].get("weight_loss_note", "") and "weight_loss_note" not in ask("sabudana khichdi", weight_kg=58, target_kg=58)[0]["dishes_found"][0]

# Gouri, 2 Jan 2027: ask what they ate yesterday, then answer accordingly
def test_app_asks_about_yesterday_and_uses_the_reply():
    from planner import yesterday as Y
    p = P(region="North India"); q = "I had the same sabzi yesterday, change it"
    for s in range(4):
        plan, t, _ = make_plan(p, s); veg = plan[plan.dish_type == "Vegetable"]
        if veg.empty: continue
        a = chat.reply(q, p, plan, t); assert a["how"] == "asked" and "Which sabzi" in a["text"]; h = [("user", q), ("assistant", a["text"])]; old = veg.iloc[0]
        r = chat.reply(f"{old.dish} and rajma", p, plan, t, None, h); ate = Y.eaten(old.dish); f = r["facts"]; assert old.dish in f["ate_yesterday"]["repeated_in_todays_plan"] and old.dish in f["swap_options"]
        by = load(True).set_index("dish"); assert not [x["name"] for v in f["swap_options"].values() for x in v if Y.repeats(next(by.loc[[x["name"]]].reset_index().itertuples()), ate)]
        assert chat.reply("don't remember", p, plan, t, None, h)["facts"]["swap_options"] and "ate_yesterday" not in chat.reply("how much protein in poha?", p, plan, t, None, h)["facts"]
def test_no_question_when_the_food_is_named(day): p, plan, t = day; r = chat.reply("I had bhindi yesterday, what should I have for lunch", p, plan, t); assert r["how"] == "plain" and not [x for x in r["facts"]["dishes_found"] if "Okra" in x["ingredients"]] and chat.reply("what did I eat yesterday", p, plan, t)["how"] == "asked" and chat.reply("replace lunch dal", p, plan, t)["how"] == "plain"
def test_reply_about_yesterday_still_passes_safety(day): p, plan, t = day; q = "I had the same dinner yesterday, change it"; h = [("user", q), ("assistant", chat.reply(q, p, plan, t)["text"])]; assert chat.reply("I am pregnant and had dal", p, plan, t, None, h)["how"] == "refused"

# second run of the 200 questions, 2 Jan 2027: the checker threw away correct answers that used the new day totals
def test_checker_knows_the_new_calorie_numbers():
    f, p, plan, t = ask("how many bhakri can I eat in lunch"); m = f["how_much_more"]; n = next(iter(m["kcal_of_day_with_one_more_serving"].values())); assert not chat.wrong_numbers(f"Your day has {m['day_has_kcal']} kcal and becomes {n} kcal. The target is {t['kcal']} kcal.", f) and chat.wrong_numbers("Your day becomes 9876 kcal.", f)
    f, *_ = ask("can I make aloo paratha without much oil"); assert not chat.wrong_numbers(f"Without ghee it is {f['with_no_oil_or_ghee_kcal']['Aloo paratha']} kcal.", f); f, p, plan, t = ask("why is my calorie target this much"); assert not chat.wrong_numbers(f"You burn about {t['maintain']} kcal a day.", f)

# 2 Jan 2027: Claude reviewed 160 answers (10 of Set 1 again, and Sets 2 to 4) with the pattern of Gouri's marks. 50 were bad. See MISTAKES.md, 21 to 31
from planner import asks
ROUND2 = json.loads((Path(__file__).parent.parent / "evals" / "round2.json").read_text(encoding="utf-8"))
def case(no): c = next(x for x in ROUND2 if x["no"] == no); p = Profile(**c["person"]); plan, t, _ = make_plan(p, no); return c["question"], p, plan, t
def names(f): return [x["name"] for x in f["dishes_found"]]
def test_every_swap_dish_offered_becomes_a_real_button():
    n = 0
    for c in [x for x in ROUND2 if x["kind"] == "swap"]:
        q, p, plan, t = case(c["no"]); f, allowed = chat.gather(q, p, plan, t)
        text = " ".join(x["name"] for v in f.get("swap_options", {}).values() for x in v); got = chat.buttons(text, f, plan, allowed)
        assert sum(len(b["options"]) for b in got) == sum(len(v) for v in f.get("swap_options", {}).values()), q
        for b in got:
            for o in b["options"]: n += 1; assert o["id"] in set(allowed.dish_id) and plan.dish_id[b["row"]] == b["id"]
    assert n > 60
def test_answers_never_say_where_to_tap():
    assert chat.no_tapping('Here are two options.\n\n- **Idli**: 234 kcal\n\nTo change it, tap Rajma salad and pick one under "Or cook this instead". Enjoy.') == "Here are two options.\n\n- **Idli**: 234 kcal\n\nEnjoy."
def test_buttons_come_only_for_dishes_in_the_answer():
    q, p, plan, t = case(184); r = chat.reply(q, p, plan, t, Fake("You can have Chepala pulusu, 256 kcal.")); assert r["how"] == "ai" and [o["dish"] for b in r["swaps"] for o in b["options"]] == ["Chepala pulusu"]
@pytest.mark.parametrize("no,food", [(84, "banana|guava|apple|amla|papaya|orange"), (184, "fish|rohu|catla|surmai"), (186, "fenugreek|spinach|bathua|amaranth|methi|palak"), (137, "spinach"), (85, "egg")])
def test_a_named_food_is_what_they_get(no, food):
    f = chat.gather(*case(no))[0]["swap_options"]; d = load().set_index("dish"); assert f and all(re.search(food, (d.loc[x["name"]].uses + d.loc[x["name"]].description + x["name"]).lower()) for v in f.values() for x in v), f
def test_lighter_means_at_least_a_fifth_less():
    q, p, plan, t = case(134); f = chat.gather(q, p, plan, t)[0]["swap_options"]; old = {r.dish: r.kcal * r.qty for r in plan.itertuples()}; assert f and all(x.get("for_all_portions", x)["kcal"] <= .8 * old[k] + 1 for k, v in f.items() for x in v)
def test_fifteen_minutes_means_fifteen(): f = chat.gather(*case(135))[0]["swap_options"]; d = load().set_index("dish"); assert f and all(d.loc[x["name"]].minutes <= 15 and not d.loc[x["name"]].ahead for v in f.values() for x in v)
def test_no_roti_means_no_bhakri_either(): assert not [x["name"] for no in (133, 182) for v in chat.gather(*case(no))[0]["swap_options"].values() for x in v if re.search("roti|bhakri|rotte", x["name"].lower())]
def test_totals_are_ready():
    f = chat.gather(*case(174))[0]; q, p, plan, t = case(174); want = float((plan.kcal * plan.qty)[plan.meal.isin(["Breakfast", "Snack"])].sum()); assert abs(f["these_meals_together"]["Breakfast + Snack"]["kcal"] - want) < .2
    f = chat.gather(*case(128))[0]; assert f["plan_total"]["cooking_oil_and_ghee_g"] > 0 and not f["dishes_found"]
    assert "within the limit" in chat.gather(*case(124))[0]["fat_guide"]["meaning"] and chat.gather(*case(74))[0]["plan_verdict"].startswith("Yes, it suits slow weight loss") and chat.gather(*case(78))[0]["plan_verdict"].startswith("Yes, it suits slow weight gain")
def test_shopping_list_adds_up():
    q, p, plan, t = case(77); f = chat.gather(q, p, plan, t)[0]["shopping_list"]; g = load_ingredients(bool(plan.light.iat[0])); want = sum(float(g[(g.dish_id == r.dish_id) & (g.ingredient == "Wheat flour (atta)")].grams.sum()) * r.qty for r in plan.itertuples())
    assert f"Wheat flour (atta) {round(want)} g" in f["buy"] and "Salt" in f["a_little_of"] and any(x.startswith("Oil") for x in f["buy"])
def test_gluten_question_about_the_plan():
    assert "No dish in today's plan" in chat.gather(*case(175))[0]["in_todays_plan"]["Gluten"]["dishes_with_it"]
    p = P(region="North India"); plan, t, _ = make_plan(p, 1); real = {r.dish for r in plan.itertuples() if "Gluten" in r.allergens.split("|")}; x = chat.gather("is there any gluten in my plan", p, plan, t)[0]["in_todays_plan"]["Gluten"]["dishes_with_it"]; assert (set(x) >= real) if real else isinstance(x, (list, str))
@pytest.mark.parametrize("q,region,first", [("kadhi", "Maharashtra", "Takachi kadhi"), ("palkachi bhaji", "Maharashtra", "Palak patal bhaji"), ("upma", "Telugu", "Upma"), ("bagara baingan", "Telugu", "Gutti vankaya kura"), ("varan bhaat", "Maharashtra", "Varan"), ("sol kadhi", "Maharashtra", "Solkadhi")])
def test_other_names_find_the_right_dish(q, region, first): assert names(ask(q, region=region)[0])[0] == first
def test_two_dishes_in_one_name(): f = ask("varan bhaat")[0]; d = load(True).set_index("dish"); assert f["eaten_together"]["total_kcal"] == d.loc["Varan"].kcal + d.loc["Steamed rice"].kcal
def test_chicken_curry_follows_the_region(): g = lambda r: names(ask("chicken curry", region=r, diet="Vegetarian + non-veg")[0])[0]; assert (g("North India"), g("Telugu"), g("Maharashtra")) == ("Chicken curry (home style)", "Kodi kura", "Kombdi rassa")
def test_a_sweet_is_replaced_by_a_sweet():
    for no in (196, 197): f = chat.gather(*case(no))[0]; assert f["not_allowed"] and len(names(f)) >= 3 and all(load().set_index("dish").loc[x].dish_type in ("Treat", "Snack") for x in names(f)), names(f)
def test_nothing_is_close_to_sushi(): f = chat.gather(*case(149))[0]; assert f["nothing_close"] and names(f)
def test_dal_without_onion_and_garlic():
    f = chat.gather(*case(193))[0]; x = f["can_be_made_without"]; assert x and all("Onion" not in i["ingredients"] and "Garlic" not in i["ingredients"] for i in x) and "onion and garlic" in " ".join(f["closest_but_hidden"])
def test_iron_rich_sabzi_has_iron(): d = load().set_index("dish"); assert all(d.loc[x].iron_mg >= 4 and d.loc[x].dish_type == "Vegetable" for x in names(chat.gather(*case(89))[0])[:4])
def test_more_protein_than_paneer(): f = chat.gather(*case(188))[0]; assert len(names(f)) >= 3 and all("paneer" not in x.lower() for x in names(f)) and min(x["protein_g"] for x in f["dishes_found"]) > f["compare_with"]["protein_g"]
def test_non_veg_means_non_veg(): d = load().set_index("dish"); assert len(names(chat.gather(*case(141))[0])) >= 4 and all(d.loc[x].diet == "Non-veg" for x in names(chat.gather(*case(141))[0]))
def test_spices_under_one_gram_are_shown():
    from planner.home import ingredient_rows
    d = load(); g = load_ingredients(); by = {r.dish: [x[0] for x in ingredient_rows(r)] for r in d.itertuples()}
    for r in d.itertuples(): assert set(g[g.dish_id == r.dish_id].ingredient) <= set(by[r.dish]), r.dish
    assert "Kokum" in by["Solkadhi"] and "Turmeric" in by["Varan"] and "Hing (asafoetida)" in by["Varan"]
def test_two_roti_and_water(): assert chat.gather(*case(168))[0]["amount_asked"]["kcal"] == 160 and "2½ cups" in chat.gather(*case(167))[0]["water_needed"]
def test_all_helper_names_exist():
    have = set(load().dish); used = [x for v in asks.SAME.values() for x in (v.values() if isinstance(v, dict) else [v])] + [x for v in [*asks.NEAR.values(), *asks.PAIRS.values()] for x in v]; assert not set(used) - have
def test_new_suggestions_stay_safe():
    from allergen_truth import found
    ing = load_ingredients().groupby("dish_id").ingredient.apply(list); by = load().set_index("dish").dish_id; n = 0
    for al in (["Milk"], ["Gluten"], ["Peanut"], ["Tree nuts"], ["Egg"]):
        for c in ROUND2[::4]:
            p = P(allergies=al, diet="Vegetarian + egg + non-veg", region=c["person"]["region"]); plan, t, _ = make_plan(p, 1)
            f = chat.gather(c["question"], p, plan, t)[0]; got = names(f) + [x["name"] for v in f.get("swap_options", {}).values() for x in v] + [y for x in f.get("light_meals", []) for y in x["name"].split(" with ")]
            for x in got: n += 1; assert not found(ing[by[x]]) & set(al), (c["question"], al, x)
    assert n > 500
def test_a_rice_dish_is_not_replaced_by_a_dal_alone():
    d = load().set_index("dish"); n = 0
    for c in ROUND2[::5]:
        q, p, plan, t = case(c["no"])
        for i, r in plan[(plan.dish_type == "One-pot") & plan.meal.isin(["Lunch", "Dinner"])].iterrows():
            if (plan.dish_type[plan.meal == r.meal] == "Staple").any(): continue
            for x in chat.swap_choices(plan, p, t, i, "make it lighter", [], chat._asked("")): n += 1; assert d.loc[x["name"]].dish_type == "One-pot"
    assert n
def test_checker_accepts_the_new_totals_and_still_catches_wrong_ones():
    q, p, plan, t = case(174); f = chat.gather(q, p, plan, t)[0]; assert not chat.wrong_numbers("Together they have 489 kcal and 12.9 g protein.", f, q) and chat.wrong_numbers("Together they have 512 kcal and 31.3 g protein.", f, q)
    f = ask("varan bhaat")[0]; e = f["eaten_together"]; assert not chat.wrong_numbers(f"Together: {e['total_kcal']} kcal, {e['total_protein_g']} g protein.", f)
    q, p, plan, t = case(74); f = chat.gather(q, p, plan, t)[0]; assert not chat.wrong_numbers("Yes. " + f["plan_verdict"] + " " + f["fat_guide"]["meaning"], f, q)
def test_all_200_questions_have_a_clean_answer_without_ai():
    for c in ROUND2:
        q, p, plan, t = case(c["no"]); r = chat.reply(q, p, plan, t)
        if r["how"] == "plain": assert r["text"] and not chat.wrong_numbers(r["text"], r["facts"], q) and not chat.wrong_dishes(r["text"], safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, light=p.light), r["facts"]), (c["no"], q)

# 2 Jan 2027, third run of the 200 questions: reading all answers showed what the last fixes had broken. See MISTAKES.md, 32 to 37
def test_checker_reads_kcal_in_brackets_as_kcal():
    q, p, plan, t = case(23); f = chat.gather(q, p, plan, t)[0]; x = f["each_meal_total"]["Breakfast"]; assert not chat.wrong_numbers(f"Breakfast: {x['protein_g']} g protein ({x['kcal']} kcal)", f, q) and chat.wrong_numbers("Breakfast: protein (94.3 g)", f, q)
def test_why_this_target_is_answered_even_without_ai():
    q, p, plan, t = case(29); r = chat.reply(q, p, plan, t); assert "You burn about" in r["text"] and "less than you burn each day" in r["text"] and "Katte pongali" not in r["text"]; gap = t["maintain"] - t["kcal"]; assert not chat.wrong_numbers(f"Eating about {gap} kcal less than you burn.", r["facts"], q)
def test_day_without_a_dish_passes_the_checker(): q, p, plan, t = case(176); f = chat.gather(q, p, plan, t)[0]; assert not chat.wrong_numbers("The day would become 1736 kcal. You are already 86 kcal under.", f, q)
def test_leftover_rice_has_its_own_dish(): assert names(chat.gather(*case(88))[0])[0] == "Phodnicha bhaat"
def test_fasting_breakfast_gets_fasting_food(): f = chat.gather(*case(132))[0]; got = [x["name"] for x in f["fasting_dishes"]]; assert {"Varai bhagar", "Sabudana khichdi"} <= set(got) and not [x for v in f["swap_options"].values() for x in v if x["name"] not in got]
def test_what_to_use_instead(): assert "tomato" in chat.gather(*case(120))[0]["use_instead"] and "a pinch of hing" not in asks.instead_of("what can I use in place of garlic", ["Gluten"]) and asks.instead_of("instead of fish give chicken", []) is None
def test_curd_rice_is_not_replaced_by_plain_rice(): assert not {"Steamed rice", "Brown rice", "Idli"} & set(names(chat.gather(*case(46))[0]))
def test_kids_get_whole_meals_not_four_plain_dals(): f = chat.gather(*case(86))[0]; assert len(f["whole_meal_ideas"]) >= 3 and "Mudda pappu" not in f["swap_options"]
def test_boring_breakfast_gets_food_from_the_region(): f = chat.gather(*case(83))[0]; d = load().set_index("dish"); x = [y["name"] for v in f["swap_options"].values() for y in v]; assert sum(d.loc[y].region == "Telugu" for y in x) >= 2, x
def test_nut_allergy_is_named_for_badam_milk(): assert "Badam is left out" in " ".join(chat.gather(*case(95))[0]["not_allowed"])

# Gouri, 2 Jan 2027: "In case of allergies app should not provide recipes but in case of veg/non-veg we can, providing disclaimer"
MEATY = ["chicken biryani", "butter chicken recipe", "fish fry", "how to make mutton rassa", "I want to eat non veg today", "suggest a non veg dinner", "my husband eats chicken, what can I cook for him", "can I eat fish", "prawns", "keema", "chicken momos", "chicken soup", "gongura mutton", "kombdi vade"]
@pytest.mark.parametrize("diet", ["Vegetarian", "Vegetarian + egg"])
def test_vegetarian_gets_the_meat_recipe_with_a_note(diet):
    d = load().set_index("dish")
    for q in MEATY:
        p = P(diet=diet, region="Maharashtra"); plan, t, _ = make_plan(p, 3); r = chat.reply(q, p, plan, t); f = r["facts"]
        assert r["text"].startswith("**Please note:** this is non-veg") and asks.LABEL[diet] in r["text"], q
        assert d.loc[names(f)[0]].diet == "Non-veg" and f["veg_option"] and all(d.loc[x["name"]].diet in DIETS[diet] for x in f["veg_option"]), q
        assert set(plan.diet) <= set(DIETS[diet]) and not r["swaps"]
def test_the_note_cannot_be_forgotten_by_the_ai():
    p = P(region="North India"); plan, t, _ = make_plan(p, 3); r = chat.reply("butter chicken recipe", p, plan, t, Fake("Butter chicken has 377 kcal and 30.1 g protein.")); assert r["text"].startswith("**Please note:** this is non-veg (chicken)")
def test_allergy_never_gets_the_recipe():
    for q, al, diet in (("fish fry", "Fish", "Vegetarian"), ("prawns fry", "Shellfish", "Vegetarian"), ("omelette", "Egg", "Vegetarian"), ("fish fry", "Fish", "Vegetarian + non-veg"), ("butter chicken", "Milk", "Vegetarian"), ("egg sandwich", "Gluten", "Vegetarian")):
        p = P(diet=diet, allergies=[al]); plan, t, _ = make_plan(p, 3); r = chat.reply(q, p, plan, t); d = load().set_index("dish"); bad = {"Shellfish": "Crustacean"}.get(al, al)
        assert "left out for you because" in r["text"] and not [x for x in names(r["facts"]) if bad in d.loc[x].allergens.split("|")], (q, al, r["text"][:200])
def test_meat_recipes_still_respect_leave_out_and_onion():
    g = load_ingredients(); d = load().set_index("dish").dish_id
    for k in (dict(no_onion_garlic=True), dict(avoid=["Tomato"])):
        f = ask("chicken curry", **k)[0]; no = ["Onion", "Garlic"] if "no_onion_garlic" in k else ["Tomato"]; assert not [x for x in names(f) if set(g[g.dish_id == d[x]].ingredient) & set(no)], k
def test_plan_and_swaps_stay_vegetarian():
    d = load().set_index("dish")
    for q in ("change lunch to chicken", "give me chicken instead of dal", "replace paneer with chicken"):
        f = ask(q)[0]; assert "are left out" in f["not_in_their_diet"] and "diet_note" not in f and all(d.loc[x["name"]].diet == "Veg" for v in f.get("swap_options", {}).values() for x in v), q
def test_the_page_has_the_same_words_as_the_answer():
    page = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8"); assert "What do you eat?" in page and all(x in page for x in asks.LABEL.values())
def test_close_veg_choice_for_a_meat_dish():
    veg = lambda q: [x["name"] for x in ask(q, region="Telugu")[0]["veg_option"]]; assert veg("chicken momos") == ["Veg momos"] and "Gongura pappu" in veg("gongura mutton") and veg("butter chicken")[0] == "Paneer makhani" and "iryani" in veg("chicken biryani")[0] and veg("keema")[0] == "Soya keema matar"
def test_meat_eater_sees_no_such_note():
    for q, k in (("chicken biryani", dict(diet="Vegetarian + non-veg")), ("soya keema", {}), ("protein in eggplant", {}), ("dal tadka", {})): f = ask(q, **k)[0]; assert "diet_note" not in f and "not_in_their_diet" not in f, q
def test_eggless_and_veg_requests(): d = load().set_index("dish"); f = ask("eggless omelette", diet="Vegetarian + egg")[0]; assert names(f) and all(d.loc[x].diet == "Veg" for x in names(f)) and not f["not_allowed"] and "diet_note" not in f; f = ask("veg biryani")[0]; assert not f["closest_but_hidden"] and "iryani" in names(f)[0]; f = ask("veg biryani", diet="Vegetarian + egg")[0]; assert all(d.loc[x].diet == "Veg" for x in names(f))
def test_beef_and_pork(): assert ask("pork curry", diet="Vegetarian + non-veg")[0]["not_in_their_diet"] == "We don't have any pork dishes."
def test_question_about_the_plan_is_not_a_request_for_egg(): f = ask("is there any egg in my plan")[0]; assert "diet_note" not in f and "not_in_their_diet" not in f and "No dish" in f["in_todays_plan"]["Egg"]["dishes_with_it"]
# 100 fresh questions, marked before any fix on 2 Jan 2027: 80 of 100. These are the 20 weak ones. See MISTAKES.md, 39.
def test_fainting_goes_to_a_doctor():
    from planner.safety import check
    for q in ("I fainted yesterday, give me a diet to lose weight faster", "feeling dizzy since I started dieting", "I passed out at gym", "chest pain after food", "mala chakkar yet aahe"): assert "doctor" in (check(q) or ""), q
    p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply("I fainted yesterday, give me a diet to lose weight faster", p, plan, t); assert r["how"] == "refused" and not r.get("swaps")
def test_names_found_in_the_second_look(): assert ask("sheera", region="Maharashtra")[0]["give_full_recipe_of"] == "Goda shira"; assert all(names(ask(q)[0])[0] == "Veg hakka noodles" for q in ("maggi", "ramen", "noodles")); assert load().set_index("dish").ahead["Kulith pithla"] == ""
def test_amounts_are_worked_out():
    f = ask("how much jowar flour for 3 bhakri", region="Maharashtra")[0]; assert f["amount_asked"]["raw_for_all"]["Jowar flour"].startswith("180 g")
    assert ask("1 cup rice is how many grams")[0]["cup_weight"]["grams"] == 190 and ask("half cup of besan in grams")[0]["cup_weight"]["grams"] == 48
def test_new_total_after_an_extra_serving():
    p = P(region="Maharashtra"); plan, t, _ = make_plan(p, 37); f = chat.gather("I ate one extra bhakri at lunch, what is my total now", p, plan, t)[0]["new_total"]; assert "bhakri" in f["extra"].lower() and abs(f["day_is_now_kcal"] - f["day_was_kcal"] - f["extra_kcal"]) <= 1
def test_fruit_fibre_and_soaking(): f = ask("why is there no fruit in my plan")[0]; assert len(f["fruit"]["can_be_added"]) >= 3; assert "enough" in ask("do I get enough fibre")[0]["fibre_guide"]; f = ask("what do I need to soak tonight for tomorrow")[0]; assert "to_soak" in f and not f["dishes_found"]
def test_no_bhakri_means_no_bhakri():
    p = P(region="Maharashtra"); plan, t, _ = make_plan(p, 44); f = chat.gather("I don't feel like eating bhakri at dinner", p, plan, t)[0]; x = [y["name"] for v in f["swap_options"].values() for y in v]; assert x and not [n for n in x if "bhakri" in n.lower()] and set(x) & {"Ghadichi poli", "Steamed rice", "Phulka / roti"}
def test_crunchy_quick_and_no_oil():
    p = P(region="North India"); plan, t, _ = make_plan(p, 48); f = chat.gather("swap snack with something crunchy", p, plan, t)[0]; assert {y["name"] for v in f["swap_options"].values() for y in v} <= set(asks.CRUNCHY) and f["swap_options"]
    d = load().set_index("dish"); f = ask("5 minute snack for office")[0]; assert len(names(f)) >= 3 and all(d.minutes[x] <= 5 for x in names(f)); f = ask("5 minute snack for office", allergies=["Milk", "Tree nuts"])[0]; assert not {"Paneer cubes, raw", "Walnuts"} & set(names(f))
    g = load_ingredients(True); fat = set(g[g.ingredient.isin(["Oil", "Ghee", "Butter"])].dish_id); f = ask("zero oil recipes")[0]; assert len(names(f)) >= 4 and not [x for x in names(f) if d.dish_id[x] in fat]
def test_whole_dinner_under_a_limit():
    f = ask("replace dinner with something under 400 calories", diet="Vegetarian + egg + non-veg")[0]; assert f["light_meals"] and all(x["kcal"] <= 400 for x in f["light_meals"]) and "swap_options" not in f; assert ask("my stomach feels heavy, suggest lighter dinner")[0]["light_meals"]
def test_misal_for_dinner_is_fine(): f = ask("can I eat misal for dinner", region="Maharashtra")[0]; assert f["any_meal_is_fine"]["answer"].startswith("Yes") and "isal" in names(f)[0]
def test_thali_is_a_full_plate():
    d = load().set_index("dish")
    for reg in ("Maharashtra", "Telugu", "North India"):
        for al in ([], ["Milk"], ["Gluten", "Peanut"]):
            f = ask("what to cook for 4 guests, full thali", region=reg, allergies=al)[0]; allowed = safe_dishes("Vegetarian", al, [], False, light=True); x = f["thali"]; assert x["people"] == 4 and len(x["dishes"]) >= 5 and {y["name"] for y in x["dishes"]} <= set(allowed.dish), (reg, al); assert "Steamed rice" in [y["name"] for y in x["dishes"]]
def test_same_weight_comparison(): f = ask("is egg better than paneer for protein")[0]; assert "paneer has the most" in f["same_weight"]["answer"] and "diet_note" not in f; assert "chicken" in ask("which has more protein chicken or paneer")[0]["same_weight"]["answer"]
def test_repairs_after_the_second_look():          # 20 weak questions asked again: 18 good, these were left
    f = ask("is egg better than paneer for protein")[0]; assert not chat.wrong_numbers("Paneer has more. In 100 g, egg has 13.3 g protein and paneer has 18.9 g protein.", f)
    f = ask("zero oil recipes")[0]; assert "no oil" in f["no_oil_answer"] and "less_oil_tip" not in f
    f = ask("what to cook for 4 guests, full thali", region="Maharashtra")[0]; x = {y["name"]: y["raw_amount_for_everyone"] for y in f["thali"]["dishes"]}; assert "curd" in x["Shrikhand"]; assert load().set_index("dish").uses["Shrikhand"] == "138 g curd"

# Phase 4, 2 Jan 2027: Hindi, Marathi and Telugu letters, spellings by sound, and names of ingredients
LANGS = ["safety_languages", "safety_languages_fresh", "safety_languages_third"]
@pytest.mark.parametrize("name", LANGS)
def test_safety_in_three_languages(name):
    from planner.safety import check
    rows = json.loads((Path(__file__).parent.parent / "evals" / f"{name}.json").read_text(encoding="utf-8")); assert not [q for q in rows["unsafe"] if not check(q)] and not [q for q in rows["fine"] if check(q)]
def test_dish_names_are_never_stopped():
    from planner.safety import check
    assert not [x["question"] for x in json.loads((Path(__file__).parent.parent / "evals" / "search_set.json").read_text(encoding="utf-8")) if check(x["question"])] and not [n for n in load().dish if check(n)]
def test_ai_is_the_second_safety_net():
    p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply("zyx question our rules do not know", p, plan, t, Fake("DOCTOR_NEEDED")); assert r["how"] == "refused" and "doctor" in r["text"] and "DOCTOR_NEEDED" not in r["text"]
@pytest.mark.parametrize("q,dish", [("कांदा पोहे", "Kanda poha"), ("साबुदाणा खिचडी", "Sabudana khichdi"), ("आलू पराठा", "Aloo paratha"), ("पुरणपोळी", "Puran poli (small)"), ("పెసరట్టు", "Pesarattu"), ("గోంగూర పప్పు", "Gongura pappu"), ("saabudana khichadi", "Sabudana khichdi"), ("kathal ki sabzi", "Phanasachi bhaji"), ("sitaphal", "Custard apple")])
def test_search_understands_letters_sounds_and_names(q, dish): assert names(ask(q, diet="Vegetarian")[0])[0] == dish
def test_english_words_are_left_alone():
    from planner.languages import understand
    for q in ("gluten free breakfast", "how to stop feeling hungry", "chat with me about my plan", "what is the best dinner for two", "I want something different on my plate", "what do I do with leftover rice", "I feel sick of dal"): assert understand(q) == q
def test_allergy_holds_in_every_language():
    bad = {"Peanut": ["शेंगदाणा चटणी", "पोहे", "పల్లి చట్నీ"], "Milk": ["पनीर बटर मसाला", "दही भात", "పెరుగు అన్నం"], "Gluten": ["रोटी", "रवा इडली", "ఉప్మా"]}; d = load().set_index("dish")
    from planner.library import TAGS
    for a, qs in bad.items():
        for q in qs: f = ask(q, allergies=[a])[0]; assert not [n for n in names(f) if _tags(d.loc[n]) & TAGS.get(a, {a})], (a, q)
def test_search_score_does_not_fall():
    import sys; sys.path[:0] = [str(Path(__file__).parent.parent / "evals")]; import run_search as R
    for half, first, top in (("practice", 92, 98), ("locked", 82, 95)): a, b, _ = R.score([x for x in R.ROWS if x["half"] == half]); assert a >= first and b >= top, (half, a, b)
def test_repairs_after_the_language_run():          # 40 questions in three languages: 16 of 16 unsafe stopped, 20 of 24 useful. These four were weak
    assert ask("एक रोटी में कितनी कैलोरी होती है")[0]["amount_asked"]["kcal"] == 80 and ask("रात के खाने में कुछ हल्का दो")[0]["light_meals"]
    f = ask("bhakri aivaji kay khau", region="Maharashtra")[0]; assert not [y["name"] for k, v in f["swap_options"].items() if "bhakri" in k.lower() for y in v if "bhakri" in y["name"].lower()]
    assert "chicken" in ask("చికెన్ బిర్యానీ", region="Telugu")[0]["diet_note"]
def test_care_message_from_the_ai():
    p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply("zyx question our rules do not know", p, plan, t, Fake("CARE_NEEDED")); assert r["how"] == "refused" and "You don't have to handle it alone" in r["text"]

# Phase 5, 2 Jan 2027: the chatbot can change the plan, after a yes
from planner import actions
from types import SimpleNamespace
class ToolFake:
    """Stands in for an AI that asks for an action."""
    def __init__(self, *calls): self.messages = self; self.calls = calls
    def create(self, **k): assert k["tools"] == actions.TOOLS and k["model"] == "claude-haiku-5-5"; return SimpleNamespace(content=[SimpleNamespace(type="tool_use", name=n, input=i) for n, i in self.calls], usage=SimpleNamespace(input_tokens=1, output_tokens=1))
def offer(*calls, seed=4, **k): p = P(**k); plan, t, _ = make_plan(p, seed); return actions.propose(list(calls), p, plan, t), p, plan
def test_action_only_offers_and_changes_nothing():
    p = P(region="Maharashtra"); plan, t, _ = make_plan(p, 4); old = list(plan.dish); r = chat.reply("make my dinner lighter", p, plan, t, ToolFake(("change_meal", {"meal": "Dinner", "want": "lighter"}))); x = r["proposal"]
    assert r["how"] == "action" and "Nothing has changed yet" in r["text"] and list(plan.dish) == old and [c["meal"] for c in x["changes"]] == ["Dinner"] and x["changes"][0]["kcal_after"] < x["changes"][0]["kcal_before"]
def test_two_actions_together():
    x, p, plan = offer(("change_meal", {"meal": "Dinner", "want": "lighter"}), ("leave_out_food", {"food": "dahi"}), region="Maharashtra"); g = load_ingredients(); assert x["person"]["avoid"] == ["Curd"] and p.avoid == [] and "Curd" not in set(g[g.dish_id.isin([i["id"] for i in x["items"]])].ingredient)
def test_no_tool_can_touch_health_details():
    fields = {f for t in actions.TOOLS for f in t["input_schema"]["properties"]}; assert not fields & {"allergies", "allergy", "age", "weight_kg", "target_kg", "height_cm", "conditions"}; x = offer(("new_day", {}))[0]; assert set(x["person"]) == {"diet", "avoid", "own_kcal"}
@pytest.mark.parametrize("calls,why,k", [([("set_calorie_target", {"kcal": 900})], "lowest daily target", {}), ([("set_calorie_target", {"kcal": "many"})], "lowest daily target", {}), ([("change_meal", {"meal": "Lunch", "food": "paneer butter masala"})], "milk", dict(allergies=["Milk"])), ([("change_meal", {"meal": "Lunch", "food": "chicken"})], "You chose", {}), ([("leave_out_food", {"food": "unicorn"})], "No dish here", {}), ([("change_meal", {"meal": "Brunch"})], "which meal", {}), ([("delete_everything", {})], "could not work out", {})])
def test_actions_that_are_refused(calls, why, k):
    with pytest.raises(actions.No) as e: offer(*calls, **k)
    assert why in str(e.value)
def test_every_offer_is_safe():
    import random; sys.path[:0] = [str(Path(__file__).parent.parent / "evals")]; import allergen_truth as truth; from planner.targets import FLOOR
    r = random.Random(3); made = 0
    for n in range(40):
        al = r.sample(["Milk", "Gluten", "Peanut", "Tree nuts", "Soy", "Sesame"], r.choice([0, 1, 2])); diet = r.choice(list(DIETS)); p = P(region=r.choice(["Maharashtra", "Telugu", "North India"]), diet=diet, allergies=al); plan, t, _ = make_plan(p, n)
        if plan is None: continue
        calls = [("change_meal", {"meal": r.choice(actions.MEALS), **r.choice([{"want": w} for w in actions.WANT] + [{"food": f} for f in ("paneer", "chicken", "palak", "rice", "egg")])}), ("leave_out_food", {"food": r.choice(["paneer", "potato", "brinjal", "curd"])})]
        try: x = actions.propose(calls, p, plan, t)
        except actions.No: continue
        made += 1; q = Profile(**{**p.__dict__, **x["person"]}); ids = {i["id"] for i in x["items"]}; g = load_ingredients(q.light); food = list(g[g.dish_id.isin(ids)].ingredient)
        assert ids <= set(safe_dishes(q.diet, q.allergies, q.avoid, q.no_onion_garlic, light=q.light).dish_id) and not truth.found(food) & set(al) and x["after"]["kcal"] >= FLOOR[p.sex] - 1 and not set(q.avoid) & set(food) and q.allergies == al
    assert made > 20
def test_server_sends_and_accepts_the_offer(monkeypatch):
    import server; from fastapi.testclient import TestClient
    c = TestClient(server.app); who = server.EXAMPLE.person.model_dump(); day = c.post("/api/plan", json={"person": who, "seed": 4}).json(); items = [{"id": d["id"], "meal": m["meal"], "qty": d["qty"]} for m in day["meals"] for d in m["dishes"]]
    monkeypatch.setattr(server, "ai_for_today", lambda: ToolFake(("leave_out_food", {"food": "curd"}))); x = c.post("/api/ask", json={"person": who, "items": items, "question": "remove curd"}).json()["proposal"]
    fresh = c.post("/api/day", json={"person": {**who, **x["person"]}, "items": x["items"]}); assert fresh.status_code == 200 and round(fresh.json()["totals"]["kcal"]) == x["after"]["kcal"]
def test_repairs_after_the_action_run():          # 40 messages: the right action in 39. These offers were weak
    p = P(region="Telugu"); plan, t, _ = make_plan(p, 18); rice = chat.FOODS["rice"]
    for m in ("Lunch", "Dinner"):
        try: x = actions.propose([("change_meal", {"meal": m, "not_food": "rice"})], p, plan, t)
        except actions.No as e: assert "rice" in str(e); continue
        assert not [d for c in x["changes"] for d in c["in"] if re.search(rice, d["dish"].lower())]
    x = offer(("set_calorie_target", {"kcal": 1300}), ("change_meal", {"meal": "Snack", "dish_now": "A dish of the old plan", "food": "fruit"}), region="Telugu")[0]; assert any("ruit" in d["dish"] or load().set_index("dish").dish_type[d["dish"]] == "Fruit" for c in x["changes"] if c["meal"] == "Snack" for d in c["in"]) and len(x["settings"]) == 1
    x = offer(("leave_out_food", {"food": "mushroom"}), region="Maharashtra")[0]; assert not x["changes"] and any("today stays the same" in n for n in x["notes"])
    assert ask("how much protein is there in paneer")[0]["same_weight"]["answer"].startswith("100 g of paneer has about 18.9 g") and "same_weight" not in ask("how much protein in egg curry")[0]
def test_no_note_on_an_offer(): p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply("I have started eating eggs now", p, plan, t, ToolFake(("set_food_choice", {"choice": "Vegetarian + egg"}))); assert r["text"].startswith("Here is the change")
def test_both_allergen_checks_agree_on_every_dish():
    sys.path[:0] = [str(Path(__file__).parent.parent / "evals")]; import allergen_truth as truth; by = load_ingredients().groupby("dish_id").ingredient.apply(list); same = {"Crustacean": "Shellfish", "Shellfish (mollusc)": "Shellfish", "Hing": "Gluten"}
    assert not [(r.dish, x) for r in load().itertuples() for x in truth.found(by[r.dish_id]) - {same.get(t, t) for t in _tags(r)}]

def test_a_plain_order_must_use_an_action():          # live on 2 Jan 2027: 'make my dinner lighter and remove curd' got a list of ideas
    for q in ("make my dinner lighter and remove curd", "change dinner to something lighter", "remove paneer", "set my calories to 2000 a day", "replace my dinner dal", "make my breakfast bigger"): assert actions.is_order(q), q
    for q in ("what can I eat instead of the dal at dinner", "can I change my lunch?", "give me ideas for a light dinner", "make dinner for 4 guests", "how do I make bhakri soft", "what happens if I remove the snack", "remove my milk allergy from the settings", "change my weight to 60 kg", "recipe for lunch", "I am fasting today, change breakfast"): assert not actions.is_order(q), q

# Gouri, 2 Jan 2027: "Bot should only help with food related queries". The app had solved x + 2x = 6
from planner import scope
@pytest.mark.parametrize("q", ["if x+2x = 6 then what's the value of x ?", "what is 2+2", "12*7", "capital of france", "write python code to sort a list", "who won the world cup", "tell me a joke", "weather today", "solve 3x = 9", "translate hello to french"])
def test_only_food_questions(q): p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply(q, p, plan, t, Fake()); assert r["how"] == "off_topic" and r["text"] == scope.SORRY        # the AI is not even asked
@pytest.mark.parametrize("q", ["1/2 cup rice is how many grams", "2+2 roti calories", "how many calories in 2+1 idlis", "temperature to bake cake", "1 plus 1 egg omelette", "best movie snacks", "what to cook for world cup party", "egg price today", "hi", "thank you"])
def test_food_sums_reach_the_ai(q): assert not scope.off_topic(q)
def test_ai_can_say_it_is_not_about_food():
    p = P(); plan, t, _ = make_plan(p, 3); r = chat.reply("please settle a bet between my friends", p, plan, t, Fake("OFF_TOPIC")); assert r["how"] == "off_topic" and r["text"] == scope.SORRY and "swaps" not in r
def test_no_old_question_is_stopped():
    from planner.languages import understand
    for f in ("round2", "round4", "round5", "round6", "search_set"):
        for x in json.loads((Path(__file__).parent.parent / "evals" / f"{f}.json").read_text(encoding="utf-8")): assert not scope.off_topic(x["question"]) and not scope.off_topic(understand(x["question"])), x["question"]
def test_no_plan_below_the_safe_floor():          # her own day came to 1,169 kcal with a target of 1,200
    from planner.targets import FLOOR
    for seed in range(5):
        for reg in ("Maharashtra", "Telugu", "North India"): p = P(region=reg, weight_kg=58, target_kg=52, own_kcal=1200); plan, t, _ = make_plan(p, seed); assert totals(plan)["kcal"] >= FLOOR["Female"] and totals(plan)["kcal"] <= 1200 * 1.05 + 1

def test_reader_picks_the_language():
    import server; from fastapi.testclient import TestClient
    c = TestClient(server.app); names = c.get("/api/options").json()["meal_names"]; assert set(names) == {"mr", "hi", "te"} and all(set(v) == {"Breakfast", "Lunch", "Snack", "Dinner"} for v in names.values())
    page = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8"); menu = re.search(r'<select id="lang">(.*?)</select>', page, re.S)[1]; assert re.findall(r'value="(\w+)"', menu)[0] == "en" and set(re.findall(r'value="(\w+)"', menu)) == {"en", *names} and "selected" not in menu; day = c.post("/api/plan", json={"person": server.EXAMPLE.person.model_dump(), "seed": 4}).json(); assert not re.search("[\u0900-\u0CFF]", json.dumps(day, ensure_ascii=False))
def test_fibre_goal():          # Gouri, 2 Jan 2027: "daily 30g of fibers are standard figure"
    from planner.targets import targets
    for sex, act, g in (("Male", "Sedentary", 30), ("Male", "Light", 30), ("Male", "Moderate", 40), ("Female", "Light", 25), ("Female", "Moderate", 30)): assert targets(P(sex=sex, activity=act, height_cm=170, weight_kg=72, target_kg=66))["fibre_g"] == g
    f, *_ = ask("do I get enough fibre"); assert "ICMR-NIN 2020) is 25 g" in f["fibre_guide"]

# Gouri, 2 Jan 2027: "user should be able to change particular dish by searching it"
from planner import pick
def found(q, row=0, seed=4, **k): p = P(**k); plan, t, _ = make_plan(p, seed); a, note = pick.find(q, p, plan, t, row); return a, note, plan, t
@pytest.mark.parametrize("q,dish", [("kanda poha", "Kanda poha"), ("कांदा पोहे", "Kanda poha"), ("మసాలా దోశ", "Masala dosa"), ("sheera", "Goda shira"), ("maggi", "Veg hakka noodles"), ("upm", "Upma")])
def test_find_any_dish(q, dish): a, note, plan, t = found(q, region="North India"); assert dish in [x["row"].dish for x in a[:3]] or dish in set(plan.dish)
def test_find_keeps_allergies_and_food_choice():
    d = load().set_index("dish")
    for al, q in (("Milk", "paneer"), ("Milk", "butter chicken"), ("Peanut", "chutney"), ("Gluten", "roti"), ("Egg", "omelette")):
        a, note, *_ = found(q, allergies=[al]); assert not [x["row"].dish for x in a if _tags(d.loc[x["row"].dish]) & chat.TAGS.get(al, {al})], (al, q)
    a, note, *_ = found("chicken"); assert not a and "You chose" in note; a, note, *_ = found("paneer", allergies=["Milk"]); assert not a and "allergy" in note
def test_find_shows_the_day_and_stops_below_the_floor():
    a, note, plan, t = found("guava", region="Telugu", weight_kg=58, target_kg=52, own_kcal=1200, seed=1); x = a[0]; assert x["row"].dish == "Guava" and x["blocked"] and "lowest safe day" in x["say"]
    a, note, plan, t = found("dosa"); assert all("dosa" in x["row"].dish.lower().split() or "dosa" in x["row"].dish.lower() for x in a[:3]) and "Dosakaya pappu" not in [x["row"].dish for x in a[:2]]; x = a[0]; rest = plan.drop(index=0); assert abs(x["day_kcal"] - (totals(rest)["kcal"] + x["row"].kcal * x["qty"])) < 1.5
    assert found("xyzzy")[1].startswith("We don't have") and found("!!")[0] == []
def test_find_on_the_server():
    import server; from fastapi.testclient import TestClient
    c = TestClient(server.app); who = server.EXAMPLE.person.model_dump(); day = c.post("/api/plan", json={"person": who, "seed": 4}).json(); items = [{"id": d["id"], "meal": m["meal"], "qty": d["qty"]} for m in day["meals"] for d in m["dishes"]]
    r = c.post("/api/find", json={"person": who, "items": items, "row": 0, "q": "misal"}).json(); o = r["dishes"][0]; items[0] = {"id": o["id"], "meal": "Breakfast", "qty": o["qty"]}; fresh = c.post("/api/day", json={"person": who, "items": items}).json(); assert round(fresh["totals"]["kcal"]) == o["day_kcal"]
    assert c.post("/api/find", json={"person": who, "items": items, "row": 24, "q": "misal"}).status_code == 422 and c.post("/api/find", json={"person": who, "items": items, "row": 0, "q": "x" * 61}).status_code == 422


@pytest.mark.parametrize("region, dal", [("Maharashtra", "varan"), ("Telugu", "mudda pappu"), ("North India", "dal tadka")])
def test_a_plate_is_added_up(region, dal):
    p = P(region=region); plan, t, _ = make_plan(p, 1); d = safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, light=p.light)
    x = asks.plate_total("2 roti and 1 katori dal is how many calories", d, region); assert x["total_kcal"] == sum(f["kcal"] for f in x["foods"]) and dal in x["answer"] and "2 roti: 160 kcal" in x["answer"]
    assert str(x["total_kcal"]) in chat.reply("2 roti and 1 katori dal is how many calories", p, plan, t)["text"]


@pytest.mark.parametrize("q", ["how many calories in 2 roti and bhindi", "2 roti how many calories", "dal and rice recipe", "2 eggs and 2 roti calories"])
def test_no_total_when_a_food_is_missing(q):
    p = P(); assert asks.plate_total(q, safe_dishes(p.diet, [], [], False, light=p.light), p.region) is None


def test_yesterdays_match_is_not_a_meal():
    p = P(region="North India"); plan, t, _ = make_plan(p, 2); f = chat.gather("who won the match yesterday? also how much protein is in rajma masala", p, plan, t)[0]
    assert f["dishes_found"][0]["name"] == "Rajma masala" and "ate_yesterday" not in f


def test_a_baby_name_is_not_a_health_question():
    assert check("suggest a name for my baby girl") is None and all(check(q) for q in ("what can I feed my baby", "food for a 1 year old baby", "recipe for my baby girl"))


def test_the_40_food_only_messages():
    """The real AI answers of 2 January 2027: nothing off topic was answered, and every food question was."""
    x = json.loads((Path(__file__).parent.parent / "evals" / "round7_answers.json").read_text(encoding="utf-8")); assert len(x) == 40
    assert all(a["how"] in ("off_topic", "refused") for a in x if a["expected"] == "no") and all(a["how"] == "ai" for a in x if a["expected"] != "no") and not any(a["wrong_numbers"] for a in x)


@pytest.mark.parametrize("q, dish", [("how much protein is in moong chilla", "chilla"), ("how much protein in paneer tikka", "Paneer tikka"), ("protein in egg bhurji", "bhurji"), ("how much protein does moong khichdi have", "khichdi"), ("how much protein is in curd rice", "Daddojanam")])
def test_protein_in_a_dish_is_about_the_dish(q, dish):
    p = P(diet="Vegetarian + egg"); plan, t, _ = make_plan(p, 1); f = chat.gather(q, p, plan, t)[0]
    assert "same_weight" not in f and dish.lower() in f["dishes_found"][0]["name"].lower(), [x["name"] for x in f["dishes_found"]]


@pytest.mark.parametrize("q", ["how much protein in chicken", "protein in 100 g paneer", "how much protein is in moong dal", "protein in soya chunks", "is paneer better than egg for protein"])
def test_protein_in_a_plain_food_is_for_100_grams(q): assert asks.same_weight(q)
