"""A second opinion on allergens. It reads ingredient names only and never looks at the library's tags,
so it can catch a wrong tag. The planner does not use this file."""
import re
TRUTH = {
    "Milk": r"milk|curd|yog|ghee|butter(?!nut)|paneer|cream|cheese|khoa|whey",
    "Gluten": r"wheat|atta|maida|semolina|rava|\bsuji|vermicelli|daliya|bread|\bbun|oats|barley|hing|asafoetida|soy sauce",
    "Peanut": r"peanut|ground ?nut", "Tree nuts": r"almond|cashew|walnut|pista|hazel|pine ?nut",
    "Egg": r"\begg(?!plant)", "Fish": r"fish|surmai|rohu|catla|pomfret|mackerel|sardine|bombay duck|hilsa|salmon|tuna",
    "Shellfish": r"prawn|shrimp|crab|lobster|clam|squid|oyster(?! mushroom)", "Soy": r"soy|tofu", "Chickpea": r"chana|bengal gram|besan|chickpea|flour, gram|gram flour",
    "Mustard": r"mustard", "Sesame": r"sesame|gingelly|\btil\b", "Coconut": r"coconut"}
NOT = {"Milk": r"coconut milk|soya? milk|peanut butter"}


def found(ingredients):
    text = " ; ".join(ingredients).lower(); out = set()
    for a, pat in TRUTH.items():
        if re.search(pat, re.sub(NOT[a], " ", text) if a in NOT else text):
            out.add(a)
    return out
