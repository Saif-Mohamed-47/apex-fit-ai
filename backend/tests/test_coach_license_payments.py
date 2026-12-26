"""The coach license, bought through the same InstaPay queue as the trainee plans.

What these protect: only a coach can buy a license, only an admin can turn one
on, the price and the duration come from the server, the launch price is a
first-purchase price, and an approval lands on the license for the right number
of days.
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import clock, models, auth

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


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email="coach@apex.fit", role="coach", is_admin=False, **extra):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("CoachPass123!"),
        role=role,
        subscription_tier="free",
        is_admin=is_admin,
        age=30,
        weight_kg=80.0,
        height_cm=180.0,
        gender="male",
        goal="gain_muscle",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=4,
        full_name="Saif Coach",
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


def buy(token, plan_id="coach_monthly", data=PNG_BYTES, filename="proof.png", content_type="image/png"):
    return client.post(
        "/coach/license-requests",
        data={"plan_id": plan_id},
        files={"proof": (filename, data, content_type)},
        headers=headers(token),
    )


def approve(admin_token, request_id):
    return client.post(f"/admin/plan-payments/{request_id}/approve", headers=headers(admin_token))


def coach_row(user_id):
    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == user_id).first()
    db.close()
    return row


# --- what the coach sees ----------------------------------------------------


def test_the_license_page_carries_the_three_prices_and_the_instapay_number():
    _, token = make_user()
    res = client.get("/coach/license-offer", headers=headers(token))
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["instapay_number"] == "01211934365"
    assert body["available"] is True
    amounts = {plan["plan_id"]: plan["amount_egp"] for plan in body["plans"]}
    assert amounts == {"coach_launch": 399, "coach_monthly": 599, "coach_annual": 5999}
    assert body["launch_available"] is True
    assert body["current"]["active"] is False
    assert body["pending"] is None
    assert body["steps"]


def test_a_trainee_cannot_open_or_use_the_license_page():
    _, token = make_user(email="trainee@apex.fit", role="client")
    assert client.get("/coach/license-offer", headers=headers(token)).status_code == 403
    assert buy(token).status_code == 403


def test_an_admin_without_a_coach_account_cannot_buy_a_license():
    _, token = make_user(email="admin@apex.fit", role="client", is_admin=True)
    assert client.get("/coach/license-offer", headers=headers(token)).status_code == 403


# --- asking -----------------------------------------------------------------


def test_a_transfer_is_recorded_as_pending_at_the_server_price():
    coach, token = make_user()
    res = buy(token, plan_id="coach_annual")
    assert res.status_code == 200, res.text
    row = res.json()
    assert row["status"] == "pending"
    assert row["plan_id"] == "coach_annual"
    assert row["amount_egp"] == 5999
    assert row["months"] == 12
    assert row["has_proof"] is True

    offer = client.get("/coach/license-offer", headers=headers(token)).json()
    assert offer["pending"]["id"] == row["id"]
    assert offer["current"]["active"] is False


def test_the_client_cannot_send_its_own_price_or_duration():
    coach, token = make_user()
    res = client.post(
        "/coach/license-requests",
        data={"plan_id": "coach_monthly", "amount_egp": "1", "months": "12", "days": "3650"},
        files={"proof": ("proof.png", PNG_BYTES, "image/png")},
        headers=headers(token),
    )
    assert res.status_code == 200, res.text
    row = res.json()
    assert row["amount_egp"] == 599
    assert row["months"] == 1


def test_a_second_request_while_one_is_pending_is_refused():
    _, token = make_user()
    assert buy(token).status_code == 200
    second = buy(token, plan_id="coach_annual")
    assert second.status_code == 409


def test_a_file_that_is_not_an_image_is_refused():
    _, token = make_user()
    res = buy(token, data=b"not an image at all", filename="proof.png", content_type="image/png")
    assert res.status_code == 400


def test_a_trainee_plan_cannot_be_bought_through_the_license_door():
    _, token = make_user()
    res = buy(token, plan_id="vip_coach")
    assert res.status_code == 400


# --- the owner's queue ------------------------------------------------------


def test_the_payments_queue_marks_a_coach_row_as_a_license():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token).json()

    res = client.get("/admin/plan-payments?status=pending", headers=headers(admin_token))
    assert res.status_code == 200, res.text
    rows = res.json()
    mine = next(item for item in rows if item["id"] == row["id"])
    assert mine["kind"] == "coach_license"
    assert mine["user_email"] == coach.email
    assert mine["coach_license_active"] is False


def test_a_coach_cannot_approve_their_own_request():
    coach, token = make_user()
    row = buy(token).json()
    assert approve(token, row["id"]).status_code == 403
    assert coach_row(coach.id).is_coach_active is False
    offer = client.get("/coach/license-offer", headers=headers(token)).json()
    assert offer["pending"] is not None
    assert offer["current"]["active"] is False


# --- approval ---------------------------------------------------------------


def test_approving_the_monthly_license_turns_it_on_for_thirty_days():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token, plan_id="coach_monthly").json()

    res = approve(admin_token, row["id"])
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["is_coach_active"] is True

    expected = clock.app_today() + timedelta(days=30)
    fresh = coach_row(coach.id)
    assert fresh.is_coach_active is True
    assert fresh.subscription_expires_at == expected
    assert body["subscription_expires_at"] == str(expected)

    offer = client.get("/coach/license-offer", headers=headers(token)).json()
    assert offer["current"]["active"] is True
    assert offer["current"]["expires_at"] == str(expected)
    assert offer["pending"] is None


def test_approving_the_yearly_license_turns_it_on_for_a_year():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token, plan_id="coach_annual").json()

    assert approve(admin_token, row["id"]).status_code == 200
    fresh = coach_row(coach.id)
    assert fresh.subscription_expires_at == clock.app_today() + timedelta(days=365)


def test_the_launch_offer_is_three_months_and_disappears_after_the_first_purchase():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token, plan_id="coach_launch").json()
    assert row["amount_egp"] == 399
    assert row["months"] == 3

    assert approve(admin_token, row["id"]).status_code == 200
    fresh = coach_row(coach.id)
    assert fresh.subscription_expires_at == clock.app_today() + timedelta(days=90)

    offer = client.get("/coach/license-offer", headers=headers(token)).json()
    assert offer["launch_available"] is False
    assert [plan["plan_id"] for plan in offer["plans"]] == ["coach_monthly", "coach_annual"]
    assert offer["launch_note"] is None

    # And the row itself is refused, not just hidden.
    again = buy(token, plan_id="coach_launch")
    assert again.status_code == 400


def test_renewing_early_adds_the_days_to_the_end_instead_of_burning_them():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)

    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.id == coach.id).first()
    running_until = clock.app_today() + timedelta(days=10)
    user.is_coach_active = True
    user.subscription_expires_at = running_until
    db.commit()
    db.close()

    row = buy(token, plan_id="coach_monthly").json()
    assert approve(admin_token, row["id"]).status_code == 200
    fresh = coach_row(coach.id)
    assert fresh.subscription_expires_at == running_until + timedelta(days=30)


def test_approval_writes_the_license_history_and_tells_the_coach():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token, plan_id="coach_monthly").json()
    approve(admin_token, row["id"])

    db = TestingSessionLocal()
    log = (
        db.query(models.CoachLicenseLog)
        .filter(models.CoachLicenseLog.coach_id == coach.id)
        .all()
    )
    assert len(log) == 1
    assert log[0].action == "activate"
    assert log[0].months == 1
    assert f"#{row['id']}" in log[0].reason

    bell = (
        db.query(models.CoachMessage)
        .filter(
            models.CoachMessage.user_id == coach.id,
            models.CoachMessage.kind == "coach_license_approved",
        )
        .all()
    )
    assert len(bell) == 1
    db.close()


def test_a_reviewed_request_cannot_be_approved_twice():
    _, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token).json()
    assert approve(admin_token, row["id"]).status_code == 200
    assert approve(admin_token, row["id"]).status_code == 400


# --- rejection --------------------------------------------------------------


def test_a_rejection_keeps_the_license_off_and_shows_the_reason():
    coach, token = make_user()
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token).json()

    res = client.post(
        f"/admin/plan-payments/{row['id']}/reject",
        json={"reason": "المبلغ مش مطابق"},
        headers=headers(admin_token),
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "rejected"

    fresh = coach_row(coach.id)
    assert not fresh.is_coach_active
    assert fresh.subscription_expires_at is None

    offer = client.get("/coach/license-offer", headers=headers(token)).json()
    assert offer["pending"] is None
    rejected = [item for item in offer["requests"] if item["status"] == "rejected"]
    assert rejected and rejected[0]["rejection_reason"] == "المبلغ مش مطابق"

    db = TestingSessionLocal()
    bell = (
        db.query(models.CoachMessage)
        .filter(
            models.CoachMessage.user_id == coach.id,
            models.CoachMessage.kind == "coach_license_rejected",
        )
        .all()
    )
    assert len(bell) == 1
    db.close()


# --- the proof belongs to its owner ----------------------------------------


def test_the_proof_is_readable_by_its_owner_and_an_admin_only():
    _, token = make_user()
    _, other_token = make_user(email="other-coach@apex.fit")
    _, admin_token = make_user(email="owner@apex.fit", role="client", is_admin=True)
    row = buy(token).json()

    assert client.get(f"/payments/plan-requests/{row['id']}/proof", headers=headers(token)).status_code == 200
    assert client.get(f"/payments/plan-requests/{row['id']}/proof", headers=headers(admin_token)).status_code == 200
    assert client.get(f"/payments/plan-requests/{row['id']}/proof", headers=headers(other_token)).status_code == 404
