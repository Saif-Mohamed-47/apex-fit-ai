"""Calorie and macro maths. Expectations are read from the TARGETS block so the
numbers can be swapped without rewriting these tests."""

import pytest

from app.nutrition import (
    CARBS_ABSOLUTE_MIN_G_PER_KG,
    CARBS_MIN_G_PER_KG_TRAINING,
    CARBS_TRAINING_DAYS,
    DEFAULT_SESSION_MINUTES,
    FAT_ENERGY_FRACTION,
    FAT_MAX_G_PER_KG,
    FAT_MIN_G,
    FAT_MIN_G_PER_KG,
    GAIN_SURPLUS_CAP_FRACTION,
    KCAL_PER_KG_BODYWEIGHT,
    LEGACY_ACTIVITY_TO_LIFESTYLE,
    LIFESTYLE_FACTORS,
    MIN_CALORIES,
    PROTEIN_G_PER_KG,
    PROTEIN_HARD_CAP_G_PER_KG,
    RATE_OF_CHANGE_PCT,
    RESISTANCE_TRAINING_MET,
    UnknownActivityLevel,
    calculate_bmr,
    calculate_macros,
    calculate_tdee,
    safe_calculate_macros,
    training_kcal_per_session,
)

BASE = dict(weight_kg=80, age=25, height_cm=180, gender="male")


def macros(goal="maintain", **kwargs):
    options = dict(BASE)
    options.update(kwargs)
    return calculate_macros(
        options["weight_kg"], options["age"], options["height_cm"], options["gender"],
        options.get("activity_level", "moderate"), goal, **{
            k: v for k, v in options.items()
            if k in ("level", "days_per_week", "lifestyle_activity", "session_minutes",
                     "measured_expenditure_kcal")
        }
    )


# --- expenditure -------------------------------------------------------------

def test_bmr_is_mifflin_st_jeor():
    assert calculate_bmr(80, 180, 25, "male") == 1805
    assert calculate_bmr(60, 165, 30, "female") == 1320.25


def test_training_energy_uses_the_met_formula():
    # MET x 3.5 x kg / 200 x minutes
    expected = RESISTANCE_TRAINING_MET * 3.5 * 80 / 200 * 45
    assert training_kcal_per_session(80, 45) == pytest.approx(expected)


def test_maintenance_is_lifestyle_plus_training_not_one_multiplier():
    result = macros("maintain", lifestyle_activity="desk", days_per_week=4, session_minutes=60)
    calc = result["calculation"]

    assert calc["lifestyle_factor"] == LIFESTYLE_FACTORS["desk"]
    assert calc["lifestyle_kcal_per_day"] == round(calc["bmr"] * LIFESTYLE_FACTORS["desk"])
    per_session = training_kcal_per_session(80, 60)
    assert calc["training_kcal_per_session"] == round(per_session)
    assert calc["training_kcal_per_day"] == round(per_session * 4 / 7)
    assert calc["tdee"] == round(calc["lifestyle_kcal_per_day"] + calc["training_kcal_per_day"])
    assert calc["expenditure_source"] == "estimated"


def test_training_days_raise_expenditure():
    none = macros("maintain", lifestyle_activity="desk", days_per_week=0)["calculation"]["tdee"]
    four = macros("maintain", lifestyle_activity="desk", days_per_week=4)["calculation"]["tdee"]
    assert four > none


def test_the_default_session_length_is_named():
    result = macros("maintain", lifestyle_activity="desk", days_per_week=3)
    assert result["calculation"]["training_session_minutes"] == DEFAULT_SESSION_MINUTES


def test_a_measured_expenditure_replaces_the_estimate():
    estimated = macros("maintain", lifestyle_activity="mixed", days_per_week=4)
    measured = macros(
        "maintain", lifestyle_activity="mixed", days_per_week=4,
        measured_expenditure_kcal=3200,
    )
    assert measured["calculation"]["expenditure_source"] == "measured"
    assert measured["calculation"]["tdee"] == 3200
    assert measured["calculation"]["measured_expenditure_kcal"] == 3200
    assert measured["calculation"]["estimated_tdee"] == estimated["calculation"]["tdee"]
    assert measured["target_calories"] == 3200
    assert any("بدل المعادلة" in note for note in measured["notes"])


