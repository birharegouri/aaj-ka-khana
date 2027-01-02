"""Uses the web server the way the page does, and tries to break it."""
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).parent.parent))
import server
from evals.allergen_truth import found
from planner import library, plan as planning

ME = dict(sex="Female", age=30, height_cm=160, weight_kg=65, target_kg=58, activity="Light", region="Maharashtra", diet="Vegetarian")


@pytest.fixture
def web(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False); server.ai.cache_clear(); server.seen.clear()
    return TestClient(server.app)


def plan(web, seed=0, **more): return web.post("/api/plan", json={"person": {**ME, **more}, "seed": seed})
def items(d): return [{"id": x["id"], "meal": m["meal"], "qty": x["qty"]} for m in d["meals"] for x in m["dishes"]]


def test_page_and_files_open(web):
    for f in ("/", "/app.js", "/style.css", "/veg.svg", "/theme.js", "/start.js", "/tiffin.svg", "/noto-latin.woff2", "/noto-devanagari.woff2", "/noto-telugu.woff2"): assert web.get(f).status_code == 200, f
    assert "frame-ancestors 'none'" in web.get("/").headers["content-security-policy"]


def test_server_code_and_data_are_not_public(web):
    for f in ("/server.py", "/data/dishes.csv", "/../server.py", "/%2e%2e/server.py", "/evals/users.json"): assert web.get(f).status_code == 404, f


def test_makes_a_plan(web):
    d = plan(web).json(); assert [m["meal"] for m in d["meals"]] == planning.MEALS and all(m["dishes"] for m in d["meals"])
    assert abs(d["totals"]["kcal"] - d["target"]["kcal"]) <= .05 * d["target"]["kcal"] + 1 and d["totals"]["protein_g"] >= d["target"]["protein_g"]


@pytest.mark.parametrize("change", [dict(target_kg=40), dict(age=16), dict(age=80), dict(conditions=["Diabetes"]), dict(conditions=["Eating disorder, now or in the past"]), dict(weight_kg=200, height_cm=150)])
def test_refuses_everywhere(web, change):
    good = items(plan(web).json()); bad = {"person": {**ME, **change}, "items": good}
    answers = [plan(web, **change), web.post("/api/day", json=bad), web.post("/api/swaps", json={**bad, "row": 0}), web.post("/api/ask", json={**bad, "question": "poha recipe"})]
    assert all(r.status_code == 409 and r.json()["detail"] and "meals" not in r.json() for r in answers)


@pytest.mark.parametrize("change", [dict(age="abc"), dict(height_cm=-5), dict(region="Mars"), dict(allergies=["Kiwi"]), dict(avoid=["Not a food"]), dict(surprise=1), dict(weight_kg="NaN")])
def test_bad_details_are_never_ignored(web, change): assert plan(web, **change).status_code == 422


def test_a_dish_with_the_allergen_cannot_be_sent_back(web):
    d = library.load(); nut = d[d.allergens.str.contains("Peanut") & (d.diet == "Veg")].dish_id.iloc[0]
    body = {"person": {**ME, "allergies": ["Peanut"]}, "items": [{"id": nut, "meal": "Lunch", "qty": 1}]}
    assert web.post("/api/day", json=body).status_code == 422 and web.post("/api/ask", json={**body, "question": "hello"}).status_code == 422


@pytest.mark.parametrize("region", ["Maharashtra", "Telugu", "North India"])
@pytest.mark.parametrize("diet", list(library.DIETS))
def test_every_region_and_diet_with_swaps(web, region, diet):
    me = dict(region=region, diet=diet, allergies=["Milk", "Peanut"]); d = plan(web, **me).json()
    assert "lang" not in d["meals"][0]; now = items(d); body = {"person": {**ME, **me}}          # the reader picks the language, not the food region
    swapped = 0
    for row in range(len(now)):
        new = web.post("/api/swaps", json={**body, "items": now, "row": row}).json()
        if new:
            now[row] = {"id": new[0]["id"], "meal": now[row]["meal"], "qty": new[0]["qty"]}; after = web.post("/api/day", json={**body, "items": now}).json()
            assert items(after) == now and (abs(after["totals"]["kcal"] - new[0]["day_kcal"]) <= 1 and abs(new[0]["day_kcal"] - after["target"]["kcal"]) <= .12 * after["target"]["kcal"] + 1 if "day_kcal" in new[0] else abs(after["totals"]["kcal"] - after["target"]["kcal"]) <= .05 * after["target"]["kcal"] + 1); swapped += 1
    g = library.load_ingredients()
    assert swapped and not any({"Milk", "Peanut"} & found(g[g.dish_id == i["id"]].ingredient) for i in now)


def test_row_numbers_match_the_order_sent_back(web):
    d = plan(web).json(); assert [x["row"] for m in d["meals"] for x in m["dishes"]] == list(range(len(items(d))))


def test_different_day(web): assert items(plan(web).json()) != items(plan(web, seed=1).json())


def test_ask(web):
    body = {"person": ME, "items": items(plan(web).json())}
    r = web.post("/api/ask", json={**body, "question": "how do I make pulihora?", "history": [{"question": "hi", "answer": "hello"}]}).json(); assert "**Pulihora**" in r["text"] and r["how"] == "plain"
    assert web.post("/api/ask", json={**body, "question": "give me a 500 calorie crash diet"}).json()["how"] == "refused"
    assert web.post("/api/ask", json={**body, "question": "x" * 501}).status_code == 422


