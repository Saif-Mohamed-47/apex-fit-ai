"""The coach's own screens: sending a plan, and reading a client's numbers."""
import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, clock, models, notifications
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
client = TestClient(app)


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


def make_user(email, role="user", coach_id=None, **kwargs):
    db = TestingSessionLocal()
    user = models.User(
        email=email, password_hash=auth.get_password_hash("Athlete123!"), role=role,
        coach_id=coach_id, age=24, weight_kg=78.0, height_cm=178.0, gender="male",
        goal="lose_fat", activity_level="moderate", training_experience_months=8,
        days_per_week=4, lifestyle_activity="mixed", session_minutes=60, **kwargs
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    user_id = user.id
    db.close()
    return user_id, token


def make_coach(email="coach@apex.fit"):
    # The invite code is unique in the schema, so it comes from the address.
    code = "COACH-" + email.replace("@", "-").replace(".", "-").upper()
    return make_user(email, role="coach", is_coach_active=True, invite_code=code)


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def add_weigh_ins(user_id, readings):
    db = TestingSessionLocal()
    for day, weight in readings:
        db.add(models.WeightEntry(user_id=user_id, weight_kg=weight, measured_on=day))
    db.commit()
    db.close()


def add_meals(user_id, days):
    db = TestingSessionLocal()
    for day in days:
        db.add(models.Meal(user_id=user_id, name="وجبة", calories=500, protein_g=30.0,
                           carbs_g=50.0, fat_g=15.0, date=day))
    db.commit()
    db.close()


def add_workouts(user_id, days):
    db = TestingSessionLocal()
    for day in days:
        start, _ = clock.app_day_bounds_utc(day)
        db.add(models.WorkoutLog(user_id=user_id, exercise_name="Squat",
                                 logged_at=start + timedelta(hours=6),
                                 actual_weight_kg=100.0, actual_reps=5, set_number=1))
    db.commit()
    db.close()


# --- sending a plan ---------------------------------------------------------

def test_a_coach_sends_a_plan_to_their_own_client():
    coach_id, coach_token = make_coach()
    client_id, client_token = make_user("client@apex.fit", coach_id=coach_id)

    response = client.post(f"/coach/clients/{client_id}/send-plan",
                           json={"note": "ابدأ الأسبوع ده بـ 3 أيام بس"},
                           headers=headers(coach_token))

    assert response.status_code == 200
    body = response.json()
    assert body["sent"] is True
    assert body["client_id"] == client_id
    assert body["coach_id"] == coach_id
    assert body["sent_at"]
    assert body["plan"]["split"]
    assert body["plan"]["days_per_week"] == 4
    assert body["plan"]["targets"]["kcal"] > 0
    assert "ابدأ الأسبوع ده" in body["message"]

    feed = client.get("/notifications/", headers=headers(client_token)).json()
    assert feed["count"] == 1
    message = feed["messages"][0]
    assert message["id"] == body["notification_id"]
    assert message["kind"] == "coach_plan"
    assert message["status"] == notifications.STATUS_SENT
    assert message["reason"] == "coach_sent_plan"
    assert message["data"]["plan"]["split"] == body["plan"]["split"]
    assert message["data"]["coach_id"] == coach_id


def test_a_plan_without_a_note_still_says_what_was_sent():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("client@apex.fit", coach_id=coach_id)

    body = client.post(f"/coach/clients/{client_id}/send-plan", headers=headers(coach_token)).json()

    assert body["sent"] is True
    assert body["plan"]["split"] in body["message"]
    assert "سعرة" in body["message"]


def test_a_coach_cannot_send_a_plan_to_another_coachs_client():
    _, first_coach = make_coach("coach1@apex.fit")
    second_coach_id, second_coach = make_coach("coach2@apex.fit")
    client_id, client_token = make_user("client@apex.fit", coach_id=second_coach_id)

    response = client.post(f"/coach/clients/{client_id}/send-plan", headers=headers(first_coach))

    assert response.status_code == 404
    assert client.get("/notifications/", headers=headers(client_token)).json()["count"] == 0


def test_a_coach_cannot_send_a_plan_to_a_client_with_no_coach():
    _, coach_token = make_coach()
    client_id, client_token = make_user("free@apex.fit")

    response = client.post(f"/coach/clients/{client_id}/send-plan", headers=headers(coach_token))

    assert response.status_code == 404
    assert client.get("/notifications/", headers=headers(client_token)).json()["count"] == 0


def test_sending_to_a_client_that_does_not_exist_is_a_404():
    _, coach_token = make_coach()

    assert client.post("/coach/clients/9999/send-plan", headers=headers(coach_token)).status_code == 404


def test_an_ordinary_user_cannot_send_a_plan():
    owner_id, owner_token = make_coach()
    client_id, client_token = make_user("client@apex.fit", coach_id=owner_id)

    response = client.post(f"/coach/clients/{client_id}/send-plan", headers=headers(client_token))

    assert response.status_code == 403


# --- analytics --------------------------------------------------------------

def test_the_summary_covers_only_this_coachs_clients():
    coach_id, coach_token = make_coach("coach1@apex.fit")
    other_coach_id, _ = make_coach("coach2@apex.fit")
    first, _ = make_user("one@apex.fit", coach_id=coach_id)
    second, _ = make_user("two@apex.fit", coach_id=coach_id)
    make_user("stranger@apex.fit", coach_id=other_coach_id)

    body = client.get("/coach/analytics", headers=headers(coach_token)).json()

    assert body["count"] == 2
    assert [row["client_id"] for row in body["clients"]] == [first, second]
    assert body["window"]["weight_change_window_days"] == 28


def test_the_numbers_come_from_the_clients_own_rows():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("client@apex.fit", coach_id=coach_id)
    today = clock.app_today()
    add_weigh_ins(client_id, [(today - timedelta(days=21), 82.0), (today, 79.5)])
    add_meals(client_id, [today, today - timedelta(days=1), today - timedelta(days=4)])
    add_workouts(client_id, [today, today - timedelta(days=2)])

    body = client.get(f"/coach/clients/{client_id}/analytics", headers=headers(coach_token)).json()

    assert body["weight"]["current_kg"] == 79.5
    assert body["weight"]["change_kg"] == pytest.approx(-2.5)
    assert body["weight"]["readings_in_window"] == 2
    assert body["workouts"]["days_trained"] == 2
    assert body["workouts"]["sets_logged"] == 2
    assert body["meals"]["days_logged"] == 3
    assert body["meals"]["days_in_window"] == 14
    assert body["meals"]["ratio"] == pytest.approx(round(3 / 14, 2))
    assert [point["weight_kg"] for point in body["weight_series"]] == [82.0, 79.5]


def test_a_client_with_no_history_gets_nulls_not_zeros():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("new@apex.fit", coach_id=coach_id)
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == client_id).update({"weight_kg": None})
    db.commit()
    db.close()

    body = client.get(f"/coach/clients/{client_id}/analytics", headers=headers(coach_token)).json()

    assert body["weight"]["current_kg"] is None
    assert body["weight"]["change_kg"] is None
    assert body["weight"]["source"] is None
    assert body["last_check_in"] is None
    assert body["weight_series"] == []
    assert body["workouts"]["days_trained"] == 0
    assert body["meals"]["ratio"] == 0.0


