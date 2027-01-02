"""Small tests for each part. Run: python -m pytest -q"""
import json, sys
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
    d = load(); assert len(d) == 515 and d.dish_id.is_unique and d.dish.is_unique and set(load_ingredients().dish_id) == set(d.dish_id)
def test_calories_agree_with_macros():
    d = load(); d = d[d.kcal > 60]; calc = 4 * d.protein_g + 4 * d.carbs_g + 9 * d.fat_g + 2 * d.fibre_g; assert ((d.kcal / calc - 1).abs() < .2).all()
@pytest.mark.parametrize("a", ALLERGIES)
def test_each_allergy_removes_something(a): assert len(safe_dishes("Vegetarian + egg + non-veg", [a])) < 515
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
    assert "Aloo paratha is left out for you because it contains gluten" in say("aloo ka paratha", allergies=["Gluten"]) and "you chose vegetarian food" in say("fried surmai")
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
def test_dish_we_do_not_have_is_marked(day): assert chat.gather("pizza", *day)[0]["not_known"] == ["pizza"]
