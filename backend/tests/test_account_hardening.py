import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth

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

def signup_payload(email="athlete@apex.fit", password="Athlete123!"):
    return {
        "email": email,
        "password": password,
        "age": 25,
        "weight_kg": 80.0,
        "height_cm": 180.0,
        "gender": "male",
        "goal": "gain_muscle",
        "activity_level": "moderate",
        "training_experience_months": 12,
        "days_per_week": 4,
    }

def login(email, password="Athlete123!"):
    return client.post(
        "/login",
        data={"username": email, "password": password},
    )

def create_coach(email="coach@apex.fit", invite_code="COACH-TEST-1234"):
    db = TestingSessionLocal()
    coach = models.User(
        email=email,
        password_hash=auth.get_password_hash("CoachPass123!"),
        role="coach",
        invite_code=invite_code,
        age=30, weight_kg=85.0, height_cm=180.0,
        gender="male", goal="maintain", activity_level="active",
        training_experience_months=48, days_per_week=5
    )
    db.add(coach)
    db.commit()
    db.refresh(coach)
    db.close()
    return coach


def test_signup_stores_email_in_canonical_lowercase():
    res = client.post("/users/", json=signup_payload("MixedCase@Apex.FIT"))
    assert res.status_code == 200
    assert res.json()["email"] == "mixedcase@apex.fit"


def test_login_is_case_insensitive():
    client.post("/users/", json=signup_payload("CaseTest@Apex.FIT"))

    res = login("  CASETEST@apex.fit  ")
    assert res.status_code == 200
    assert res.json()["access_token"]


def test_duplicate_signup_with_different_case_is_rejected():
    first = client.post("/users/", json=signup_payload("dup@apex.fit"))
    assert first.status_code == 200

    second = client.post("/users/", json=signup_payload("DUP@Apex.FIT"))
    assert second.status_code == 400
    assert "already registered" in second.json()["detail"].lower()


def test_signup_rejects_password_shorter_than_eight_characters():
    res = client.post("/users/", json=signup_payload("short@apex.fit", password="1234"))
    assert res.status_code == 422


def test_a_coach_cannot_add_a_client_by_email():
    """A coach must never pull someone else's data by knowing their email."""
    coach = create_coach()

    db = TestingSessionLocal()
    db.add(models.User(
        email="Legacy.Client@Apex.FIT",
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client",
        age=24, weight_kg=70.0, height_cm=175.0,
        gender="male", goal="maintain", activity_level="moderate",
        training_experience_months=6, days_per_week=3
    ))
    db.commit()
    db.close()

    token = auth.create_access_token({"sub": coach.email})
    res = client.post(
        "/coach/clients/add",
        json={"email": "legacy.client@apex.fit"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code in (404, 405)

    db = TestingSessionLocal()
    target = db.query(models.User).filter(func.lower(models.User.email) == "legacy.client@apex.fit").first()
    db.close()
    assert target.coach_id is None


def test_checkout_is_unavailable_for_every_plan():
    client.post("/users/", json=signup_payload("buyer@apex.fit"))
    token = login("buyer@apex.fit").json()["access_token"]

    for plan_id in ("pro", "vip_coach", "admin_unlimited"):
        res = client.post(
            "/payments/checkout",
            json={"plan_id": plan_id},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 503

    db = TestingSessionLocal()
    buyer = db.query(models.User).filter(models.User.email == "buyer@apex.fit").first()
    leaked = db.query(models.User).filter(models.User.email == "master_coach@apexfit.ai").first()
    db.close()
    assert buyer.subscription_tier == "free"
    assert buyer.coach_id is None
    assert leaked is None


def test_test_cleanup_endpoint_is_gone():
    client.post("/users/", json=signup_payload("cleanup@apex.fit"))
    token = login("cleanup@apex.fit").json()["access_token"]

    res = client.delete(
        "/workout-logs/test-cleanup/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code in (404, 405)


def test_signing_up_never_makes_a_coach():
    """The coach role carries an unlimited AI quota, so signup cannot grant it."""
    payload = signup_payload(email="sneaky-coach@apex.fit")
    payload["role"] = "coach"

    res = client.post("/users/", json=payload)

    assert res.status_code == 200
    assert res.json()["role"] == "client"


def test_impossible_body_numbers_are_refused():
    cases = (
        ("age", -5),
        ("age", 400),
        ("weight_kg", -80.0),
        ("height_cm", 12.0),
        ("days_per_week", 12),
        ("training_experience_months", -3),
    )
    for index, (field, value) in enumerate(cases):
        payload = signup_payload(email=f"bad-{index}@apex.fit")
        payload[field] = value
        res = client.post("/users/", json=payload)
        assert res.status_code == 422, f"{field}={value} was accepted"
