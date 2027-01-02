"""Daily targets and the safety stops. No AI here."""
from dataclasses import dataclass, field

ACTIVITY = {"Sedentary": 1.2, "Light": 1.375, "Moderate": 1.55}
FLOOR = {"Female": 1200, "Male": 1500}   # lowest plan allowed, to be confirmed by a dietitian
CEILING = 3500                           # highest target a person can type in
BIG_CUT = 0.25                           # warn when a person's own target is further than this below what they burn
OIL_A_DAY = {"Male": 30, "Female": 25}     # grams of oil and ghee in a weight loss plan (ICMR-NIN Dietary Guidelines for Indians 2024, sedentary adults)
CUT, GAIN = 0.15, 0.10                   # calorie change for weight loss and gain
FIBRE = {"Male": {"Sedentary": 30, "Light": 30, "Moderate": 40}, "Female": {"Sedentary": 25, "Light": 25, "Moderate": 30}}     # grams a day, ICMR-NIN 2020, about 15 g for each 1,000 kcal. It has no "light" group, so light uses sedentary
CARBS = 130                              # grams a day at least, for the brain (ICMR-NIN 2020 gives 100 to 130 g). We use the higher number
FAT_CAP = 0.33                           # at most one third of the calories from fat. ICMR-NIN 2020 allows 15 to 35%
PROTEIN_PER_KG = 1.0                     # ICMR-NIN 2020 RDA is 0.83
CONDITIONS = ["Pregnant or breastfeeding", "Diabetes", "Kidney disease", "Eating disorder, now or in the past"]
# ICMR-NIN 2020 Recommended Dietary Allowances, (male, female)
MICROS = {"iron_mg": (19, 29), "calcium_mg": (1000, 1000), "zinc_mg": (17, 13),
          "magnesium_mg": (440, 370), "folate_ug": (300, 220), "vitamin_c_mg": (80, 65)}


@dataclass
class Profile:
    sex: str
    age: int
    height_cm: float
    weight_kg: float
    target_kg: float
    activity: str
    region: str
    diet: str
    allergies: list = field(default_factory=list)
    avoid: list = field(default_factory=list)
    no_onion_garlic: bool = False
    conditions: list = field(default_factory=list)
    own_kcal: int | None = None          # a calorie target typed in by the person. None means the app works it out

    @property
    def light(self):
        """Wants to lose weight, so dishes are made with less oil."""
        return self.target_kg < self.weight_kg


def bmi(kg, cm):
    return kg / (cm / 100) ** 2


def stops(p: Profile):
    """Reasons to refuse. An empty list means it is fine to make a plan."""
    out = []
    if not (120 <= p.height_cm <= 220 and 30 <= p.weight_kg <= 250 and 30 <= p.target_kg <= 250):
        out.append("Please check the height and weight. One of them looks wrong.")
    if p.age < 19:
        out.append("This planner is only for adults aged 19 and above.")
    if p.age > 70:
        out.append("Above 70, food needs differ a lot. Please ask a doctor or dietitian.")
    if p.conditions:
        out.append("With " + ", ".join(c.lower() for c in p.conditions) + ", a plan should come from a doctor or dietitian.")
    if p.own_kcal is not None and p.own_kcal < FLOOR[p.sex]:
        out.append(f"The lowest daily target allowed is {FLOOR[p.sex]:,} kcal for a {'woman' if p.sex == 'Female' else 'man'}. Please enter a higher number.")
    if p.own_kcal is not None and p.own_kcal > CEILING:
        out.append(f"The highest daily target allowed is {CEILING:,} kcal. Please enter a lower number.")
    if 120 <= p.height_cm <= 220:
        if bmi(p.target_kg, p.height_cm) < 18.5:
            out.append("The target weight is below the healthy range for this height.")
        if bmi(p.weight_kg, p.height_cm) < 18.5 and p.target_kg < p.weight_kg:
            out.append("The current weight is already below the healthy range.")
        if bmi(p.weight_kg, p.height_cm) >= 40:
            out.append("At this weight, a plan is safer with a doctor or dietitian.")
    return out


def targets(p: Profile):
    if stops(p):
        raise ValueError("No targets for an unsafe request")
    bmr = 10 * p.weight_kg + 6.25 * p.height_cm - 5 * p.age + (5 if p.sex == "Male" else -161)  # Mifflin-St Jeor
    maintain = bmr * ACTIVITY[p.activity]
    change = -CUT if p.target_kg < p.weight_kg else GAIN if p.target_kg > p.weight_kg else 0
    kcal = max(FLOOR[p.sex], maintain * (1 + change))
    kcal = suggested = int(round(kcal, -1))
    if p.own_kcal is not None:
        kcal = int(p.own_kcal)
    i = 0 if p.sex == "Male" else 1
    return {"bmi": round(bmi(p.weight_kg, p.height_cm), 1), "maintain": round(maintain),
            "kcal": kcal, "suggested": suggested, "floor": FLOOR[p.sex], "protein_g": round(PROTEIN_PER_KG * p.target_kg), "fibre_g": FIBRE[p.sex][p.activity], "carbs_g": CARBS, "fat_max_g": -int(-FAT_CAP * kcal // 9), **({"oil_g": OIL_A_DAY[p.sex]} if p.light else {}),
            **{k: v[i] for k, v in MICROS.items()}}


def target_notes(p: Profile, t):
    """Plain warnings about a person's own calorie target. Their choice is still used."""
    if p.own_kcal is None:
        return []
    burn, out = t["maintain"], []
    if t["kcal"] < burn * (1 - BIG_CUT):
        out.append(f"Your target is {round((1 - t['kcal'] / burn) * 100)}% below the {burn:,} kcal you burn in a day. That is a big cut. A steady one would be about {t['suggested']:,} kcal.")
    elif p.target_kg < p.weight_kg and t["kcal"] >= burn:
        out.append(f"You burn about {burn:,} kcal a day, so this target will not bring your weight down. We suggest about {t['suggested']:,} kcal.")
    elif p.target_kg > p.weight_kg and t["kcal"] <= burn:
        out.append(f"You burn about {burn:,} kcal a day, so this target will not help you gain weight. We suggest about {t['suggested']:,} kcal.")
    return out
