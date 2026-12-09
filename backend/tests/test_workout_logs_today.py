"""GET /workout-logs/today: one call for today's logged sets, in the app timezone."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth, clock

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


def local(day_offset, hour, minute):
    """A wall-clock time on the app's local day, stored as naive UTC."""
    zone = ZoneInfo(clock.APP_TIMEZONE)
    day = clock.app_today() + timedelta(days=day_offset)
    aware = datetime.combine(day, time(hour, minute), tzinfo=zone)
    return aware.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


def make_user(email):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client",
        subscription_tier="free",
        age=25, weight_kg=80.0, height_cm=180.0,
        gender="male", goal="gain_muscle", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    user_id = user.id
    db.close()
    return user_id, token


def add_log(user_id, exercise, logged_at, weight=50.0, reps=10):
    db = TestingSessionLocal()
    log = models.WorkoutLog(
        user_id=user_id,
        exercise_name=exercise,
        logged_at=logged_at,
        actual_weight_kg=weight,
        actual_reps=reps,
        set_number=1,
        difficulty_rating="moderate",
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    log_id = log.id
    db.close()
    return log_id


def get_today(token):
    return client.get("/workout-logs/today", headers={"Authorization": f"Bearer {token}"})


def test_returns_only_the_current_local_day():
    user_id, token = make_user("today@apex.fit")

    # 00:05 local today is still the previous UTC day, and 23:30 local today is
    # still today in Cairo. Both must be counted.
    early = add_log(user_id, "Squat", local(0, 0, 5), weight=60.0, reps=8)
    late = add_log(user_id, "Squat", local(0, 23, 30), weight=70.0, reps=6)
    noon = add_log(user_id, "Bench Press", local(0, 12, 0), weight=50.0, reps=10)

    # Yesterday 23:00 local and tomorrow 00:30 local are outside the day.
    yesterday = add_log(user_id, "Deadlift", local(-1, 23, 0))
    tomorrow = add_log(user_id, "Deadlift", local(1, 0, 30))

    res = get_today(token)
    assert res.status_code == 200
    body = res.json()

    assert body["date"] == str(clock.app_today())
    assert body["timezone"] == clock.APP_TIMEZONE
    assert body["set_count"] == 3
    assert body["exercise_count"] == 2

    returned = {log["id"] for log in body["logs"]}
    assert returned == {early, late, noon}
    assert yesterday not in returned
    assert tomorrow not in returned

    by_name = {item["exercise_name"]: item for item in body["exercises"]}
    assert set(by_name) == {"Squat", "Bench Press"}
    assert by_name["Squat"]["sets_logged"] == 2
    assert by_name["Squat"]["total_reps"] == 14
    assert by_name["Squat"]["top_weight_kg"] == 70.0
    assert by_name["Bench Press"]["sets_logged"] == 1


def test_local_times_are_rendered_by_the_server_in_the_app_timezone():
    user_id, token = make_user("local@apex.fit")

    # 00:05 local today. Its UTC stamp is the previous day, which is exactly the
    # case a device-side conversion gets wrong.
    add_log(user_id, "Squat", local(0, 0, 5), weight=60.0, reps=8)
    add_log(user_id, "Bench Press", local(0, 21, 30), weight=50.0, reps=10)

    body = get_today(token).json()
    zone = ZoneInfo(clock.APP_TIMEZONE)

    logs = {log["exercise_name"]: log for log in body["logs"]}
    for log in body["logs"]:
        raw = datetime.fromisoformat(log["logged_at"])
        assert raw.tzinfo is None  # the stored UTC value, untouched
        local_dt = datetime.fromisoformat(log["logged_at_local"])
        assert local_dt.tzinfo is not None
        assert local_dt.utcoffset() == datetime.now(zone).utcoffset()
        assert local_dt.astimezone(ZoneInfo("UTC")).replace(tzinfo=None) == raw

    squat_local = datetime.fromisoformat(logs["Squat"]["logged_at_local"])
    assert (squat_local.date(), squat_local.hour, squat_local.minute) == (clock.app_today(), 0, 5)

    bench_local = datetime.fromisoformat(logs["Bench Press"]["logged_at_local"])
    assert (bench_local.hour, bench_local.minute) == (21, 30)

    # The per-exercise summary carries the local rendering too.
    by_name = {item["exercise_name"]: item for item in body["exercises"]}
    squat_summary_local = datetime.fromisoformat(by_name["Squat"]["last_logged_at_local"])
    assert (squat_summary_local.hour, squat_summary_local.minute) == (0, 5)
    assert by_name["Squat"]["last_logged_at"] == logs["Squat"]["logged_at"]


def test_returns_only_the_requesting_users_logs():
    mine, my_token = make_user("mine@apex.fit")
    theirs, _ = make_user("theirs@apex.fit")

    my_log = add_log(mine, "Squat", local(0, 9, 0))
    their_log = add_log(theirs, "Squat", local(0, 9, 0))
    their_other_log = add_log(theirs, "Row", local(0, 10, 0))

    body = get_today(my_token).json()

    returned = {log["id"] for log in body["logs"]}
    assert returned == {my_log}
    assert their_log not in returned
    assert their_other_log not in returned
    assert body["set_count"] == 1
    assert body["exercise_count"] == 1


def test_an_empty_day_answers_zero_instead_of_404():
    user_id, token = make_user("empty@apex.fit")
    add_log(user_id, "Squat", local(-2, 12, 0))

    res = get_today(token)
    assert res.status_code == 200
    body = res.json()
    assert body["logs"] == []
    assert body["exercises"] == []
    assert body["set_count"] == 0
    assert body["exercise_count"] == 0


def test_requires_a_signed_in_user():
    assert client.get("/workout-logs/today").status_code == 401
