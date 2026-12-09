import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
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


def make_user(email="buyer@apex.fit", tier="free"):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("BuyerPass123!"),
        role="client",
        subscription_tier=tier,
        ai_messages_today=5,
        age=25, weight_kg=80.0, height_cm=180.0,
        gender="male", goal="gain_muscle", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
        full_name="Saif Saad", phone_number="01012345678",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_plans_are_listed_and_flagged_as_not_buyable():
    res = client.get("/payments/plans")
    assert res.status_code == 200
    body = res.json()
    assert {p["plan_id"] for p in body["plans"]} == {"pro", "vip_coach"}
    assert body["payments_enabled"] is False
    assert "مش متاح" in body["message"]


def test_checkout_is_unavailable_and_grants_nothing():
    user, token = make_user()

    res = client.post(
        "/payments/checkout",
        json={"plan_id": "pro"},
        headers=headers(token),
    )
    assert res.status_code == 503
    assert "مش متاح" in res.json()["detail"]

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    recorded = db.query(models.Transaction).count()
    db.close()
    assert refreshed.subscription_tier == "free"
    assert refreshed.ai_messages_today == 5
    assert recorded == 0


def test_checkout_never_grants_the_vip_plan_either():
    user, token = make_user("vip@apex.fit")

    res = client.post(
        "/payments/checkout",
        json={"plan_id": "vip_coach"},
        headers=headers(token),
    )
    assert res.status_code == 503

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    leaked = db.query(models.User).filter(models.User.email == "master_coach@apexfit.ai").first()
    db.close()
    assert refreshed.subscription_tier == "free"
    assert refreshed.coach_id is None
    assert leaked is None


def test_checkout_accepts_no_card_fields():
    user, token = make_user("card@apex.fit")

    # A client that tries to send card data gets the same "not available" answer;
    # the fields are not part of the request model and are never stored.
    res = client.post(
        "/payments/checkout",
        json={
            "plan_id": "pro",
            "card_number": "4242424242424242",
            "cvv": "123",
            "expiry": "12/30",
        },
        headers=headers(token),
    )
    assert res.status_code == 503
    assert "4242" not in res.text


def test_checkout_requires_authentication():
    res = client.post("/payments/checkout", json={"plan_id": "pro"})
    assert res.status_code in (401, 403)


def test_transactions_endpoint_is_empty_for_a_new_user():
    user, token = make_user("history@apex.fit")
    res = client.get("/payments/transactions", headers=headers(token))
    assert res.status_code == 200
    assert res.json() == []


def test_no_activation_endpoint_exists():
    user, token = make_user("approve@apex.fit")
    for path in (
        "/payments/requests",
        "/admin/payment-requests",
        "/payments/checkout/1/approve",
        "/payments/transactions/1/approve",
    ):
        res = client.post(path, json={}, headers=headers(token))
        assert res.status_code in (404, 405), path
