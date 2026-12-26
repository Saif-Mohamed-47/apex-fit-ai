"""Every way one level could reach another level's features, tried from the API.

The screens can hide a button; these tests are about the server, so they call
the endpoints directly with a token, and they also try the things a curious
client does: send a tier in the body, set a coach id, ask for someone else's
proof, approve their own payment.
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import clock, models, auth, ratelimit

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

PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c6300010000050001a5f645400000000049454e44ae426082"
)

SMART_ENDPOINTS = [
    ("POST", "/nutrition/parse", {"json": {"text": "فراخ ورز"}}),
    ("GET", "/workout-recommendation/adaptive/Squats", {}),
    ("GET", "/workout-logs/progress/Squats", {}),
]

PRO_ENDPOINTS = [
    ("POST", "/coach/join", {"json": {"code": "COACH-XXXX"}}),
    ("GET", "/coach/clients", {}),
    ("GET", "/coach/analytics", {}),
    ("GET", "/admin/plan-payments", {}),
]


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    ratelimit.signup_limiter.reset()
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email, tier="free", is_admin=False, role="client", **extra):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("TraineePass123!"),
        role=role,
        subscription_tier=tier,
        is_admin=is_admin,
        age=25,
        weight_kg=80.0,
        height_cm=180.0,
        gender="male",
        goal="gain_muscle",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=4,
        full_name="Saif Saad",
        phone_number="01012345678",
        **extra,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def smart_user(email="smart@apex.fit", **extra):
    return make_user(
        email,
        tier="pro",
        plan_expires_at=clock.app_today() + timedelta(days=20),
        **extra,
    )


def pro_user(email="pro@apex.fit", **extra):
    return make_user(
        email,
        tier="vip_coach",
        plan_expires_at=clock.app_today() + timedelta(days=20),
        **extra,
    )


def call(method, path, token, kwargs):
    return client.request(method, path, headers=headers(token), **kwargs)


# --- 1. free ---------------------------------------------------------------


def test_free_is_refused_on_every_smart_endpoint():
    _, token = make_user("free@apex.fit")
    for method, path, kwargs in SMART_ENDPOINTS:
        res = call(method, path, token, kwargs)
        assert res.status_code == 403, f"{path} answered {res.status_code}"
        detail = res.json()["detail"]
        assert detail["code"] == "subscription_required"
        assert detail["required_level"] == "smart"


def test_free_is_refused_on_every_pro_endpoint():
    _, token = make_user("free2@apex.fit")
    for method, path, kwargs in PRO_ENDPOINTS:
        res = call(method, path, token, kwargs)
        assert res.status_code == 403, f"{path} answered {res.status_code}"


def test_free_keeps_the_core_app():
    _, token = make_user("free3@apex.fit")
    # The plan, the log, the report: the free tier is not a locked app.
    assert client.get("/workout-recommendation/", headers=headers(token)).status_code == 200
    assert client.get("/workout-logs/today", headers=headers(token)).status_code in (200, 404)
    assert client.get("/users/me", headers=headers(token)).status_code == 200


# --- 2. smart --------------------------------------------------------------


def test_smart_opens_its_own_endpoints():
    _, token = smart_user()
    for method, path, kwargs in SMART_ENDPOINTS:
        res = call(method, path, token, kwargs)
        assert res.status_code != 403, f"{path} refused a smart account"


def test_smart_is_refused_on_every_pro_endpoint():
    _, token = smart_user("smart2@apex.fit")
    for method, path, kwargs in PRO_ENDPOINTS:
        res = call(method, path, token, kwargs)
        assert res.status_code == 403, f"{path} answered {res.status_code}"
    join = client.post("/coach/join", json={"code": "COACH-XXXX"}, headers=headers(token))
    assert join.json()["detail"]["required_level"] == "pro"


# --- 3. pro -----------------------------------------------------------------


def test_pro_can_link_to_a_coach_and_smart_cannot():
    coach, _ = make_user(
        "coach@apex.fit",
        role="coach",
        is_coach_active=True,
        subscription_expires_at=clock.app_today() + timedelta(days=100),
    )

    db = TestingSessionLocal()
    smart_invite = models.CoachInvite(coach_id=coach.id, code="COACH-SMART1", status="unused")
    pro_invite = models.CoachInvite(coach_id=coach.id, code="COACH-PRO001", status="unused")
    db.add_all([smart_invite, pro_invite])
    db.commit()
    db.close()

    _, smart_token = smart_user("smart3@apex.fit")
    refused = client.post("/coach/join", json={"code": "COACH-SMART1"}, headers=headers(smart_token))
    assert refused.status_code == 403

    _, pro_token = pro_user("pro1@apex.fit")
    joined = client.post("/coach/join", json={"code": "COACH-PRO001"}, headers=headers(pro_token))
    assert joined.status_code == 200, joined.text

    db = TestingSessionLocal()
    # The smart account's code was not spent by the refusal.
    assert db.query(models.CoachInvite).filter(models.CoachInvite.code == "COACH-SMART1").first().status == "unused"
    db.close()


def test_pro_opens_everything():
    _, token = pro_user("pro2@apex.fit")
    for method, path, kwargs in SMART_ENDPOINTS:
        assert call(method, path, token, kwargs).status_code != 403


# --- 4. tampering ----------------------------------------------------------


def signup_body(**overrides):
    body = {
        "email": "newbie@apex.fit",
        "password": "NewbiePass123!",
        "full_name": "New Person",
        "age": 24,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "gain_muscle",
        "activity_level": "moderate",
        "training_experience_months": 6,
        "days_per_week": 3,
    }
    body.update(overrides)
    return body


def test_a_tier_or_a_role_in_the_signup_body_is_ignored():
    body = signup_body(
        subscription_tier="vip_coach",
        plan_expires_at=str(clock.app_today() + timedelta(days=365)),
        subscription_expires_at=str(clock.app_today() + timedelta(days=365)),
        role="coach",
        is_admin=True,
        is_coach_active=True,
        coach_id=1,
    )
    res = client.post("/users/", json=body)
    assert res.status_code == 200, res.text

    db = TestingSessionLocal()
    created = db.query(models.User).filter(models.User.email == "newbie@apex.fit").first()
    db.close()

    assert created.role == "client"
    assert created.is_admin is False
    assert created.is_coach_active is False
    assert created.coach_id is None
    assert created.subscription_tier in (None, "free")
    assert created.plan_expires_at is None

    token = auth.create_access_token({"sub": created.email})
    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "free"


def test_a_coach_code_at_signup_does_not_buy_the_pro_feature():
    coach, _ = make_user(
        "coach2@apex.fit",
        role="coach",
        is_coach_active=True,
        subscription_expires_at=clock.app_today() + timedelta(days=100),
    )
    db = TestingSessionLocal()
    db.add(models.CoachInvite(coach_id=coach.id, code="COACH-SIGNUP", status="unused"))
    db.commit()
    db.close()

    res = client.post("/users/", json=signup_body(email="code@apex.fit", coach_invite_code="COACH-SIGNUP"))
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "subscription_required"

    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.email == "code@apex.fit").first() is None
    invite = db.query(models.CoachInvite).filter(models.CoachInvite.code == "COACH-SIGNUP").first()
    db.close()
    # The code is still good for after the plan is bought.
    assert invite.status == "unused"


def test_the_level_is_read_from_the_database_not_from_the_token():
    user, token = make_user("flip@apex.fit")
    assert client.get("/me/entitlements", headers=headers(token)).json()["subscription"]["level"] == "free"

    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == user.id).first()
    row.subscription_tier = "vip_coach"
    row.plan_expires_at = clock.app_today() + timedelta(days=30)
    db.commit()
    db.close()

    # Same token, no new login: the server asked the database again.
    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "pro"


def test_a_tier_sent_with_a_payment_request_is_ignored():
    _, token = make_user("pay@apex.fit")
    res = client.post(
        "/payments/plan-requests",
        data={"plan_id": "pro", "subscription_tier": "vip_coach", "amount_egp": "1"},
        files={"proof": ("p.png", PNG_BYTES, "image/png")},
        headers=headers(token),
    )
    assert res.status_code == 200, res.text
    row = res.json()
    # The amount and the plan come from the price list, not from the form.
    assert row["amount_egp"] == 299
    assert row["plan_id"] == "pro"
    assert row["status"] == "pending"

    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "free"


def test_a_trainee_cannot_approve_their_own_payment():
    _, token = make_user("self@apex.fit")
    request_id = client.post(
        "/payments/plan-requests",
        data={"plan_id": "vip_coach"},
        files={"proof": ("p.png", PNG_BYTES, "image/png")},
        headers=headers(token),
    ).json()["id"]

    res = client.post(f"/admin/plan-payments/{request_id}/approve", headers=headers(token))
    assert res.status_code == 403

    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "free"


def test_a_coach_dashboard_api_is_closed_to_a_paying_trainee():
    """Buying the top plan does not make someone a coach."""
    _, token = pro_user("pro3@apex.fit")
    for path in ("/coach/clients", "/coach/analytics", "/coach/invites"):
        assert client.get(path, headers=headers(token)).status_code == 403