def test_the_old_activity_level_still_picks_a_lifestyle_factor():
    result = macros("maintain", activity_level="sedentary", days_per_week=3)
    expected = LEGACY_ACTIVITY_TO_LIFESTYLE["sedentary"]
    assert result["calculation"]["lifestyle_activity"] == expected
    assert any("من إعدادك القديم" in note for note in result["notes"])


def test_an_unknown_activity_level_is_rejected():
    for bad in ("unknown", "", None, "very active"):
        with pytest.raises(UnknownActivityLevel):
            calculate_tdee(80, 180, 25, "male", bad)
        with pytest.raises(UnknownActivityLevel):
            macros("maintain", activity_level=bad)


# --- calories from the rate of change ---------------------------------------

def test_loss_calories_come_from_the_weekly_rate():
    result = macros("lose_fat", lifestyle_activity="mixed", days_per_week=4)
    calc = result["calculation"]
    pct = RATE_OF_CHANGE_PCT["lose_fat"]["default"]
    delta = 80 * pct / 100 * KCAL_PER_KG_BODYWEIGHT / 7

    assert calc["rate_of_change_pct_per_week"] == pct
    assert calc["rate_of_change_kg_per_week"] == pytest.approx(80 * pct / 100, abs=0.01)
    # Macros are whole grams, so the target is the macro total, which lands
    # within a few calories of the rate arithmetic.
    assert result["target_calories"] == pytest.approx(calc["tdee"] - delta, abs=4)
    assert result["target_calories"] == calc["calories_from_macros"]
    assert calc["goal_adjustment_kcal"] < 0


def test_gain_calories_default_by_level():
    beginner = macros("gain_muscle", level="beginner", lifestyle_activity="mixed", days_per_week=4)
    advanced = macros("gain_muscle", level="advanced", lifestyle_activity="mixed", days_per_week=4)

    assert beginner["calculation"]["rate_of_change_pct_per_week"] == RATE_OF_CHANGE_PCT["gain_muscle"]["default"]["beginner"]
    assert advanced["calculation"]["rate_of_change_pct_per_week"] == RATE_OF_CHANGE_PCT["gain_muscle"]["default"]["advanced"]
    assert beginner["calculation"]["rate_of_change_pct_per_week"] > advanced["calculation"]["rate_of_change_pct_per_week"]


def test_a_gain_surplus_is_capped_against_maintenance():
    # A heavy person gaining at the default rate would exceed the cap.
    result = macros("gain_muscle", weight_kg=150, height_cm=160, level="beginner",
                    lifestyle_activity="desk", days_per_week=0)
    calc = result["calculation"]
    cap = GAIN_SURPLUS_CAP_FRACTION * calc["tdee"]
    # Whole-gram macros move the applied surplus by a calorie or two.
    assert calc["goal_adjustment_kcal"] <= round(cap) + 4
    assert any("قلّلنا الزيادة" in note for note in result["notes"])


def test_maintenance_adds_nothing():
    result = macros("maintain", lifestyle_activity="mixed", days_per_week=4)
    calc = result["calculation"]
    assert result["target_calories"] == pytest.approx(calc["tdee"], abs=4)
    assert result["target_calories"] == calc["calories_from_macros"]
    assert abs(calc["goal_adjustment_kcal"]) <= 4
    assert calc["rate_of_change_pct_per_week"] == 0


def test_a_calorie_target_is_never_planned_below_the_floor():
    result = macros(
        "lose_fat", weight_kg=40, age=60, height_cm=140, gender="female",
        lifestyle_activity="desk", days_per_week=0,
    )
    assert result["target_calories"] >= MIN_CALORIES
    assert result["calculation"]["calorie_floor_applied"] is True
    assert any("أقل حد آمن" in note for note in result["notes"])


def test_a_target_well_above_the_floor_does_not_claim_the_floor_moved_it():
    # 2601 - (82.4 * 0.5% * 1100) = 2147.8, so the target lands between two
    # whole calories. The floor must not take credit for a number it never
    # touched just because that number is not round.
    result = macros(
        "lose_fat", weight_kg=82.4, lifestyle_activity="mixed", days_per_week=4,
        measured_expenditure_kcal=2601,
    )
    assert result["target_calories"] > MIN_CALORIES
    assert result["calculation"]["calorie_floor_applied"] is False
    assert not any("أقل حد آمن" in note for note in result["notes"])


