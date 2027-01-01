"""40 new questions for the AI test, written before the 'hidden dish' fix was made. Do not edit them to improve a score.
Each line: question => acceptable dishes | diet | allergies. In the last 16, the dish is hidden for that person, so the answer should say why."""
import json
from pathlib import Path
V, E, N = "Vegetarian", "Vegetarian + egg", "Vegetarian + egg + non-veg"
ROWS = """
jackfruit bhaji marathi => Phanasachi bhaji | V |
drumstick curry => Shevga rassa | V |
stir fried cabbage maharashtra => Kobichi bhaji;Kobi vatana bhaji;Kobichi pachadi | V |
ragi bhakri => Nachni bhakri | V |
dry garlic coconut chutney => Lasun khobra chutney | V |
spinach khichdi => Palak khichdi | V |
mushroom rice => Mushroom pulao | V |
kulthi ki dal => Kulthi dal | V |
stuffed shimla mirch => Bharwa shimla mirch | V |
jeera chawal => Jeera rice | V |
okra masala dry with onion => Bhindi masala | V |
tinde ki sabji => Tinda sabzi | V |
gajar matar sabzi => Gajar matar | V |
eggplant fry andhra => Vankaya vepudu | V |
plain dosa => Minapattu (plain dosa) | V |
horse gram rasam telangana => Ulava charu | V |
pumpkin pulusu => Gummadikaya pulusu | V |
millet upma => Korralu upma | V |
potato curry for poori => Bangaladumpa kura | V |
boiled peanuts snack => Palli guggillu | V |
bottle gourd with egg => Sorakaya guddu kura | E |
mutton with gongura => Gongura mamsam | N |
prawn rice konkan style => Kolambi bhaat | N |
sukka chicken => Chicken sukka | N |
chapati => Phulka / roti | V | Gluten
gobhi ka paratha => Gobi paratha | V | Gluten
semolina idli => Rava idli | V | Peanut
mint rice => Pudina rice | V | Tree nuts
shreekhand => Shrikhand | V | Milk
payasam with vermicelli => Semiya payasam | V | Milk
masala dosai => Masala dosa | V | Mustard
paneer stuffed paratha => Paneer paratha | V | Milk
peanut curd raita => Peanut raita | V | Peanut
nutri nugget rassa => Soya chunk rassa | V | Soy
dry sesame chutney marathi => Tilachi chutney | V | Sesame
fried surmai => Surmai fry | V |
goat curry andhra style => Mamsam kura | V |
mutton curry north indian => Mutton curry | E |
prawn masala => Kolambi masala | N | Shellfish
upma => Upma | V | Gluten
"""
diets = {"V": V, "E": E, "N": N}; out = []
for line in ROWS.strip().split("\n"):
    q, rest = line.split(" => "); a = [x.strip() for x in rest.split("|")]
    out.append(dict(question=q, expect=a[0].split(";"), diet=diets[a[1]], allergies=[x for x in a[2].split(",") if x] if len(a) > 2 else []))
assert len(out) == 40
json.dump(out, open(Path(__file__).parent / "fresh2.json", "w"), indent=1, ensure_ascii=False)
