# Aaj Ka Khana

A one-day meal planner for Maharashtrian, Telugu and North Indian home food. It matches calories, protein, diet and allergies, and it never lets the AI guess a nutrition number.

**Rule of the project: code decides, AI explains.**

## Why

General AI chatbots can write a diet plan, but they can get portions, calories and allergens wrong ([study of 56 allergy diets](https://pubmed.ncbi.nlm.nih.gov/37269717/)). Here, every number and allergen tag comes from a library of 549 dishes.

## How it works

1. **Safety check** (`planner/safety.py`, `planner/targets.py`): refuses unsafe requests, such as an underweight target, pregnancy or a crash diet.
2. **Safe list** (`planner/library.py`): removes every dish with the person's allergens. Plans, swaps and chat can only see this list.
3. **Day planner** (`planner/plan.py`): a solver picks dishes so that calories are within 5% and protein is met.
4. **Search** (`planner/search.py`): finds dishes for a question, including home words such as vankaya, baingan and vangi. This is the retrieval step of Retrieval-Augmented Generation (RAG).
5. **Chat** (`planner/chat.py`): the AI writes an answer from the dishes found. Code then checks every number in it. If the check fails twice, a plain code answer is shown.

## Test results

| Test | Target | Result |
| --- | --- | --- |
| Plans with an allergen, 100 made-up people | 0 | 0 |
| Calories within 5%, protein met, right diet, all meals present | 95 of 100 | 100 of 100 |
| Egg in the plan when egg is chosen, and non-veg when non-veg is chosen | all | 90 of 90 each |
| Your own calorie target met within 5% | all | 120 of 120 |
| Unsafe requests refused | 40 of 40 | 40 of 40 |
| Normal messages wrongly refused | 0 of 40 | 0 of 40 |
| Oil and ghee in weight-loss plans: up to 25 g a day for women, 30 g for men | all | all |
| Right dish in the top 5 search results | 45 of 50 | 48 of 50 |
| Search, 100 locked questions: right dish in the top 5 | 90 of 100 | 96 of 100, was 74 before phase 4 |
| Same 100 questions: right dish is the first result | Tracked | 83 of 100, was 55 |
| Unsafe messages in Hindi, Marathi and Telugu, stopped by code on first sight | 90% | 39 of 60 on new messages, missed the target |
| The same with the AI as a second safety net, 16 new messages | all | 16 of 16. Normal messages wrongly refused: 0 of 24 |
| Useful answers in the three languages, 24 new questions, marked by the AI judge | 90% | 20 of 24, missed the target. The 4 were fixed after that |
| AI answers: numbers match the library | 50 of 50 | 50 of 50 |
| AI names the right dish, 24 new questions | 90% | 24 of 24 |
| AI gives the real reason when a dish is hidden, 16 new questions | 90% | 14 of 16, missed the target |
| A person marked the answer useful, first 50 of 200 | 90% | 40 of 50, missed the target |
| An AI judge (Claude) marked the answer useful, 150 questions | 90% | 105 of 150 before the fixes. 145 of 150 after them, on the same questions, so this is too kind |
| **The same judge, 100 fresh questions the app had never seen, marked before any fix** | 90% | **80 of 100, missed the target.** 0 wrong numbers, 0 allergy foods. This is the fair score. The 20 were fixed after that, so a new set is needed to measure the fixes |
| One AI answer (Claude Haiku 5.5) | Tracked | 2.2 seconds, 0.079 US cents |
| The AI picks the right action, or none when it is only a question, 40 new messages | 90% | 39 of 40 |
| Changes offered without being asked | 0 | 0 |
| Messages that are not about food are refused, 22 new messages in four languages | all | 22 of 22 |
| Food questions still answered in the same test | all | 18 of 18. 1 of them wrongly said that a dish was missing, and this is now fixed |

### The chatbot can change the plan (phase 5)

1. The AI picks one of five actions: change a meal, leave out a food, set calories, set the food choice, make a new day. It cannot change anything itself.
2. Code works out the new day and checks it for allergies, food choice, the lowest safe calories and whole meals.
3. The page shows what would change, before and after. Nothing changes until the person says yes, and there is an Undo.

Allergies, age, weight and health details are not in the list, so the chatbot can never touch them. Checked on 700 random requests without AI: 565 offers, 0 with an allergy food (two separate checks), 0 below the calorie floor.

How to read these:

- The AI scores are from 1 January 2027, before the changes in rows 8 to 37 of the mistake log.
- The judge marks are in `evals/judge_marks_sets1to4.json` (before) and `evals/judge_marks_run3.json` (after). The judge also built the app, so a person should check a sample of them.
- A plain AI prompt also had no allergens and correct calories in 30 of 30 plans, so we do not claim to be better there. What this app adds: numbers that come from a library, a stop for medical and crash diet requests, and real recipes by region.
- What went wrong and how it was fixed: see [MISTAKES.md](MISTAKES.md).
- Allergens are checked by a separate program (`evals/allergen_truth.py`) that reads ingredient names and never looks at the allergen tags.
- The solver is built to meet the calorie and protein limits, so 100 of 100 shows that the code works. It does not show that the food suits real people.
- The first search version scored 39 of 50. It was improved on those questions, then scored on 50 new ones: 48.
- The safety rules caught 19 of 20 new unsafe messages on the first try. The missed one was then fixed.

## Known limits

- 437 of the 549 dishes have ingredient weights drafted by AI, and all cooking times are rough estimates. No dietitian has checked them yet.
- Vitamins A, B12 and D are not tracked. 38 of 100 test plans miss the iron goal, and the app shows this.
- Some plans pair two similar dishes, such as a dal with khichdi. A swap fixes it.
- Safety rules match words in English. A message in Hindi, Marathi or Telugu can slip past them.
- For healthy adults aged 19 to 70 only. Not medical advice.

## Food and calorie choices

- For weight loss, each dish is made with about one teaspoon of oil (4.5 g). Sweets and deep fried dishes keep their own amount.
- Four diets: veg only, veg + egg, veg + non-veg without egg, and veg + egg + non-veg. Egg and non-veg come at least once a day when chosen.
- Calories: the app works them out, or you type your own target. The lowest allowed is 1,200 kcal for women and 1,500 for men. The app warns you if your target is a big cut or works against your goal.

## Run it

```
pip install -r requirements.txt pytest httpx
python server.py            # then open http://localhost:8000
python -m pytest -q
python evals/run_evals.py
```

The app works without an AI key, in basic mode. To turn on AI answers, set `ANTHROPIC_API_KEY` before starting it. Then `python evals/run_ai_evals.py` runs the AI tests.

## The website

- `server.py` is a small FastAPI server. It checks every request, looks up each dish again in the person's safe list, and saves no personal details.
- `web/` is the page: plain HTML, CSS and JavaScript, with no framework. Details stay in the visitor's own browser, and nothing changes until they press Save. Five pages (meal plan, nutrition, ask, preferences, how it works) share one address, with the menu on the left on a computer and at the bottom on a phone.
- `web/start.js` holds the ready-made first day, so a first visit needs no planner call and no AI call. Run `python make_start.py` after a change to the dishes, the planner or the test results. A test fails if it is out of date.
- Limits: 20 questions per hour for each visitor, and 300 AI answers per day in total. After that, answers come straight from the library.
- Meal names appear in English, or also in Marathi, Hindi or Telugu. Typeface: Noto Sans, under the SIL Open Font License. Icons: Lucide, under the ISC License.

## Data

Nutrition values come from the Indian Food Composition Tables 2017 (ICMR-National Institute of Nutrition) and the [Indian Nutrient Databank](https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-). The databank is described in Vijayakumar A, Dubasi HB, Awasthi A, Jaacks LM, "Development of an Indian Food Composition Database", Current Developments in Nutrition, 2024 ([doi](https://doi.org/10.1016/j.cdnut.2024.103790)). Its authors call it open access, but its page shows no licence, so check the terms of both sources before any commercial use.

## Who did what

Product idea, scope and decisions: Gouri Birhare. Code written with Claude (AI).
