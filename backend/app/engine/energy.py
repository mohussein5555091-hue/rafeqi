"""The one calorie formula (spec 6.3): 4 kcal per gram of protein and of carbs, 9 per gram of fat.

Every calorie number Rafeqi shows (a food, a meal, a day) comes from here, so a user who looks up each ingredient's
protein, carbs and fat and multiplies by 4/4/9 gets the same numbers. The USDA `kcal` in foods.yaml is never used.
"""


def kcal_of(protein: float, carbs: float, fat: float) -> float:
    return 4 * protein + 4 * carbs + 9 * fat
