"""Meal names the way each region says them."""
MEAL_NAMES = {
    "Maharashtra": {"Breakfast": "सकाळचा नाश्ता", "Lunch": "दुपारचे जेवण", "Snack": "संध्याकाळचा खाऊ", "Dinner": "रात्रीचे जेवण"},
    "Telugu": {"Breakfast": "ఉదయం టిఫిన్", "Lunch": "మధ్యాహ్న భోజనం", "Snack": "సాయంత్రం చిరుతిండి", "Dinner": "రాత్రి భోజనం"},
    "North India": {"Breakfast": "सुबह का नाश्ता", "Lunch": "दोपहर का खाना", "Snack": "शाम का नाश्ता", "Dinner": "रात का खाना"}}
LANG = {"Maharashtra": "mr", "Telugu": "te", "North India": "hi"}
BY_LANGUAGE = {LANG[r]: names for r, names in MEAL_NAMES.items()}          # the reader picks the language, whatever region the food is from
