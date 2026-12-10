"""A locally issued token must still work when Supabase is configured.

The API tries Supabase first and falls back to its own JWT. A project publishes
EC signing keys, so decoding a locally issued HS256 token against them fails
inside the key constructor. That error used to escape the fallback and turn
every authenticated request into a 500.
"""
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from jose.exceptions import JOSEError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, models, supabase_auth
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


def published_signing_key():
    """The public half of an EC key, the way a Supabase project publishes one."""
    key = ec.generate_private_key(ec.SECP256R1())
    public = key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    from jose import jwk

    return jwk.construct(public, algorithm="ES256").to_dict()


@pytest.fixture
def supabase_configured(monkeypatch):
    monkeypatch.setattr(supabase_auth, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(supabase_auth, "SUPABASE_SECRET_KEY", "")
    monkeypatch.setattr(supabase_auth, "_fetch_jwks", lambda force=False: [published_signing_key()])
    monkeypatch.setattr(supabase_auth, "_jwks_cache", {"keys": None, "fetched_at": 0.0})


def make_user(email="fallback@apex.fit"):
    db = TestingSessionLocal()
    user = models.User(
        email=email, password_hash=auth.get_password_hash("Athlete123!"), role="user",
        age=24, weight_kg=78.0, height_cm=178.0, gender="male", goal="lose_fat",
        activity_level="moderate", training_experience_months=8, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return token


def test_a_local_token_is_reported_as_not_a_supabase_token(supabase_configured):
    token = make_user()
    with pytest.raises(supabase_auth.SupabaseAuthError):
        supabase_auth.verify_token(token)


def test_a_local_token_still_reaches_its_own_routes(supabase_configured):
    """The 500 that made every screen empty in a fresh clone."""
    token = make_user()
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    assert response.json()["email"] == "fallback@apex.fit"


def test_a_junk_token_is_still_a_401(supabase_configured):
    response = client.get("/users/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_verification_errors_are_supabase_auth_errors(supabase_configured):
    """Nothing from the token check should escape as an unhandled jose error."""
    try:
        supabase_auth.verify_token("header.payload.signature")
    except supabase_auth.SupabaseAuthError:
        pass
    except JOSEError as exc:  # pragma: no cover - the failure this test guards
        pytest.fail(f"jose error escaped: {exc}")


def test_a_user_without_a_profile_is_sent_to_onboarding(supabase_configured):
    """Signing up leaves a row with no profile; /users/me must say so, not 500."""
    db = TestingSessionLocal()
    user = models.User(email="newcomer@apex.fit", password_hash=auth.get_password_hash("Athlete123!"), role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()

    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "profile_required"
    assert detail["email"] == "newcomer@apex.fit"
    assert "age" in detail["missing"]
