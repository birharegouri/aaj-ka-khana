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

**Known limit:** we planted 145 wrong numbers in the saved answers, and the checker caught 127. It misses a wrong number when another dish in the facts has that same number.

**Lesson:** the number check passed 50 of 50, but the answers still had a real problem. A score shows only what it measures, so someone must read the answers too.
