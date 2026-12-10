"""The coach license paid by hand: price, transfer, review queue."""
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


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email, role="coach", active=False, admin=False):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Pass123!"),
        role=role,
        is_coach_active=active,
        is_admin=admin,
        age=30, weight_kg=85.0, height_cm=180.0,
        gender="male", goal="maintain", activity_level="active",
        training_experience_months=48, days_per_week=5,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


@pytest.fixture
def numbers(monkeypatch):
    monkeypatch.setenv("INSTAPAY_NUMBER", "01011112222")
    monkeypatch.setenv("VODAFONE_CASH_NUMBER", "01099998888")
    return None


def test_the_launch_price_shows_until_the_slots_are_gone(monkeypatch):
    monkeypatch.delenv("INSTAPAY_NUMBER", raising=False)
    monkeypatch.delenv("VODAFONE_CASH_NUMBER", raising=False)
    coach, token = make_user("coach_launch@apex.fit")

    body = client.post("/coach/activate", headers={"Authorization": f"Bearer {token}"}).json()
    assert body["amount_egp"] == 249
    assert body["launch"] is True
    assert body["launch_note"] == "سعر الإطلاق — أول 10 مدربين، مثبت 12 شهر"
    assert body["launch_lock_months"] == 12
    assert body["regular_price_egp"] == 449

    # Ten coaches already paying means the launch window is closed.
    for i in range(10):
        make_user(f"coach_paid_{i}@apex.fit", active=True)

    body = client.post("/coach/activate", headers={"Authorization": f"Bearer {token}"}).json()
    assert body["amount_egp"] == 449
    assert body["launch"] is False
    assert body["launch_note"] is None
    assert body["launch_slots_left"] == 0


def test_the_transfer_details_come_from_the_published_numbers(numbers):
    coach, token = make_user("coach_numbers@apex.fit")

    body = client.post("/coach/activate", headers={"Authorization": f"Bearer {token}"}).json()

    assert body["available"] is True
    assert body["message"] is None
    numbers = {method["id"]: method["number"] for method in body["methods"]}
    assert numbers == {"instapay": "01011112222", "vodafone_cash": "01099998888"}
    assert len(body["steps"]) == 4


def test_a_submitted_transfer_waits_for_review_and_is_not_paid_twice(numbers):
    coach, token = make_user("coach_submit@apex.fit")
    headers = {"Authorization": f"Bearer {token}"}

    first = client.post(
        "/coach/payment-requests",
        json={"method": "instapay", "reference": "TRX-99881"},
        headers=headers,
    )
    assert first.status_code == 200
    body = first.json()
    assert body["status"] == "pending"
    # The amount is what the coach agreed to, kept on the row.
    assert body["amount_egp"] == 249
    assert body["plan_months"] == 1

    again = client.post(
        "/coach/payment-requests",
        json={"method": "instapay", "reference": "TRX-99882"},
        headers=headers,
    )
    assert again.status_code == 409

    # Submitting does not turn the license on by itself.
    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == coach.id).first()
    db.close()
    assert refreshed.is_coach_active is False

    listed = client.get("/coach/payment-requests", headers=headers).json()
    assert [row["reference"] for row in listed] == ["TRX-99881"]


