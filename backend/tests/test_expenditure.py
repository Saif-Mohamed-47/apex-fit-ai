"""Measured expenditure: the app measuring instead of guessing."""

from datetime import timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app import clock, expenditure, models
from app.nutrition import KCAL_PER_KG_BODYWEIGHT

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


def make_user(db, email="measured@apex.fit", weight=80.0):
    user = models.User(
        email=email,
        password_hash="x",
        role="client",
        age=25, weight_kg=weight, height_cm=180.0, gender="male",
        goal="maintain", activity_level="moderate",
        lifestyle_activity="mixed", session_minutes=60,
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def add_weight(db, user, days_ago, weight_kg):
    db.add(models.WeightEntry(
        user_id=user.id,
        weight_kg=weight_kg,
        measured_on=clock.app_today() - timedelta(days=days_ago),
    ))
    db.commit()


def add_meals(db, user, days_ago, calories):
    db.add(models.Meal(
        user_id=user.id, name="meal", calories=calories,
        protein_g=0, carbs_g=0, fat_g=0,
        date=clock.app_today() - timedelta(days=days_ago),
    ))
    db.commit()


def fill_good_data(db, user, start_weight=80.0, end_weight=79.0, intake=2400):
    """15 weigh-ins across a 14-day span, 15 days of intake, losing 1 kg."""
    step = (end_weight - start_weight) / 14.0
    for index in range(15):
        days_ago = 15 - index
        add_weight(db, user, days_ago, round(start_weight + step * index, 2))
    for index in range(15):
        add_meals(db, user, 15 - index, intake)


def test_an_empty_day_is_missing_data_not_zero_calories():
    db = Session()
    user = make_user(db)
    # Ten real days and one day with nothing logged.
    for days_ago in range(1, 11):
        add_meals(db, user, days_ago, 2500)

    counted, excluded = expenditure.daily_intake(
        db, user.id, clock.app_today() - timedelta(days=20), clock.app_today()
    )

    assert len(counted) == 10
    assert excluded == []
    assert sum(counted.values()) / len(counted) == 2500  # no zero pulled the mean down
    db.close()


def test_an_implausibly_low_day_is_left_out_of_the_average():
    db = Session()
    user = make_user(db)
    for days_ago in range(1, 11):
        add_meals(db, user, days_ago, 2500)
    add_meals(db, user, 11, 300)  # a half-logged day

    counted, excluded = expenditure.daily_intake(
        db, user.id, clock.app_today() - timedelta(days=20), clock.app_today()
    )

    assert len(counted) == 10
    assert len(excluded) == 1
    assert 300 not in counted.values()
    db.close()


def test_too_little_data_returns_no_number_and_says_what_is_missing():
    db = Session()
    user = make_user(db)
    add_weight(db, user, 3, 80.0)
    add_weight(db, user, 1, 79.8)
    add_meals(db, user, 2, 2400)

    result = expenditure.estimate_measured_expenditure(db, user)

    assert result["available"] is False
    assert result["expenditure_kcal"] is None
    assert result["confidence"] == expenditure.CONFIDENCE_INSUFFICIENT
    assert any("قياسات الوزن" in item for item in result["missing"])
    assert any("أكل مسجّل" in item for item in result["missing"])
    assert result["weight_entries"] == 2
    assert result["intake_days"] == 1
    assert any("بالمعادلة" in note for note in result["notes"])
    db.close()


def test_enough_data_measures_expenditure_from_the_weight_trend():
    db = Session()
    user = make_user(db)
    # Losing 1 kg over 14 days while eating 2400 kcal a day.
    fill_good_data(db, user, start_weight=80.0, end_weight=79.0, intake=2400)

    result = expenditure.estimate_measured_expenditure(db, user)

    assert result["available"] is True
    # Losing 1 kg in 14 days while eating 2400 means burning about 2400 + 550.
    expected = 2400 + ((1.0 / 14.0) * KCAL_PER_KG_BODYWEIGHT)
    assert result["expenditure_kcal"] == pytest.approx(expected, abs=5)
    assert result["expenditure_kcal"] > result["mean_intake_kcal"]
    assert result["mean_intake_kcal"] == 2400
    assert result["weight_change_kg"] == pytest.approx(-1.0, abs=0.05)
    assert result["weight_change_per_week_kg"] == pytest.approx(-0.5, abs=0.05)
    assert result["intake_days"] == 15
    assert result["weight_entries"] == 15
    assert result["confidence"] == expenditure.CONFIDENCE_HIGH
    assert result["missing"] == []
    db.close()


def test_a_flat_weight_means_expenditure_equals_intake():
    db = Session()
    user = make_user(db)
    fill_good_data(db, user, start_weight=80.0, end_weight=80.0, intake=2400)

    result = expenditure.estimate_measured_expenditure(db, user)

    assert result["expenditure_kcal"] == pytest.approx(2400, abs=5)
    db.close()


def test_one_wild_weigh_in_does_not_move_the_line():
    db = Session()
    user = make_user(db)
    fill_good_data(db, user, start_weight=80.0, end_weight=79.0, intake=2400)
    # A typo: 15 kg heavier than the trend on one day, replacing that day's entry.
    typo_day = clock.app_today() - timedelta(days=7)
    db.query(models.WeightEntry).filter(
        models.WeightEntry.user_id == user.id,
        models.WeightEntry.measured_on == typo_day,
    ).delete()
    db.commit()
    add_weight(db, user, 7, 94.0)

    result = expenditure.estimate_measured_expenditure(db, user)

    assert result["weight_entries_excluded"] == 1
    expected = 2400 + ((1.0 / 14.0) * KCAL_PER_KG_BODYWEIGHT)
    assert result["expenditure_kcal"] == pytest.approx(expected, abs=40)
    assert any("من الحساب" in note for note in result["notes"])
    db.close()


def test_another_users_data_is_not_used():
    db = Session()
    user = make_user(db)
    other = make_user(db, email="other@apex.fit")
    fill_good_data(db, other)

    result = expenditure.estimate_measured_expenditure(db, user)

    assert result["available"] is False
    assert result["weight_entries"] == 0
    assert result["intake_days"] == 0
    db.close()


def test_a_reading_far_from_the_last_one_is_refused_before_it_is_stored():
    db = Session()
    user = make_user(db)
    add_weight(db, user, 3, 80.0)

    problem = expenditure.check_new_weight_entry(
        db, user.id, 95.0, clock.app_today()
    )
    assert problem is not None
    assert "80" in problem

    fine = expenditure.check_new_weight_entry(db, user.id, 80.6, clock.app_today())
    assert fine is None
    db.close()


def test_the_same_day_is_not_compared_with_itself():
    db = Session()
    user = make_user(db)
    today = clock.app_today()
    add_weight(db, user, 0, 80.0)

    assert expenditure.check_new_weight_entry(db, user.id, 95.0, today) is None
    db.close()


def test_gaining_weight_means_burning_less_than_eaten():
    db = Session()
    user = make_user(db)
    fill_good_data(db, user, start_weight=79.0, end_weight=80.0, intake=3000)

    result = expenditure.estimate_measured_expenditure(db, user)

    expected = 3000 - ((1.0 / 14.0) * KCAL_PER_KG_BODYWEIGHT)
    assert result["expenditure_kcal"] == pytest.approx(expected, abs=5)
    assert result["expenditure_kcal"] < result["mean_intake_kcal"]
    db.close()


def test_each_confidence_band_carries_its_own_plain_line():
    db = Session()
    user = make_user(db)

    thin = expenditure.estimate_measured_expenditure(db, user)
    assert thin["confidence"] == expenditure.CONFIDENCE_INSUFFICIENT
    assert thin["confidence_note"] == expenditure.CONFIDENCE_NOTES[
        expenditure.CONFIDENCE_INSUFFICIENT
    ]

    # Four weigh-ins across a fifteen-day span and ten intake days clear the
    # guards but not the high bar.
    for days_ago, weight in [(15, 80.0), (10, 79.8), (5, 79.6), (0, 79.4)]:
        add_weight(db, user, days_ago, weight)
    for days_ago in range(1, 11):
        add_meals(db, user, days_ago, 2200)

    medium = expenditure.estimate_measured_expenditure(db, user)
    assert medium["available"] is True
    assert medium["confidence"] == expenditure.CONFIDENCE_MEDIUM
    assert medium["confidence_note"] == expenditure.CONFIDENCE_NOTES[
        expenditure.CONFIDENCE_MEDIUM
    ]

    other = make_user(db, email="high@apex.fit")
    fill_good_data(db, other)
    high = expenditure.estimate_measured_expenditure(db, other)
    assert high["confidence"] == expenditure.CONFIDENCE_HIGH
    assert high["confidence_note"] == expenditure.CONFIDENCE_NOTES[
        expenditure.CONFIDENCE_HIGH
    ]

    notes = {thin["confidence_note"], medium["confidence_note"], high["confidence_note"]}
    assert len(notes) == 3  # three different lines, not one reused
    assert all(note.strip() for note in notes)
    db.close()
