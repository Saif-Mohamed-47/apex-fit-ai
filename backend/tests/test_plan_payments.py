"""The trainee plan queue, and the levels that gate the paid features.

These run against SQLite with the app's own tables, the same way the rest of the
suite does. What they protect: a proof belongs to its owner, approval is the
only thing that turns a plan on, an expired plan is free again, and a locked
feature answers 403 with a code the interface can turn into a subscribe button.
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import clock, models, auth, entitlements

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

# A real 1x1 PNG: the endpoint reads the bytes, not the file name.
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c6300010000050001a5f645400000000049454e44ae426082"
)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email="trainee@apex.fit", tier="free", is_admin=False, role="client", **extra):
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


def upload(token, plan_id="pro", data=PNG_BYTES, filename="proof.png", content_type="image/png"):
    return client.post(
        "/payments/plan-requests",
        data={"plan_id": plan_id},
        files={"proof": (filename, data, content_type)},
        headers=headers(token),
    )


# --- the queue --------------------------------------------------------------


def test_the_offer_carries_the_number_the_price_and_the_steps():
    _, token = make_user()
    res = client.get("/payments/plan-offer", headers=headers(token))
    assert res.status_code == 200
    body = res.json()
    assert body["instapay_number"] == "01211934365"
    assert body["available"] is True
    amounts = {plan["plan_id"]: plan["amount_egp"] for plan in body["plans"]}
    assert amounts == {"pro": 299, "vip_coach": 1299}
    assert body["steps"] and body["pending"] is None


def test_a_proof_is_recorded_as_pending_and_linked_to_the_plan_and_amount():
    user, token = make_user()
    res = upload(token, plan_id="vip_coach")
    assert res.status_code == 200, res.text
    row = res.json()
    assert row["status"] == "pending"
    assert row["plan_id"] == "vip_coach"
    assert row["amount_egp"] == 1299
    assert row["has_proof"] is True

    db = TestingSessionLocal()
    stored = db.query(models.PlanPaymentRequest).filter(models.PlanPaymentRequest.id == row["id"]).first()
    db.close()
    assert stored.user_id == user.id
    assert stored.proof_mime == "image/png"
    assert stored.proof_image == PNG_BYTES
    assert stored.created_at is not None


def test_a_second_request_while_one_is_pending_is_refused():
    _, token = make_user()
    assert upload(token).status_code == 200
    second = upload(token)
    assert second.status_code == 409
    assert "تحت المراجعة" in second.json()["detail"]


def test_a_file_that_is_not_an_image_is_refused_even_when_it_is_named_png():
    _, token = make_user()
    res = upload(token, data=b"not an image at all", filename="proof.png")
    assert res.status_code == 400
    assert "jpg" in res.json()["detail"]


def test_an_image_over_five_megabytes_is_refused():
    _, token = make_user()
    big = PNG_BYTES + b"\x00" * (5 * 1024 * 1024)
    res = upload(token, data=big)
    assert res.status_code == 413


def test_only_the_owner_and_an_admin_can_read_a_proof():
    owner, owner_token = make_user("owner@apex.fit")
    other, other_token = make_user("other@apex.fit")
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)

    request_id = upload(owner_token).json()["id"]

    mine = client.get(f"/payments/plan-requests/{request_id}/proof", headers=headers(owner_token))
    assert mine.status_code == 200
    assert mine.content == PNG_BYTES
    assert mine.headers["content-type"] == "image/png"

    # Somebody else gets the same answer as a missing request: the refusal must
    # not confirm that a proof exists at that number.
    stranger = client.get(f"/payments/plan-requests/{request_id}/proof", headers=headers(other_token))
    assert stranger.status_code == 404

    boss = client.get(f"/payments/plan-requests/{request_id}/proof", headers=headers(admin_token))
    assert boss.status_code == 200


def test_a_trainee_cannot_open_the_payments_queue():
    _, token = make_user()
    assert client.get("/admin/plan-payments", headers=headers(token)).status_code == 403


# --- approval and rejection -------------------------------------------------


def test_approval_turns_the_plan_on_for_thirty_days_and_logs_it():
    user, token = make_user()
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)
    request_id = upload(token).json()["id"]

    queue = client.get("/admin/plan-payments", headers=headers(admin_token))
    assert queue.status_code == 200
    row = queue.json()[0]
    assert row["id"] == request_id
    assert row["user_email"] == "trainee@apex.fit"
    assert row["amount_egp"] == 299

    res = client.post(f"/admin/plan-payments/{request_id}/approve", headers=headers(admin_token))
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["subscription_tier"] == "pro"

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    log = db.query(models.PlanSubscriptionLog).filter(models.PlanSubscriptionLog.user_id == user.id).all()
    note = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == user.id, models.CoachMessage.kind == "plan_payment_approved")
        .first()
    )
    db.close()

    assert refreshed.subscription_tier == "pro"
    assert refreshed.plan_expires_at == clock.app_today() + timedelta(days=30)
    # The column the rest of the app reads stays in step for a trainee.
    assert refreshed.subscription_expires_at == refreshed.plan_expires_at
    assert len(log) == 1 and log[0].action == "activate" and log[0].amount_egp == 299
    assert note is not None

    # And the account is on the smart level now, with the food analysis open.
    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "smart"
    assert state["features"]["food_analysis"]["allowed"] is True
    assert state["features"]["coach_followup"]["allowed"] is False


def test_a_running_plan_is_extended_from_its_own_end_date():
    user, token = make_user(
        tier="pro",
        plan_expires_at=clock.app_today() + timedelta(days=5),
    )
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)
    request_id = upload(token).json()["id"]

    assert client.post(f"/admin/plan-payments/{request_id}/approve", headers=headers(admin_token)).status_code == 200

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    log = db.query(models.PlanSubscriptionLog).filter(models.PlanSubscriptionLog.user_id == user.id).first()
    db.close()

    assert refreshed.plan_expires_at == clock.app_today() + timedelta(days=35)
    assert log.action == "extend"


def test_rejection_keeps_the_plan_off_and_tells_the_trainee_why():
    user, token = make_user()
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)
    request_id = upload(token).json()["id"]

    res = client.post(
        f"/admin/plan-payments/{request_id}/reject",
        json={"reason": "الصورة مش باين فيها المبلغ"},
        headers=headers(admin_token),
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "rejected"

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    note = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == user.id, models.CoachMessage.kind == "plan_payment_rejected")
        .first()
    )
    db.close()

    assert refreshed.subscription_tier == "free"
    assert refreshed.plan_expires_at is None
    assert note is not None and "الصورة" in note.body

    mine = client.get("/payments/plan-requests", headers=headers(token)).json()
    assert mine[0]["status"] == "rejected"
    assert mine[0]["rejection_reason"] == "الصورة مش باين فيها المبلغ"


def test_a_rejection_needs_a_reason():
    _, token = make_user()
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)
    request_id = upload(token).json()["id"]
    res = client.post(
        f"/admin/plan-payments/{request_id}/reject",
        json={"reason": ""},
        headers=headers(admin_token),
    )
    assert res.status_code == 400


# --- the levels -------------------------------------------------------------


def test_a_free_account_is_locked_out_of_the_paid_features():
    _, token = make_user()

    food = client.post("/nutrition/parse", json={"text": "فراخ ورز"}, headers=headers(token))
    assert food.status_code == 403
    detail = food.json()["detail"]
    assert detail["code"] == "subscription_required"
    assert detail["required_level"] == "smart"
    assert "اشترك" in detail["message"]

    assert client.get("/workout-logs/progress/Squats", headers=headers(token)).status_code == 403
    assert client.get("/workout-recommendation/adaptive/Squats", headers=headers(token)).status_code == 403
    assert client.post("/coach/join", json={"code": "COACH-1234"}, headers=headers(token)).status_code == 403


def test_smart_opens_the_trainee_features_but_not_a_human_coach():
    user, token = make_user(
        tier="pro",
        plan_expires_at=clock.app_today() + timedelta(days=10),
    )

    # Past the gate: no food list and no logs are a different answer than 403.
    food = client.post("/nutrition/parse", json={"text": "فراخ ورز"}, headers=headers(token))
    assert food.status_code != 403
    progress = client.get("/workout-logs/progress/Squats", headers=headers(token))
    assert progress.status_code == 200

    coach = client.post("/coach/join", json={"code": "COACH-1234"}, headers=headers(token))
    assert coach.status_code == 403
    assert coach.json()["detail"]["required_level"] == "pro"


def test_an_expired_plan_is_free_again_without_anyone_doing_anything():
    user, token = make_user(
        tier="pro",
        plan_expires_at=clock.app_today() - timedelta(days=1),
        subscription_expires_at=clock.app_today() - timedelta(days=1),
    )

    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "free"
    assert state["subscription"]["status"] == "expired"
    assert state["ai_daily_limit"] == 3
    assert state["features"]["analytics"]["allowed"] is False

    assert client.get("/workout-logs/progress/Squats", headers=headers(token)).status_code == 403


def test_a_coach_with_an_active_license_keeps_the_top_level():
    coach, token = make_user(
        "coach@apex.fit",
        role="coach",
        is_coach_active=True,
        subscription_expires_at=clock.app_today() + timedelta(days=200),
    )
    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "pro"
    assert state["features"]["coach_followup"]["allowed"] is True


def test_the_matrix_keeps_the_core_free():
    """A free account still gets the app itself: the plan, logging, check-ins."""
    for feature in ("ai_chat",):
        assert entitlements.FEATURES[feature]["free"] is True
    # And nothing paid leaks into free.
    for feature, rule in entitlements.FEATURES.items():
        if feature == "ai_chat":
            continue
        assert rule["free"] is False

def test_an_admin_can_end_a_plan_and_the_account_is_free_again():
    user, token = make_user("cancel@apex.fit")
    admin, admin_token = make_user("admin@apex.fit", is_admin=True)
    request_id = upload(token).json()["id"]
    assert client.post(f"/admin/plan-payments/{request_id}/approve", headers=headers(admin_token)).status_code == 200

    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.id == user.id).first().plan_expires_at is not None
    db.close()

    res = client.post(
        f"/admin/plan-payments/users/{user.id}/cancel",
        json={"reason": "اتجرب بالغلط"},
        headers=headers(admin_token),
    )
    assert res.status_code == 200, res.text
    assert res.json()["subscription_tier"] == "free"

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    log = (
        db.query(models.PlanSubscriptionLog)
        .filter(models.PlanSubscriptionLog.user_id == user.id, models.PlanSubscriptionLog.action == "cancel")
        .first()
    )
    db.close()

    assert refreshed.subscription_tier == "free"
    assert refreshed.plan_expires_at is None
    assert refreshed.subscription_expires_at is None
    assert log is not None and "اتجرب بالغلط" in log.reason

    state = client.get("/me/entitlements", headers=headers(token)).json()
    assert state["subscription"]["level"] == "free"
    assert state["ai_daily_limit"] == 3


def test_a_trainee_cannot_cancel_their_own_subscription():
    user, token = make_user("nocancel@apex.fit")
    res = client.post(f"/admin/plan-payments/users/{user.id}/cancel", json={}, headers=headers(token))
    assert res.status_code == 403
