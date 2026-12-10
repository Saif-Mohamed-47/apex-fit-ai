"""One place decides what a number of training months means."""

import pytest

from app import training_level as levels
from app.training_level import (
    LEVEL_ADVANCED,
    LEVEL_BEGINNER,
    LEVEL_EXPERIENCED,
    LEVEL_INTERMEDIATE,
    LEVEL_LABELS,
    LEVELS,
    LEVEL_THRESHOLDS,
    training_level,
    training_level_label,
)
from app.workout import get_workout_recommendation


def test_each_threshold_is_inclusive_and_the_next_month_moves_up():
    for index, (upper_bound, level) in enumerate(LEVEL_THRESHOLDS):
        assert training_level(upper_bound) == level
        following = (
            LEVEL_THRESHOLDS[index + 1][1]
            if index + 1 < len(LEVEL_THRESHOLDS)
            else LEVEL_EXPERIENCED
        )
        assert training_level(upper_bound + 1) == following


def test_zero_missing_and_negative_experience_are_beginner():
    assert training_level(0) == LEVEL_BEGINNER
    assert training_level(None) == LEVEL_BEGINNER
    assert training_level(-12) == LEVEL_BEGINNER


def test_a_very_long_career_is_the_experienced_tier():
    assert training_level(500) == LEVEL_EXPERIENCED


def test_every_level_has_a_label():
    for level in LEVELS:
        assert LEVEL_LABELS[level]
    assert training_level_label(24) == LEVEL_LABELS[training_level(24)]


def test_a_value_that_is_not_a_number_is_rejected():
    with pytest.raises(ValueError):
        training_level("about a year")


def test_the_workout_programme_reads_the_same_level():
    for months in (0, 3, 6, 7, 12, 18, 19, 24, 36, 37, 60):
        for days in (3, 4, 6):
            rec = get_workout_recommendation(months, days, "male")
            assert rec["level"] == training_level(months)


def test_the_splits_themselves_did_not_change():
    # The month boundaries used to live in workout.py; these are the splits it
    # produced before the thresholds moved out.
    assert get_workout_recommendation(3, 4, "male")["split"] == "Full Body"
    assert get_workout_recommendation(12, 3, "male")["split"] == "Full Body"
    assert get_workout_recommendation(12, 4, "male")["split"] == "Push/Pull/Legs (Intermediate)"
    assert get_workout_recommendation(24, 4, "male")["split"] == "Push/Pull/Legs (Advanced)"
    assert get_workout_recommendation(48, 6, "male")["split"] == "Arnold Split (Pro)"
    assert get_workout_recommendation(48, 4, "male")["split"] == "Push/Pull/Legs (Advanced)"
    assert get_workout_recommendation(12, 4, "female")["split"] == "Glutes, Lower & Upper Tone (Female Focus)"
