import logging

from app import exercise_format


def test_parse_sets_reads_the_common_wordings():
    assert exercise_format.parse_sets("3 sets x 8-12 reps") == 3
    assert exercise_format.parse_sets("4 sets x 12-15 reps") == 4
    assert exercise_format.parse_sets("3x8-12") == 3
    assert exercise_format.parse_sets("3 Sets x 10 reps") == 3


def test_parse_sets_returns_none_when_there_is_no_count():
    assert exercise_format.parse_sets("AMRAP until failure") is None
    assert exercise_format.parse_sets("") is None
    assert exercise_format.parse_sets(None) is None


def test_with_one_more_set_keeps_the_rest_of_the_wording():
    assert exercise_format.with_one_more_set("3 sets x 8-12 reps") == "4 sets x 8-12 reps"
    assert exercise_format.with_one_more_set("3 sets x 10 reps") == "4 sets x 10 reps"
    assert exercise_format.with_one_more_set("3x8-12") == "4x8-12"


def test_with_one_more_set_leaves_unreadable_text_alone_and_warns(caplog):
    """ISSUE-003: the old string replace did nothing here, silently."""
    with caplog.at_level(logging.WARNING):
        assert exercise_format.with_one_more_set("3-4 sets x 8-12 reps") == "3-4 sets x 8-12 reps"
    assert any("set count" in record.message for record in caplog.records)


def test_parse_rep_range():
    assert exercise_format.parse_rep_range("3 sets x 8-12 reps") == (8, 12)
    assert exercise_format.parse_rep_range("3 sets x 12-15 reps") == (12, 15)
    assert exercise_format.parse_rep_range("3 sets x 10 reps") == (10, 10)
    assert exercise_format.parse_rep_range("3 sets x 12 to 15 reps") == (12, 15)
    assert exercise_format.parse_rep_range("3 sets to failure") is None


def test_upper_rep_target_is_what_progression_waits_for():
    assert exercise_format.upper_rep_target("3 sets x 8-12 reps") == 12
    assert exercise_format.upper_rep_target("3 sets x 15 reps") == 15
    assert exercise_format.upper_rep_target("as many as possible") is None


def test_every_library_exercise_has_a_readable_set_count_and_rep_target():
    """Guards the volume bump and the progression check against a wording change."""
    from app.data.exercises import EXERCISES

    problems = []
    for category, exercises in EXERCISES.items():
        for exercise in exercises:
            text = exercise.get("sets_reps", "")
            if exercise_format.parse_sets(text) is None:
                problems.append(f"{category}/{exercise['exercise_name']}: no set count in {text!r}")
            # Timed work (a plank, a wall sit) has seconds instead of reps.
            if (
                exercise_format.upper_rep_target(text) is None
                and exercise_format.upper_hold_target(text) is None
            ):
                problems.append(f"{category}/{exercise['exercise_name']}: no rep or hold target in {text!r}")

    assert problems == []
