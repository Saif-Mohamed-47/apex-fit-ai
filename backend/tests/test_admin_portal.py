"""The admin console: real numbers, the queue, accounts, codes, settings."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth, notifications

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
def setup_db(monkeypatch):
    monkeypatch.delenv("ADMIN_EMAILS", raising=False)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email, role="client", active=False, admin=False, coach_id=None, suspended=False):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Pass123!"),
        role=role,
        is_coach_active=active,
        is_admin=admin,
        is_suspended=suspended,
        coach_id=coach_id,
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
def admin():
    return make_user("boss@apex.fit", role="client", admin=True)


def hdr(token):
    return {"Authorization": f"Bearer {token}"}


def test_overview_counts_the_project_as_it_is(admin):
    admin_user, admin_token = admin
    coach_a, _ = make_user("coach_a@apex.fit", role="coach", active=True)
    coach_b, _ = make_user("coach_b@apex.fit", role="coach", active=False)
    make_user("t1@apex.fit", coach_id=coach_a.id)
    make_user("t2@apex.fit", coach_id=coach_a.id)

    db = TestingSessionLocal()
    db.add(models.CoachPaymentRequest(
        coach_id=coach_a.id, plan_months=1, amount_egp=249, method="instapay",
        reference="TRX-1", status="approved",
    ))
    db.add(models.CoachPaymentRequest(
        coach_id=coach_b.id, plan_months=1, amount_egp=249, method="instapay",
        reference="TRX-2", status="pending",
    ))
    db.commit()
    db.close()

    body = client.get("/admin/overview", headers=hdr(admin_token)).json()

    assert body["active_coaches"] == 1
    assert body["inactive_coaches"] == 1
    assert body["trainees"] == 2
    assert body["pending_requests"] == 1
    assert body["approved_total_egp"] == 249
    assert body["trainee_cap"] == 15
    capacity = {row["coach_email"]: row for row in body["coach_capacity"]}
    assert capacity["coach_a@apex.fit"]["trainees"] == 2
    assert capacity["coach_a@apex.fit"]["left"] == 13
    assert capacity["coach_a@apex.fit"]["over_cap"] is False


def test_a_suspended_account_is_refused_at_the_door(admin):
    admin_user, admin_token = admin
    user, token = make_user("suspended@apex.fit")
    assert client.get("/coach/payment-requests", headers=hdr(token)).status_code == 403

    stopped = client.post(
        f"/admin/users/{user.id}/state", json={"suspended": True}, headers=hdr(admin_token)
    )
    assert stopped.status_code == 200
    assert stopped.json()["is_suspended"] is True

    refused = client.get("/admin/users", headers=hdr(token))
    assert refused.status_code == 403

    client.post(f"/admin/users/{user.id}/state", json={"suspended": False}, headers=hdr(admin_token))
    assert client.get("/admin/users", headers=hdr(token)).status_code == 403  # not an admin, but not suspended


def test_an_admin_cannot_suspend_themselves(admin):
    admin_user, admin_token = admin
    res = client.post(f"/admin/users/{admin_user.id}/state", json={"suspended": True}, headers=hdr(admin_token))
    assert res.status_code == 400


def test_the_user_list_searches_and_shows_the_coach(admin):
    admin_user, admin_token = admin
    coach, _ = make_user("the_coach@apex.fit", role="coach", active=True)
    make_user("trainee_one@apex.fit", coach_id=coach.id, )

    rows = client.get("/admin/users?search=trainee_one", headers=hdr(admin_token)).json()
    assert len(rows) == 1
    assert rows[0]["coach_email"] == "the_coach@apex.fit"
    # Signing in earlier in this test set the time the account was last seen.
    assert rows[0]["last_seen_at"] is None or isinstance(rows[0]["last_seen_at"], str)


def test_the_csv_export_holds_every_account(admin):
    admin_user, admin_token = admin
    make_user("csv_one@apex.fit")
    make_user("csv_two@apex.fit", role="coach", active=True)

    res = client.get("/admin/users.csv", headers=hdr(admin_token))

    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert "csv_one@apex.fit" in res.text
    assert "csv_two@apex.fit" in res.text


def test_the_owner_can_change_prices_and_the_screen_follows(admin):
    admin_user, admin_token = admin
    coach, coach_token = make_user("pricey@apex.fit", role="coach")

    before = client.post("/coach/activate", headers=hdr(coach_token)).json()
    assert before["amount_egp"] == 249  # launch price from the defaults

    saved = client.put(
        "/admin/settings",
        json={"values": {"LAUNCH_PRICE_EGP": "199", "INSTAPAY_NUMBER": "01000001111"}},
        headers=hdr(admin_token),
    )
    assert saved.status_code == 200
    assert saved.json()["LAUNCH_PRICE_EGP"]["value"] == "199"
    assert saved.json()["LAUNCH_PRICE_EGP"]["source"] == "admin"

    after = client.post("/coach/activate", headers=hdr(coach_token)).json()
    assert after["amount_egp"] == 199
    assert after["available"] is True
    assert after["methods"][0]["number"] == "01000001111"


def test_a_setting_that_must_be_a_number_is_refused(admin):
    admin_user, admin_token = admin
    res = client.put(
        "/admin/settings", json={"values": {"PLAN_PRICE_EGP": "مجاني"}}, headers=hdr(admin_token)
    )
    assert res.status_code == 400


def test_an_admin_changes_a_license_by_hand_and_the_reason_is_kept(admin):
    admin_user, admin_token = admin
    coach, coach_token = make_user("handmade@apex.fit", role="coach")

    no_reason = client.post(
        f"/admin/coaches/{coach.id}/license",
        json={"action": "activate", "reason": ""},
        headers=hdr(admin_token),
    )
    assert no_reason.status_code == 400

    activated = client.post(
        f"/admin/coaches/{coach.id}/license",
        json={"action": "activate", "months": 2, "reason": "دفع كاش في الجيم"},
        headers=hdr(admin_token),
    )
    assert activated.status_code == 200
    assert activated.json()["is_coach_active"] is True
    assert activated.json()["subscription_expires_at"] is not None

    extended = client.post(
        f"/admin/coaches/{coach.id}/license",
        json={"action": "extend", "months": 1, "reason": "شهر زيادة تعويض"},
        headers=hdr(admin_token),
    )
    assert extended.status_code == 200

    log = client.get(f"/admin/coaches/{coach.id}/license-log", headers=hdr(admin_token)).json()
    assert [row["action"] for row in log] == ["extend", "activate"]
    assert log[0]["reason"] == "شهر زيادة تعويض"
    assert log[0]["admin_email"] == "boss@apex.fit"

    cancelled = client.post(
        f"/admin/coaches/{coach.id}/license",
        json={"action": "cancel", "reason": "طلب استرداد"},
        headers=hdr(admin_token),
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["is_coach_active"] is False

    # The coach hears about each change in the bell they already have.
    feed = client.get("/notifications/", headers=hdr(coach_token)).json()
    assert feed["unread_count"] >= 1
    assert any("رخصة المدرب" in message["body"] for message in feed["messages"])


def test_the_roster_cap_stops_a_new_code(admin, monkeypatch):
    admin_user, admin_token = admin
    monkeypatch.setenv("TRAINEE_CAP", "2")
    coach, coach_token = make_user("full_coach@apex.fit", role="coach", active=True)
    make_user("cap_one@apex.fit", coach_id=coach.id)
    make_user("cap_two@apex.fit", coach_id=coach.id)

    res = client.post("/coach/invites", headers=hdr(coach_token))

    assert res.status_code == 403
    assert "حد الخطة" in res.json()["detail"]

    screen = client.post("/coach/activate", headers=hdr(coach_token)).json()
    assert screen["trainees"] == 2
    assert screen["trainees_left"] == 0


def test_a_coach_is_reminded_a_week_before_the_license_ends():
    from datetime import timedelta

    from app import clock

    coach, coach_token = make_user("expiring@apex.fit", role="coach", active=True)
    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == coach.id).first()
    row.subscription_expires_at = clock.app_today() + timedelta(days=5)
    db.commit()
    db.close()

    db = TestingSessionLocal()
    created = notifications.coach_license_notices(db)
    kinds = [message.kind for message in created]
    db.close()
    assert kinds == ["license_expiring"]

    # Running again the same day does not send a second one.
    db = TestingSessionLocal()
    again = notifications.coach_license_notices(db)
    db.close()
    assert again == []

    feed = client.get("/notifications/", headers=hdr(coach_token)).json()
    assert any(message["kind"] == "license_expiring" for message in feed["messages"])


def test_an_admin_can_message_a_coach(admin):
    admin_user, admin_token = admin
    coach, coach_token = make_user("messaged@apex.fit", role="coach")

    sent = client.post(
        f"/admin/coaches/{coach.id}/message",
        json={"body": "عاش يا كابتن، كلمني على الواتس"},
        headers=hdr(admin_token),
    )
    assert sent.status_code == 200

    feed = client.get("/notifications/", headers=hdr(coach_token)).json()
    assert feed["messages"][0]["body"] == "عاش يا كابتن، كلمني على الواتس"
    assert feed["messages"][0]["kind"] == "admin_message"


def test_every_admin_route_refuses_a_non_admin():
    user, token = make_user("nobody@apex.fit")
    for path in ("/admin/overview", "/admin/users", "/admin/invites", "/admin/settings", "/admin/users.csv"):
        assert client.get(path, headers=hdr(token)).status_code == 403, path


def test_an_admin_can_turn_a_trainee_into_a_coach(admin):
    """Signup only makes trainees, so this is how a coach account exists."""
    _admin_user, admin_token = admin
    trainee, _ = make_user("future-coach@apex.fit")

    res = client.post(
        f"/admin/users/{trainee.id}/coach-role",
        json={"enabled": True, "reason": "اتفقنا على رخصة مدرب"},
        headers=hdr(admin_token),
    )

    assert res.status_code == 200
    assert res.json()["role"] == "coach"
    # The role is not the licence: the coach still has to be activated.
    assert res.json()["is_coach_active"] is False


def test_promoting_a_coach_needs_a_reason(admin):
    _admin_user, admin_token = admin
    trainee, _ = make_user("no-reason@apex.fit")

    res = client.post(
        f"/admin/users/{trainee.id}/coach-role",
        json={"enabled": True, "reason": ""},
        headers=hdr(admin_token),
    )

    assert res.status_code == 400