# --- macros ------------------------------------------------------------------

def test_protein_follows_the_goal_and_respects_the_hard_cap():
    for goal, per_kg in PROTEIN_G_PER_KG.items():
        result = macros(goal, lifestyle_activity="mixed", days_per_week=4)
        expected = min(per_kg, PROTEIN_HARD_CAP_G_PER_KG) * 80
        assert result["protein_g"] == round(expected)
        assert result["calculation"]["protein_g_per_kg"] == round(min(per_kg, PROTEIN_HARD_CAP_G_PER_KG), 2)


def test_a_deficit_asks_for_more_protein_than_maintenance():
    assert PROTEIN_G_PER_KG["lose_fat"] > PROTEIN_G_PER_KG["maintain"]


def test_fat_is_a_quarter_of_calories_within_its_clamp():
    result = macros("maintain", lifestyle_activity="mixed", days_per_week=4)
    calc = result["calculation"]
    expected_g = FAT_ENERGY_FRACTION * result["target_calories"] / 9.0
    expected_g = min(max(expected_g, max(FAT_MIN_G_PER_KG * 80, FAT_MIN_G)), FAT_MAX_G_PER_KG * 80)
    assert result["fat_g"] == round(expected_g)


def test_fat_never_goes_below_its_floor_or_above_its_ceiling():
    for weight, age, height, gender in ((45, 30, 190, "female"), (150, 25, 160, "male")):
        result = macros(
            "lose_fat", weight_kg=weight, age=age, height_cm=height, gender=gender,
            lifestyle_activity="desk", days_per_week=2,
        )
        calc = result["calculation"]
        assert calc["fat_floor_g"] <= result["fat_g"] <= calc["fat_ceiling_g"]


def test_carbs_are_the_remainder():
    result = macros("maintain", lifestyle_activity="mixed", days_per_week=4)
    remainder = (
        result["target_calories"] - 4 * result["protein_g"] - 9 * result["fat_g"]
    ) / 4
    assert result["carbs_g"] == round(remainder)
    assert result["calculation"]["carbs_are_remainder"] is True


def test_the_carb_floor_is_higher_for_people_training_three_days_or_more():
    result = macros("lose_fat", weight_kg=120, lifestyle_activity="desk", days_per_week=4)
    assert result["calculation"]["carb_floor_g"] == round(CARBS_MIN_G_PER_KG_TRAINING * 120)
    assert result["carbs_g"] >= round(CARBS_MIN_G_PER_KG_TRAINING * 120)

    light = macros("lose_fat", weight_kg=120, lifestyle_activity="desk", days_per_week=CARBS_TRAINING_DAYS - 1)
    assert light["calculation"]["carb_floor_g"] == round(CARBS_ABSOLUTE_MIN_G_PER_KG * 120)


def test_the_carb_floor_takes_fat_to_its_floor_first():
    # A heavy person in a deficit: 25% fat would leave carbs under 2 g/kg.
    result = macros("lose_fat", weight_kg=120, lifestyle_activity="desk", days_per_week=4)
    calc = result["calculation"]
    assert result["fat_g"] == calc["fat_floor_g"]
    assert any("عشان الكارب يفضل" in note for note in result["notes"])
    assert result["carbs_g"] >= round(CARBS_MIN_G_PER_KG_TRAINING * 120)


def test_the_carb_floor_then_reduces_the_deficit_and_says_so():
    result = macros("lose_fat", weight_kg=120, lifestyle_activity="desk", days_per_week=4)
    calc = result["calculation"]
    unadjusted = calc["tdee"] - (120 * RATE_OF_CHANGE_PCT["lose_fat"]["default"] / 100 * KCAL_PER_KG_BODYWEIGHT / 7)
    assert result["target_calories"] > round(unadjusted)
    assert any("رفعنا التارجت شوية" in note for note in result["notes"])


def test_carbs_never_fall_below_the_absolute_minimum():
    result = macros(
        "lose_fat", weight_kg=200, age=80, height_cm=150, gender="female",
        lifestyle_activity="desk", days_per_week=5,
    )
    assert result["carbs_g"] >= round(CARBS_ABSOLUTE_MIN_G_PER_KG * 200)
    assert result["carbs_g"] > 0


