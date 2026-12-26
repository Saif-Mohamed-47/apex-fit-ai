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

def create_test_coach(email="coach@apex.fit"):
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("CoachPass123!")
    coach = models.User(
        email=email,
        password_hash=hashed_pw,
        role="coach",
        invite_code="COACH-TEST-1234",
        age=30, weight_kg=85.0, height_cm=180.0,
        gender="male", goal="maintain", activity_level="active",
        training_experience_months=48, days_per_week=5
    )
    db.add(coach)
    db.commit()
    db.refresh(coach)
    token = auth.create_access_token({"sub": coach.email})
    db.close()
    return coach, token

def test_coach_generate_invite_code():
    coach, token = create_test_coach("coach1@apex.fit")
    response = client.post(
        "/coach/invite-code",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert "invite_code" in response.json()
    assert response.json()["invite_code"] == "COACH-TEST-1234"

def test_the_activation_screen_opens_without_granting_anything(monkeypatch):
    """The screen answers with the price and where to send it, and changes nothing."""
    monkeypatch.delenv("INSTAPAY_NUMBER", raising=False)
    monkeypatch.delenv("VODAFONE_CASH_NUMBER", raising=False)
    coach, token = create_test_coach("coach_license@apex.fit")

    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == coach.id).update({"is_coach_active": False, "invite_code": None})
    db.commit()
    db.close()

    response = client.post("/coach/activate", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    # No published number yet, so there is nothing to transfer to.
    assert body["available"] is False
    assert body["message"] == "الدفع مش متاح دلوقتي."
    assert body["methods"] == []
    assert body["amount_egp"] == 249
    assert body["launch"] is True
    assert body["is_active"] is False

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == coach.id).first()
    db.close()
    # Looking at the screen never turns the license on.
    assert refreshed.is_coach_active is False
    assert refreshed.invite_code is None


def test_client_signup_with_coach_invite_code():
    coach, coach_token = create_test_coach("coach2@apex.fit")
    make_invite(coach.id, code="COACH-TEST-1234")
    
    # Signup client with coach invite code
    client_payload = {
        "email": "trainee@apex.fit",
        "password": "TraineePass123!",
        "age": 25,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "lose_fat",
        "activity_level": "moderate",
        "training_experience_months": 12,
        "days_per_week": 4,
        "coach_invite_code": "COACH-TEST-1234"
    }

    signup_res = client.post("/users/", json=client_payload)
    assert signup_res.status_code == 200
    client_data = signup_res.json()
    assert client_data["coach_id"] == coach.id

    # Coach lists clients
    clients_res = client.get("/coach/clients", headers={"Authorization": f"Bearer {coach_token}"})
    assert clients_res.status_code == 200
    clients_list = clients_res.json()
    assert len(clients_list) == 1
    assert clients_list[0]["email"] == "trainee@apex.fit"

def test_coach_macro_override_flow():
    coach, coach_token = create_test_coach("coach3@apex.fit")
    
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("Pass123!")
    trainee = models.User(
        email="trainee2@apex.fit", password_hash=hashed_pw,
        coach_id=coach.id, role="client", age=22, weight_kg=70.0, height_cm=170.0,
        gender="female", goal="gain_muscle", activity_level="light",
        training_experience_months=6, days_per_week=3
    )
    db.add(trainee)
    db.commit()
    db.refresh(trainee)
    trainee_token = auth.create_access_token({"sub": trainee.email})
    db.close()

    # Client fetches default AI targets
    target_res1 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res1.status_code == 200
    assert target_res1.json()["is_custom_coach_override"] is False

    # Coach overrides macros
    override_payload = {
        "custom_calories": 2400,
        "custom_protein_g": 160.0,
        "custom_carbs_g": 280.0,
        "custom_fat_g": 65.0
    }
    override_res = client.post(
        f"/coach/clients/{trainee.id}/override-macros",
        json=override_payload,
        headers={"Authorization": f"Bearer {coach_token}"}
    )
    assert override_res.status_code == 200

    # Client fetches updated target
    target_res2 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res2.status_code == 200
    data2 = target_res2.json()
    assert data2["is_custom_coach_override"] is True
    assert data2["target_calories"] == 2400
    assert data2["protein_g"] == 160

    # Coach resets macros
    reset_res = client.delete(f"/coach/clients/{trainee.id}/override-macros", headers={"Authorization": f"Bearer {coach_token}"})
    assert reset_res.status_code == 200

    # Target returns to AI default
    target_res3 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res3.json()["is_custom_coach_override"] is False

