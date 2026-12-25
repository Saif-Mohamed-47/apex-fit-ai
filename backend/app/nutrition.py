"""Calorie and macro maths.

Every number that decides a target lives in the TARGETS block below.

The shape of the calculation:

    BMR (Mifflin-St Jeor)
      x lifestyle factor (habitual activity, no training in it)
      + training energy from METs (resistance training, days per week)
      = estimated maintenance
      +/- the goal's rate of change
      = calorie target, floored

Protein and fat are set first, in grams per kilogram of body weight; carbs are
whatever calories are left, with a floor that is defended by taking fat down to
its own floor and then by giving calories back.

A measured expenditure value may be passed in and will replace the estimate.
That is the hook for the correction loop; nothing measures it yet.
"""

import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# TARGETS - the numbers to change. Values are reviewed against the evidence and
# swapped here, never inside the maths below.
# ---------------------------------------------------------------------------

# Rate of change as a percentage of body weight per week, per goal.
# Gain defaults depend on the training level; loss and maintenance do not.
RATE_OF_CHANGE_PCT = {
    "lose_fat": {"default": 0.5, "min": 0.5, "max": 1.0},
    "gain_muscle": {
        "default": {"beginner": 0.35, "intermediate": 0.35, "advanced": 0.25},
        "min": 0.25,
        "max": 0.5,
    },
    "maintain": {"default": 0.0, "min": 0.0, "max": 0.0},
}

# Energy in a kilogram of body mass, and the days it is spread over.
KCAL_PER_KG_BODYWEIGHT = 7700
DAYS_PER_WEEK = 7

# A gaining target never adds more than this share of maintenance.
GAIN_SURPLUS_CAP_FRACTION = 0.20

# Protein in grams per kilogram of body weight, per goal, with a hard cap.
PROTEIN_G_PER_KG = {
    "lose_fat": 2.2,
    "maintain": 1.8,
    "gain_muscle": 1.8,
}
PROTEIN_HARD_CAP_G_PER_KG = 2.6

# Fat is a share of the calorie target, clamped between a floor and a ceiling.
FAT_ENERGY_FRACTION = 0.25
FAT_MIN_G_PER_KG = 0.5
FAT_MIN_G = 40
FAT_MAX_G_PER_KG = 1.0

# Carbs are the remainder. Anyone training this many days a week gets the higher
# floor; nobody ever goes below the absolute minimum.
CARBS_TRAINING_DAYS = 3
CARBS_MIN_G_PER_KG_TRAINING = 2.0
CARBS_ABSOLUTE_MIN_G_PER_KG = 1.0

# A calorie target is never planned below this.
MIN_CALORIES = 1200

# Lifestyle factors: habitual activity only, with training counted separately.
LIFESTYLE_FACTORS = {
    "desk": 1.2,
    "mixed": 1.3,
    "on_feet": 1.4,
}
DEFAULT_LIFESTYLE_ACTIVITY = "mixed"

# What each lifestyle level is called when a note is shown to the user.
LIFESTYLE_ARABIC = {
    "desk": "شغل مكتبي",
    "mixed": "حركة متوسطة",
    "on_feet": "شغل واقف",
}


def lifestyle_arabic(lifestyle):
    return LIFESTYLE_ARABIC.get(str(lifestyle or "").lower(), "حركة متوسطة")

# Stored rows only have the old five-step activity_level. Map it onto the
# lifestyle factor so those rows keep working; new rows set lifestyle_activity.
LEGACY_ACTIVITY_TO_LIFESTYLE = {
    "sedentary": "desk",
    "light": "mixed",
    "moderate": "mixed",
    "active": "on_feet",
    "extreme": "on_feet",
}

# Training energy: kcal per minute = MET x 3.5 x kg / 200.
RESISTANCE_TRAINING_MET = 6.0
MET_OXYGEN_ML_PER_KG_MIN = 3.5
MET_DIVISOR = 200
DEFAULT_SESSION_MINUTES = 60

# Legacy goal labels written before the canonical set was fixed (see docs/EVAL.md).
GOAL_ALIASES = {
    "fat_loss": "lose_fat",
}

FORMULA_NAME = "Mifflin-St Jeor"

EXPENDITURE_ESTIMATED = "estimated"
EXPENDITURE_MEASURED = "measured"


class UnknownActivityLevel(ValueError):
    """A stored activity_level that is not one of LEGACY_ACTIVITY_TO_LIFESTYLE."""


def normalize_goal(goal):
    """Maps legacy goal labels onto the canonical set used by the calculator."""
    clean = str(goal).lower().strip() if goal else ""
    return GOAL_ALIASES.get(clean, clean)


