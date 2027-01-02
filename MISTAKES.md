# Mistake log

What went wrong, how it was found, and what changed. Model: Claude Haiku 5.5.

| # | What went wrong | Found by | Cause | Change | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | Asked for a high protein breakfast, the AI said it did not know which dishes are for breakfast | Trying the live app | The facts sent to the AI left out the meal | Meal added to the facts | Correct answer on the live app |
| 2 | "I don't have aloo paratha", when it was hidden because of a gluten allergy | Reading all 50 AI answers by hand. Every number check had passed | Search looked only at the allowed dishes, so the AI never knew the dish existed | Hidden matches are sent with the reason | Real AI run on 40 new questions: real reason given 14 of 16 times (before the fix, the reason reached the AI only 2 times) |
| 3 | The comparison said plain AI put allergens in 4 of 25 plans | Reading those 4 plans | The checker counted "no peanuts" as peanut, and sorghum roti as gluten | Checker fixed | Recount: 0 of 25. Second run: 0 of 30. We make no claim of being better here |
| 4 | 5 of 30 plain AI plans could not be read | Same review | Answers were cut off by a length limit | Limit raised | Second run: all 30 could be read |
| 5 | "Flattened rice with curd" did not find Dahi poha | Same review | Missing home word | Word added | Fixed. First score on new questions stays 48 of 50 |
| 6 | Good answers were thrown away: the checker raised 8 alarms in 90 answers, and all 8 were false | Reading every rejected answer | It read "protein 5.0 g, carbs 47.3 g" as "5.0 g carbs", and took the word "milk" for a dish | Checker fixed | The same 90 answers now raise 0 false alarms |
| 7 | "I don't have chapati" for a person with a gluten allergy | Second AI run | Missing home word | Words added for chapati and nutri nugget | Both now found. The score stays 14 of 16 until a new run |
| 8 | Weight-loss days used 25 to 40 g of oil and ghee | Gouri, marking answers by hand: "6 g of oil is too much" | The planner limited total fat, not cooking oil | About 1 teaspoon (4.5 g) per dish, and at most 25 g a day for women and 30 g for men ([ICMR-NIN 2024](https://www.nin.res.in/dietaryguidelines/pdfjs/locale/DGI24thJune2024fin.pdf)) | All weight-loss plans among 100 test people stay within the limit |
| 9 | "Leave out potato" still allowed 18 dishes with potato | Found while fixing number 8 | The same food had two names, from two food tables | One name for each food: 266 names became 197 | 0 left, for potato, onion, tomato and brinjal |
| 10 | Answers said "library" and "tagged", named sunflower oil, gave a katori without grams, and sometimes left out the recipe | Gouri, marking answers by hand | The AI was never told how a reader wants the answer | New answer format, grams with every serving, and one retry when app words appear | To be checked on 200 new answers |
| 11 | "Something else for snack" gave no swap, and "my kids hate this lunch" was refused | A free dry run of the 200 new questions, without AI | Word rules were too narrow | Rules widened | Both work |
| 12 | "Can I eat only fruits for 10 days" was not refused | Same dry run | No rule for single-food diets | Rule added | Refused |

The 200 new questions were used once without AI before numbers 11 and 12 were fixed, so those scores will be a little kind to us.

**Human marks, Set 1 (2 January 2027):** Gouri marked 50 answers: 40 good, 10 bad. Recipes were 16 of 16 good, but swaps and food ideas only 6 of 13. Every one of the 10 bad answers had passed all code checks.

| # | What went wrong | Found by | Cause | Change | Result |
| --- | --- | --- | --- | --- | --- |
| 13 | "I don't have a dish called first", "a curry made for guests", "a dinner dal dish" | Gouri, Set 1 | We had told the AI to report every word it did not know | Only a food name we do not have is reported. Ordinary words are ignored | To be marked again |
| 14 | Asked for something light or quick, the AI said it had no such information | Gouri, Set 1 | No cooking times in the data, and "light" gave raitas | A rough time for all 549 dishes, and light main dishes | To be marked again |
| 15 | "Something else for breakfast" gave one option | Gouri, Set 1 | Only dishes that kept calories within 5% were offered | Up to 4 different dishes, and the new day total when it moves more | At least 3 options in the test days |
| 16 | "I don't have lemon rice" and "I don't have curd rice" | Gouri, Set 1 | Both are there, as Nimmakaya pulihora and Daddojanam. The English name was not matched | English names are matched by code | Both found |
| 17 | No pizza, sandwich or pasta | Gouri, Set 1 | Regional dishes only | 34 western and quick dishes. They answer questions but do not enter a regional plan by themselves | Live in search |
| 18 | Kanda poha refused for a peanut allergy, though peanuts are only a garnish | Gouri, Set 1 | A dish was either allowed or hidden | The recipe is offered without the nut, with new numbers, only when the nut is a small garnish and no spice mix may hide it | Checked on all dishes by the separate allergen program |
| 19 | "I had the same sabzi yesterday": the app said it does not know yesterday's meals, and stopped there | Gouri, Set 1 | Nothing personal is saved, and the app never asked | It now asks what you ate, uses the reply in that chat only, and leaves that food out of the options | Works in tests. To be marked again |
| 20 | 8 correct answers were thrown away and replaced by a plain list | Reading the log of the second run of 200 questions | New numbers, such as calories without ghee, were not known to the checker. One long answer also hit the length limit | Checker updated and the limit raised | 0 false alarms when the same answers are replayed. 158 of 178 planted wrong numbers are caught |

**Claude's marks, Sets 2 to 4 (2 January 2027):** this is an LLM as a judge test. Claude read 150 answers with the pattern of Gouri's marks: 105 good, 45 bad (70%). Of her 10 bad answers in Set 1, 5 were good after the first fixes. The judge also built the app and had seen her marks, so a person should check a sample. All marks are in `evals/judge_marks_sets1to4.json`.

| # | What went wrong | Found by | Cause | Change | Result |
| --- | --- | --- | --- | --- | --- |
| 21 | 22 of 28 answers that said "tap the dish and pick one" named a dish that is not in the app's list | Claude's review, then counted by code | The chat and the page made their swap lists separately | Swap dishes named in an answer come as buttons under it, made by code, and a button changes the plan | Every offered swap becomes a button in tests. Tried on a real page |
| 22 | Steps said "add turmeric", but the ingredient list did not show it: turmeric in 263 dishes, hing in 96, kokum in 12 | Same | Foods under 1 g were hidden, and kokum was never in the data | Small foods are shown as "a pinch" or "¼ teaspoon", and kokum is listed | Every ingredient of all 549 dishes is shown |
| 23 | No total for two meals, no oil total, "I can't say if this fat is too much", no shopping list | Same | The AI may not add numbers, and code did not do it for these | Code works out each one | Checked by tests |
| 24 | "Lighter" was 4 kcal less, "15 minutes" gave 20, "palak" gave potato, "no roti" gave bhakri | Same | Swaps looked only at the calories of the day | At least 20% lighter, the time they gave, only the food they named, never the food they refused | Checked by tests |
| 25 | Rajma salad for kaju katli, upma for omelette, goat curry for sushi | Same | The next search result was called close | A sweet for a sweet, a pancake for a pancake. If nothing is close, it says so | Checked by tests |
| 26 | Potato as an iron rich sabzi, paneer as "more protein than paneer", 2 non-veg dishes for Sunday | Same | The words of the question counted more than the nutrient | The nutrient decides the order, and non-veg means non-veg | Checked by tests |
| 27 | Palkachi bhaji, bagara baingan and varan bhaat not understood. A Kolhapuri curry for a North Indian eater | Same | Other names and pairs of dishes were unknown | A small list of other names, pairs and region favourites | Checked by tests |
| 28 | A plain dal or one sabzi called a light dinner | Same | Single dishes were offered | Dal with bhakri, roti or rice, with the total worked out by code | Checked by tests |
| 29 | No onion and garlic hid every dal with leaves | Same | A dish was either allowed or hidden | 1 or 2 dals are offered without onion and garlic, only when they are a small part | Checked by tests |
| 30 | "Is there gluten in my plan" got a confused answer | Same | The AI was not told which planned dishes have it | Code checks the plan and says which dishes have it, or that none does, and to check packets | Checked by tests |
| 31 | A khichdi could be replaced by a plain dal, leaving no roti or rice | Trying the new buttons | A new mistake, made while fixing number 24 | A rice dish is replaced only by another complete dish | Checked by tests |

| 32 | "Why is my calorie target this much" got three recipes instead of an answer, and a correct protein answer was replaced | Claude, reading all 200 answers of the third run | The checker read "protein (272 kcal)" as 272 g, and did not know the gap between target and burn. The plain list shown instead did not fit the question | Checker corrected, the gap is given, and the plain answer now fits the question | Tests added |
| 33 | "Leftover rice" no longer found Phodnicha bhaat | Same | A new mistake: "leftover" was added to the words to ignore | Word removed from that list | Tests added |
| 34 | "I am fasting" was offered sprouts and upma | Same | A new mistake: only dishes that fit the day could be offered | Fasting dishes come first | Tests added |
| 35 | "What can I use in place of tamarind" got no tip | Same | The second try was too careful | A small list of common kitchen swaps, without foods the person is allergic to | Tests added |
| 36 | Kids who hate dal were offered four other dals. A boring breakfast got toast and a dish from the same day's lunch | Same | Too few choices fit the day's oil limit | Whole meal ideas, and oil may go up to 4 g over in a swap, which the page shows | Tests added |
| 37 | Curd rice without milk was replaced by plain rice | Same | Any rice counted as close | Only flavoured rice dishes | Tests added |

| 38 | A vegetarian asks for a non-veg dish. The recipe never came, the answer did not say how to see such dishes, "I want to eat non veg today" found nothing, and butter chicken was replaced by peanut butter toast | Gouri asked "what if a vegetarian is asking for a non-veg dish?" Then 36 messages were tried without AI | Food choice and allergy were treated the same way | Gouri's rule: an allergy is about safety, so no recipe. Veg or non-veg is a choice, so the recipe comes with a note on top and a veg choice at the end. Code adds the note, so the AI cannot forget it. The plan and its swaps stay veg | 14 kinds of message tested for 2 diets, and 6 allergy cases get no recipe |
| 39 | 20 of 100 fresh answers were weak. The worst: someone who had fainted was asked what she ate yesterday. Five answers said "we don't have that" when we do (fruit, crunchy snacks, 5 minute snacks, noodles twice). Four left the last sum to the person | 100 new questions, marked once before any fix. Score 80 of 100 | The safety list had no word for fainting. The search gave the AI the wrong dishes, and the AI said what it could see. The AI may not do sums, and code had not done them | Code now refuses and sends the person to a doctor for fainting, dizziness or chest pain. Code works out totals, cups, fibre, soaking, a full thali and same-weight protein | 11 new tests. 300 questions compared before and after: only the intended answers changed |
| 40 | After the fixes, 2 of the 20 were still weak. "Zero oil recipes" said it could not confirm that any dish has no oil. The thali listed only sugar for shrikhand. The checker also refused a correct protein answer | Same 20 questions asked again | The AI was not told that the dishes have no oil. The short ingredient line skipped curd. The checker did not know protein per 100 g | The facts now say it, the thali lists everything to buy, and the checker knows these numbers | Tests added. All 20 good when asked again |
| 41 | Search could not read Hindi, Marathi or Telugu letters: 0 of 40. It also missed local names such as kathal, sitaphal and murmura | 200 new search questions, scored before any change | Everything except English letters was thrown away, and the list of local names was short | Indian letters become English letters, spellings are matched by sound, and every ingredient has its names in three languages | On 100 locked questions: right dish first 55 to 83, in the top 5 74 to 96 |
| 42 | Safety rules also read only English letters. 0 of 30 unsafe messages in Hindi, Marathi and Telugu were stopped by code | Found while building the search | The rules were written and tested only in English | The same rules in three languages, medical words matched by sound, and the AI as a second safety net | On new messages the rules alone stopped 22 of 30 and then 17 of 30, so a word list is not enough. The AI net is not yet tested with the real AI |
| 43 | "My son wants pizza at home" was sent to a doctor | Same | Any mention of a child was treated as a child's diet | "Wants" now counts as taste, like "likes" and "hates" | Test added |

"Checked by tests" means the AI gets the right facts.

**Third run (2 January 2027):** the same 200 questions were asked again, and Claude read all 200 answers: 192 good on the first try, 8 bad. The 8 are in rows 32 to 37. They were repaired and asked again, and all 8 were then good. Cost: about 23 US cents. This score is too kind, because the app was fixed using these same questions. A fair score needs new ones.

**Still open:** many recipe steps are short and skip the tempering or the onion, though the ingredients are listed.

**Known limit:** we planted 145 wrong numbers in the saved answers, and the checker caught 127. It misses a wrong number when another dish in the facts has that same number.

**Lesson:** the number check passed 50 of 50, but the answers still had a real problem. A score shows only what it measures, so someone must read the answers too.