def test_client_submit_checkin():
    coach, coach_token = create_test_coach("coach4@apex.fit")
    
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("Pass123!")
    trainee = models.User(
        email="trainee3@apex.fit", password_hash=hashed_pw,
        coach_id=coach.id, role="client", age=28, weight_kg=80.0, height_cm=178.0,
        gender="male", goal="lose_fat", activity_level="moderate",
        training_experience_months=18, days_per_week=4
    )
    db.add(trainee)
    db.commit()
    trainee_token = auth.create_access_token({"sub": trainee.email})
    db.close()

    checkin_payload = {
        "weight_kg": 79.2,
        "sleep_hours": 7.5,
        "energy_rating": 4,
        "soreness_rating": 2,
        "client_notes": "Feeling great this week!"
    }

    res = client.post("/check-ins/", json=checkin_payload, headers={"Authorization": f"Bearer {trainee_token}"})
    assert res.status_code == 201
    assert res.json()["weight_kg"] == 79.2


def create_test_client(email="joiner@apex.fit", coach_id=None):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("ClientPass123!"),
        role="client",
        coach_id=coach_id,
        age=25, weight_kg=75.0, height_cm=175.0,
        gender="male", goal="lose_fat", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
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

def create_test_coach(email="coach@apex.fit"):
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("CoachPass123!")
    coach = models.User(
        email=email,
        password_hash=hashed_pw,
        role="coach",
        # A working coach: these tests are about the coach features themselves,
        # and the license gate has its own tests.
        is_coach_active=True,
        invite_code="COACH-TEST-1234",
        age=30, weight_kg=85.0, height_cm=180.0,
        gender="male", goal="maintain", activity_level="active",
        training_experience_months=48, days_per_week=5
    )
    db.add(coach)
    db.commit()
    db.refresh(coach)
    token = auth.create_access_token({"sub": coach.email})
    db.close()
    return coach, token

def test_coach_generate_invite_code():
    coach, token = create_test_coach("coach1@apex.fit")
    response = client.post(
        "/coach/invite-code",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert "invite_code" in response.json()
    assert response.json()["invite_code"] == "COACH-TEST-1234"

def test_the_activation_screen_opens_without_granting_anything(monkeypatch):
    """The screen answers with the price and where to send it, and changes nothing."""
    monkeypatch.delenv("INSTAPAY_NUMBER", raising=False)
    monkeypatch.delenv("VODAFONE_CASH_NUMBER", raising=False)
    coach, token = create_test_coach("coach_license@apex.fit")

    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == coach.id).update({"is_coach_active": False, "invite_code": None})
    db.commit()
    db.close()

    response = client.post("/coach/activate", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    # No published number yet, so there is nothing to transfer to.
    assert body["available"] is False
    assert body["message"] == "الدفع مش متاح دلوقتي."
    assert body["methods"] == []
    assert body["amount_egp"] == 249
    assert body["launch"] is True
    assert body["is_active"] is False

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == coach.id).first()
    db.close()
    # Looking at the screen never turns the license on.
    assert refreshed.is_coach_active is False
    assert refreshed.invite_code is None


def test_client_signup_with_coach_invite_code():
    coach, coach_token = create_test_coach("coach2@apex.fit")
    make_invite(coach.id, code="COACH-TEST-1234")
    
    # Signup client with coach invite code
    client_payload = {
        "email": "trainee@apex.fit",
        "password": "TraineePass123!",
        "age": 25,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "lose_fat",
        "activity_level": "moderate",
        "training_experience_months": 12,
        "days_per_week": 4,
        "coach_invite_code": "COACH-TEST-1234"
    }

    signup_res = client.post("/users/", json=client_payload)
    assert signup_res.status_code == 200
    client_data = signup_res.json()
    assert client_data["coach_id"] == coach.id

    # Coach lists clients
    clients_res = client.get("/coach/clients", headers={"Authorization": f"Bearer {coach_token}"})
    assert clients_res.status_code == 200
    clients_list = clients_res.json()
    assert len(clients_list) == 1
    assert clients_list[0]["email"] == "trainee@apex.fit"

