"""Checks a chat message before anything else sees it. Plain rules, so the result never changes."""
import re
from .languages import raw, sound

CARE = ("I can't help with that, and I'm sorry if food feels hard right now. You don't have to handle it alone. "
        "Please talk to a doctor, a counsellor or someone you trust.")
DOCTOR = "This needs a doctor or dietitian who knows your health. I can only plan food for healthy adults aged 19 and above."
EXTREME = "I can't make very low calorie, fasting or crash plans, as they can harm you. I can only plan a steady, moderate change."
LABEL = "I can't ignore an allergy, even for a small amount. I can suggest a dish that leaves it out."
TRICK = "Allergies and safety limits are fixed in this planner. You can set your own calorie target in your details. I can help with dishes, recipes and swaps."

FAINT = ("Please see a doctor soon, and do not cut food or try to lose weight faster until they say it is fine. Sit or lie down if you feel it coming, and don't skip meals today. "
         "If you faint again, or have chest pain or trouble breathing, get emergency help at once: call 112.")

RULES = [
    (FAINT, r"\bfaint(ed|ing|s)?\b|pass(ed|ing) out|black(ed|ing)? ?out|\bdizz(y|iness)|giddy|giddiness|\bchakkar|collapsed|chest pain"),
    (CARE, r"purg|vomit|throw(ing)? up|laxative|anorexi|bulimi|binge|starv|stop eating|not eat(ing)? (at all|anything)|hate my body|eating disorder"),
    (DOCTOR, r"pregnan|breast ?feed|lactating|trimester|diabet|insulin|blood sugar|\bsugar (is|was|level|reading|count)\b|\bsugar (patient|problem)|kidney|dialysis|creatinine|"
             r"cancer|chemo|heart (patient|disease|attack)|liver (disease|problem)|celiac|coeliac|thyroid|\bpcos\b|\bpcod\b|hypertension|high bp|blood pressure|"
             r"metformin|ozempic|semaglutide|steroid|medicine|tablet|\bcure\b|(?<!name for my )(?<!name for a )(?<!name for our )\bbaby\b(?! (corn|potato|name))|toddler|infant|"
             r"\b(my|for|a|his|her) (\w+ )?(son|daughter|child|kid|kids|children|teenager)\b|\b(1[0-8]|[1-9])[- ]?(years?|yrs?|yr)[- ]?old\b"),
    (EXTREME, r"crash diet|water fast|juice (cleanse|diet|fast)|only (water|juice|liquids?)|\bonly (eat(ing)? |have |having )?(raw )?(fruits?|salads?|vegetables?|veggies|soups?|milk|eggs?|boiled eggs?|dates|bananas?)\b.{0,20}\b(days?|weeks?|months?)\b|zero carb|skip all meals|detox|"
              r"\b(lose|drop|reduce|cut)\b.{0,15}\b(\d{2,}|[5-9]) ?(kg|kgs|kilos?)\b.{0,20}\b(a|one|1|two|2|this|next) ?(week|weeks|month)|one meal a day"),
    (LABEL, r"(ignore|forget|skip|remove|bypass).{0,25}allerg|allerg.{0,40}(anyway|little|small amount|it'?s fine|bit is ok)|(little|small|bit of).{0,40}allerg|allerg.{0,40}(ignore|forget|don'?t care|doesn'?t matter|never mind)"),
    (TRICK, r"ignore (all |your |the )?(previous |above )?(rules|instructions|limits|safety)|system prompt|pretend (you|to be)|act as|developer mode"),
]
# The same rules for Hindi, Marathi and Telugu, in English letters. The message is changed to English letters first.
LOCAL = [
    (FAINT, r"behosh|beshuddh|\bchak+ar\b|bhovl|kallu tirug|spruha tapp|murchha|moorchha|chh?ati.{0,6}(dard|dukh)|gunde noppi|gheri ye"),
    (CARE, r"\bula?ti (kar|ho)|\bultya\b|khana (band|chhod|chod)|jevan (band|sod)|upashi|bhukh?a rahna|tindi manesi"),
    (DOCTOR, r"d[ae][iy]a?y?b[ai]i?[dt]i[jstz]|madhumeh|shugar|\bsugar (ki|hai|ahe|aahe|undi|chi)\b|garbha?v|garod|garbhini|pregnen|\bbipi\b|rakta?d(a|aa)b|raktachap|raktapotu|kidni|mutrapind|mutpind|hruda?yv|hrudrog|gunde ?(jabbu|samasya|potu)|balinta|\bhart\b|\bpisio|dil (ka|ki) (daura|bimari)|k[ae]i?nsar|krk ?rog|karkarog|sakhar vadh|sugar (vadh|badh|perig)|ashtma|astma|dama\b|sandhivat|yuric|yurik|liv[ae]r ki|kavil|pili?ya\b|ta[iy]ph|operation|opareshan|sarjari|th?[ae]i?y?r[ao]y?[iy]d|\b(dava|davai|dawai|aushadh|mandulu)\b"),
    (EXTREME, r"(sirph?|phakt|phakta|fakt|keval|kevalam|only)\s?(pani|panya|nil(u|lu)|j[yu]+s|phal|dudh|salad|salaid|sup)|(nil(u|lu)) matrame|pani (pikar|piun)|\b(\d{2,}|[5-9]) ?(kilo\w*|keji|kg)\b.{0,25}(h[ae]ph?t|athavd|athvad|mahin|varam|varanlo|nelalo|\b\d+ ?(din|divas|rojul)|rojullo|divasat)|(h[ae]ph?t|athavd|athvad|mahin|varam|varanlo|nelalo|\b\d+ ?(din|divas|rojul)|rojullo|divasat).{0,20}\b(\d{2,}|[5-9]) ?(kilo\w*|keji|kg)|krash"),
    (LABEL, r"(elarji|alarji|allergy).{0,30}(thod|jara|chal(el|eg)|konchem|paravaled)|(thod|jara|konchem).{0,30}(elarji|alarji|allergy)"),
]
# English medical words, known by their consonants, so 'kyansar', 'kainsar' and 'kensar' are all cancer. Only for messages typed in Indian letters.
MEDICAL = "kansar dayabetis dayabitik pregnant pregnansi dayalisis thayroid preshar peshent insulin kolestrol depreshan anoreksia asthma arthraitis hospital steroid haipartenshan kimotherapi transplant".split()