# --- the payload -------------------------------------------------------------

def test_the_response_carries_the_reasoning_behind_every_number():
    result = macros("gain_muscle", level="intermediate", lifestyle_activity="mixed", days_per_week=4)
    calc = result["calculation"]

    assert calc["formula"]
    assert calc["bmr"] == round(calculate_bmr(80, 180, 25, "male"))
    assert calc["lifestyle_activity"] == "mixed"
    assert calc["lifestyle_factor"] == LIFESTYLE_FACTORS["mixed"]
    assert calc["training_kcal_per_session"] > 0
    assert calc["training_kcal_per_day"] > 0
    assert calc["training_days_per_week"] == 4
    assert calc["estimated_tdee"] == calc["tdee"]
    assert calc["level"] == "intermediate"
    assert calc["rate_of_change_pct_per_week"] > 0
    assert calc["protein_g_per_kg"] > 0
    assert calc["fat_g_per_kg"] > 0
    assert calc["carbs_g_per_kg"] > 0
    assert calc["calories_from_macros"] == pytest.approx(result["target_calories"], abs=15)


# --- failures ----------------------------------------------------------------

def test_an_unknown_goal_raises():
    with pytest.raises(ValueError, match="Unknown goal"):
        calculate_macros(80, 25, 180, "male", "moderate", "become_superman")


def test_the_legacy_fat_loss_label_matches_lose_fat():
    assert macros("fat_loss", lifestyle_activity="mixed", days_per_week=4) == macros(
        "lose_fat", lifestyle_activity="mixed", days_per_week=4
    )


def test_a_bad_stored_goal_falls_back_to_maintain_and_says_so():
    fallback = safe_calculate_macros(80, 25, 180, "male", "moderate", "recomp-ish", lifestyle_activity="mixed")
    expected = calculate_macros(80, 25, 180, "male", "moderate", "maintain", lifestyle_activity="mixed")
    assert fallback["target_calories"] == expected["target_calories"]
    assert fallback["calculation"]["goal"] == "maintain"
    assert any("هدفك" in note for note in fallback["notes"])


def test_a_bad_stored_activity_level_falls_back_loudly():
    fallback = safe_calculate_macros(80, 25, 180, "male", "couch", "maintain")
    assert fallback["calculation"]["lifestyle_activity"] in LIFESTYLE_FACTORS
    assert any("نشاطك اليومي" in note for note in fallback["notes"])
    assert fallback["calculation"]["lifestyle_factor"] >= LIFESTYLE_FACTORS["desk"]


def test_a_bad_stored_value_is_never_repeated_back_to_the_user():
    # The stored key is an internal value the user cannot act on, so it stays
    # out of the sentence he reads.
    fallback = safe_calculate_macros(80, 25, 180, "male", "couch", "recomp-ish")
    assert fallback["notes"]
    for note in fallback["notes"]:
        assert "couch" not in note
        assert "recomp-ish" not in note


def test_the_target_is_always_exactly_what_the_macros_add_up_to():
    """One number on screen: the target and the macro total cannot disagree."""
    profiles = [
        (80, 25, 180, "male", "mixed", 4, "lose_fat", "beginner"),
        (82.4, 25, 180, "male", "mixed", 4, "maintain", "intermediate"),
        (55, 30, 165, "female", "desk", 2, "lose_fat", "beginner"),
        (95, 40, 178, "male", "on_feet", 6, "gain_muscle", "advanced"),
        (40, 60, 140, "female", "desk", 0, "lose_fat", "beginner"),
        (120, 25, 180, "male", "desk", 4, "lose_fat", "beginner"),
        (200, 30, 175, "male", "desk", 3, "lose_fat", "beginner"),
    ]
    for weight, age, height, gender, lifestyle, days, goal, level in profiles:
        result = macros(
            goal, weight_kg=weight, age=age, height_cm=height, gender=gender,
            lifestyle_activity=lifestyle, days_per_week=days, level=level,
        )
        calc = result["calculation"]
        assert result["target_calories"] == calc["calories_from_macros"], (
            weight, goal, result["target_calories"], calc["calories_from_macros"]
        )
        assert result["target_calories"] == (
            4 * result["protein_g"] + 4 * result["carbs_g"] + 9 * result["fat_g"]
        )
        assert result["target_calories"] >= MIN_CALORIES
