"""Cardio and bodyweight work: what closes a session, and what it costs."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, cardio, clock, models, workout
from app.data.exercises import BODYWEIGHT_FOR_FOCUS, EXERCISES
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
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


def local(day_offset, hour, minute):
    """A wall-clock time on the app's local day, stored as naive UTC."""
    zone = ZoneInfo(clock.APP_TIMEZONE)
    day = clock.app_today() + timedelta(days=day_offset)
    aware = datetime.combine(day, time(hour, minute), tzinfo=zone)
    return aware.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


def make_user(email="cardio@apex.fit", weight_kg=80.0):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client",
        subscription_tier="free",
        age=25,
        weight_kg=weight_kg,
        height_cm=180.0,
        gender="male",
        goal="lose_fat",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=4,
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


# ---------------------------------------------------------------------------
# The prescription: the goal decides the block, the level decides the size.
# ---------------------------------------------------------------------------


def test_fat_loss_gets_the_longest_hardest_block():
    fat_loss = cardio.prescription("lose_fat", "intermediate")
    muscle = cardio.prescription("gain_muscle", "intermediate")
    maintain = cardio.prescription("maintain", "intermediate")

    assert fat_loss["intensity"] == "high"
    assert muscle["intensity"] == "light"
    assert maintain["intensity"] == "moderate"

    assert fat_loss["duration_min"] > maintain["duration_min"] > muscle["duration_min"]
    assert muscle["duration_min"] <= 12


def test_an_unknown_or_missing_goal_falls_back_to_the_middle():
    for goal in (None, "", "get_shredded", "endurance"):
        assert cardio.prescription(goal)["goal"] == "maintain"


def test_the_level_moves_the_block_within_the_goal():
    beginner = cardio.prescription("lose_fat", "beginner")["duration_min"]
    experienced = cardio.prescription("lose_fat", "experienced")["duration_min"]
    assert beginner < experienced


def test_a_distance_is_offered_only_for_activities_that_have_one():
    running = cardio.prescription("lose_fat", "intermediate")
    assert running["has_distance"] is True
    assert running["distance_km"] and running["distance_km"] > 0

    rope = cardio.prescription("maintain", "intermediate")
    rope_has_distance = cardio.has_distance("jump_rope")
    assert rope_has_distance is False
    assert cardio.suggested_distance_km("jump_rope", 15) is None


def test_the_energy_estimate_follows_the_met_equation():
    # 9.8 MET x 3.5 x 80 kg / 200 x 30 min = 411.6 -> 412
    assert cardio.kcal_burned("run", 30, 80.0, "moderate") == 412
    # The same block costs more for a heavier person and less for a lighter one.
    assert cardio.kcal_burned("run", 30, 100.0) > cardio.kcal_burned("run", 30, 60.0)
    # Intensity scales it, so a logged "light" block is not the prescribed one.
    assert cardio.kcal_burned("run", 30, 80.0, "high") > cardio.kcal_burned("run", 30, 80.0, "light")


def test_no_body_weight_means_no_invented_number():
    assert cardio.kcal_burned("run", 30, None) is None
    assert cardio.kcal_burned("run", 30, 0) is None


# ---------------------------------------------------------------------------
# Every plan now carries both: bodyweight work and a cardio block.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "experience,days,gender",
    [
        (1, 3, "male"),
        (1, 4, "male"),
        (12, 3, "male"),
        (12, 4, "male"),
        (24, 5, "male"),
        (60, 6, "male"),
        (12, 3, "female"),
        (12, 4, "female"),
        (24, 5, "female"),
    ],
)
@pytest.mark.parametrize("goal", ["lose_fat", "gain_muscle", "maintain"])
def test_every_day_ends_with_bodyweight_work_and_cardio(experience, days, gender, goal):
    rec = workout.get_workout_recommendation(experience, days, gender, goal=goal)
    for day in rec["schedule"]:
        names = [ex["exercise_name"] for ex in day["exercises"]]
        bodyweight_names = {
            ex["exercise_name"]
            for group in BODYWEIGHT_FOR_FOCUS.values()
            for ex in EXERCISES[group]
        }
        assert bodyweight_names & set(names), f"{day['day']} has no bodyweight work"
        assert day["cardio"]["goal"] == goal
        assert day["cardio"]["duration_min"] > 0


def test_the_goal_reaches_the_plan_the_api_returns():
    _, token = make_user()
    res = client.get("/workout-recommendation/", headers=auth_headers(token))
    assert res.status_code == 200
    body = res.json()
    assert body["cardio_goal"] == "lose_fat"
    for day in body["schedule"]:
        assert day["cardio"]["intensity"] == "high"
        assert day["cardio"]["duration_min"] >= 20