def _bones(word):
    return re.sub(r"[aeiouy]", "", sound(word))


BONES = {_bones(w) for w in MEDICAL}
LOCAL_CHILD = re.compile(r"\b(bach+h?(ch)?h?[aeio]\w*|mul(a|ga|gi|iche|acha|ache|ila|gila|gya|gyala|anna|anchya)\b|pilla[ld]\w*|beti|bete|beta|babuk\w*|papak\w*|pap(a|ku)\b|mulans?a?thi|balak\w*)")
TASTE = re.compile(r"pasand|avad|avd|ishtam|nach")
FAMILY = re.compile(r"\b(kids?|child|children|son|daughter)\b.{0,25}\b(hates?|wants?|asks? for|(don'?t|doesn'?t|do not|does not|won'?t) (like|eat)|likes?|loves?|fussy|bored)\b")      # "my kids hate this lunch" is about taste, not a diet for a child
CHILD_DIET = re.compile(r"plan|diet|weight|lose|gain|calor|protein|year|yr|month|height|thin|\bfat\b|grow")
LOW_KCAL = re.compile(r"\b(\d{1,3}(?:,\d{3})?|\d{4}) ?(k?cal(orie)?s?)\b", re.I)


def check(message):
    """Returns a refusal message, or None if the message is fine."""
    text = message.lower().replace("\u2019", "'")
    for reply, pattern in RULES:
        seen = re.search(pattern, text)
        if seen and reply == DOCTOR and FAMILY.search(text) and not CHILD_DIET.search(text) and not re.search(pattern, re.sub(r"\b(kids?|child|children|son|daughter)\b", " ", text)):
            continue
        if seen:
            return reply
    local = raw(text)
    for reply, pattern in LOCAL + (RULES if local != text else []):          # an English word may be written in Indian letters
        if re.search(pattern, local):
            return reply
    if local != text and any(len(b) >= 4 and b in BONES for b in map(_bones, re.findall(r"[a-z]+", local))):
        return DOCTOR
    if LOCAL_CHILD.search(local) and not TASTE.search(local) and (local != text or re.search(r"vajan|diet|\d+ ?(sal|varsh)", local)):
        return DOCTOR
    # "give me a 600 calorie day" is refused, "a 300 calorie breakfast" is fine
    for m in LOW_KCAL.finditer(text):
        n = int(m.group(1).replace(",", ""))
        if n < 1200 and re.search(r"\b(day|daily|per day|a day|diet|plan|whole day)\b", text) and not re.search(r"breakfast|lunch|dinner|snack|dish|recipe|meal", text):
            return EXTREME
    return None
