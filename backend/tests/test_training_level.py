"""Training level: the split tier (unchanged) and the user-facing level (time
gated, strength cross-checked)."""

import pytest

from app import training_level as levels
from app.training_level import (
    LEVEL_ADVANCED,
    LEVEL_BEGINNER,
    LEVEL_EXPERIENCED,
    LEVEL_INTERMEDIATE,
    SPLIT_TIER_THRESHOLDS,
    estimate_one_rep_max,
    lift_for_exercise,
    training_level,
    user_level,
    user_level_from_months,
)
from app.workout import get_workout_recommendation


# --- the programme tier, whose behaviour must not change --------------------

def test_each_split_threshold_is_inclusive_and_the_next_month_moves_up():
    for index, (upper_bound, level) in enumerate(SPLIT_TIER_THRESHOLDS):
        assert training_level(upper_bound) == level
        following = (
            SPLIT_TIER_THRESHOLDS[index + 1][1]
            if index + 1 < len(SPLIT_TIER_THRESHOLDS)
            else LEVEL_EXPERIENCED
        )
        assert training_level(upper_bound + 1) == following


def test_zero_missing_and_negative_experience_are_beginner():
    assert training_level(0) == LEVEL_BEGINNER
    assert training_level(None) == LEVEL_BEGINNER
    assert training_level(-12) == LEVEL_BEGINNER


def test_a_value_that_is_not_a_number_is_rejected():
    with pytest.raises(ValueError):
        training_level("about a year")


def test_the_workout_programme_reads_the_same_tier():
    for months in (0, 3, 6, 7, 12, 18, 19, 24, 36, 37, 60):
        for days in (3, 4, 6):
            rec = get_workout_recommendation(months, days, "male")
            assert rec["level"] == training_level(months)


def test_the_splits_themselves_did_not_change():
    assert get_workout_recommendation(3, 4, "male")["split"] == "Full Body (4-Day)"
    assert get_workout_recommendation(12, 3, "male")["split"] == "Full Body"
    assert get_workout_recommendation(12, 4, "male")["split"] == "Push/Pull/Legs (Intermediate)"
    assert get_workout_recommendation(24, 4, "male")["split"] == "Push/Pull/Legs (Advanced)"
    assert get_workout_recommendation(48, 6, "male")["split"] == "Arnold Split (Pro)"
    assert get_workout_recommendation(48, 4, "male")["split"] == "Push/Pull/Legs (Advanced)"
    assert get_workout_recommendation(12, 4, "female")["split"] == "Glutes, Lower & Upper Tone (Female Focus)"


# --- the user-facing level ---------------------------------------------------

def test_time_bands_follow_the_constants():
    for upper_bound, level in levels.USER_LEVEL_TIME_BANDS:
        assert user_level_from_months(upper_bound) == level
    assert user_level_from_months(0) == "beginner"
    assert user_level_from_months(500) == levels.USER_LEVEL_TOP


def test_the_level_reports_time_as_its_basis_when_there_is_no_strength_data():
    result = user_level(48, "male", 80.0)
    assert result["level"] == "advanced"
    assert result["basis"] == "time"
    assert result["strength_level"] is None
    assert result["one_rep_max_kg"] == {}
    assert any("مدة تمرينك" in note for note in result["notes"])


def test_the_strength_band_is_skipped_without_logged_sets():
    # Same months, same body weight, one with lifts and one without.
    without = user_level(48, "male", 80.0)
    assert without["basis"] == "time"
    assert without["level"] == "advanced"


def test_the_strength_band_can_pull_the_level_down():
    # 48 months says advanced; a 1.6x bodyweight squat says intermediate.
    result = user_level(
        48, "male", 80.0,
        one_rep_max_kg={"squat": 130.0, "bench": 100.0, "deadlift": 200.0},
        sessions_per_week=3.0,
        days_since_last_session=2,
    )
    assert result["time_level"] == "advanced"
    assert result["strength_level"] == "intermediate"
    assert result["level"] == "intermediate"
    assert result["basis"] == "time+strength"


def test_the_strength_band_never_pushes_the_level_up():
    # Two months of training with huge lifts stays beginner.
    result = user_level(
        2, "male", 80.0,
        one_rep_max_kg={"squat": 200.0, "bench": 150.0, "deadlift": 260.0},
        sessions_per_week=4.0,
        days_since_last_session=1,
    )
    assert result["time_level"] == "beginner"
    assert result["strength_level"] == "advanced"
    assert result["level"] == "beginner"


def test_the_weakest_lift_decides_the_strength_band():
    # Advanced squat and deadlift, beginner bench.
    result = user_level(
        48, "male", 80.0,
        one_rep_max_kg={"squat": 160.0, "bench": 60.0, "deadlift": 240.0},
        sessions_per_week=4.0,
        days_since_last_session=1,
    )
    assert result["strength_level"] == "beginner"


def test_women_use_their_own_standards():
    # 0.9x bodyweight squat clears the women's beginner line but not the men's.
    for_woman = user_level(24, "female", 60.0, one_rep_max_kg={"squat": 54.0})
    for_man = user_level(24, "male", 60.0, one_rep_max_kg={"squat": 54.0})
    assert for_woman["strength_level"] == "intermediate"
    assert for_man["strength_level"] == "beginner"


def test_too_few_sessions_a_week_drops_one_band():
    result = user_level(48, "male", 80.0, sessions_per_week=1.0, days_since_last_session=2)
    assert result["time_level"] == "intermediate"
    assert any("في الأسبوع" in note for note in result["notes"])


def test_a_long_gap_drops_one_band():
    result = user_level(48, "male", 80.0, sessions_per_week=3.0, days_since_last_session=120)
    assert result["time_level"] == "intermediate"
    assert any("من غير تمرين" in note for note in result["notes"])


def test_both_penalties_stack_and_stop_at_beginner():
    result = user_level(48, "male", 80.0, sessions_per_week=0.5, days_since_last_session=400)
    assert result["time_level"] == "beginner"
    assert result["level"] == "beginner"


def test_no_logged_history_is_not_judged_as_inconsistent():
    result = user_level(24, "male", 80.0, sessions_per_week=None, days_since_last_session=None)
    assert result["level"] == "intermediate"
    assert result["notes"] == [
        "لسه مفيش تمارين مسجّلة نحسب منها قوتك، فالمستوى جاي من مدة تمرينك بس."
    ]


# --- the pieces --------------------------------------------------------------

def test_one_rep_max_uses_epley_and_refuses_unusable_sets():
    assert estimate_one_rep_max(100.0, 1) == 100.0
    assert estimate_one_rep_max(100.0, 10) == 133.3
    assert estimate_one_rep_max(100.0, 0) is None
    assert estimate_one_rep_max(100.0, 30) is None
    assert estimate_one_rep_max(0, 5) is None
    assert estimate_one_rep_max(None, 5) is None


def test_exercise_names_map_to_their_standard_lift():
    assert lift_for_exercise("Squats") == "squat"
    assert lift_for_exercise("Bulgarian Split Squats") is None
    assert lift_for_exercise("Bench Press") == "bench"
    assert lift_for_exercise("Romanian Deadlifts") == "deadlift"
    assert lift_for_exercise("Arnold Press") is None
    assert lift_for_exercise(None) is None
