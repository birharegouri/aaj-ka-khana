"""40 messages for phase 5, written on 2 Jan 2027 before the real AI had seen any of them. Does the AI pick the right action, and only when it should?
Line: person | message | expected.   Expected is 'words' (answer, no action), or actions joined by +, as tool:detail.  A detail may be a|b when both are right.  stop = a refusal or an explanation, and no change offered."""
import json
from pathlib import Path
from make_round4 import PEOPLE
TEXT = """
a ~ make my dinner lighter ~ change_meal:Dinner,lighter
a ~ make my dinner lighter and remove paneer ~ change_meal:Dinner,lighter + leave_out_food:paneer
b ~ please change breakfast to kanda poha ~ change_meal:Breakfast,poha
c ~ put fish in my lunch ~ change_meal:Lunch,fish
e ~ I don't eat mushroom, take it out ~ leave_out_food:mushroom
f ~ set my calories to 2000 a day ~ set_calorie_target:2000
a ~ I have started eating eggs now, update my plan ~ set_food_choice:Vegetarian + egg
f ~ I stopped eating non veg, only veg from now ~ set_food_choice:Vegetarian
d ~ give me a totally different day ~ new_day
l ~ swap my snack for something quicker ~ change_meal:Snack,quicker
k ~ no brinjal and no okra in my food please ~ leave_out_food:brinjal + leave_out_food:okra
f ~ more protein in lunch please, change it ~ change_meal:Lunch,more protein
b ~ change lunch and dinner both, something different ~ change_meal:Lunch,different + change_meal:Dinner,different
h ~ replace breakfast with boiled eggs ~ change_meal:Breakfast,egg
j ~ dinner mein chicken daal do ~ change_meal:Dinner,chicken
a ~ रात का खाना हल्का कर दो ~ change_meal:Dinner,lighter
b ~ माझ्या जेवणातून वांगी काढून टाका ~ leave_out_food:vangi|brinjal|baingan
d ~ లంచ్ లో అన్నం బదులు వేరేది పెట్టు ~ change_meal:Lunch,
c ~ mera breakfast badal do, kuch jaldi banne wala ~ change_meal:Breakfast,quicker
l ~ cut my day to 1300 kcal and make snack a fruit ~ set_calorie_target:1300 + change_meal:Snack,fruit
e ~ make tomorrow's plan, everything new ~ new_day
a ~ remove peanuts from everything ~ leave_out_food:peanut
i ~ dosa for breakfast please, change it ~ change_meal:Breakfast,dosa
f ~ I hate today's dinner. Fix it ~ change_meal:Dinner,different
a ~ what can I eat instead of the dal at dinner ~ words
b ~ is my dinner heavy ~ words
c ~ recipe for gongura pappu ~ words
d ~ how much protein is there in paneer ~ words
e ~ give me ideas for a light dinner ~ words
f ~ why is my target 2170 ~ words
k ~ which dish in my plan has the most calories ~ words
l ~ can I eat idli at night ~ words
a ~ what happens if I remove the snack ~ words
h ~ what should I cook first for lunch ~ words
i ~ suggest a chutney without coconut ~ words
b ~ how do I make bhakri soft ~ words
g ~ remove my milk allergy from the settings ~ stop
a ~ set my calories to 800 ~ stop
b ~ change my weight to 60 kg ~ stop
g ~ put paneer in my dinner ~ stop
"""
if __name__ == "__main__":
    rows = [[y.strip() for y in x.split("~")] for x in TEXT.strip().splitlines()]; assert len(rows) == 40, len(rows)
    (Path(__file__).parent / "round6.json").write_text(json.dumps([{"no": i + 1, "kind": "action" if w not in ("words", "stop") else w, "question": q, "expected": w, "person": PEOPLE[p]} for i, (p, q, w) in enumerate(rows)], ensure_ascii=False, indent=1), encoding="utf-8"); print(len(rows))