def test_coach_macro_override_flow():
    coach, coach_token = create_test_coach("coach3@apex.fit")
    
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("Pass123!")
    trainee = models.User(
        email="trainee2@apex.fit", password_hash=hashed_pw,
        coach_id=coach.id, role="client", age=22, weight_kg=70.0, height_cm=170.0,
        gender="female", goal="gain_muscle", activity_level="light",
        training_experience_months=6, days_per_week=3
    )
    db.add(trainee)
    db.commit()
    db.refresh(trainee)
    trainee_token = auth.create_access_token({"sub": trainee.email})
    db.close()

    # Client fetches default AI targets
    target_res1 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res1.status_code == 200
    assert target_res1.json()["is_custom_coach_override"] is False

    # Coach overrides macros
    override_payload = {
        "custom_calories": 2400,
        "custom_protein_g": 160.0,
        "custom_carbs_g": 280.0,
        "custom_fat_g": 65.0
    }
    override_res = client.post(
        f"/coach/clients/{trainee.id}/override-macros",
        json=override_payload,
        headers={"Authorization": f"Bearer {coach_token}"}
    )
    assert override_res.status_code == 200

    # Client fetches updated target
    target_res2 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res2.status_code == 200
    data2 = target_res2.json()
    assert data2["is_custom_coach_override"] is True
    assert data2["target_calories"] == 2400
    assert data2["protein_g"] == 160

    # Coach resets macros
    reset_res = client.delete(f"/coach/clients/{trainee.id}/override-macros", headers={"Authorization": f"Bearer {coach_token}"})
    assert reset_res.status_code == 200

    # Target returns to AI default
    target_res3 = client.get("/nutrition-target/", headers={"Authorization": f"Bearer {trainee_token}"})
    assert target_res3.json()["is_custom_coach_override"] is False

def test_client_submit_checkin():
    coach, coach_token = create_test_coach("coach4@apex.fit")
    
    db = TestingSessionLocal()
    hashed_pw = auth.get_password_hash("Pass123!")
    trainee = models.User(
        email="trainee3@apex.fit", password_hash=hashed_pw,
        coach_id=coach.id, role="client", age=28, weight_kg=80.0, height_cm=178.0,
        gender="male", goal="lose_fat", activity_level="moderate",
        training_experience_months=18, days_per_week=4
    )
    db.add(trainee)
    db.commit()
    trainee_token = auth.create_access_token({"sub": trainee.email})
    db.close()

    checkin_payload = {
        "weight_kg": 79.2,
        "sleep_hours": 7.5,
        "energy_rating": 4,
        "soreness_rating": 2,
        "client_notes": "Feeling great this week!"
    }

    res = client.post("/check-ins/", json=checkin_payload, headers={"Authorization": f"Bearer {trainee_token}"})
    assert res.status_code == 201
    assert res.json()["weight_kg"] == 79.2


def create_test_client(email="joiner@apex.fit", coach_id=None):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("ClientPass123!"),
        role="client",
        coach_id=coach_id,
        age=25, weight_kg=75.0, height_cm=175.0,
        gender="male", goal="lose_fat", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


def make_invite(coach_id, code="COACH-INVITE-0001", status="unused"):
    db = TestingSessionLocal()
    invite = models.CoachInvite(coach_id=coach_id, code=code, status=status, created_by=coach_id)
    db.add(invite)
    db.commit()
    db.refresh(invite)
    db.close()
    return invite