def lifestyle_factor(lifestyle_activity):
    """The lifestyle multiplier for a named activity level."""
    key = str(lifestyle_activity).lower().strip() if lifestyle_activity else ""
    if key not in LIFESTYLE_FACTORS:
        raise ValueError(
            f"Unknown lifestyle_activity {lifestyle_activity!r}. "
            f"Must be one of: {', '.join(sorted(LIFESTYLE_FACTORS))}."
        )
    return LIFESTYLE_FACTORS[key]


def legacy_lifestyle_activity(activity_level):
    """The lifestyle level a stored five-step activity_level maps onto."""
    key = str(activity_level).lower().strip() if activity_level else ""
    if key not in LEGACY_ACTIVITY_TO_LIFESTYLE:
        raise UnknownActivityLevel(
            f"Unknown activity_level {activity_level!r}. "
            f"Must be one of: {', '.join(sorted(LEGACY_ACTIVITY_TO_LIFESTYLE))}."
        )
    return LEGACY_ACTIVITY_TO_LIFESTYLE[key]


def training_kcal_per_session(weight_kg, session_minutes):
    """Energy one resistance session costs (MET formula)."""
    return (
        RESISTANCE_TRAINING_MET
        * MET_OXYGEN_ML_PER_KG_MIN
        * weight_kg
        / MET_DIVISOR
        * session_minutes
    )


def calculate_bmr(weight_kg, height_cm, age, gender):
    """Basal metabolic rate in kcal (Mifflin-St Jeor)."""
    base = (10 * weight_kg) + (6.25 * height_cm) - (5 * age)
    if str(gender).lower().strip() == "male":
        return base + 5
    return base - 161


def calculate_tdee(
    weight_kg,
    height_cm,
    age,
    gender,
    activity_level,
    days_per_week=0,
    session_minutes=None,
    lifestyle_activity=None,
):
    """Estimated daily expenditure: BMR x lifestyle factor + training energy."""
    lifestyle = lifestyle_activity or legacy_lifestyle_activity(activity_level)
    minutes = DEFAULT_SESSION_MINUTES if session_minutes is None else session_minutes
    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    per_session = training_kcal_per_session(weight_kg, minutes)
    training_daily = per_session * (days_per_week or 0) / float(DAYS_PER_WEEK)
    return round((bmr * lifestyle_factor(lifestyle)) + training_daily)


def _rate_of_change_pct(goal, level):
    """The weekly rate of change for a goal, as a percentage of body weight."""
    settings = RATE_OF_CHANGE_PCT[goal]
    default = settings["default"]
    if isinstance(default, dict):
        chosen_level = level if level in default else "intermediate"
        return default[chosen_level]
    return default


