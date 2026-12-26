"""The level comes from logged training, not from the row alone."""

from datetime import timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app import clock, models, user_level

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def make_user(db, months=48, weight=80.0, gender="male", tag="a"):
    user = models.User(
        email=f"level-{tag}-{months}-{weight}@apex.fit",
        password_hash="x",
        role="client",
        age=25, weight_kg=weight, height_cm=180.0, gender=gender,
        goal="maintain", activity_level="moderate",
        training_experience_months=months, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def log_set(db, user, exercise, days_ago, weight, reps=5):
    db.add(models.WorkoutLog(
        user_id=user.id,
        exercise_name=exercise,
        logged_at=clock.app_now().replace(tzinfo=None) - timedelta(days=days_ago),
        actual_weight_kg=weight,
        actual_reps=reps,
        set_number=1,
        difficulty_rating="moderate",
    ))
    db.commit()


def test_no_logs_means_the_level_comes_from_time_alone():
    db = Session()
    user = make_user(db, months=48)

    result = user_level.compute_user_level(user, db)

    assert result["basis"] == "time"
    assert result["level"] == "advanced"
    assert result["one_rep_max_kg"] == {}
    assert result["sessions_per_week"] is None
    assert result["days_since_last_session"] is None
    db.close()


def test_one_rep_maxes_are_estimated_from_logged_sets():
    db = Session()
    user = make_user(db, months=48)
    log_set(db, user, "Squats", days_ago=2, weight=100.0, reps=5)
    log_set(db, user, "Squats", days_ago=2, weight=120.0, reps=3)
    log_set(db, user, "Bench Press", days_ago=2, weight=80.0, reps=5)
    log_set(db, user, "Bulgarian Split Squats", days_ago=2, weight=40.0, reps=8)

    best = user_level.one_rep_maxes(db, user.id)

    assert set(best) == {"squat", "bench"}
    assert best["squat"] == round(120.0 * (1 + 3 / 30.0), 1)
    assert best["bench"] == round(80.0 * (1 + 5 / 30.0), 1)
    db.close()


def test_weak_lifts_pull_a_long_career_down_and_the_basis_says_so():
    db = Session()
    user = make_user(db, months=48, weight=80.0)
    # 48 months says advanced; a 1.6x bodyweight squat says intermediate.
    # Three sessions a week so consistency is not what moves the level.
    for days_ago in (1, 3, 5, 8, 10, 12, 15, 17, 19, 22, 24, 26):
        log_set(db, user, "Squats", days_ago=days_ago, weight=110.0, reps=5)

    result = user_level.compute_user_level(user, db)

    assert result["time_level"] == "advanced"
    assert result["strength_level"] == "intermediate"
    assert result["level"] == "intermediate"
    assert result["basis"] == "time+strength"
    db.close()


def test_one_session_a_week_is_not_consistent():
    db = Session()
    user = make_user(db, months=24)
    # Five weeks of history, so the four-week window has really been lived and
    # the sessions inside it can be judged.
    log_set(db, user, "Squats", days_ago=2, weight=100.0)
    log_set(db, user, "Squats", days_ago=9, weight=100.0)
    log_set(db, user, "Squats", days_ago=16, weight=100.0)
    log_set(db, user, "Squats", days_ago=23, weight=100.0)
    log_set(db, user, "Squats", days_ago=31, weight=100.0)

    result = user_level.compute_user_level(user, db)

    assert result["sessions_per_week"] == 1.0
    assert result["time_level"] == "beginner"
    assert any("في الأسبوع" in note for note in result["notes"])
    db.close()


def test_a_brand_new_trainee_is_not_called_inconsistent():
    """A first session is not four weeks of neglect.

    Someone who signed up today and logged one workout has no window to be
    judged over, so the level must not be dropped for inconsistency.
    """
    db = Session()
    user = make_user(db, months=24)
    log_set(db, user, "Squats", days_ago=0, weight=100.0)

    result = user_level.compute_user_level(user, db)

    assert result["sessions_per_week"] is None
    assert not any("في الأسبوع" in note for note in result["notes"])
    db.close()


def test_a_three_month_gap_is_detraining():
    db = Session()
    user = make_user(db, months=48)
    log_set(db, user, "Squats", days_ago=120, weight=100.0)

    result = user_level.compute_user_level(user, db)

    assert result["days_since_last_session"] == 120
    assert result["time_level"] == "intermediate"
    assert any("من غير تمرين" in note for note in result["notes"])
    db.close()


def test_another_users_logs_are_not_counted():
    db = Session()
    mine = make_user(db, months=24, weight=80.0, tag="mine")
    theirs = make_user(db, months=24, weight=80.0, tag="theirs")
    log_set(db, theirs, "Squats", days_ago=2, weight=200.0, reps=1)

    result = user_level.compute_user_level(mine, db)

    assert result["one_rep_max_kg"] == {}
    assert result["basis"] == "time"
    db.close()
