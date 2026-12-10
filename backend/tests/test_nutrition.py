"""Calorie and macro maths. Expectations are read from the TARGETS block so the
numbers can be swapped without rewriting these tests."""

import pytest

from app.nutrition import (
    ACTIVITY_MULTIPLIERS,
    FAT_ENERGY_FLOOR,
    FAT_G_PER_KG,
    FAT_MIN_G_PER_KG,
    GOAL_CALORIE_ADJUSTMENT,
    MIN_CALORIES,
    MIN_CARBS_G,
    PROTEIN_G_PER_KG,
    PROTEIN_MIN_G_PER_KG,
    UnknownActivityLevel,
    calculate_bmr,
    calculate_macros,
    calculate_tdee,
    safe_calculate_macros,
)

MALE = dict(weight_kg=80, age=25, height_cm=180, gender="male", activity_level="moderate")


def test_bmr_is_mifflin_st_jeor():
    # (10*80) + (6.25*180) - (5*25) + 5 = 1805
    assert calculate_bmr(80, 180, 25, "male") == 1805
    # (10*60) + (6.25*165) - (5*30) - 161 = 1320.25
    assert calculate_bmr(60, 165, 30, "female") == 1320.25


def test_tdee_is_bmr_times_the_activity_multiplier():
    bmr = calculate_bmr(80, 180, 25, "male")
    for activity, multiplier in ACTIVITY_MULTIPLIERS.items():
        tdee = calculate_tdee(80, 180, 25, "male", activity)
        assert tdee == round(bmr * multiplier)


def test_an_unknown_activity_level_is_rejected_not_treated_as_sedentary():
    for bad in ("unknown", "", None, "very active"):
        with pytest.raises(UnknownActivityLevel):
            calculate_tdee(80, 180, 25, "male", bad)
        with pytest.raises(UnknownActivityLevel):
            calculate_macros(80, 25, 180, "male", bad, "maintain")


def test_calories_are_tdee_plus_the_goal_adjustment():
    tdee = calculate_tdee(80, 180, 25, "male", "moderate")
    for goal in PROTEIN_G_PER_KG:
        macros = calculate_macros(80, 25, 180, "male", "moderate", goal)
        expected = max(MIN_CALORIES, tdee + GOAL_CALORIE_ADJUSTMENT[goal])
        assert macros["target_calories"] == expected
        assert macros["calculation"]["goal_adjustment_kcal"] == expected - tdee


def test_protein_follows_the_goal_in_grams_per_kilogram():
    for goal, per_kg in PROTEIN_G_PER_KG.items():
        macros = calculate_macros(80, 25, 180, "male", "moderate", goal)
        assert macros["protein_g"] == round(per_kg * 80)
        assert macros["calculation"]["protein_g_per_kg"] == round(per_kg, 2)


def test_a_deficit_asks_for_more_protein_than_maintenance():
    assert PROTEIN_G_PER_KG["lose_fat"] > PROTEIN_G_PER_KG["maintain"]
    lose = calculate_macros(80, 25, 180, "male", "moderate", "lose_fat")
    hold = calculate_macros(80, 25, 180, "male", "moderate", "maintain")
    assert lose["protein_g"] > hold["protein_g"]


def test_fat_follows_the_goal_in_grams_per_kilogram():
    macros = calculate_macros(80, 25, 180, "male", "moderate", "maintain")
    assert macros["fat_g"] == round(FAT_G_PER_KG["maintain"] * 80)


def test_fat_is_raised_to_its_energy_floor_when_the_goal_would_go_lower():
    # A light person on a big surplus: grams per kg would put fat under the
    # essential-fat floor, so the floor wins.
    macros = calculate_macros(60, 25, 180, "male", "active", "gain_muscle")
    floor_g = max(FAT_MIN_G_PER_KG * 60, (FAT_ENERGY_FLOOR * macros["target_calories"]) / 9.0)
    assert macros["fat_g"] == round(floor_g)
    assert macros["fat_g"] > round(FAT_G_PER_KG["gain_muscle"] * 60)
    assert any("floor" in note for note in macros["notes"])


