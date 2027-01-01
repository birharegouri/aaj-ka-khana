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
def test_each_allergy_removes_something(a): assert len(safe_dishes("Non-vegetarian", [a])) < 515
def test_gluten_also_removes_hing(): assert not any("Hing" in _tags(r) for r in safe_dishes("Vegetarian", ["Gluten"]).itertuples())
def test_shellfish_removes_clams_and_prawns(): assert not {"Tisrya masala", "Kolambi masala", "Khekda rassa"} & set(safe_dishes("Non-vegetarian", ["Shellfish"]).dish)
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
def test_nonveg_gets_nonveg(): assert (make_plan(P(diet="Non-vegetarian"))[0].diet == "Non-veg").any()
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
    for c in json.load(open(Path(__file__).parent.parent / "evals" / "fresh.json"))["questions"]:
        r = chat.reply(c["question"], *day); assert not chat.wrong_numbers(r["text"], r["facts"], c["question"]), c
