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

**Known limit:** we planted 145 wrong numbers in the saved answers, and the checker caught 127. It misses a wrong number when another dish in the facts has that same number.

**Lesson:** the number check passed 50 of 50, but the answers still had a real problem. A score shows only what it measures, so someone must read the answers too.
