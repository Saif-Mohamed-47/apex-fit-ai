"""GET /nutrition-target/ and /users/me: the reasoning travels with the numbers,
the level reports its basis, and a coach override still wins."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import clock, models, auth
from app.nutrition import (
    LEGACY_ACTIVITY_TO_LIFESTYLE,
    LIFESTYLE_FACTORS,
    calculate_macros,
)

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
        lifestyle_activity="mixed", session_minutes=60,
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
    expected = calculate_macros(
        80.0, 25, 180.0, "male", "moderate", "gain_muscle",
        level="intermediate", days_per_week=4,
        lifestyle_activity="mixed", session_minutes=60,
    )
    assert body["target_calories"] == expected["target_calories"]
    assert calc["bmr"] == expected["calculation"]["bmr"]
    assert calc["lifestyle_activity"] == "mixed"
    assert calc["lifestyle_factor"] == LIFESTYLE_FACTORS["mixed"]
    assert calc["training_kcal_per_session"] > 0
    assert calc["training_kcal_per_day"] > 0
    assert calc["expenditure_source"] == "estimated"
    assert calc["measured_expenditure_kcal"] is None
    assert calc["rate_of_change_pct_per_week"] > 0
    assert calc["goal_adjustment_kcal"] == body["target_calories"] - calc["tdee"]
    assert calc["protein_g_per_kg"] > 0
    assert body["is_custom_coach_override"] is False
    assert body["training_level"] in ("beginner", "intermediate", "advanced")
    assert body["training_level_basis"] == "time"


def test_a_coach_override_wins_and_keeps_its_old_shape():
    token = make_user(custom_calories=2400, custom_protein_g=160.0,
                      custom_carbs_g=280.0, custom_fat_g=65.0)
    res = get_targets(token)
    assert res.status_code == 200
    assert res.json() == {
        "protein_g": 160,
        "carbs_g": 280,
        "fat_g": 65,
        "target_calories": 2400,
        # Nothing logged today, so the raised target equals the plan's one.
        "adjusted_target_calories": 2400,
        "cardio": {"burned_kcal": 0, "minutes": 0, "entries": 0},
        "is_custom_coach_override": True,
        # The server names its own day so the screen reads meals for that date.
        "today": clock.app_today().isoformat(),
    }


def test_an_override_wins_even_when_the_stored_activity_level_is_unusable():
    token = make_user(activity_level="couch", lifestyle_activity=None,
                      custom_calories=2100, custom_protein_g=150.0,
                      custom_carbs_g=200.0, custom_fat_g=60.0)
    body = get_targets(token).json()
    assert body["target_calories"] == 2100
    assert body["is_custom_coach_override"] is True


def test_a_legacy_row_without_a_lifestyle_level_still_works_and_says_so():
    token = make_user(lifestyle_activity=None, activity_level="active")
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    expected = LEGACY_ACTIVITY_TO_LIFESTYLE["active"]
    assert body["calculation"]["lifestyle_activity"] == expected
    assert any("من إعدادك القديم" in note for note in body["notes"])


def test_a_stored_activity_level_nobody_recognises_falls_back_loudly():
    token = make_user(activity_level="couch", lifestyle_activity=None)
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    assert body["calculation"]["lifestyle_activity"] in LIFESTYLE_FACTORS
    assert any("نشاطك اليومي" in note for note in body["notes"])
    assert body["calculation"]["lifestyle_factor"] >= LIFESTYLE_FACTORS["desk"]


def test_a_stored_goal_nobody_recognises_falls_back_to_maintain():
    token = make_user(goal="recomp-ish")
    res = get_targets(token)
    assert res.status_code == 200
    body = res.json()

    assert body["calculation"]["goal"] == "maintain"
    assert any("هدفك" in note for note in body["notes"])


def test_the_profile_response_carries_the_level_and_its_basis():
    token = make_user(training_experience_months=24)
    res = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()

    assert body["training_level"] == "intermediate"
    assert body["training_level_basis"] == "time"
    assert body["training_level_detail"]["time_level"] == "intermediate"
    assert body["training_experience_months"] == 24


def test_the_split_tier_is_reported_separately_from_the_level():
    token = make_user(training_experience_months=48)
    rec = client.get("/workout-recommendation/", headers={"Authorization": f"Bearer {token}"}).json()
    me = client.get("/users/me", headers={"Authorization": f"Bearer {token}"}).json()

    # The programme tier can be "experienced" while the displayed level tops out
    # at "advanced"; they are different questions.
    assert rec["programme_level"] == "experienced"
    assert me["training_level"] == "advanced"