def test_a_day_is_recognised_by_the_muscles_it_trains():
    push_day = [{"target_muscle": "chest"}, {"target_muscle": "triceps"}]
    pull_day = [{"target_muscle": "back"}, {"target_muscle": "rear delts"}]
    upper_day = [{"target_muscle": "chest"}, {"target_muscle": "back"}]
    legs_day = [{"target_muscle": "quads"}, {"target_muscle": "calves"}]
    whole_body = [
        {"target_muscle": "chest"},
        {"target_muscle": "back"},
        {"target_muscle": "quads"},
    ]
    assert workout.day_focus(push_day) == "push"
    assert workout.day_focus(pull_day) == "pull"
    assert workout.day_focus(upper_day) == "upper"
    assert workout.day_focus(legs_day) == "legs"
    assert workout.day_focus(whole_body) == "full_body"


# ---------------------------------------------------------------------------
# Logging: the type, the duration, the distance, and what it costs.
# ---------------------------------------------------------------------------


def test_logging_a_run_stores_the_distance_and_the_energy():
    _, token = make_user()
    res = client.post(
        "/cardio-logs/",
        headers=auth_headers(token),
        json={"kind": "run", "duration_min": 20, "distance_km": 3.4, "intensity": "high"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["kind"] == "run"
    assert body["kind_name_ar"] == "جري"
    assert body["distance_km"] == 3.4
    assert body["intensity_ar"] == "عالي"
    assert body["calories_kcal"] == cardio.kcal_burned("run", 20, 80.0, "high")


def test_an_unknown_activity_or_a_zero_minute_block_is_refused():
    _, token = make_user()
    bad_kind = client.post(
        "/cardio-logs/", headers=auth_headers(token), json={"kind": "swim", "duration_min": 20}
    )
    assert bad_kind.status_code == 422
    zero = client.post(
        "/cardio-logs/", headers=auth_headers(token), json={"kind": "run", "duration_min": 0}
    )
    assert zero.status_code == 422


def test_todays_cardio_totals_count_only_today():
    user_id, token = make_user()
    db = TestingSessionLocal()
    for logged_at, minutes, kcal in (
        (local(0, 7, 0), 20, 300),
        (local(0, 19, 0), 15, 150),
        (local(-1, 19, 0), 30, 400),
    ):
        db.add(
            models.CardioLog(
                user_id=user_id,
                kind="run",
                duration_min=minutes,
                intensity="moderate",
                calories_kcal=kcal,
                logged_at=logged_at,
            )
        )
    db.commit()
    db.close()

    res = client.get("/cardio-logs/today", headers=auth_headers(token))
    assert res.status_code == 200
    body = res.json()
    assert body["entry_count"] == 2
    assert body["total_minutes"] == 35
    assert body["burned_kcal"] == 450


def test_the_days_budget_rises_by_what_the_cardio_burned():
    user_id, token = make_user()
    before = client.get("/nutrition-target/", headers=auth_headers(token)).json()
    assert before["cardio"]["burned_kcal"] == 0
    assert before["adjusted_target_calories"] == round(before["target_calories"])

    created = client.post(
        "/cardio-logs/",
        headers=auth_headers(token),
        json={"kind": "run", "duration_min": 30, "distance_km": 5.0, "intensity": "high"},
    )
    burned = created.json()["calories_kcal"]

    after = client.get("/nutrition-target/", headers=auth_headers(token)).json()
    assert after["cardio"]["burned_kcal"] == burned
    assert after["cardio"]["minutes"] == 30
    assert after["adjusted_target_calories"] == round(after["target_calories"]) + burned
    # The base target the plan set is still visible next to the raised one.
    assert after["target_calories"] == before["target_calories"]


def test_a_trainee_can_only_delete_their_own_cardio_row():
    owner_id, owner_token = make_user("owner@apex.fit")
    other_id, other_token = make_user("other@apex.fit")

    created = client.post(
        "/cardio-logs/",
        headers=auth_headers(owner_token),
        json={"kind": "jog", "duration_min": 15, "distance_km": 2.0},
    )
    log_id = created.json()["id"]

    assert client.delete(f"/cardio-logs/{log_id}", headers=auth_headers(other_token)).status_code == 404
    assert client.delete(f"/cardio-logs/{log_id}", headers=auth_headers(owner_token)).status_code == 204
    remaining = client.get("/cardio-logs/today", headers=auth_headers(owner_token)).json()
    assert remaining["entry_count"] == 0
