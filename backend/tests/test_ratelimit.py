import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth, ratelimit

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


def make_user(email="target@apex.fit", password="TargetPass123!"):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash(password),
        role="client",
        age=25, weight_kg=80.0, height_cm=180.0,
        gender="male", goal="maintain", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.close()


def attempt_login(email, password):
    return client.post("/login", data={"username": email, "password": password})


def test_login_attempts_are_capped_per_email_and_address():
    make_user()

    for _ in range(10):
        assert attempt_login("target@apex.fit", "wrong-password").status_code == 401

    blocked = attempt_login("target@apex.fit", "wrong-password")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    assert int(blocked.headers["Retry-After"]) > 0

    # Even the right password is refused while the window is full.
    assert attempt_login("target@apex.fit", "TargetPass123!").status_code == 429


def test_the_limit_is_per_email_not_global():
    make_user("first@apex.fit")
    make_user("second@apex.fit")

    for _ in range(10):
        attempt_login("first@apex.fit", "wrong-password")
    assert attempt_login("first@apex.fit", "wrong-password").status_code == 429

    # A different account from the same address is untouched.
    assert attempt_login("second@apex.fit", "wrong-password").status_code == 401


def test_signup_is_capped_per_address():
    payload = {
        "email": "spam1@apex.fit",
        "password": "SpamPass123!",
        "age": 25, "weight_kg": 80, "height_cm": 180,
        "gender": "male", "goal": "maintain", "activity_level": "moderate",
        "training_experience_months": 12, "days_per_week": 4,
    }

    for i in range(5):
        payload["email"] = f"spam{i}@apex.fit"
        assert client.post("/users/", json=payload).status_code == 200

    payload["email"] = "spam5@apex.fit"
    blocked = client.post("/users/", json=payload)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_a_correct_login_still_works_below_the_limit():
    make_user()
    assert attempt_login("target@apex.fit", "TargetPass123!").status_code == 200


def test_limiter_window_expires(monkeypatch):
    limiter = ratelimit.SlidingWindowLimiter(limit=2, window_seconds=60)
    assert limiter.allow("k") is True
    assert limiter.allow("k") is True
    assert limiter.allow("k") is False

    # Move the clock past the window: the key is free again.
    real_monotonic = ratelimit.time.monotonic
    monkeypatch.setattr(ratelimit.time, "monotonic", lambda: real_monotonic() + 61)
    assert limiter.allow("k") is True