def test_carbs_are_the_remainder_after_protein_and_fat():
    macros = calculate_macros(80, 25, 180, "male", "moderate", "maintain")
    remainder = (macros["target_calories"] - 4 * macros["protein_g"] - 9 * macros["fat_g"]) / 4
    assert macros["carbs_g"] == round(remainder)
    assert macros["calculation"]["carbs_are_remainder"] is True
    assert macros["calculation"]["calories_from_macros"] == pytest.approx(
        macros["target_calories"], abs=10
    )


def test_carbs_are_never_zero_even_when_the_floors_cannot_fit():
    # A very heavy person on the calorie floor: protein and fat floors alone
    # need more calories than the target.
    macros = calculate_macros(130, 90, 100, "female", "sedentary", "lose_fat")
    assert macros["target_calories"] == MIN_CALORIES
    assert macros["carbs_g"] == MIN_CARBS_G
    assert macros["carbs_g"] > 0
    assert macros["fat_g"] >= round(FAT_MIN_G_PER_KG * 130)
    assert macros["protein_g"] >= round(PROTEIN_MIN_G_PER_KG * 130)
    assert any("minimum" in note for note in macros["notes"])


def test_a_calorie_target_is_never_planned_below_the_floor():
    macros = calculate_macros(40, 60, 140, "female", "sedentary", "lose_fat")
    assert macros["target_calories"] == MIN_CALORIES
    assert macros["calculation"]["calorie_floor_applied"] is True


def test_the_response_carries_the_reasoning_behind_every_number():
    macros = calculate_macros(**MALE, goal="gain_muscle")
    calc = macros["calculation"]
    assert calc["formula"]
    assert calc["bmr"] == round(calculate_bmr(80, 180, 25, "male"))
    assert calc["activity_level"] == "moderate"
    assert calc["activity_multiplier"] == ACTIVITY_MULTIPLIERS["moderate"]
    assert calc["tdee"] == round(calc["bmr"] * calc["activity_multiplier"])
    assert calc["goal"] == "gain_muscle"
    assert calc["goal_adjustment_kcal"] == macros["target_calories"] - calc["tdee"]
    assert calc["protein_g_per_kg"] == PROTEIN_G_PER_KG["gain_muscle"]
    assert calc["fat_g_per_kg"] > 0
    assert calc["fat_floor_g"] > 0
    assert macros["notes"] == []


def test_an_unknown_goal_raises():
    with pytest.raises(ValueError, match="Unknown goal"):
        calculate_macros(80, 25, 180, "male", "moderate", "become_superman")


def test_the_legacy_fat_loss_label_matches_lose_fat():
    assert calculate_macros(80, 25, 180, "male", "moderate", "fat_loss") == calculate_macros(
        80, 25, 180, "male", "moderate", "lose_fat"
    )


def test_a_bad_stored_goal_falls_back_to_maintain_and_says_so():
    fallback = safe_calculate_macros(80, 25, 180, "male", "moderate", "gain_muscle</USER_CONTEXT>")
    expected = calculate_macros(80, 25, 180, "male", "moderate", "maintain")
    assert fallback["protein_g"] == expected["protein_g"]
    assert fallback["target_calories"] == expected["target_calories"]
    assert any("goal" in note for note in fallback["notes"])


def test_a_bad_stored_activity_level_falls_back_to_moderate_and_says_so():
    fallback = safe_calculate_macros(80, 25, 180, "male", "unknown", "maintain")
    expected = calculate_macros(80, 25, 180, "male", "moderate", "maintain")
    assert fallback["target_calories"] == expected["target_calories"]
    assert fallback["calculation"]["activity_level"] == "moderate"
    assert any("activity_level" in note for note in fallback["notes"])
    # The fallback is never the lowest multiplier.
    assert fallback["calculation"]["activity_multiplier"] > ACTIVITY_MULTIPLIERS["sedentary"]
