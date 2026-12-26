"""Weight history API, and the measured expenditure it feeds."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import clock, expenditure, models, auth

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email="weights@apex.fit", weight=80.0):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client", subscription_tier="free",
        age=25, weight_kg=weight, height_cm=180.0, gender="male",
        goal="maintain", activity_level="moderate",
        lifestyle_activity="mixed", session_minutes=60,
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    user_id = user.id
    db.close()
    return user_id, token


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_a_reading_is_stored_for_today_and_becomes_the_current_weight():
    user_id, token = make_user()

    res = client.post("/weight-entries/", json={"weight_kg": 79.4}, headers=auth_headers(token))

    assert res.status_code == 201
    body = res.json()
    assert body["weight_kg"] == 79.4
    assert body["measured_on"] == str(clock.app_today())

    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.id == user_id).first().weight_kg == 79.4
    db.close()


def test_a_second_reading_on_the_same_day_replaces_the_first():
    _, token = make_user()
    client.post("/weight-entries/", json={"weight_kg": 79.4}, headers=auth_headers(token))
    res = client.post("/weight-entries/", json={"weight_kg": 79.1}, headers=auth_headers(token))

    assert res.status_code == 201
    listing = client.get("/weight-entries/", headers=auth_headers(token)).json()
    assert len(listing) == 1
    assert listing[0]["weight_kg"] == 79.1


def test_a_reading_several_kilos_off_the_last_one_is_refused():
    _, token = make_user()
    client.post("/weight-entries/", json={"weight_kg": 80.0, "measured_on": str(clock.app_today() - timedelta(days=2))}, headers=auth_headers(token))

    res = client.post("/weight-entries/", json={"weight_kg": 95.0}, headers=auth_headers(token))

    assert res.status_code == 422
    assert "80" in res.json()["detail"]
    listing = client.get("/weight-entries/", headers=auth_headers(token)).json()
    assert len(listing) == 1  # nothing was stored


def test_a_future_reading_is_refused():
    _, token = make_user()
    future = clock.app_today() + timedelta(days=1)

    res = client.post("/weight-entries/", json={"weight_kg": 80.0, "measured_on": str(future)}, headers=auth_headers(token))

    assert res.status_code == 422


def test_only_my_entries_come_back_newest_first():
    mine_id, mine_token = make_user(email="mine@apex.fit")
    _, other_token = make_user(email="other@apex.fit")

    client.post("/weight-entries/", json={"weight_kg": 80.0, "measured_on": str(clock.app_today() - timedelta(days=3))}, headers=auth_headers(mine_token))
    client.post("/weight-entries/", json={"weight_kg": 79.6, "measured_on": str(clock.app_today())}, headers=auth_headers(mine_token))
    client.post("/weight-entries/", json={"weight_kg": 70.0}, headers=auth_headers(other_token))

    listing = client.get("/weight-entries/", headers=auth_headers(mine_token)).json()

    assert [entry["weight_kg"] for entry in listing] == [79.6, 80.0]
    assert all(entry["user_id"] == mine_id for entry in listing)


def test_an_older_reading_does_not_overwrite_the_current_weight():
    user_id, token = make_user(weight=78.0)
    client.post("/weight-entries/", json={"weight_kg": 78.0, "measured_on": str(clock.app_today())}, headers=auth_headers(token))
    client.post("/weight-entries/", json={"weight_kg": 78.6, "measured_on": str(clock.app_today() - timedelta(days=5))}, headers=auth_headers(token))

    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.id == user_id).first().weight_kg == 78.0
    db.close()


# --- the measurement reaching the targets ------------------------------------

def fill_good_data(user_id):
    db = TestingSessionLocal()
    for index in range(15):
        days_ago = 15 - index
        db.add(models.WeightEntry(
            user_id=user_id,
            weight_kg=round(80.0 - (index / 14.0), 2),
            measured_on=clock.app_today() - timedelta(days=days_ago),
        ))
        db.add(models.Meal(
            user_id=user_id, name="day", calories=2400,
            protein_g=0, carbs_g=0, fat_g=0,
            date=clock.app_today() - timedelta(days=days_ago),
        ))
    db.commit()
    db.close()


def test_targets_use_the_measured_expenditure_once_the_guards_pass():
    user_id, token = make_user()
    fill_good_data(user_id)

    body = client.get("/nutrition-target/", headers=auth_headers(token)).json()

    measured = body["measured_expenditure"]
    assert measured["available"] is True
    assert measured["confidence"] == expenditure.CONFIDENCE_HIGH
    assert measured["intake_days"] == 15
    assert measured["weight_entries"] == 15
    assert body["calculation"]["expenditure_source"] == "measured"
    assert body["calculation"]["measured_expenditure_kcal"] == measured["expenditure_kcal"]
    assert body["calculation"]["tdee"] == measured["expenditure_kcal"]
    assert body["calculation"]["estimated_tdee"] != body["calculation"]["tdee"]


def test_without_enough_data_the_estimate_stays_and_the_response_says_why():
    user_id, token = make_user()
    db = TestingSessionLocal()
    db.add(models.WeightEntry(
        user_id=user_id, weight_kg=80.0, measured_on=clock.app_today() - timedelta(days=2),
    ))
    db.commit()
    db.close()

    body = client.get("/nutrition-target/", headers=auth_headers(token)).json()

    measured = body["measured_expenditure"]
    assert measured["available"] is False
    assert measured["expenditure_kcal"] is None
    assert measured["missing"]
    assert body["calculation"]["expenditure_source"] == "estimated"
    assert body["calculation"]["measured_expenditure_kcal"] is None
    assert body["target_calories"] > 0


def test_a_coach_override_is_untouched_by_the_measurement():
    user_id, token = make_user()
    fill_good_data(user_id)
    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.id == user_id).first()
    user.custom_calories = 2400
    user.custom_protein_g = 160.0
    user.custom_carbs_g = 280.0
    user.custom_fat_g = 65.0
    db.commit()
    db.close()

    body = client.get("/nutrition-target/", headers=auth_headers(token)).json()

    assert body == {
        "protein_g": 160, "carbs_g": 280, "fat_g": 65,
        "target_calories": 2400,
        # No cardio logged in this test, so the raised target is the same number.
        "adjusted_target_calories": 2400,
        "cardio": {"burned_kcal": 0, "minutes": 0, "entries": 0},
        "is_custom_coach_override": True,
        "today": clock.app_today().isoformat(),
    }


def test_a_refused_reading_never_touches_the_profile_weight():
    user_id, token = make_user(email="keeps@apex.fit", weight=80.0)
    client.post(
        "/weight-entries/",
        json={"weight_kg": 80.0, "measured_on": str(clock.app_today() - timedelta(days=2))},
        headers=auth_headers(token),
    )

    jump = client.post("/weight-entries/", json={"weight_kg": 95.0}, headers=auth_headers(token))
    future = client.post(
        "/weight-entries/",
        json={"weight_kg": 78.0, "measured_on": str(clock.app_today() + timedelta(days=3))},
        headers=auth_headers(token),
    )

    assert jump.status_code == 422
    assert future.status_code == 422
    # Both refusals read as a person talking, not a machine code.
    assert "كجم" in jump.json()["detail"] and "مااتسجّلش" in jump.json()["detail"]
    assert "لسه مجاش" in future.json()["detail"]

    assert client.get("/users/me", headers=auth_headers(token)).json()["weight_kg"] == 80.0
    listing = client.get("/weight-entries/", headers=auth_headers(token)).json()
    assert [row["weight_kg"] for row in listing] == [80.0]


def test_a_confirmed_jump_is_accepted_for_that_reading_only():
    _, token = make_user(email="confirm@apex.fit", weight=80.0)
    client.post(
        "/weight-entries/",
        json={"weight_kg": 80.0, "measured_on": str(clock.app_today() - timedelta(days=2))},
        headers=auth_headers(token),
    )

    res = client.post(
        "/weight-entries/",
        json={"weight_kg": 95.0, "confirm_weight_jump": True},
        headers=auth_headers(token),
    )

    assert res.status_code == 201
    assert res.json()["weight_kg"] == 95.0
    assert client.get("/users/me", headers=auth_headers(token)).json()["weight_kg"] == 95.0

    # The confirmation covered that one reading: the guard is still armed, and
    # a correction of today's reading still has to agree with yesterday's.
    again = client.post("/weight-entries/", json={"weight_kg": 100.0}, headers=auth_headers(token))
    assert again.status_code == 422
    assert "80" in again.json()["detail"]
    assert client.get("/users/me", headers=auth_headers(token)).json()["weight_kg"] == 95.0

    # Correcting the confirmed reading is not a dead end either: the same
    # confirmation works on the correction.
    fixed = client.post(
        "/weight-entries/",
        json={"weight_kg": 94.8, "confirm_weight_jump": True},
        headers=auth_headers(token),
    )
    assert fixed.status_code == 201
    assert client.get("/users/me", headers=auth_headers(token)).json()["weight_kg"] == 94.8


def test_a_refusal_writes_the_date_the_way_an_arabic_sentence_reads():
    """An ISO date inside RTL text flips on screen (2026-12-06 -> 06-12-2026)."""
    import re

    _, token = make_user(email="dates@apex.fit", weight=80.0)
    two_days_ago = clock.app_today() - timedelta(days=2)
    client.post(
        "/weight-entries/",
        json={"weight_kg": 80.0, "measured_on": str(two_days_ago)},
        headers=auth_headers(token),
    )

    jump = client.post("/weight-entries/", json={"weight_kg": 95.0}, headers=auth_headers(token))
    future = client.post(
        "/weight-entries/",
        json={"weight_kg": 79.0, "measured_on": str(clock.app_today() + timedelta(days=2))},
        headers=auth_headers(token),
    )

    for response, expected in (
        (jump, two_days_ago),
        (future, clock.app_today() + timedelta(days=2)),
    ):
        detail = response.json()["detail"]
        assert not re.search(r"\d{4}-\d{2}-\d{2}", detail)
        assert clock.arabic_date(expected) in detail
        assert str(expected.year) in detail