def test_a_reference_that_is_too_short_is_refused(numbers):
    coach, token = make_user("coach_bad_ref@apex.fit")

    res = client.post(
        "/coach/payment-requests",
        json={"method": "instapay", "reference": "12"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 400
    assert "رقم العملية" in res.json()["detail"]


def test_submitting_before_a_number_is_published_is_refused(monkeypatch):
    monkeypatch.delenv("INSTAPAY_NUMBER", raising=False)
    monkeypatch.delenv("VODAFONE_CASH_NUMBER", raising=False)
    coach, token = make_user("coach_closed@apex.fit")

    res = client.post(
        "/coach/payment-requests",
        json={"method": "instapay", "reference": "TRX-11111"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 503
    assert res.json()["detail"] == "الدفع مش متاح دلوقتي."


def test_an_admin_approves_and_the_license_turns_on(numbers):
    coach, coach_token = make_user("coach_approved@apex.fit")
    admin, admin_token = make_user("admin@apex.fit", role="client", admin=True)
    coach_headers = {"Authorization": f"Bearer {coach_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    created = client.post(
        "/coach/payment-requests",
        json={"method": "vodafone_cash", "reference": "VF-777123"},
        headers=coach_headers,
    ).json()

    queue = client.get("/admin/activations", headers=admin_headers)
    assert queue.status_code == 200
    assert [row["id"] for row in queue.json()] == [created["id"]]
    assert queue.json()[0]["coach_email"] == "coach_approved@apex.fit"

    approved = client.post(f"/admin/activations/{created['id']}/approve", headers=admin_headers)
    assert approved.status_code == 200
    assert approved.json()["request"]["status"] == "approved"
    assert approved.json()["is_coach_active"] is True

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == coach.id).first()
    notice = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == coach.id, models.CoachMessage.kind == "coach_license_approved")
        .all()
    )
    db.close()
    assert refreshed.is_coach_active is True
    assert refreshed.subscription_expires_at is not None
    assert len(notice) == 1
    assert notice[0].read_at is None

    # The queue no longer holds it, and the coach sees an active license.
    assert client.get("/admin/activations", headers=admin_headers).json() == []
    screen = client.post("/coach/activate", headers=coach_headers).json()
    assert screen["is_active"] is True


def test_a_rejection_needs_a_reason_and_the_coach_reads_it(numbers):
    coach, coach_token = make_user("coach_rejected@apex.fit")
    admin, admin_token = make_user("admin2@apex.fit", role="client", admin=True)
    coach_headers = {"Authorization": f"Bearer {coach_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    created = client.post(
        "/coach/payment-requests",
        json={"method": "instapay", "reference": "TRX-20202"},
        headers=coach_headers,
    ).json()

    no_reason = client.post(
        f"/admin/activations/{created['id']}/reject",
        json={"reason": ""},
        headers=admin_headers,
    )
    assert no_reason.status_code == 400

    rejected = client.post(
        f"/admin/activations/{created['id']}/reject",
        json={"reason": "رقم العملية مش مطابق لأي تحويل"},
        headers=admin_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    screen = client.post("/coach/activate", headers=coach_headers).json()
    assert screen["requests"][0]["rejection_reason"] == "رقم العملية مش مطابق لأي تحويل"
    assert screen["is_active"] is False

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == coach.id).first()
    db.close()
    assert refreshed.is_coach_active is False


def test_a_coach_cannot_review_the_queue(numbers):
    coach, coach_token = make_user("coach_nosy@apex.fit")
    headers = {"Authorization": f"Bearer {coach_token}"}

    assert client.get("/admin/activations", headers=headers).status_code == 403
    assert client.post("/admin/activations/1/approve", headers=headers).status_code == 403
    assert client.post(
        "/admin/activations/1/reject", json={"reason": "لأ"}, headers=headers
    ).status_code == 403


def test_an_email_on_the_admin_list_becomes_an_admin_on_first_request(monkeypatch):
    """The owner names admins in the environment, not by hand in the database."""
    monkeypatch.setenv("ADMIN_EMAILS", " owner@apex.fit , second@apex.fit ")
    user, token = make_user("owner@apex.fit", role="client")
    assert user.is_admin is False

    res = client.get("/admin/activations", headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 200
    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    db.close()
    assert refreshed.is_admin is True


def test_an_email_off_the_list_stays_a_regular_user(monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "owner@apex.fit")
    user, token = make_user("someone@apex.fit", role="client")

    res = client.get("/admin/activations", headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 403
    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    db.close()
    assert refreshed.is_admin is False


def test_taking_an_email_off_the_list_does_not_demote(monkeypatch):
    user, token = make_user("owner@apex.fit", role="client")
    headers = {"Authorization": f"Bearer {token}"}
    monkeypatch.setenv("ADMIN_EMAILS", "owner@apex.fit")
    assert client.get("/admin/activations", headers=headers).status_code == 200

    # Removing the email stops new accounts being promoted; it does not demote.
    monkeypatch.setenv("ADMIN_EMAILS", "")
    assert client.get("/admin/activations", headers=headers).status_code == 200