def calculate_macros(
    weight_kg,
    age,
    height_cm,
    gender,
    activity_level,
    goal,
    level=None,
    days_per_week=0,
    lifestyle_activity=None,
    session_minutes=None,
    measured_expenditure_kcal=None,
):
    """Calories and macros for a goal, with the reasoning that produced them.

    `activity_level` is the stored five-step value and is only used to pick a
    lifestyle factor when `lifestyle_activity` is not given.

    `measured_expenditure_kcal` is the hook for a measured maintenance value.
    When it is passed, it replaces the estimate and the response says so.
    """
    clean_goal = normalize_goal(goal)
    if clean_goal not in PROTEIN_G_PER_KG:
        raise ValueError(
            f"Unknown goal '{goal}'. Goal must be one of: "
            f"{', '.join(sorted(PROTEIN_G_PER_KG))}."
        )

    notes = []

    # --- expenditure -----------------------------------------------------
    lifestyle = lifestyle_activity
    if not lifestyle:
        lifestyle = legacy_lifestyle_activity(activity_level)
        notes.append(
            "مفيش نشاط يومي محفوظ، فحسبناه من إعدادك القديم: "
            f"{lifestyle_arabic(lifestyle)}. راجعه من الإعدادات."
        )
    factor = lifestyle_factor(lifestyle)
    minutes = DEFAULT_SESSION_MINUTES if session_minutes is None else session_minutes
    days = days_per_week or 0

    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    per_session_kcal = training_kcal_per_session(weight_kg, minutes)
    training_kcal_per_day = per_session_kcal * days / float(DAYS_PER_WEEK)
    estimated_tdee = round((bmr * factor) + training_kcal_per_day)

    if measured_expenditure_kcal:
        tdee = round(measured_expenditure_kcal)
        expenditure_source = EXPENDITURE_MEASURED
        notes.append(
            "حسبنا الحرق من وزنك وأكلك المسجّل بدل المعادلة، فكمّل تسجيلهم."
        )
    else:
        tdee = estimated_tdee
        expenditure_source = EXPENDITURE_ESTIMATED

    # --- calories from the rate of change --------------------------------
    rate_pct = _rate_of_change_pct(clean_goal, level)
    rate_kg_per_week = weight_kg * rate_pct / 100.0
    rate_kcal_per_day = rate_kg_per_week * KCAL_PER_KG_BODYWEIGHT / DAYS_PER_WEEK

    if clean_goal == "lose_fat":
        adjustment = -rate_kcal_per_day
    elif clean_goal == "gain_muscle":
        surplus_cap = GAIN_SURPLUS_CAP_FRACTION * tdee
        adjustment = min(rate_kcal_per_day, surplus_cap)
        if adjustment < rate_kcal_per_day:
            notes.append(
                "قلّلنا الزيادة شوية، لأن الزيادة السريعة أغلبها بيطلع دهون."
            )
    else:
        adjustment = 0.0

    requested_calories = tdee + adjustment
    target_calories = max(MIN_CALORIES, requested_calories)
    # The floor applied only when the goal would have gone below it. Comparing
    # the rounded numbers instead flagged every target that was not a whole
    # calorie, and told the user the floor moved a number it never touched.
    calorie_floor_applied = requested_calories < MIN_CALORIES
    if calorie_floor_applied:
        notes.append(
            f"رفعنا التارجت لأقل حد آمن ({MIN_CALORIES} كالوري)، لأن هدفك كان "
            f"هيطلعه {round(requested_calories)} كالوري."
        )

    # --- protein ---------------------------------------------------------
    protein_g = PROTEIN_G_PER_KG[clean_goal] * weight_kg
    protein_cap_g = PROTEIN_HARD_CAP_G_PER_KG * weight_kg
    protein_capped = protein_g > protein_cap_g
    if protein_capped:
        protein_g = protein_cap_g
        notes.append("البروتين عند أقصى حد مفيد؛ الزيادة عنه مش بتزوّد عضل.")

    # --- fat -------------------------------------------------------------
    fat_floor_g = max(FAT_MIN_G_PER_KG * weight_kg, FAT_MIN_G)
    fat_ceiling_g = FAT_MAX_G_PER_KG * weight_kg
    fat_g = (FAT_ENERGY_FRACTION * target_calories) / 9.0
    if fat_g < fat_floor_g:
        fat_g = fat_floor_g
        notes.append(f"رفعنا الدهون لأقل حد صحي ({round(fat_floor_g)} جم).")
    elif fat_g > fat_ceiling_g:
        fat_g = fat_ceiling_g
        notes.append(
            f"الدهون وصلت لأقصى حد ({round(fat_ceiling_g)} جم) لأن السقف بيتحسب على وزنك. "
            "لو عايز دسم أكتر، قلّل من الكاربوهيدرات."
        )

    # --- carbs, and the floors that defend them ---------------------------
    carb_floor_g = CARBS_ABSOLUTE_MIN_G_PER_KG * weight_kg
    if days >= CARBS_TRAINING_DAYS:
        carb_floor_g = CARBS_MIN_G_PER_KG_TRAINING * weight_kg

    carbs_g = (target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0
    if carbs_g < carb_floor_g:
        shortfall_kcal = 4 * (carb_floor_g - carbs_g)

        # 1. Fat comes down to its floor first.
        trimmable_fat_kcal = max(0.0, (9 * fat_g) - (9 * fat_floor_g))
        fat_cut = min(shortfall_kcal, trimmable_fat_kcal)
        if fat_cut > 0:
            fat_g -= fat_cut / 9.0
            shortfall_kcal -= fat_cut
            notes.append(
                "قلّلنا الدهون لأقل حد عشان الكارب يفضل فوق الحد الأدنى."
            )

        # 2. Then the deficit gives way: the calorie target moves up.
        if shortfall_kcal > 0:
            target_calories += shortfall_kcal
            notes.append(
                f"رفعنا التارجت شوية عشان الكارب ما ينزلش تحت {round(carb_floor_g)} جم."
            )
            carbs_g = (target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0

        carbs_g = (target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0
        if carbs_g < CARBS_ABSOLUTE_MIN_G_PER_KG * weight_kg:
            carbs_g = CARBS_ABSOLUTE_MIN_G_PER_KG * weight_kg
            notes.append(
                "الكارب عند أقل حد ليه؛ لو حسّيت إن طاقتك واطية، زوّد الكارب شوية."
            )

    protein_g = round(protein_g)
    fat_g = round(fat_g)
    target_calories = round(target_calories)

    # One number, not two. Carbohydrate fills what the rounded protein and fat
    # leave, and the calorie target is then exactly what the three macros add up
    # to, so the screen can never show a target and a macro total that disagree
    # by a calorie.
    carbs_g = round((target_calories - (4 * protein_g) - (9 * fat_g)) / 4.0)
    calories_from_macros = (4 * protein_g) + (4 * carbs_g) + (9 * fat_g)
    # A gram of carbohydrate is 4 kcal, so the floor is met in whole grams.
    while calories_from_macros < MIN_CALORIES:
        carbs_g += 1
        calories_from_macros += 4
    target_calories = calories_from_macros

    return {
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
        "target_calories": target_calories,
        "calculation": {
            "formula": FORMULA_NAME,
            "bmr": round(bmr),
            "lifestyle_activity": lifestyle,
            "lifestyle_factor": factor,
            "lifestyle_kcal_per_day": round(bmr * factor),
            "training_met": RESISTANCE_TRAINING_MET,
            "training_session_minutes": minutes,
            "training_days_per_week": days,
            "training_kcal_per_session": round(per_session_kcal),
            "training_kcal_per_day": round(training_kcal_per_day),
            "estimated_tdee": estimated_tdee,
            "measured_expenditure_kcal": (
                round(measured_expenditure_kcal) if measured_expenditure_kcal else None
            ),
            "tdee": tdee,
            "expenditure_source": expenditure_source,
            "goal": clean_goal,
            "level": level,
            "rate_of_change_pct_per_week": rate_pct,
            "rate_of_change_kg_per_week": round(rate_kg_per_week, 2),
            "goal_adjustment_kcal": target_calories - tdee,
            "calorie_floor_kcal": MIN_CALORIES,
            "calorie_floor_applied": calorie_floor_applied,
            "protein_g_per_kg": round(protein_g / weight_kg, 2) if weight_kg else 0.0,
            "protein_capped": protein_capped,
            "fat_g_per_kg": round(fat_g / weight_kg, 2) if weight_kg else 0.0,
            "fat_floor_g": round(fat_floor_g),
            "fat_ceiling_g": round(fat_ceiling_g),
            "carb_floor_g": round(carb_floor_g),
            "carbs_g_per_kg": round(carbs_g / weight_kg, 2) if weight_kg else 0.0,
            "carbs_are_remainder": True,
            "calories_from_macros": calories_from_macros,
        },
        "notes": notes,
    }


def safe_calculate_macros(
    weight_kg,
    age,
    height_cm,
    gender,
    activity_level,
    goal,
    user_id=None,
    **kwargs
):
    """calculate_macros that survives unusable stored values, loudly.

    A bad goal falls back to 'maintain' and a bad activity level falls back to
    DEFAULT_LIFESTYLE_ACTIVITY, so one bad row cannot take down the dashboard or
    the coach chat. Both fallbacks are logged and named in the response notes,
    so they are visible rather than silent.
    """
    notes = []
    effective_activity = activity_level

    if not kwargs.get("lifestyle_activity"):
        try:
            legacy_lifestyle_activity(activity_level)
        except UnknownActivityLevel:
            logger.error(
                "Unrecognised activity_level %r (user %s); using %r instead.",
                activity_level, user_id, DEFAULT_LIFESTYLE_ACTIVITY,
            )
            # The stored value is not repeated back: it is an internal key the
            # user cannot act on. The action is what belongs in the sentence.
            notes.append(
                "نشاطك اليومي مش معروف، فحسبناه "
                f"{lifestyle_arabic(DEFAULT_LIFESTYLE_ACTIVITY)}. ظبطه من الإعدادات."
            )
            kwargs["lifestyle_activity"] = DEFAULT_LIFESTYLE_ACTIVITY
            effective_activity = DEFAULT_LIFESTYLE_ACTIVITY

    try:
        result = calculate_macros(
            weight_kg, age, height_cm, gender, effective_activity, goal, **kwargs
        )
    except ValueError:
        logger.warning(
            "Unrecognised goal %r (user %s); falling back to 'maintain' targets.",
            goal, user_id,
        )
        notes.append(
            "هدفك مش معروف، فحسبنا التارجت على الحفاظ على الوزن. "
            "اختار هدفك من الإعدادات."
        )
        result = calculate_macros(
            weight_kg, age, height_cm, gender, effective_activity, "maintain", **kwargs
        )

    result["notes"] = notes + result["notes"]
    return result