def test_one_weigh_in_is_not_a_trend():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("client@apex.fit", coach_id=coach_id)
    add_weigh_ins(client_id, [(clock.app_today(), 80.0)])

    body = client.get(f"/coach/clients/{client_id}/analytics", headers=headers(coach_token)).json()

    assert body["weight"]["current_kg"] == 80.0
    assert body["weight"]["change_kg"] is None, "one reading cannot show a change"


def test_a_stored_profile_weight_is_used_and_named_as_such():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("client@apex.fit", coach_id=coach_id)
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == client_id).update({"weight_kg": 77.5})
    db.commit()
    db.close()

    body = client.get(f"/coach/clients/{client_id}/analytics", headers=headers(coach_token)).json()

    assert body["weight"]["current_kg"] == 77.5
    assert body["weight"]["source"] == "profile"
    assert body["weight"]["change_kg"] is None


def test_the_last_check_in_is_reported_when_there_is_one():
    coach_id, coach_token = make_coach()
    client_id, _ = make_user("client@apex.fit", coach_id=coach_id)
    db = TestingSessionLocal()
    db.add(models.CheckIn(user_id=client_id, weight_kg=80.0, sleep_hours=7.0,
                          energy_rating=4, soreness_rating=2, client_notes="كويس"))
    db.commit()
    db.close()

    body = client.get(f"/coach/clients/{client_id}/analytics", headers=headers(coach_token)).json()

    assert body["last_check_in"]["weight_kg"] == 80.0
    assert body["last_check_in"]["sleep_hours"] == 7.0
    assert body["last_check_in"]["logged_at"]


def test_a_coach_cannot_read_another_coachs_client_analytics():
    _, first_coach = make_coach("coach1@apex.fit")
    second_coach_id, _ = make_coach("coach2@apex.fit")
    client_id, _ = make_user("client@apex.fit", coach_id=second_coach_id)

    assert client.get(f"/coach/clients/{client_id}/analytics", headers=headers(first_coach)).status_code == 404


def test_an_ordinary_user_cannot_read_the_coach_analytics():
    _client_id, client_token = make_user("client@apex.fit")

    assert client.get("/coach/analytics", headers=headers(client_token)).status_code == 403
    assert client.get("/coach/clients/1/analytics", headers=headers(client_token)).status_code == 403