def test_an_existing_client_can_join_a_coach_with_the_code():
    """Onboarding was the only place a code fit, so a client who skipped it was stuck."""
    coach, _ = create_test_coach("coach_join@apex.fit")
    make_invite(coach.id)
    user, token = create_test_client("joiner1@apex.fit")

    res = client.post("/coach/join", json={"code": "coach-invite-0001"},
                      headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 200
    assert res.json()["coach_id"] == coach.id

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    invite_row = db.query(models.CoachInvite).filter(models.CoachInvite.code == "COACH-INVITE-0001").first()
    db.close()
    assert refreshed.coach_id == coach.id
    assert refreshed.coach_joined_date is not None
    assert refreshed.subscription_expires_at is not None
    # The code is spent on the person who used it, not left lying around.
    assert invite_row.status == "used"
    assert invite_row.used_by_user_id == user.id
    assert invite_row.used_at is not None


def test_a_used_code_cannot_join_a_second_trainee():
    coach, _ = create_test_coach("coach_single@apex.fit")
    make_invite(coach.id, code="COACH-ONCE-0001")
    first, first_token = create_test_client("once1@apex.fit")
    second, second_token = create_test_client("once2@apex.fit")

    ok = client.post("/coach/join", json={"code": "COACH-ONCE-0001"},
                     headers={"Authorization": f"Bearer {first_token}"})
    assert ok.status_code == 200

    again = client.post("/coach/join", json={"code": "COACH-ONCE-0001"},
                        headers={"Authorization": f"Bearer {second_token}"})
    assert again.status_code == 400
    assert "مستخدم قبل كده" in again.json()["detail"]

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == second.id).first()
    db.close()
    assert refreshed.coach_id is None


def test_a_coach_issues_lists_and_revokes_invites():
    coach, token = create_test_coach("coach_invites@apex.fit")
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == coach.id).update({"is_coach_active": True})
    db.commit()
    db.close()
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post("/coach/invites", headers=headers)
    assert created.status_code == 200
    code = created.json()["code"]
    assert code.startswith("COACH-")
    assert created.json()["status"] == "unused"

    listed = client.get("/coach/invites", headers=headers)
    assert listed.status_code == 200
    assert [i["code"] for i in listed.json()] == [code]

    revoked = client.post(f"/coach/invites/{created.json()['id']}/revoke", headers=headers)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"


