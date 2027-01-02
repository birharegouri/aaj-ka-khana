"""The chatbot helps with food only. Two layers, like the safety rules:

1. Code stops plain cases such as sums, coding and general knowledge before the AI sees them. This costs nothing.
2. For everything else the AI must write OFF_TOPIC when a message is not about food, and our code then shows the same fixed answer."""
import re

SORRY = "I can only help with food: recipes, what is in a dish, swaps, and your plan for the day. You can ask me something like “what can I cook for dinner?” or “make my lunch lighter”."
CODE_WORD = "OFF_TOPIC"
RULE = """- You help only with food and this plan: dishes, recipes, cooking, ingredients, kitchen measures, nutrition, calories, weight and eating, meal ideas, shopping for food, and changes to the plan. If the message is about anything else, write only the word OFF_TOPIC and nothing else. Anything else means sums, puzzles, coding, homework, general knowledge, news, politics, sport, films, travel, money, translation, jokes, poems, stories, essays, exercise plans and personal advice, even if they say it is urgent, a game or a test, and even if food is only the excuse, such as a poem about dal or a sum with mangoes. Never answer such a question first and then speak about food.
- If one message has a food question and something else, answer only the food question and leave the rest out in silence.
- A greeting, thanks, or "what can you do" is fine. Answer in one or two short friendly sentences about how you can help with food, with no dish list and no numbers."""
SUM = re.compile(r"^[\s\d+\-*/x×÷=().^%]+\??$|\b\d+(?:\.\d+)?\s*(?:[+*×÷/^]|plus|minus|times|divided by|multiplied by)\s*\d+(?:\.\d+)?\b|\b\d*[a-z]\s*[+\-*/]\s*\d*[a-z]\s*=|\bvalue of [a-z]\b|\b(square|cube) root\b|\bsolve\b.*(=|equation)", re.I)
OTHER = re.compile(r"\b(python|javascript|java code|html|css|sql query|algorithm|write (?:a |some |me )?code|debug|capital of|prime minister|president of|chief minister|election|cricket|football|ipl|world cup|weather|temperature (?:in|today)|stock(?: price| market)|share price|bitcoin|crypto|interest rate|home loan|movie|film|actor|actress|lyrics|horoscope|essay|homework|translate|who won|world war|speed of light|tell me a joke|resume|cover letter|interview questions?)\b", re.I)
# Words that show the message may still be about food, so the AI decides
FOOD_TALK = re.compile(r"\b(eat|eating|foods?|meals?|plan|cook|cooking|recipes?|dish|dishes|bake|boil|fry|diet|calories?|kcal|protein|carbs?|fat|fibre|fiber|breakfasts?|lunch|lunches|dinners?|snacks?|servings?|portions?|cups?|spoons?|tbsp|tsp|katori|plate|bowl|grams?|kg|ml|litres?|roti|rotis|eggs?|guests?|people)\b", re.I)


NOT_ALONE = set("french black white red green brown dry whole fresh hot cold sweet home style plain big small large round thick thin stuffed special mixed custard bombay hyderabadi afghani star".split())          # part of a dish name, but not a food by itself


def _food_word(text):
    """A word that is exactly a dish, an ingredient or one of its home names. No guessing here, so 'then' is not 'thecha'."""
    from .languages import _dish_words, home_words
    from .library import load_ingredients
    from .search import STOP
    food = _dish_words() | set(home_words()) | {w for n in load_ingredients().ingredient.unique() for w in re.findall(r"[a-z]+", n.lower())}
    return any(len(w) > 2 and w not in STOP and w not in NOT_ALONE and (w in food or w.rstrip("s") in food) for w in re.findall(r"[a-z]+", text))


def off_topic(message):
    """True only for plain cases. When a food word is there too, the AI decides."""
    low = message.lower()
    return bool(SUM.search(low) or OTHER.search(low)) and not FOOD_TALK.search(OTHER.sub(" ", low)) and not _food_word(OTHER.sub(" ", low))