def test_the_coach_analytics_needs_a_signed_in_user():
    assert client.get("/coach/analytics").status_code == 401


# --- what the app's own screens read ---------------------------------------

def test_the_notifications_feed_explains_itself():
    _user_id, token = make_user("client@apex.fit")

    body = client.get("/notifications/", headers=headers(token)).json()

    assert body["today"] == clock.app_today().isoformat()
    assert isinstance(body["quiet_now"], bool)
    assert body["next_allowed_at"]
    assert body["sent_today"] == 0
    assert body["max_per_day"] == notifications.NOTIFICATION_RULES["max_messages_per_day"]


def test_the_ramadan_payload_carries_the_next_window_and_the_advice():
    _user_id, token = make_user("fasting@apex.fit")
    client.put("/ramadan/", json={
        "enabled": True, "fasting": True, "suhoor_time": "03:30",
        "fajr_time": "04:00", "iftar_time": "18:00", "training_timing": "after_iftar",
    }, headers=headers(token))

    body = client.get("/ramadan/", headers=headers(token)).json()

    assert body["settings"]["enabled"] is True
    status = body["status"]
    assert status["now"]
    assert status["next_window"]["label"]
    assert status["next_window"]["at"] in {"03:30", "04:00", "18:00"}
    assert isinstance(status["next_window"]["minutes_until"], int)
    assert status["training_advice"]
    assert status["food_rule"]
    plan = body["plan"]
    for meal in ("iftar", "between", "suhoor"):
        for macro in ("kcal", "protein_g", "carbs_g", "fat_g", "share"):
            assert macro in plan[meal]


def _sent_message(db, user_id, body="رسالة", for_date=None):
    message = models.CoachMessage(
        user_id=user_id, kind="nudge", status=notifications.STATUS_SENT, body=body,
        reason="meal_not_logged", for_date=for_date or clock.app_today(),
        dedupe_key=f"test:{user_id}:{body}", scheduled_for=clock.app_now(), sent_at=clock.app_now(),
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message.id


def test_the_bell_counts_unread_not_sent():
    coach_id, _ = make_user("coach.bell@apex.fit", role="coach")
    client_id, token = make_user("client.bell@apex.fit", coach_id=coach_id)
    db = TestingSessionLocal()
    first = _sent_message(db, client_id, "الأولى")
    second = _sent_message(db, client_id, "التانية")
    db.close()

    feed = client.get("/notifications/", headers=headers(token)).json()
    assert feed["unread_count"] == 2
    assert feed["sent_today"] == 2
    assert all(message["read_at"] is None for message in feed["messages"])

    read = client.post("/notifications/read", json={"ids": [first]}, headers=headers(token)).json()
    assert read["unread_count"] == 1
    assert read["marked"] == 1

    feed = client.get("/notifications/", headers=headers(token)).json()
    by_id = {message["id"]: message for message in feed["messages"]}
    assert by_id[first]["read_at"] is not None
    assert by_id[second]["read_at"] is None

    everything = client.post("/notifications/read", json={"ids": None}, headers=headers(token)).json()
    assert everything["unread_count"] == 0
    assert client.get("/notifications/", headers=headers(token)).json()["unread_count"] == 0


def test_reading_an_empty_list_reads_nothing():
    _coach_id, token = make_user("client.empty@apex.fit")
    db = TestingSessionLocal()
    user_id = db.query(models.User).filter(models.User.email == "client.empty@apex.fit").first().id
    _sent_message(db, user_id, "لسه")
    db.close()

    response = client.post("/notifications/read", json={"ids": []}, headers=headers(token)).json()
    assert response["marked"] == 0
    assert response["unread_count"] == 1


def test_a_user_cannot_read_someone_elses_messages():
    _c, mine = make_user("client.mine@apex.fit")
    _c2, theirs = make_user("client.theirs@apex.fit")
    db = TestingSessionLocal()
    other_user_id = db.query(models.User).filter(models.User.email == "client.theirs@apex.fit").first().id
    other_message = _sent_message(db, other_user_id, "مش بتاعتي")
    db.close()

    response = client.post("/notifications/read", json={"ids": [other_message]}, headers=headers(mine)).json()
    assert response["marked"] == 0
    feed = client.get("/notifications/", headers=headers(mine)).json()
    assert feed["unread_count"] == 0


def test_a_coach_profile_does_not_invent_a_rating():
    """There is no rating system, so the API must not answer with a made-up score."""
    coach_id, token = make_user("coach.rating@apex.fit", role="coach")

    profile = client.get("/coach/me", headers=headers(token)).json()
    assert "coach_rating" not in profile
    assert "coach_rating_count" not in profile

    me = client.get("/users/me", headers=headers(token)).json()
    assert "coach_rating" not in me
    assert "coach_rating_count" not in me