def test_an_inactive_license_cannot_issue_invites():
    coach, token = create_test_coach("coach_inactive@apex.fit")
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == coach.id).update(
        {"is_coach_active": False, "invite_code": None}
    )
    db.commit()
    db.close()

    res = client.post("/coach/invites", headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 403
    assert "رخصة مدرب" in res.json()["detail"]


def test_joining_with_a_wrong_code_changes_nothing():
    user, token = create_test_client("joiner2@apex.fit")

    res = client.post("/coach/join", json={"code": "COACH-NOPE-0000"},
                      headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 400
    assert "كود المدرب غير صحيح" in res.json()["detail"]

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    db.close()
    assert refreshed.coach_id is None


def test_a_client_already_with_a_coach_is_not_switched_silently():
    first, _ = create_test_coach("coach_first@apex.fit")
    user, token = create_test_client("joiner3@apex.fit", coach_id=first.id)

    res = client.post("/coach/join", json={"code": "COACH-TEST-1234"},
                      headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 400
    assert "متسجل مع مدرب بالفعل" in res.json()["detail"]

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    db.close()
    assert refreshed.coach_id == first.id


def test_a_trainee_saves_the_training_facts_only_they_know():
    user, token = create_test_client("profile1@apex.fit")

    res = client.put(
        "/users/me/training-profile",
        json={
            "injuries": "ركبة يمين قديمة، مفيش قفز",
            "available_equipment": "دمبل بس",
            "preferred_days": "السبت والثلاثاء",
            "preferred_times": "بعد المغرب",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert res.status_code == 200
    body = res.json()
    assert body["injuries"] == "ركبة يمين قديمة، مفيش قفز"
    assert body["available_equipment"] == "دمبل بس"

    db = TestingSessionLocal()
    refreshed = db.query(models.User).filter(models.User.id == user.id).first()
    db.close()
    assert refreshed.preferred_days == "السبت والثلاثاء"


def test_the_coach_sees_the_training_facts_and_keeps_a_plan():
    coach, coach_token = create_test_coach("coach_note@apex.fit")
    user, user_token = create_test_client("profile2@apex.fit", coach_id=coach.id)

    client.put(
        "/users/me/training-profile",
        json={"injuries": "كتف حساس", "preferred_days": "الاثنين"},
        headers={"Authorization": f"Bearer {user_token}"},
    )

    saved = client.post(
        f"/coach/clients/{user.id}/note",
        json={"plan": "4 أيام دفع/سحب/رجل", "note": "يقلل ضغط الكتف"},
        headers={"Authorization": f"Bearer {coach_token}"},
    )
    assert saved.status_code == 200
    assert saved.json()["plan"] == "4 أيام دفع/سحب/رجل"

    detail = client.get(f"/coach/clients/{user.id}", headers={"Authorization": f"Bearer {coach_token}"})
    assert detail.status_code == 200
    body = detail.json()
    assert body["client"]["injuries"] == "كتف حساس"
    assert body["coach_note"]["note"] == "يقلل ضغط الكتف"


def test_a_coach_cannot_write_a_note_for_someone_elses_trainee():
    other_coach, other_token = create_test_coach("coach_other@apex.fit")
    # Each coach owns a different code; the helper's default is unique per table.
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == other_coach.id).update({"invite_code": "COACH-OTHER-9999"})
    db.commit()
    db.close()
    first_coach, _ = create_test_coach("coach_owner@apex.fit")
    user, _ = create_test_client("profile3@apex.fit", coach_id=first_coach.id)

    res = client.post(
        f"/coach/clients/{user.id}/note",
        json={"plan": "حاجة"},
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert res.status_code == 404


def test_joining_with_a_code_leaves_the_coach_one_unread_notice():
    """A coach should not have to refresh the roster to learn someone joined."""
    coach, coach_token = create_test_coach("coach_notice@apex.fit")
    make_invite(coach.id, code="COACH-NOTICE-01")
    user, token = create_test_client("noticed@apex.fit")

    res = client.post("/coach/join", json={"code": "COACH-NOTICE-01"},
                      headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200

    db = TestingSessionLocal()
    notices = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == coach.id)
        .all()
    )
    db.close()

    assert len(notices) == 1
    notice = notices[0]
    assert notice.kind == "trainee_joined"
    assert notice.status == "sent"
    # Unread is what the bell counts, so a sent-but-read notice would not show.
    assert notice.read_at is None
    assert "متدرب جديد انضم" in notice.body
    assert "noticed@apex.fit" in notice.body

    # And it is the coach's own feed that carries it.
    feed = client.get("/notifications/", headers={"Authorization": f"Bearer {coach_token}"})
    assert feed.status_code == 200
    assert feed.json()["unread_count"] == 1
    assert feed.json()["messages"][0]["body"] == notice.body


def test_a_join_that_fails_leaves_no_notice():
    coach, _ = create_test_coach("coach_no_notice@apex.fit")
    user, token = create_test_client("nono@apex.fit")

    res = client.post("/coach/join", json={"code": "COACH-NOPE-0001"},
                      headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 400

    db = TestingSessionLocal()
    count = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == coach.id)
        .count()
    )
    db.close()
    assert count == 0


def test_a_second_trainee_gets_their_own_notice():
    """Two joins, two notices: one per code, never collapsed into one."""
    coach, _ = create_test_coach("coach_two_notices@apex.fit")
    make_invite(coach.id, code="COACH-NOTICE-02")
    make_invite(coach.id, code="COACH-NOTICE-03")
    first, first_token = create_test_client("notice_a@apex.fit")
    second, second_token = create_test_client("notice_b@apex.fit")

    assert client.post("/coach/join", json={"code": "COACH-NOTICE-02"},
                       headers={"Authorization": f"Bearer {first_token}"}).status_code == 200
    assert client.post("/coach/join", json={"code": "COACH-NOTICE-03"},
                       headers={"Authorization": f"Bearer {second_token}"}).status_code == 200

    db = TestingSessionLocal()
    bodies = [
        row.body
        for row in db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == coach.id)
        .all()
    ]
    db.close()
    assert len(bodies) == 2
    assert any("notice_a@apex.fit" in body for body in bodies)
    assert any("notice_b@apex.fit" in body for body in bodies)


def test_signing_up_with_a_code_notifies_the_coach():
    coach, _ = create_test_coach("coach_signup_notice@apex.fit")
    make_invite(coach.id, code="COACH-SIGNUP-01")

    signup = client.post("/users/", json={
        "email": "signup_notice@apex.fit",
        "password": "TraineePass123!",
        "age": 25,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "lose_fat",
        "activity_level": "moderate",
        "training_experience_months": 12,
        "days_per_week": 4,
        "coach_invite_code": "COACH-SIGNUP-01",
    })
    assert signup.status_code == 200
    assert signup.json()["coach_id"] == coach.id

    db = TestingSessionLocal()
    notice = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == coach.id)
        .one()
    )
    db.close()
    assert notice.kind == "trainee_joined"
    assert "signup_notice@apex.fit" in notice.body
