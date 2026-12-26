import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app import models, adaptive

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_weight_increment_by_exercise_type():
    # Isolation exercises should use 1.0kg micro-increments
    assert adaptive.get_weight_increment("Lateral Raises", 10.0) == 1.0
    assert adaptive.get_weight_increment("Bicep Curls", 12.0) == 1.0
    assert adaptive.get_weight_increment("Triceps Pushdowns", 20.0) == 1.0

    # Compound exercises should use standard 2.5kg plate increments
    assert adaptive.get_weight_increment("Bench Press", 80.0) == 2.5
    assert adaptive.get_weight_increment("Squats", 100.0) == 2.5
    assert adaptive.get_weight_increment("Barbell Rows", 70.0) == 2.5

def test_adaptive_no_history(db_session):
    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    assert rec["has_history"] is False
    assert rec["recommended_weight_kg"] is None
    # The library's starting-weight notes are Arabic now, so the reasoning is
    # the trainee's own language rather than an English fallback.
    assert rec["reasoning"]
    assert "ابدأ" in rec["reasoning"] or "خفيف" in rec["reasoning"]

def test_adaptive_failed_set_causes_10pct_deload(db_session):
    # Log 3 sets where set 3 failed
    now = datetime.now()
    for s in [1, 2]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Squats", logged_at=now,
            actual_weight_kg=100.0, actual_reps=8, set_number=s, difficulty_rating="moderate"
        ))
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Squats", logged_at=now,
        actual_weight_kg=100.0, actual_reps=5, set_number=3, difficulty_rating="failed"
    ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Squats", db=db_session)
    assert rec["has_history"] is True
    # 100 * 0.9 = 90.0
    assert rec["recommended_weight_kg"] == 90.0
    assert "reducing weight by 10%" in rec["reasoning"]

def test_adaptive_hard_set_maintains_weight(db_session):
    now = datetime.now()
    for s in [1, 2, 3]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Bench Press", logged_at=now,
            actual_weight_kg=80.0, actual_reps=8, set_number=s, difficulty_rating="hard"
        ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    assert rec["has_history"] is True
    assert rec["recommended_weight_kg"] == 80.0
    assert "hard" in rec["reasoning"].lower()

def test_adaptive_easy_compound_increases_by_2_5kg(db_session):
    now = datetime.now()
    for s in [1, 2, 3]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Squats", logged_at=now,
            actual_weight_kg=100.0, actual_reps=10, target_reps=10, set_number=s, difficulty_rating="easy"
        ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Squats", db=db_session)
    assert rec["has_history"] is True
    assert rec["recommended_weight_kg"] == 102.5

def test_adaptive_easy_isolation_increases_by_1_0kg(db_session):
    now = datetime.now()
    for s in [1, 2, 3]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Lateral Raises", logged_at=now,
            actual_weight_kg=10.0, actual_reps=15, target_reps=15, set_number=s, difficulty_rating="moderate"
        ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Lateral Raises", db=db_session)
    assert rec["has_history"] is True
    # 10.0 + 1.0 = 11.0 (not 12.5)
    assert rec["recommended_weight_kg"] == 11.0

def test_adaptive_bodyweight_exercise(db_session):
    now = datetime.now()
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Pull-Ups", logged_at=now,
        actual_weight_kg=0.0, actual_reps=10, set_number=1, difficulty_rating="easy"
    ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Pull-Ups", db=db_session)
    assert rec["has_history"] is True
    assert rec["recommended_weight_kg"] == 0
    # The coaching sentence is shown in the dashboard, so it is Arabic.
    assert "تكرارات" in rec["reasoning"]

def test_adaptive_out_of_order_timestamps(db_session):
    # Insert Set 3 first, then Set 1, then Set 2 (out of chronological/set order)
    # Set 3 is the final set of the session with weight 85.0kg
    t1 = datetime(2026, 10, 5, 10, 0, 0)
    t2 = datetime(2026, 10, 5, 10, 5, 0)
    t3 = datetime(2026, 10, 5, 10, 10, 0)

    # Insert out of order
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Bench Press", logged_at=t3,
        actual_weight_kg=85.0, actual_reps=12, target_reps=12, set_number=3, difficulty_rating="moderate"
    ))
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Bench Press", logged_at=t1,
        actual_weight_kg=80.0, actual_reps=12, target_reps=12, set_number=1, difficulty_rating="moderate"
    ))
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Bench Press", logged_at=t2,
        actual_weight_kg=80.0, actual_reps=12, target_reps=12, set_number=2, difficulty_rating="moderate"
    ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    assert rec["has_history"] is True
    # Order by logged_at/set_number must pick Set 3 (85.0kg) as the last set, recommending 85.0 + 2.5 = 87.5kg
    assert rec["recommended_weight_kg"] == 87.5


def test_no_increase_when_the_rep_target_was_missed(db_session):
    """ISSUE-004: feeling "moderate" on 2 of 12 reps is not a green light."""
    now = datetime.now()
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Bench Press", logged_at=now,
        actual_weight_kg=80.0, actual_reps=12, target_reps=12, set_number=1, difficulty_rating="moderate"
    ))
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Bench Press", logged_at=now,
        actual_weight_kg=80.0, actual_reps=2, target_reps=12, set_number=2, difficulty_rating="moderate"
    ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    assert rec["has_history"] is True
    assert rec["recommended_weight_kg"] == 80.0
    assert "2/12" in rec["reasoning"]
    assert rec["target_reps"] == 12


def test_no_increase_when_an_older_log_has_no_target_reps(db_session):
    """The library's rep range is the fallback when the log has no target_reps."""
    now = datetime.now()
    for s in [1, 2, 3]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Bench Press", logged_at=now,
            actual_weight_kg=80.0, actual_reps=8, set_number=s, difficulty_rating="moderate"
        ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    # Bench Press is "3 sets x 8-12 reps", so 8 reps is below the 12 rep target.
    assert rec["recommended_weight_kg"] == 80.0
    assert rec["target_reps"] == 12


def test_increase_when_every_set_hit_the_target(db_session):
    now = datetime.now()
    for s in [1, 2, 3]:
        db_session.add(models.WorkoutLog(
            user_id=1, exercise_name="Bench Press", logged_at=now,
            actual_weight_kg=80.0, actual_reps=12, target_reps=12, set_number=s, difficulty_rating="easy"
        ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Bench Press", db=db_session)
    assert rec["recommended_weight_kg"] == 82.5
    assert rec["target_reps"] == 12


def test_recommendation_always_reports_the_rep_target(db_session):
    now = datetime.now()
    db_session.add(models.WorkoutLog(
        user_id=1, exercise_name="Squats", logged_at=now,
        actual_weight_kg=100.0, actual_reps=5, target_reps=10, set_number=1, difficulty_rating="failed"
    ))
    db_session.commit()

    rec = adaptive.get_adaptive_recommendation(user_id=1, exercise_name="Squats", db=db_session)
    assert rec["target_reps"] == 10
