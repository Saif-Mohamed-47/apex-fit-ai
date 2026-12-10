"""Calorie and macro maths.

Every number that decides a target lives in the TARGETS block below, so the
values can be reviewed and changed in one place without touching the maths.
The calculation itself is: Mifflin-St Jeor BMR, times an activity multiplier,
plus a goal adjustment. Protein and fat are grams per kilogram of body weight;
carbohydrates are whatever calories are left, and never zero.

Stored goals may be legacy labels (see docs/EVAL.md), so goals are normalised
before use.
"""

import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# TARGETS - the numbers to change. Values are not final; they are reviewed
# against the evidence and swapped here, never inside the maths below.
# ---------------------------------------------------------------------------

# Grams of protein per kilogram of body weight, per goal. A deficit needs more
# protein than maintenance to hold muscle.
PROTEIN_G_PER_KG = {
    "lose_fat": 2.2,
    "maintain": 1.8,
    "gain_muscle": 2.0,
}

# Grams of fat per kilogram of body weight, per goal.
FAT_G_PER_KG = {
    "lose_fat": 0.8,
    "maintain": 0.9,
    "gain_muscle": 1.0,
}

# Fat is never below this share of the calorie target (essential fats).
FAT_ENERGY_FLOOR = 0.20

# The lowest fat target we will trim to, in grams per kilogram.
FAT_MIN_G_PER_KG = 0.5

# The lowest protein target we will trim to when making room for carbs.
PROTEIN_MIN_G_PER_KG = 1.2

# Carbs are the remainder and never drop below this many grams.
MIN_CARBS_G = 50

# Calories added to (or taken from) maintenance for each goal.
GOAL_CALORIE_ADJUSTMENT = {
    "lose_fat": -500,
    "maintain": 0,
    "gain_muscle": 300,
}

# A calorie target is never planned below this.
MIN_CALORIES = 1200

# Activity multipliers applied to BMR. Anything else is rejected, not guessed.
ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "extreme": 1.9,
}

# The activity level used when a stored value is unusable. Never "sedentary":
# falling back to the lowest multiplier would quietly shrink someone's target.
FALLBACK_ACTIVITY_LEVEL = "moderate"

# Legacy goal labels written before the canonical set was fixed (see docs/EVAL.md).
GOAL_ALIASES = {
    "fat_loss": "lose_fat",
}

FORMULA_NAME = "Mifflin-St Jeor"


class UnknownActivityLevel(ValueError):
    """A stored activity_level that is not one of ACTIVITY_MULTIPLIERS."""


def normalize_goal(goal):
    """Maps legacy goal labels onto the canonical set used by the calculator."""
    clean = str(goal).lower().strip() if goal else ""
    return GOAL_ALIASES.get(clean, clean)


def activity_multiplier(activity_level):
    """The multiplier for an activity level, or UnknownActivityLevel."""
    key = str(activity_level).lower().strip() if activity_level else ""
    if key not in ACTIVITY_MULTIPLIERS:
        raise UnknownActivityLevel(
            f"Unknown activity_level {activity_level!r}. "
            f"Must be one of: {', '.join(sorted(ACTIVITY_MULTIPLIERS))}."
        )
    return ACTIVITY_MULTIPLIERS[key]


def calculate_bmr(weight_kg, height_cm, age, gender):
    """Basal metabolic rate in kcal (Mifflin-St Jeor)."""
    base = (10 * weight_kg) + (6.25 * height_cm) - (5 * age)
    if str(gender).lower().strip() == "male":
        return base + 5
    return base - 161


def calculate_tdee(weight_kg, height_cm, age, gender, activity_level):
    """Daily energy expenditure: BMR times the activity multiplier."""
    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    return round(bmr * activity_multiplier(activity_level))


