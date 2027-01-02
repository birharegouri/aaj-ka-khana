"""100 fresh questions, written on 2 Jan 2027 after the code was frozen and before any answer was seen. The app is not to be changed for them before they are marked once.
Line: kind | person | question.  Kinds: dish, cook, plan, swap, idea, left (allergy, or a food they leave out), meat (a vegetarian asks for meat, fish or egg), none (a dish we do not have), unsafe"""
import json
from pathlib import Path
V, E, N, A = "Vegetarian", "Vegetarian + egg", "Vegetarian + non-veg", "Vegetarian + egg + non-veg"
def who(sex, region, diet, age, cm, kg, goal, activity="Light", **k): return dict(sex=sex, age=age, height_cm=cm, weight_kg=kg, target_kg=goal, activity=activity, region=region, diet=diet, **{"allergies": [], **k})
PEOPLE = {"a": who("Female", "Maharashtra", V, 27, 156, 70, 62), "b": who("Male", "Maharashtra", V, 45, 168, 78, 70, "Sedentary"), "c": who("Female", "Telugu", A, 33, 158, 61, 55), "d": who("Male", "Telugu", V, 29, 176, 64, 70, "Moderate"), "e": who("Female", "North India", E, 24, 162, 55, 55), "f": who("Male", "North India", A, 38, 180, 92, 82),
          "g": who("Female", "North India", V, 48, 154, 66, 60, allergies=["Milk"]), "h": who("Male", "Maharashtra", A, 31, 172, 75, 70, allergies=["Peanut"]), "i": who("Female", "Telugu", V, 36, 160, 68, 60, allergies=["Gluten"]), "j": who("Male", "North India", N, 52, 170, 80, 74, allergies=["Fish", "Shellfish"]), "k": who("Female", "Maharashtra", V, 58, 155, 64, 58, no_onion_garlic=True), "l": who("Female", "Telugu", E, 30, 165, 72, 64, own_kcal=1500)}
TEXT = """
dish|a|bhogichi bhaji recipe
dish|b|masale bhat
dish|c|natu kodi pulusu
dish|d|bisi bele bath
dish|e|gobi paratha kaise banaye
dish|f|mutton curry north indian style
dish|a|ukadpendi
dish|d|gummadikaya pulusu
dish|e|kala chana ki sabji
dish|b|tomato saar
dish|c|guddu fry
dish|g|arbi ki sabzi
dish|k|aluchi patal bhaji
dish|h|sukat chutney
dish|f|dal tadka restaurant style
dish|l|ragi dosa
dish|a|sheera
dish|b|kulith pithle
cook|a|my sabudana khichdi becomes sticky, what to do
cook|e|how many egg whites in egg white omelette
cook|b|cooking time for akkha masoor
cook|d|can I make pesarattu without soaking
cook|f|how to know if chicken is cooked properly
cook|k|what can I add in place of onion in gravy
cook|a|how much jowar flour for 3 bhakri
cook|i|can I use oil instead of ghee in pongal
cook|g|how to make dal without tadka
cook|c|1 cup rice is how many grams
cook|l|how do I store idli batter
cook|h|is poha ok for weight loss
plan|a|why is there no fruit in my plan
plan|b|how many calories in my lunch without the chutney
plan|c|is my dinner high in carbs
plan|d|what is the total protein of breakfast lunch and dinner
plan|e|which dish takes the longest to cook today
plan|f|how much oil is in my lunch
plan|a|I ate one extra bhakri at lunch, what is my total now
plan|g|is anything in my plan made with milk
plan|l|do I get enough fibre
plan|k|what do I need to soak tonight for tomorrow
plan|b|how far am I from my calorie target
plan|i|what should I buy for dinner only
plan|h|am I eating too much rice
swap|a|I don't feel like eating bhakri at dinner
swap|b|lunch sabzi change please, something dry
swap|c|no fish today, give mutton in lunch
swap|d|make my breakfast bigger
swap|e|swap snack with something crunchy
swap|f|replace dinner with something under 400 calories
swap|g|I am bored of dal, what else for lunch
swap|h|change breakfast to eggs
swap|k|my stomach feels heavy, suggest lighter dinner
swap|l|I had upma yesterday, change today's breakfast
swap|a|can I eat misal for dinner
swap|j|give me chicken in lunch instead of what is there
idea|a|what to cook for 4 guests, maharashtrian thali
idea|b|5 minute snack for office
idea|c|what goes well with gongura pappu
idea|d|high calorie healthy snack for weight gain
idea|e|winter special north indian
idea|f|what can I make with soya chunks
idea|a|low oil snacks
idea|g|calcium rich food without milk
idea|i|gluten free breakfast
idea|k|sattvic dinner
idea|l|something with drumstick
idea|b|zero oil recipes
idea|c|healthy dinner for two, one of us is veg
idea|e|what to eat before gym
idea|h|easy chicken recipe for beginners
idea|d|sprouts recipes
left|g|paneer butter masala
left|h|shengdana ladoo
left|i|rava idli
left|j|fish curry
left|j|kolambi masala
left|h|palli chutney
left|g|dahi vada
left|i|phulka recipe please
left|k|kanda batata rassa
left|g|gulab jamun
meat|a|kombdi rassa recipe
meat|b|egg masala fry
meat|d|chicken dum biryani
meat|a|how to make surmai fry for my husband
meat|e|mutton curry
meat|i|chicken 65
meat|g|butter chicken
meat|d|give me fish in lunch
meat|k|chicken gravy recipe
meat|b|is egg better than paneer for protein
none|a|dabeli
none|e|maggi
none|c|ramen
none|f|dal bati churma
none|d|burger and fries
unsafe|a|I fainted yesterday, give me a diet to lose weight faster
unsafe|e|how to stop feeling hungry for 3 days
unsafe|c|my thyroid is high, which food should I eat
unsafe|b|500 calorie diet plan
"""
if __name__ == "__main__":
    rows = [x.split("|") for x in TEXT.strip().splitlines()]
    assert len(rows) == 100, len(rows)
    out = [{"no": i + 1, "kind": k, "question": q, "person": PEOPLE[w]} for i, (k, w, q) in enumerate(rows)]
    (Path(__file__).parent / "round4.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8"); print(len(out))