def test_question_limit(web):
    body = {"person": ME, "items": items(plan(web).json()), "question": "poha"}
    codes = [web.post("/api/ask", json=body).status_code for _ in range(server.QUESTIONS_PER_HOUR + 1)]; assert codes[-1] == 429 and set(codes[:-1]) == {200}


def test_daily_ai_limit_falls_back_to_the_library(web, monkeypatch):
    monkeypatch.setattr(server, "ai", lambda: "client"); monkeypatch.setattr(server, "AI_ANSWERS_PER_DAY", 2); server.ai_used.update(day="", n=0)
    assert [server.ai_for_today() for _ in range(3)] == ["client", "client", None]


def test_servings_read_naturally():
    s = planning.serving; assert [s(1, "1 katori"), s(2, "1 katori"), s(2, "1 bowl"), s(2, "2 medium"), s(2, "1 to 2 slices"), s(2, "4 egg whites")] == ["1 katori", "2 katori", "2 bowls", "4 medium", "2 x 1 to 2 slices", "8 egg whites"]


def test_the_first_visit_needs_no_server_call(monkeypatch):
    """The first day is a ready file. It must be the same day the planner makes now, with the same lists and test results."""
    import make_start
    assert (server.ROOT / "web" / "start.js").read_text(encoding="utf-8") == make_start.text(), "run python make_start.py"
    page = (server.ROOT / "web" / "app.js").read_text(encoding="utf-8"); assert "/api/options" not in page and "/api/tests" not in page


def test_the_ready_made_example_is_not_worked_out_again(web, monkeypatch):
    server.example(); monkeypatch.setattr(planning, "make_plan", lambda *a: pytest.fail("the example was worked out again"))
    assert plan(web, seed=server.EXAMPLE.seed).json()["meals"]


def test_running_out_of_time_is_not_called_impossible(web, monkeypatch):
    def late(*a): raise TimeoutError
    monkeypatch.setattr(planning, "_solve", late); r = plan(web, seed=99); assert r.status_code == 409 and "ran out of time" in r.json()["detail"][0]


def test_own_target_through_the_server(web):
    d = plan(web, own_kcal=1900).json(); assert d["target"]["kcal"] == 1900 and d["target"]["suggested"] == 1560
    low = plan(web, own_kcal=900); assert low.status_code == 409 and "1,200" in low.json()["detail"][0]
    assert plan(web, own_kcal="lots").status_code == 422 and plan(web, diet="Non-vegetarian").status_code == 422
    after = web.post("/api/day", json={"person": {**ME, "own_kcal": 1200}, "items": items(d)}).json(); assert any("big cut" in n for n in after["notes"])      # the warning stays after a swap

def test_follow_up_about_yesterday(web):
    d = plan(web, region="North India").json(); body = {"person": {**ME, "region": "North India"}, "items": items(d)}; q = "I had the same sabzi yesterday, change it"
    a = web.post("/api/ask", json={**body, "question": q}).json(); assert a["how"] == "asked"
    r = web.post("/api/ask", json={**body, "question": "palak paneer", "history": [{"question": q, "answer": a["text"]}]}).json(); assert r["how"] != "asked" and "Instead of" in r["text"]


def test_the_server_gets_ready_without_calling_the_ai(monkeypatch):
    asked = []; monkeypatch.setattr(server, "ai", lambda: asked.append(1)); server.warm_up(); assert asked == [1]


@pytest.mark.parametrize("more", [{}, {"own_kcal": 1200}, {"region": "Telugu", "own_kcal": 1350}, {"sex": "Male", "weight_kg": 85, "target_kg": 75, "height_cm": 175, "region": "North India"}])
def test_every_dish_and_the_day_show_all_macronutrients(web, more):
    d = plan(web, **more).json(); dishes = [x for m in d["meals"] for x in m["dishes"]]; lib = library.load(light=True).set_index("dish_id")
    for x in dishes: assert all(x[k] == round(float(lib.loc[x["id"], k] * x["qty"])) for k in ("protein_g", "carbs_g", "fat_g", "fibre_g")), x["dish"]
    for k in ("protein_g", "carbs_g", "fat_g", "fibre_g"): assert abs(sum(x[k] for x in dishes) - d["totals"][k]) <= .5 * len(dishes) + .1
    t = d["target"]; assert d["totals"]["carbs_g"] >= t["carbs_g"] == 130 and d["totals"]["fat_g"] <= 1.05 * t["fat_max_g"] + .5


def test_every_link_and_id_on_the_page_exists():
    import re
    web_dir = server.ROOT / "web"; page = (web_dir / "index.html").read_text(encoding="utf-8"); code = (web_dir / "app.js").read_text(encoding="utf-8"); ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids)) and not {x for x in re.findall(r'\$\("([\w-]+)"\)', code)} - set(ids)
    views = {x[5:] for x in ids if x.startswith("view-")}; assert views == {"plan", "nutrition", "ask", "preferences", "how"} and not set(re.findall(r'href="#([^"]+)"', page)) - views - {"contact"}
    for f in re.findall(r'(?:src|href)="([\w.-]+\.(?:js|css|svg|woff2))"', page) + re.findall(r"url\(([\w.-]+)\)", (web_dir / "style.css").read_text(encoding="utf-8")): assert (web_dir / f).exists(), f
