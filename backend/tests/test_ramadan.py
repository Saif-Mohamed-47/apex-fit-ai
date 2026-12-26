"""Ramadan mode: the split, the times it refuses, and a coach that knows."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, clock, models, ramadan
from app.nutrition_seed import seed
from app.ai.context_builder import build_user_context_block
from app.database import Base, get_db
from app.main import app
from app.targets import daily_targets

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
client = TestClient(app)

CAIRO = ZoneInfo("Africa/Cairo")
RULES = ramadan.RAMADAN_TARGETS


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email="fasting@apex.fit"):
    db = TestingSessionLocal()
    user = models.User(
        email=email, password_hash=auth.get_password_hash("Athlete123!"), role="user",
        # Reading a meal out of Egyptian Arabic is a paid (smart) feature now;
        # these tests are about the parser, not about who may call it.
        subscription_tier="pro",
        age=24, weight_kg=78.0, height_cm=178.0, gender="male", goal="lose_fat",
        activity_level="moderate", training_experience_months=6, days_per_week=4,
        lifestyle_activity="mixed", session_minutes=60,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    user_id = user.id
    db.close()
    return user_id, token


def enable(token, **payload):
    body = {"enabled": True, "fasting": True, "suhoor_time": "03:30",
            "fajr_time": "04:00", "iftar_time": "18:00", "training_timing": "after_iftar"}
    body.update(payload)
    return client.put("/ramadan/", json=body, headers={"Authorization": f"Bearer {token}"})


def at(hour, minute=0):
    return datetime(2026, 12, 12, hour, minute, tzinfo=CAIRO)


# --- it is opt-in -----------------------------------------------------------

def test_the_mode_is_off_until_the_user_turns_it_on():
    user_id, token = make_user()

    response = client.get("/ramadan/", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json() == {"enabled": False, "settings": None, "status": None, "plan": None}
    db = TestingSessionLocal()
    assert ramadan.get_settings(db, user_id) is None
    db.close()


def test_the_coach_says_nothing_about_ramadan_when_it_is_off():
    _user_id, token = make_user()
    db = TestingSessionLocal()
    user = db.query(models.User).first()

    context = build_user_context_block(user, db)
    db.close()

    assert "Ramadan" not in context


def test_turning_it_off_removes_the_plan_and_the_coach_block():
    _user_id, token = make_user()
    enable(token)

    off = client.delete("/ramadan/", headers={"Authorization": f"Bearer {token}"}).json()

    assert off["enabled"] is False
    assert off["plan"] is None
    db = TestingSessionLocal()
    user = db.query(models.User).first()
    assert "Ramadan" not in build_user_context_block(user, db)
    db.close()


# --- the split --------------------------------------------------------------

def test_the_shares_cover_the_whole_day():
    total = RULES["iftar_share"] + RULES["between_share"] + RULES["suhoor_share"]
    assert total == pytest.approx(1.0)


def test_the_plan_splits_the_real_targets_and_they_add_up():
    _user_id, token = make_user()
    db = TestingSessionLocal()
    user = db.query(models.User).first()
    targets = daily_targets(db, user)
    db.close()

    plan = ramadan.meal_plan(targets)

    for macro in ("kcal", "protein_g", "carbs_g", "fat_g"):
        assert (
            plan["iftar"][macro] + plan["between"][macro] + plan["suhoor"][macro]
            == pytest.approx(targets[macro], abs=0.2)
        )
    assert plan["iftar"]["kcal"] > plan["suhoor"]["kcal"] > plan["between"]["kcal"]
    assert plan["iftar"]["kcal"] == pytest.approx(targets["kcal"] * RULES["iftar_share"], abs=0.2)


def test_the_endpoint_returns_the_plan_for_this_users_own_targets():
    _user_id, token = make_user()

    body = enable(token).json()
    dashboard = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {token}"}).json()

    assert body["enabled"] is True
    assert body["plan"]["total"]["kcal"] == pytest.approx(dashboard["target_calories"], abs=0.5)
    assert body["settings"]["iftar_time"] == "18:00"
    assert body["status"]["fasting_hours"] == pytest.approx(14.0)


# --- the times it refuses ---------------------------------------------------

def test_a_suhoor_after_fajr_is_refused():
    _user_id, token = make_user()

    response = enable(token, suhoor_time="04:30", fajr_time="04:00")

    assert response.status_code == 400
    assert "السحور" in response.json()["detail"]


def test_an_iftar_before_fajr_is_refused():
    _user_id, token = make_user()

    response = enable(token, suhoor_time="20:00", fajr_time="04:00", iftar_time="03:00")

    assert response.status_code == 400
    assert "الفجر" in response.json()["detail"]


def test_a_one_hour_fast_is_refused():
    _user_id, token = make_user()

    response = enable(token, suhoor_time="17:00", fajr_time="17:00", iftar_time="18:00")

    assert response.status_code == 400
    assert "ساعة" in response.json()["detail"]


def test_a_time_that_is_not_a_time_is_refused():
    _user_id, token = make_user()

    response = enable(token, iftar_time="بعد المغرب")

    assert response.status_code == 400
    assert "24" in response.json()["detail"]


def test_a_bad_training_choice_is_refused():
    _user_id, token = make_user()

    response = enable(token, training_timing="during_the_fast")

    assert response.status_code == 400
    assert "الفطار" in response.json()["detail"]


def test_a_refused_update_changes_nothing():
    _user_id, token = make_user()
    enable(token)

    enable(token, suhoor_time="05:00")
    body = client.get("/ramadan/", headers={"Authorization": f"Bearer {token}"}).json()

    assert body["settings"]["suhoor_time"] == "03:30"


# --- the day, hour by hour --------------------------------------------------

def test_after_fajr_the_user_is_fasting_and_food_is_off_the_table():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(14))
    db.close()

    assert payload["status"]["fasting_now"] is True
    assert payload["status"]["can_eat_now"] is False
    assert payload["status"]["window"] == "iftar"
    assert payload["status"]["hours_to_iftar"] == pytest.approx(4.0, abs=0.2)
    assert "مفيش أكل" in payload["status"]["food_rule"]


def test_after_iftar_the_user_can_eat_again():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(20))
    db.close()

    assert payload["status"]["fasting_now"] is False
    assert payload["status"]["can_eat_now"] is True
    assert payload["status"]["window"] == "between"


def test_before_fajr_it_is_the_suhoor_window():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(2))
    db.close()

    assert payload["status"]["window"] == "suhoor"
    assert payload["status"]["fasting_now"] is False


def test_a_user_who_is_not_fasting_today_is_never_told_to_wait():
    _user_id, token = make_user()
    enable(token, fasting=False)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(14))
    db.close()

    assert payload["status"]["fasting_now"] is False
    assert payload["status"]["can_eat_now"] is True


# --- training ---------------------------------------------------------------

def test_training_while_fasting_points_to_after_iftar_when_that_is_the_choice():
    _user_id, token = make_user()
    enable(token, training_timing="after_iftar")

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(15))
    db.close()

    assert payload["status"]["training_timing"] == "after_iftar"
    assert "بعد الفطار" in payload["status"]["training_advice"]
    assert payload["status"]["fasting_now"] is True


def test_training_while_fasting_points_to_before_iftar_when_that_is_the_choice():
    _user_id, token = make_user()
    enable(token, training_timing="before_iftar")

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    payload = ramadan.today_payload(db, user, at(15))
    db.close()

    assert "قبل الفطار" in payload["status"]["training_advice"]
    assert payload["status"]["fasting_now"] is True


# --- what the coach is told -------------------------------------------------

def test_the_coach_is_told_the_user_is_fasting_and_the_meal_times():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    context = ramadan.coach_context(db, user, at(13))
    db.close()

    assert "Ramadan mode is on" in context
    assert "fasting right now" in context
    assert "18:00" in context
    assert "kcal" in context


def test_the_coach_is_told_when_the_user_can_eat_again():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    context = ramadan.coach_context(db, user, at(21))
    db.close()

    assert "not fasting at this moment" in context


def test_the_user_context_block_carries_ramadan_inside_its_own_boundary():
    _user_id, token = make_user()
    enable(token)

    db = TestingSessionLocal()
    user = db.query(models.User).first()
    context = build_user_context_block(user, db)
    db.close()

    assert context.startswith("<USER_CONTEXT>")
    assert context.rstrip().endswith("</USER_CONTEXT>")
    assert "Ramadan mode is on" in context


# --- the server's own day ---------------------------------------------------

def test_the_parse_and_target_endpoints_say_which_day_they_mean():
    _user_id, token = make_user()
    headers = {"Authorization": f"Bearer {token}"}

    targets = client.get("/nutrition-target/", headers=headers).json()
    assert targets["today"] == clock.app_today().isoformat()

    db = TestingSessionLocal()
    seed(db)
    db.close()
    parsed = client.post("/nutrition/parse", json={"text": "طبق كشري"}, headers=headers).json()
    assert parsed["today"] == clock.app_today().isoformat()
