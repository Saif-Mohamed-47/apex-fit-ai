"""The coach path: a coach account, a license code, and what the coach reads.

Every test here answers one question a real coach would hit on the way in: can
I sign up as a coach, does the license code switch my account on and only once,
and does the trainee page actually carry the work I am supposed to follow.
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, clock, models
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
client = TestClient(app)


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


def make_user(email, role="client", active=False, admin=False, days_per_week=4):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role=role,
        is_coach_active=active,
        is_admin=admin,
        age=30,
        weight_kg=80.0,
        height_cm=178.0,
        gender="male",
        goal="maintain",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=days_per_week,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


def token_for(user):
    return {"Authorization": f"Bearer {auth.create_access_token({'sub': user.email})}"}


def mint_code(code="APEX-TEST-0001", months=1, status="unused"):
    db = TestingSessionLocal()
    row = models.CoachLicenseCode(code=code, status=status, plan_months=months)
    db.add(row)
    db.commit()
    db.refresh(row)
    db.close()
    return row


def signup(email="new-coach@apex.fit", role="coach", invite=None):
    app.dependency_overrides[auth.get_supabase_identity] = lambda: {
        "email": email,
        "sub": f"supabase-{email}",
    }
    try:
        return client.post(
            "/auth/profile",
            json={
                "full_name": "كابتن جديد",
                "phone_number": "01000000000",
                "age": 31,
                "weight_kg": 84.0,
                "height_cm": 181.0,
                "gender": "male",
                "goal": "maintain",
                "activity_level": "moderate",
                "training_experience_months": 36,
                "days_per_week": 4,
                "role": role,
                "coach_invite_code": invite,
            },
        )
    finally:
        app.dependency_overrides.pop(auth.get_supabase_identity, None)


def test_signing_up_as_a_coach_makes_a_coach_with_the_license_off():
    """The account type is chosen at signup, and the license is still a separate step."""
    response = signup()

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "coach"
    assert body["is_coach_active"] is False


def test_a_coach_signup_cannot_spend_a_trainee_invite_code():
    """An invite code belongs to a trainee joining a coach, not to a coach account."""
    coach = make_user("owner@apex.fit", role="coach", active=True)
    db = TestingSessionLocal()
    invite = models.CoachInvite(coach_id=coach.id, code="COACH-AAAA1111", status="unused")
    db.add(invite)
    db.commit()
    db.close()

    response = signup(email="coach-with-invite@apex.fit", role="coach", invite="COACH-AAAA1111")

    assert response.status_code == 400
    db = TestingSessionLocal()
    still_unused = db.query(models.CoachInvite).filter(models.CoachInvite.code == "COACH-AAAA1111").one()
    assert still_unused.status == "unused"
    db.close()


def test_a_license_code_switches_the_license_on_and_is_spent_once():
    coach = make_user("license-coach@apex.fit", role="coach")
    mint_code("APEX-ONE1-TWO2", months=1)

    first = client.post("/coach/license/redeem", json={"code": "apex-one1-two2"}, headers=token_for(coach))

Every test here answers one question a real coach would hit on the way in: can
I sign up as a coach, does the license code switch my account on and only once,
and does the trainee page actually carry the work I am supposed to follow.
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, clock, models
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
client = TestClient(app)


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


def make_user(email, role="client", active=False, admin=False, days_per_week=4):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role=role,
        is_coach_active=active,
        is_admin=admin,
        age=30,
        weight_kg=80.0,
        height_cm=178.0,
        gender="male",
        goal="maintain",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=days_per_week,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


def token_for(user):
    return {"Authorization": f"Bearer {auth.create_access_token({'sub': user.email})}"}


def mint_code(code="APEX-TEST-0001", months=1, status="unused"):
    db = TestingSessionLocal()
    row = models.CoachLicenseCode(code=code, status=status, plan_months=months)
    db.add(row)
    db.commit()
    db.refresh(row)
    db.close()
    return row


def signup(email="new-coach@apex.fit", role="coach", invite=None):
    app.dependency_overrides[auth.get_supabase_identity] = lambda: {
        "email": email,
        "sub": f"supabase-{email}",
    }
    try:
        return client.post(
            "/auth/profile",
            json={
                "full_name": "كابتن جديد",
                "phone_number": "01000000000",
                "age": 31,
                "weight_kg": 84.0,
                "height_cm": 181.0,
                "gender": "male",
                "goal": "maintain",
                "activity_level": "moderate",
                "training_experience_months": 36,
                "days_per_week": 4,
                "role": role,
                "coach_invite_code": invite,
            },
        )
    finally:
        app.dependency_overrides.pop(auth.get_supabase_identity, None)


def test_signing_up_as_a_coach_makes_a_coach_with_the_license_off():
    """The account type is chosen at signup, and the license is still a separate step."""
    response = signup()

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "coach"
    assert body["is_coach_active"] is False


def test_a_coach_signup_cannot_spend_a_trainee_invite_code():
    """An invite code belongs to a trainee joining a coach, not to a coach account."""
    coach = make_user("owner@apex.fit", role="coach", active=True)
    db = TestingSessionLocal()
    invite = models.CoachInvite(coach_id=coach.id, code="COACH-AAAA1111", status="unused")
    db.add(invite)
    db.commit()
    db.close()

    response = signup(email="coach-with-invite@apex.fit", role="coach", invite="COACH-AAAA1111")

    assert response.status_code == 400
    db = TestingSessionLocal()
    still_unused = db.query(models.CoachInvite).filter(models.CoachInvite.code == "COACH-AAAA1111").one()
    assert still_unused.status == "unused"
    db.close()


def test_a_license_code_switches_the_license_on_and_is_spent_once():
    coach = make_user("license-coach@apex.fit", role="coach")
    mint_code("APEX-ONE1-TWO2", months=1)

    first = client.post("/coach/license/redeem", json={"code": "apex-one1-two2"}, headers=token_for(coach))
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["activated"] is True
    assert body["plan_months"] == 1

    db = TestingSessionLocal()
    stored = db.query(models.User).filter(models.User.id == coach.id).one()
    assert stored.is_coach_active is True
    assert stored.subscription_expires_at == clock.add_months(clock.app_today(), 1)
    code_row = db.query(models.CoachLicenseCode).filter(models.CoachLicenseCode.code == "APEX-ONE1-TWO2").one()
    assert code_row.status == "used"
    assert code_row.used_by_coach_id == coach.id
    log = db.query(models.CoachLicenseLog).filter(models.CoachLicenseLog.coach_id == coach.id).all()
    assert [row.action for row in log] == ["activate"]
    db.close()

    other = make_user("second-coach@apex.fit", role="coach")
    second = client.post("/coach/license/redeem", json={"code": "APEX-ONE1-TWO2"}, headers=token_for(other))
    assert second.status_code == 400
    db = TestingSessionLocal()
    still_off = db.query(models.User).filter(models.User.id == other.id).one()
    assert still_off.is_coach_active is False
    db.close()


def test_an_unknown_code_activates_nothing():
    coach = make_user("unknown-code@apex.fit", role="coach")

    response = client.post("/coach/license/redeem", json={"code": "APEX-NOPE-NOPE"}, headers=token_for(coach))

    assert response.status_code == 400
    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.id == coach.id).one().is_coach_active is False
    db.close()


def test_a_trainee_cannot_redeem_a_license_code():
    trainee = make_user("trainee@apex.fit", role="client")
    mint_code("APEX-TR4I-NEE1")

    response = client.post("/coach/license/redeem", json={"code": "APEX-TR4I-NEE1"}, headers=token_for(trainee))

    assert response.status_code == 403
    db = TestingSessionLocal()
    assert db.query(models.CoachLicenseCode).filter(models.CoachLicenseCode.code == "APEX-TR4I-NEE1").one().status == "unused"
    db.close()


def test_an_activated_coach_can_mint_a_trainee_code():
    """The license is what unlocks the invite codes, so the two steps have to chain."""
    coach = make_user("chain-coach@apex.fit", role="coach")
    mint_code("APEX-CH41-N001")

    before = client.post("/coach/invites", headers=token_for(coach))
    assert before.status_code == 403

    assert client.post(
        "/coach/license/redeem", json={"code": "APEX-CH41-N001"}, headers=token_for(coach)
    ).status_code == 200

    after = client.post("/coach/invites", headers=token_for(coach))
    assert after.status_code == 200, after.text
    assert after.json()["code"].startswith("COACH-")


def link_client(coach, email="linked@apex.fit", days_per_week=4):
    trainee = make_user(email, role="client", days_per_week=days_per_week)
    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == trainee.id).one()
    row.coach_id = coach.id
    row.coach_joined_date = clock.app_today() - timedelta(days=20)
    db.commit()
    db.close()
    return trainee


def test_the_roster_carries_the_last_weight_and_the_last_activity():
    coach = make_user("roster-coach@apex.fit", role="coach", active=True)
    trainee = link_client(coach)

    db = TestingSessionLocal()
    db.add(models.WeightEntry(user_id=trainee.id, weight_kg=77.5, measured_on=clock.app_today() - timedelta(days=2)))
    db.add(
        models.Meal(
            user_id=trainee.id,
            name="فول وبيض",
            calories=500,
            protein_g=30,
            carbs_g=40,
            fat_g=18,
            date=clock.app_today() - timedelta(days=1),
        )
    )
    db.commit()
    db.close()

    roster = client.get("/coach/clients", headers=token_for(coach)).json()

    assert len(roster) == 1
    card = roster[0]
    assert card["last_weight_kg"] == 77.5
    assert card["last_weight_on"] == str(clock.app_today() - timedelta(days=2))
    assert card["last_activity_on"] == str(clock.app_today() - timedelta(days=1))
    assert card["joined_date"] == str(clock.app_today() - timedelta(days=20))


def test_the_client_page_shows_the_fortnight_of_work_and_food():
    coach = make_user("detail-coach@apex.fit", role="coach", active=True)
    trainee = link_client(coach, days_per_week=4)

    now = clock.app_now()
    db = TestingSessionLocal()
    for set_number in (1, 2, 3):
        db.add(
            models.WorkoutLog(
                user_id=trainee.id,
                exercise_name="Bench Press",
                logged_at=now - timedelta(days=1, minutes=set_number),
                actual_weight_kg=60.0 + set_number,
                actual_reps=10,
                set_number=set_number,
                difficulty_rating="moderate",
            )
        )
    db.add(
        models.Meal(
            user_id=trainee.id,
            name="فراخ ورز",
            calories=700,
            protein_g=55,
            carbs_g=70,
            fat_g=20,
            date=clock.app_today(),
        )
    )
    db.add(models.WeightEntry(user_id=trainee.id, weight_kg=78.0, measured_on=clock.app_today() - timedelta(days=7)))
    db.add(models.WeightEntry(user_id=trainee.id, weight_kg=77.0, measured_on=clock.app_today()))
    db.commit()
    db.close()

    body = client.get(f"/coach/clients/{trainee.id}", headers=token_for(coach)).json()

    assert body["adherence"]["window_days"] == 14
    assert body["adherence"]["trained_days"] == 1
    assert body["adherence"]["planned_sessions"] == 8
    assert body["adherence"]["ratio"] == 0.12

    # Three sets of one exercise are one line on the page, not three.
    assert len(body["workouts_14d"]) == 1
    session = body["workouts_14d"][0]
    assert session["exercise_name"] == "Bench Press"
    assert session["sets"] == 3
    assert session["best_weight_kg"] == 63.0

    assert body["meal_days"][0]["date"] == str(clock.app_today())
    assert body["meal_days"][0]["calories"] == 700
    assert body["meal_days"][0]["names"] == ["فراخ ورز"]

    assert [point["weight_kg"] for point in body["weight_series"]] == [78.0, 77.0]


def test_the_analytics_summary_counts_the_trainees_and_their_adherence():
    coach = make_user("summary-coach@apex.fit", role="coach", active=True)
    trained = link_client(coach, email="trained@apex.fit", days_per_week=4)
    idle = link_client(coach, email="idle@apex.fit", days_per_week=4)

    db = TestingSessionLocal()
    for set_number in (1, 2):
        db.add(
            models.WorkoutLog(
                user_id=trained.id,
                exercise_name="Squat",
                logged_at=clock.app_now() - timedelta(days=1, minutes=set_number),
                actual_weight_kg=80.0,
                actual_reps=8,
                set_number=set_number,
                difficulty_rating="moderate",
            )
        )
    db.commit()
    db.close()

    body = client.get("/coach/analytics", headers=token_for(coach)).json()

    assert body["summary"]["clients"] == 2
    assert body["summary"]["active_last_7_days"] == 1
    # One trainee trained 1 of 4 days; the idle one trained none. Average 0.125,
    # rounded the way Python rounds it.
    assert body["summary"]["average_adherence"] == 0.12
    assert len(body["clients"]) == 2


def test_only_an_admin_can_mint_license_codes():
    coach = make_user("mint-coach@apex.fit", role="coach", active=True)
    admin = make_user("owner-admin@apex.fit", role="client", admin=True)

    refused = client.post("/admin/license-codes", json={"count": 1}, headers=token_for(coach))
    assert refused.status_code == 403

    minted = client.post(
        "/admin/license-codes",
        json={"count": 2, "plan_months": 3, "note": "دفعة أولى"},
        headers=token_for(admin),
    )
    assert minted.status_code == 200, minted.text
    rows = minted.json()["minted"]
    assert len(rows) == 2
    assert all(row["status"] == "unused" and row["plan_months"] == 3 for row in rows)

    listed = client.get("/admin/license-codes", headers=token_for(admin)).json()
    assert len(listed) == 2

    # And the code the owner handed out really is worth three months.
    trainee_coach = make_user("three-month@apex.fit", role="coach")
    activated = client.post(
        "/coach/license/redeem", json={"code": rows[0]["code"]}, headers=token_for(trainee_coach)
    )
    assert activated.status_code == 200
    assert activated.json()["plan_months"] == 3


def test_a_coach_without_a_license_is_shut_out_of_the_roster_and_analytics():
    """The license gates the work, not the account: no license, no trainees."""
    coach = make_user("no-license@apex.fit", role="coach", active=False)

    for path in ("/coach/clients", "/coach/analytics", "/coach/invites"):
        refused = client.get(path, headers=token_for(coach))
        assert refused.status_code == 403, path
        assert refused.json()["detail"]["code"] == "license_required"

    # The license screen itself still answers, so the coach can pay or redeem.
    screen = client.post("/coach/activate", headers=token_for(coach))
    assert screen.status_code == 200
    assert screen.json()["is_active"] is False


def test_an_active_coach_still_gets_the_roster():
    coach = make_user("with-license@apex.fit", role="coach", active=True)

    response = client.get("/coach/clients", headers=token_for(coach))
    assert response.status_code == 200
    assert response.json() == []


def test_a_coach_who_meant_to_be_a_trainee_can_go_back():
    """The way out of a wrong signup, and everything coach-shaped goes with it."""
    coach = make_user("wrong-type@apex.fit", role="coach", active=False)
    db = TestingSessionLocal()
    coach_row = db.query(models.User).filter(models.User.id == coach.id).first()
    coach_row.invite_code = "COACH-OLDCODE"
    coach_row.coach_bio = "مدرب قديم"
    db.add(
        models.CoachInvite(coach_id=coach.id, code="COACH-UNUSED01", status="unused")
    )
    db.commit()
    db.close()

    response = client.post("/coach/step-down", json={}, headers=token_for(coach))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "client"
    assert body["is_coach_active"] is False
    assert body["revoked_invites"] == 1

    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == coach.id).first()
    assert row.role == "client"
    assert row.is_coach_active is False
    assert row.invite_code is None
    assert row.coach_bio is None
    assert row.subscription_expires_at is None
    invites = (
        db.query(models.CoachInvite).filter(models.CoachInvite.coach_id == coach.id).all()
    )
    assert [invite.status for invite in invites] == ["revoked"]
    db.close()

    # And the account really is a trainee account now: the coach door is shut.
    assert client.get("/coach/clients", headers=token_for(coach)).status_code == 403


def test_stepping_down_with_trainees_needs_a_second_yes():
    coach = make_user("has-roster@apex.fit", role="coach", active=True)
    trainee = make_user("roster-trainee@apex.fit", role="client")
    db = TestingSessionLocal()
    row = db.query(models.User).filter(models.User.id == trainee.id).first()
    row.coach_id = coach.id
    db.commit()
    db.close()

    refused = client.post("/coach/step-down", json={}, headers=token_for(coach))
    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "has_trainees"

    # Still a coach, and the trainee is still theirs.
    db = TestingSessionLocal()
    assert db.query(models.User).filter(models.User.id == coach.id).first().role == "coach"
    db.close()

    confirmed = client.post("/coach/step-down", json={"confirm": True}, headers=token_for(coach))
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["unlinked_trainees"] == 1

    db = TestingSessionLocal()
    trainee_row = db.query(models.User).filter(models.User.id == trainee.id).first()
    assert trainee_row.coach_id is None
    assert trainee_row.subscription_expires_at is None
    db.close()
