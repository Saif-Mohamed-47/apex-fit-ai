"""The coach writing first: the rules, the limits, and the user's own switch."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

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

CAIRO = ZoneInfo("Africa/Cairo")
RULES = notifications.NOTIFICATION_RULES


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


def make_user(email="lifter@apex.fit", days_per_week=3):
    db = TestingSessionLocal()
    user = models.User(
        email=email, password_hash=auth.get_password_hash("Athlete123!"), role="user",
        age=24, weight_kg=78.0, height_cm=178.0, gender="male", goal="lose_fat",
        activity_level="moderate", training_experience_months=6, days_per_week=days_per_week,
        lifestyle_activity="mixed", session_minutes=60,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    user_id = user.id
    db.close()
    return user_id, token


def log_meal(user_id, on, kcal=600):
    db = TestingSessionLocal()
    db.add(models.Meal(user_id=user_id, name="وجبة", calories=kcal, protein_g=30.0,
                       carbs_g=60.0, fat_g=20.0, date=on))
    db.commit()
    db.close()


def log_workout(user_id, at_local):
    db = TestingSessionLocal()
    day_start, _ = clock.app_day_bounds_utc(at_local.date())
    db.add(models.WorkoutLog(
        user_id=user_id, exercise_name="Bench Press",
        logged_at=day_start + timedelta(hours=5),
        actual_weight_kg=80.0, actual_reps=8, set_number=1,
    ))
    db.commit()
    db.close()


def run_at(now):
    """Runs one scheduler tick and hands back plain dicts, so nothing is detached."""
    db = TestingSessionLocal()
    try:
        result = notifications.run(db, now=now)
        return {
            "created": [notifications.serialize(message) for message in result["created"]],
            "sent": [notifications.serialize(message) for message in result["sent"]],
            "cancelled": [notifications.serialize(message) for message in result["cancelled"]],
            "quiet_hours": result["quiet_hours"],
        }
    finally:
        db.close()


def moment(day, hour, minute=0):
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=CAIRO)


def a_training_day(start=date(2026, 12, 12)):
    """The first Saturday on or after `start`: a 3-day plan trains that day."""
    day = start
    while day.weekday() != notifications.SATURDAY:
        day += timedelta(days=1)
    return day


def a_rest_day(start=date(2026, 12, 12)):
    day = start
    while day.weekday() != notifications.FRIDAY:
        day += timedelta(days=1)
    return day


# --- the rules --------------------------------------------------------------

def test_no_food_logged_after_eight_pm_says_what_is_left():
    make_user()
    day = a_rest_day()

    result = run_at(moment(day, RULES["meal_check_after_hour"], 5))

    assert len(result["sent"]) == 1
    message = result["sent"][0]
    assert message["kind"] == notifications.KIND_MEAL
    payload = message["data"]
    assert payload["eaten_kcal"] == 0
    assert payload["remaining_kcal"] == payload["target_kcal"]
    assert str(int(payload["remaining_kcal"])) in message["body"]


def test_nothing_is_said_before_the_check_hour():
    make_user()
    day = a_rest_day()

    result = run_at(moment(day, RULES["meal_check_after_hour"] - 1, 30)
    )

    assert result["sent"] == []


def test_a_logged_meal_silences_the_food_nudge():
    user_id, _ = make_user()
    day = a_rest_day()
    log_meal(user_id, day)

    result = run_at(moment(day, 21))

    assert result["sent"] == []


def test_the_numbers_are_the_same_targets_the_dashboard_shows():
    _user_id, token = make_user()
    day = a_rest_day()

    result = run_at(moment(day, 21))
    payload = result["sent"][0]["data"]
    dashboard = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {token}"}).json()

    assert payload["target_kcal"] == pytest.approx(dashboard["target_calories"], abs=0.5)
    assert payload["eaten_kcal"] == 0
    assert payload["remaining_kcal"] == pytest.approx(payload["target_kcal"], abs=0.1)
    assert str(int(round(payload["remaining_kcal"]))) in result["sent"][0]["body"]


def test_a_training_day_without_a_set_asks_about_the_workout():
    make_user(days_per_week=3)
    day = a_training_day()

    result = run_at(moment(day, RULES["workout_check_after_hour"], 10)
    )

    assert len(result["sent"]) == 1
    message = result["sent"][0]
    assert message["kind"] == notifications.KIND_WORKOUT
    assert message["data"]["split"]


def test_a_rest_day_gets_no_workout_nudge():
    make_user(days_per_week=3)
    day = a_rest_day()

    result = run_at(moment(day, RULES["workout_check_after_hour"], 10)
    )

    assert result["sent"] == []


def test_a_logged_workout_silences_the_nudge():
    user_id, _ = make_user(days_per_week=3)
    day = a_training_day()
    log_workout(user_id, moment(day, 18))

    result = run_at(moment(day, 19, 30))

    assert result["sent"] == []


def test_a_plan_with_no_days_gets_no_workout_nudge():
    make_user(days_per_week=0)
    day = a_training_day()

    result = run_at(moment(day, RULES["workout_check_after_hour"], 10)
    )

    assert result["sent"] == []


def test_three_silent_days_get_one_comeback_and_not_a_chain():
    user_id, _ = make_user(days_per_week=0)
    today = date(2026, 12, 12)
    log_meal(user_id, today - timedelta(days=RULES["comeback_after_days"]))

    first = run_at(moment(today, 12))
    assert [message["kind"] for message in first["sent"]] == [notifications.KIND_COMEBACK]
    assert str(RULES["comeback_after_days"]) in first["sent"][0]["body"]

    for extra in range(1, 4):
        later = run_at(moment(today + timedelta(days=extra), 12))
        assert later["sent"] == [], "one message per silence, not one per day"


def test_coming_back_and_going_quiet_again_earns_a_new_message():
    user_id, _ = make_user(days_per_week=0)
    today = date(2026, 12, 12)
    log_meal(user_id, today - timedelta(days=3))
    run_at(moment(today, 12))

    log_meal(user_id, today)
    again = run_at(moment(today + timedelta(days=4), 12))

    assert [message["kind"] for message in again["sent"]] == [notifications.KIND_COMEBACK]


def test_a_user_who_never_logged_anything_is_not_told_they_went_quiet():
    make_user(days_per_week=0)

    result = run_at(moment(date(2026, 12, 12), 12))

    assert result["sent"] == []


# --- the limits -------------------------------------------------------------

def test_one_message_a_day_even_when_two_rules_fire():
    make_user(days_per_week=3)
    day = a_training_day()

    result = run_at(moment(day, 21))

    assert len(result["sent"]) == 1
    assert result["sent"][0]["kind"] == notifications.KIND_WORKOUT
    cancelled = [message for message in result["cancelled"]
                 if message["cancelled_reason"] == notifications.CANCEL_DAILY_LIMIT]
    assert [message["kind"] for message in cancelled] == [notifications.KIND_MEAL]


def test_nothing_is_sent_between_ten_pm_and_eight_am():
    make_user(days_per_week=3)
    day = a_training_day()

    quiet = run_at(moment(day, RULES["quiet_start_hour"], 30))
    assert quiet["quiet_hours"] is True
    assert quiet["sent"] == []

    early = run_at(moment(day + timedelta(days=1), RULES["quiet_end_hour"] - 1)
    )
    assert early["sent"] == []


def test_a_nudge_held_overnight_is_dropped_not_delivered_late():
    make_user(days_per_week=3)
    day = a_training_day()
    db = TestingSessionLocal()
    notifications.evaluate(db, now=moment(day, 21))
    db.close()

    next_morning = run_at(moment(day + timedelta(days=1), 9))

    assert next_morning["sent"] == []
    assert {message["cancelled_reason"] for message in next_morning["cancelled"]} == {
        notifications.CANCEL_EXPIRED
    }


def test_the_quiet_window_wraps_midnight():
    assert notifications.in_quiet_hours(moment(date(2026, 12, 12), 23)) is True
    assert notifications.in_quiet_hours(moment(date(2026, 12, 12), 2)) is True
    assert notifications.in_quiet_hours(moment(date(2026, 12, 12), 7, 59)) is True
    assert notifications.in_quiet_hours(moment(date(2026, 12, 12), 8)) is False
    assert notifications.in_quiet_hours(moment(date(2026, 12, 12), 21, 59)) is False


def test_the_first_allowed_moment_is_eight_am():
    held = notifications.next_allowed_time(moment(date(2026, 12, 12), 23))
    assert (held.date(), held.hour) == (date(2026, 12, 13), RULES["quiet_end_hour"])

    held_early = notifications.next_allowed_time(moment(date(2026, 12, 12), 3))
    assert (held_early.date(), held_early.hour) == (date(2026, 12, 12), RULES["quiet_end_hour"])


# --- the user's own switch --------------------------------------------------

def test_stop_phrase_stops_everything_and_cancels_what_was_queued():
    user_id, token = make_user(days_per_week=3)
    day = a_training_day()
    db = TestingSessionLocal()
    notifications.evaluate(db, now=moment(day, 21))
    db.close()

    reply = client.post("/chat/", json={"message": "بطّل تبعتلي رسايل", "history": []},
                        headers={"Authorization": f"Bearer {token}"})
    assert reply.status_code == 200
    assert "وقفت الرسايل" in reply.json()["reply"]

    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.id == user_id).first()
    assert user.coach_notifications_opted_out_at is not None
    queued = db.query(models.CoachMessage).filter(models.CoachMessage.user_id == user_id).all()
    db.close()
    assert queued
    assert all(message.status == notifications.STATUS_CANCELLED for message in queued)
    assert all(message.cancelled_reason == notifications.CANCEL_OPTED_OUT for message in queued)

    after = run_at(moment(day + timedelta(days=1), 21))
    assert after["created"] == [] and after["sent"] == []


def test_a_stopped_user_is_not_written_to_again_even_after_a_week():
    _user_id, token = make_user(days_per_week=3)
    client.post("/notifications/opt-out", headers={"Authorization": f"Bearer {token}"})

    for offset in range(10):
        result = run_at(moment(date(2026, 12, 12) + timedelta(days=offset), 21)
        )
        assert result["sent"] == []


def test_the_switch_can_be_turned_back_on_by_the_user():
    _user_id, token = make_user()
    headers = {"Authorization": f"Bearer {token}"}

    off = client.post("/notifications/opt-out", headers=headers).json()
    assert off["enabled"] is False
    assert client.get("/notifications/", headers=headers).json()["enabled"] is False

    on = client.post("/notifications/opt-in", headers=headers).json()
    assert on["enabled"] is True
    assert client.get("/notifications/", headers=headers).json()["enabled"] is True


def test_the_feed_shows_what_the_coach_said_and_why():
    make_user()
    day = a_rest_day()
    run_at(moment(day, 21))

    _user_id, token = make_user(email="second@apex.fit")
    run_at(moment(day, 21))

    feed = client.get("/notifications/", headers={"Authorization": f"Bearer {token}"}).json()

    assert feed["enabled"] is True
    assert feed["count"] == 1
    message = feed["messages"][0]
    assert message["kind"] == notifications.KIND_MEAL
    assert message["status"] == notifications.STATUS_SENT
    assert message["body"]
    assert message["data"]["remaining_kcal"] >= 0
    assert message["sent_at"] is not None


# --- the scheduler door -----------------------------------------------------

def test_the_runner_refuses_a_caller_without_the_token(monkeypatch):
    monkeypatch.setenv("NOTIFICATIONS_RUN_TOKEN", "runner-secret")
    make_user()

    assert client.post("/notifications/run").status_code == 403
    assert client.post("/notifications/run", headers={"X-Notifications-Token": "nope"}).status_code == 403


def test_the_runner_says_so_when_it_is_not_configured(monkeypatch):
    monkeypatch.delenv("NOTIFICATIONS_RUN_TOKEN", raising=False)

    response = client.post("/notifications/run")

    assert response.status_code == 503
    assert "NOTIFICATIONS_RUN_TOKEN" in response.json()["detail"]


def test_the_runner_answers_with_the_tokens_three_lists(monkeypatch):
    monkeypatch.setenv("NOTIFICATIONS_RUN_TOKEN", "runner-secret")
    make_user()

    response = client.post("/notifications/run", headers={"X-Notifications-Token": "runner-secret"})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"created", "sent", "cancelled", "quiet_hours"}


# --- the message the user reads --------------------------------------------

def test_the_message_is_egyptian_and_carries_no_emoji():
    for text in (
        notifications.meal_message(800, 2400),
        notifications.workout_message("Push/Pull/Legs (Intermediate)"),
        notifications.comeback_message(4),
    ):
        assert any("\u0600" <= char <= "\u06ff" for char in text), text
        assert not any(ord(char) > 0x2100 for char in text), text


def test_one_row_with_unreadable_data_does_not_take_the_feed_down(caplog):
    user_id, token = make_user()
    db = TestingSessionLocal()
    day = clock.app_now().date()
    db.add(
        models.CoachMessage(
            user_id=user_id, kind=notifications.KIND_MEAL, status=notifications.STATUS_SENT,
            body="لسه مسجلتش أكل النهاردة.", reason="meal_missing", data="not json at all",
            for_date=day, dedupe_key="broken-data-row", scheduled_for=clock.app_now(),
            sent_at=clock.app_now(),
        )
    )
    db.commit()
    db.close()

    with caplog.at_level("WARNING"):
        response = client.get("/notifications/", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["messages"][0]["data"] == {}
    assert any("not JSON" in record.message for record in caplog.records)


def test_a_database_from_before_read_at_gets_the_column(tmp_path, monkeypatch):
    """A clone that pulls this code onto an old database must not 500 on the feed."""
    from sqlalchemy import create_engine, text
    from app import database

    engine = create_engine(f"sqlite:///{tmp_path}/old.db")
    with engine.connect() as conn:
        conn.execute(text(
            "CREATE TABLE coach_messages (id INTEGER PRIMARY KEY, user_id INTEGER, kind VARCHAR)"
        ))
        conn.commit()

    monkeypatch.setattr(database, "engine", engine)
    database.init_db_migrations()
    database.init_db_migrations()  # a second start must be a no-op, not an error

    with engine.connect() as conn:
        columns = [row[1] for row in conn.execute(text("PRAGMA table_info(coach_messages)"))]
    assert "read_at" in columns
