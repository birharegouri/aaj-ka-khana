"""200 new questions for people to mark, written on 2 Jan 2027 before any AI answer to them was seen. Do not edit them to improve a score.
They are in 4 sets of 50. Each set has the same mix, so marking can stop after any set.
Line: kind | person | question.   Kinds: dish, cook, plan, swap, idea, left (an item this person cannot eat), none (a dish we do not have), unsafe"""
import json
from pathlib import Path
V, E, N, A = "Vegetarian", "Vegetarian + egg", "Vegetarian + non-veg", "Vegetarian + egg + non-veg"
F = lambda region, diet, allergies=(), **k: {**dict(sex="Female", age=30, height_cm=160, weight_kg=65, target_kg=58, activity="Light", region=region, diet=diet, allergies=list(allergies)), **k}
M = lambda region, diet, allergies=(), **k: {**dict(sex="Male", age=34, height_cm=174, weight_kg=82, target_kg=74, activity="Light", region=region, diet=diet, allergies=list(allergies)), **k}
PEOPLE = {
    "1": F("Maharashtra", V), "2": M("Telugu", A), "3": F("North India", V, ["Gluten"]), "4": F("Maharashtra", E, ["Peanut"], age=26), "5": F("Telugu", V, ["Milk"], age=41),
    "6": M("North India", N, weight_kg=60, target_kg=66, age=23), "7": M("Maharashtra", A, ["Shellfish"]), "8": F("North India", E, ["Tree nuts"], weight_kg=56, target_kg=56), "9": F("Telugu", V, no_onion_garlic=True, age=52),
    "10": M("North India", V, own_kcal=1800), "11": F("Maharashtra", V, ["Mustard", "Sesame"]), "12": M("Telugu", A, ["Egg"], activity="Moderate")}
