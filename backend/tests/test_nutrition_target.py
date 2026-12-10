"""GET /nutrition-target/: the reasoning travels with the numbers, and a coach
override still wins over the calculation."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth
from app.nutrition import ACTIVITY_MULTIPLIERS, calculate_macros

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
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


def make_user(**overrides):
    values = dict(
        email="targets@apex.fit",
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client",
        subscription_tier="free",
        age=25, weight_kg=80.0, height_cm=180.0,
        gender="male", goal="gain_muscle", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    values.update(overrides)
    db = TestingSessionLocal()
    user = models.User(**values)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return token


def get_targets(token):
    return client.get("/nutrition-target/", headers={"Authorization": f"Bearer {token}"})


def test_the_calculated_response_carries_its_reasoning():
    token = make_user()
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    for key in ("protein_g", "carbs_g", "fat_g", "target_calories"):
        assert isinstance(body[key], int)

    calc = body["calculation"]
    expected = calculate_macros(80.0, 25, 180.0, "male", "moderate", "gain_muscle")
    assert body["target_calories"] == expected["target_calories"]
    assert calc["bmr"] == expected["calculation"]["bmr"]
    assert calc["activity_multiplier"] == ACTIVITY_MULTIPLIERS["moderate"]
    assert calc["goal_adjustment_kcal"] == body["target_calories"] - calc["tdee"]
    assert calc["protein_g_per_kg"] == expected["calculation"]["protein_g_per_kg"]
    assert body["notes"] == []
    assert body["is_custom_coach_override"] is False


def test_a_coach_override_wins_and_keeps_its_old_shape():
    token = make_user(custom_calories=2400, custom_protein_g=160.0,
                      custom_carbs_g=280.0, custom_fat_g=65.0)
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    assert body == {
        "protein_g": 160,
        "carbs_g": 280,
        "fat_g": 65,
        "target_calories": 2400,
        "is_custom_coach_override": True,
    }


def test_an_override_wins_even_when_the_stored_activity_level_is_unusable():
    token = make_user(activity_level="couch", custom_calories=2100,
                      custom_protein_g=150.0, custom_carbs_g=200.0, custom_fat_g=60.0)
    body = get_targets(token).json()
    assert body["target_calories"] == 2100
    assert body["is_custom_coach_override"] is True


def test_a_stored_activity_level_nobody_recognises_falls_back_loudly():
    token = make_user(activity_level="couch")
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    assert body["calculation"]["activity_level"] == "moderate"
    assert body["calculation"]["activity_multiplier"] == ACTIVITY_MULTIPLIERS["moderate"]
    assert any("activity_level" in note for note in body["notes"])
    # Not the silent sedentary fallback the old code used.
    assert body["calculation"]["activity_multiplier"] != ACTIVITY_MULTIPLIERS["sedentary"]


def test_a_stored_goal_nobody_recognises_falls_back_to_maintain():
    token = make_user(goal="recomp-ish")
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    expected = calculate_macros(80.0, 25, 180.0, "male", "moderate", "maintain")
    assert body["target_calories"] == expected["target_calories"]
    assert any("goal" in note for note in body["notes"])


def test_the_profile_response_carries_the_level():
    token = make_user(training_experience_months=24)
    res = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["training_level"] == "advanced"
    assert res.json()["training_experience_months"] == 24