def calculate_macros(weight_kg, age, height_cm, gender, activity_level, goal):
    """Calories and macros for a goal, with the reasoning that produced them.

    Returns the four targets plus a `calculation` block (BMR, the multiplier
    used, the goal adjustment, and the grams per kilogram behind protein and
    fat) and `notes` describing anything that had to be adjusted.
    """
    clean_goal = normalize_goal(goal)
    if clean_goal not in PROTEIN_G_PER_KG:
        raise ValueError(
            f"Unknown goal '{goal}'. Goal must be one of: "
            f"{', '.join(sorted(PROTEIN_G_PER_KG))}."
        )

    notes = []

    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    multiplier = activity_multiplier(activity_level)
    tdee = round(bmr * multiplier)

    requested_calories = tdee + GOAL_CALORIE_ADJUSTMENT[clean_goal]
    target_calories = max(MIN_CALORIES, requested_calories)
    calorie_floor_applied = target_calories != requested_calories
    if calorie_floor_applied:
        notes.append(
            f"Calorie target raised to the {MIN_CALORIES} kcal floor "
            f"(the goal adjustment alone would have given {requested_calories} kcal)."
        )

    # Protein and fat are set in grams per kilogram of body weight.
    protein_g = PROTEIN_G_PER_KG[clean_goal] * weight_kg
    protein_floor_g = PROTEIN_MIN_G_PER_KG * weight_kg

    fat_target_g = FAT_G_PER_KG[clean_goal] * weight_kg
    fat_floor_g = max(FAT_MIN_G_PER_KG * weight_kg, (FAT_ENERGY_FLOOR * target_calories) / 9.0)
    fat_g = fat_target_g
    if fat_g < fat_floor_g:
        fat_g = fat_floor_g
        notes.append(
            f"Fat raised to its {round(fat_floor_g)} g floor "
            f"({round(fat_floor_g / weight_kg, 2)} g/kg)."
        )

    # Carbs are the remainder. If they would fall below the minimum, give
    # calories back by trimming fat first and then protein, never by zeroing carbs.
    carbs_g = (target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0
    if carbs_g < MIN_CARBS_G:
        shortfall_kcal = 4 * (MIN_CARBS_G - carbs_g)

        trimmable_fat_kcal = max(0.0, (9 * fat_g) - (9 * fat_floor_g))
        fat_cut = min(shortfall_kcal, trimmable_fat_kcal)
        if fat_cut > 0:
            fat_g -= fat_cut / 9.0
            shortfall_kcal -= fat_cut
            notes.append("Fat trimmed towards its floor to keep carbohydrate above the minimum.")

        if shortfall_kcal > 0:
            trimmable_protein_kcal = max(0.0, (4 * protein_g) - (4 * protein_floor_g))
            protein_cut = min(shortfall_kcal, trimmable_protein_kcal)
            if protein_cut > 0:
                protein_g -= protein_cut / 4.0
                shortfall_kcal -= protein_cut
                notes.append("Protein trimmed towards its minimum to keep carbohydrate above the minimum.")

        carbs_g = (target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0
        if carbs_g < MIN_CARBS_G:
            carbs_g = MIN_CARBS_G
            notes.append(
                f"Macro floors need more calories than the {target_calories} kcal target, "
                f"so carbohydrate is held at its {MIN_CARBS_G} g minimum."
            )

    protein_g = round(protein_g)
    fat_g = round(fat_g)
    carbs_g = round(carbs_g)
    calories_from_macros = (4 * protein_g) + (4 * carbs_g) + (9 * fat_g)

    return {
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
        "target_calories": round(target_calories),
        "calculation": {
            "formula": FORMULA_NAME,
            "bmr": round(bmr),
            "activity_level": str(activity_level).lower().strip(),
            "activity_multiplier": multiplier,
            "tdee": tdee,
            "goal": clean_goal,
            "goal_adjustment_kcal": round(target_calories) - tdee,
            "calorie_floor_kcal": MIN_CALORIES,
            "calorie_floor_applied": calorie_floor_applied,
            "protein_g_per_kg": round(protein_g / weight_kg, 2) if weight_kg else 0.0,
            "fat_g_per_kg": round(fat_g / weight_kg, 2) if weight_kg else 0.0,
            "fat_floor_g": round(fat_floor_g),
            "carbs_are_remainder": True,
            "calories_from_macros": calories_from_macros,
        },
        "notes": notes,
    }


def safe_calculate_macros(weight_kg, age, height_cm, gender, activity_level, goal, user_id=None):
    """calculate_macros that survives unusable stored values, loudly.

    A bad goal falls back to 'maintain' and a bad activity level falls back to
    FALLBACK_ACTIVITY_LEVEL, so one bad row cannot take down the dashboard or
    the coach chat. Both fallbacks are logged and named in the response notes,
    so they are visible rather than silent.
    """
    notes = []
    effective_activity = activity_level
    try:
        activity_multiplier(activity_level)
    except UnknownActivityLevel:
        logger.error(
            "Unrecognised activity_level %r (user %s); using %r instead.",
            activity_level, user_id, FALLBACK_ACTIVITY_LEVEL,
        )
        notes.append(
            f"activity_level {activity_level!r} is not recognised; "
            f"used {FALLBACK_ACTIVITY_LEVEL!r}."
        )
        effective_activity = FALLBACK_ACTIVITY_LEVEL

    try:
        result = calculate_macros(weight_kg, age, height_cm, gender, effective_activity, goal)
    except ValueError:
        logger.warning(
            "Unrecognised goal %r (user %s); falling back to 'maintain' targets.",
            goal, user_id,
        )
        notes.append(f"goal {goal!r} is not recognised; used 'maintain'.")
        result = calculate_macros(weight_kg, age, height_cm, gender, effective_activity, "maintain")

    result["notes"] = notes + result["notes"]
    return result