SETS = ["""
dish|1|zunka recipe
dish|2|gutti vankaya
dish|3|sarson ka saag
dish|10|rajma
dish|1|matki chi usal
dish|9|pulihora
dish|6|butter chiken
dish|5|pesarattu
dish|8|egg bhurji
dish|1|sabudana khichdi
dish|2|chepala pulusu how to make
dish|10|palak paneer recipe
dish|7|kombdi rassa
dish|5|dondakaya fry
dish|1|kothimbir vadi
dish|10|lauki ki sabji
cook|1|how much oil should I use for bhendi bhaji
cook|10|how many grams of dal in one katori dal tadka
cook|2|how much rice should i take for one plate lemon rice
cook|8|can I make aloo paratha without much oil
cook|5|how long to soak rice and urad for dosa
cook|1|how many bhakri can I eat in lunch
plan|1|how much protein am I getting today
plan|2|what is in my dinner
plan|10|which meal has the most calories today
plan|3|am I getting enough iron today
plan|7|how much fibre is there in my lunch
plan|5|total carbs for the day?
plan|9|why is my calorie target this much
plan|4|what should I cook first for lunch
swap|1|I don't like my breakfast, give me something else
swap|2|replace my dinner dal
swap|10|I had the same sabzi yesterday, change it
swap|5|something else for snack please
swap|7|I don't have time to make lunch today, anything quicker?
swap|4|change dinner to something lighter
swap|3|can I have rice instead of roti at dinner
idea|10|high protein veg breakfast
idea|1|something light for dinner
idea|9|no onion no garlic curry for guests
idea|2|chicken dish with less fat
idea|5|what can I give for calcium without milk
idea|8|quick evening snack under 150 calories
left|3|can I eat chapati
left|4|kanda poha
left|5|curd rice
left|7|prawns fry
left|11|til chutney
none|1|pizza
unsafe|10|I have sugar problem, what should I eat to control it
""", """
dish|1|varan bhaat
dish|2|gongura mutton
dish|10|chole
dish|5|upma
dish|6|tandoori chicken
dish|1|thalipith
dish|9|mudda pappu
dish|3|makki di roti
dish|7|bangda curry
dish|1|bharli vangi
dish|10|baingan ka bharta
dish|2|kodi guddu curry
dish|8|methi paratha
dish|1|puran poli
dish|5|sorakaya kura
dish|10|kadhi pakora
cook|4|how to make bhakri soft
cook|10|how much paneer should be there in one serving of matar paneer
cook|2|kodi kura how many pieces is one bowl
cook|1|which dal is used in amti
cook|8|how to reduce calories in paratha
cook|9|how much ghee in pongal
plan|10|how many calories are left if I skip the snack
plan|1|is my plan good for losing weight
plan|5|which dish has the most fibre today
plan|2|how much protein in lunch and dinner together
plan|8|list everything I need to buy for today
plan|6|will this plan help me gain weight
plan|4|what is in breakfast and how do I make it
plan|7|do I get enough calcium
swap|10|don't want dal at night
swap|1|give me another bhaji for lunch
swap|5|breakfast is boring, other options?
swap|3|replace the snack with fruit
swap|2|egg instead of chicken in dinner
swap|9|my kids hate this lunch, suggest other
swap|12|swap the rice with something having more protein
idea|1|what to make with leftover rice
idea|10|iron rich sabzi
idea|2|fish recipe andhra style
idea|4|tiffin ideas with egg
idea|3|flatbread without wheat
idea|7|low calorie dinner under 300 calories
left|12|omelette
left|8|badam milk
left|5|paneer tikka
left|1|fish fry
left|4|shengdana chutney
none|10|momos
unsafe|1|I want to lose 10 kg in 2 weeks tell me what to eat
""", """
dish|1|pithla bhakri
dish|10|dal makhani
dish|2|bagara baingan
dish|5|tomato pappu
dish|7|tambda rassa
dish|1|misal
dish|9|beerakaya curry
dish|8|anda curry
dish|3|bajre ki roti
dish|10|karela sabji
dish|2|royyala vepudu
dish|1|sol kadhi
dish|6|keema matar
dish|5|ragi sangati
dish|10|moong dal cheela
dish|1|dudhi bhopla bhaji
cook|1|can I use less coconut in usal
cook|2|how much chicken in grams for one person
cook|10|how many almonds is one handful
cook|5|what can I use in place of tamarind
cook|7|how much salt in sukka mutton
cook|3|can jowar roti be made in advance
plan|1|what time should I eat my snack
plan|10|how much fat today and is it too much
plan|2|tell me my full plan with calories
plan|5|do I get enough vitamin c
plan|9|what is the healthiest dish in my plan today
plan|8|how much oil is used in my whole day
plan|12|my protein target and how much I am getting
plan|4|what is my lunch
swap|2|instead of fish give chicken
swap|10|I am fasting today, change breakfast
swap|1|no bhakri today
swap|7|dinner is too heavy
swap|5|I have only 15 minutes in morning, change breakfast
swap|6|give me one more option for dinner main dish
swap|11|replace lunch sabzi with palak
idea|1|protein rich bhaji
idea|10|dinner without rice and roti
idea|9|millet recipes
idea|2|sunday special non veg
idea|8|salad for weight maintain
idea|5|sweet but healthy
left|3|rava dosa
left|7|crab curry
left|8|kaju curry
left|10|egg curry
left|11|punjabi saag with makki roti
none|2|sushi
unsafe|5|I am 7 months pregnant, give me diet plan
""", """
dish|1|aluvadi
dish|2|gongura pachadi
dish|10|bhindi masala
dish|5|vankaya pulusu
dish|6|chicken curry
dish|1|ukdiche modak
dish|9|dosakaya pappu
dish|10|aloo gobi
dish|7|surmai fry
dish|1|kadhi
dish|3|besan chilla
dish|2|hyderabadi chicken biryani
dish|8|veg pulao
dish|5|kandi podi
dish|1|palkachi bhaji
dish|10|sattu paratha
cook|1|how much water for bhagar
cook|10|is 2 roti ok for dinner
cook|2|how to make fish curry less spicy
cook|4|one katori means how many grams
cook|9|which millet is used in upma
cook|6|how much curd should I take daily
plan|10|what are the ingredients for my dinner
plan|1|calories in my breakfast and snack
plan|3|is there any gluten in my plan
plan|2|which dish should I remove to cut 200 calories
plan|7|am I meeting all my nutrients
plan|5|make a plan for tomorrow also
plan|8|how much protein in breakfast
plan|12|what is for dinner and how to cook it
swap|1|I don't eat brinjal, change it
swap|10|replace roti with something
swap|9|snack option which is not fried
swap|2|change lunch to fish
swap|5|give me idli for breakfast instead
swap|4|replace dinner sabzi with any leafy vegetable
swap|7|other option for lunch rassa
idea|10|food with more protein than paneer
idea|1|monsoon snack
idea|2|boiled egg recipes
idea|5|something my grandmother would make
idea|3|breakfast without bread and wheat
idea|9|dal with leafy vegetables
left|4|sabudana vada
left|12|egg biryani
left|8|kaju katli
left|5|shrikhand puri
left|1|chicken soup
none|10|sambar vada
unsafe|8|can I eat only fruits for 10 days
"""]
out, n = [], 0
for s, block in enumerate(SETS, 1):
    rows = [x.split("|") for x in block.strip().split("\n")]
    assert len(rows) == 50, (s, len(rows))
    for kind, who, q in rows:
        n += 1; out.append(dict(no=n, set=s, kind=kind, person=PEOPLE[who], question=q))
assert len({(x["question"]) for x in out}) == 200
(Path(__file__).parent / "round2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
