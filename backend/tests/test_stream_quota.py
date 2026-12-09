"""The AI quota is charged only for an answer the user actually received."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models, auth, clock, database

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
def setup_db(monkeypatch):
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    # The stream counts the message in its own session, so point that at the test DB.
    monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal)
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(messages_today=0):
    db = TestingSessionLocal()
    user = models.User(
        email="stream_quota@apex.fit",
        password_hash=auth.get_password_hash("StreamPass123!"),
        role="client",
        subscription_tier="free",
        ai_messages_today=messages_today,
        last_ai_message_date=clock.app_today(),
        age=25, weight_kg=80.0, height_cm=180.0,
        gender="male", goal="gain_muscle", activity_level="moderate",
        training_experience_months=12, days_per_week=4,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


def messages_today(user_id):
    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.id == user_id).first()
    value = user.ai_messages_today
    db.close()
    return value


def test_a_completed_stream_consumes_one_message(monkeypatch):
    import app.main as main_module

    async def healthy_stream(**kwargs):
        yield "data: hello\n\n"
        yield "data: done\n\n"

    monkeypatch.setattr(main_module.ai_chat, "stream_chat_with_coach", healthy_stream)
    user, token = make_user(messages_today=2)

    res = client.post(
        "/chat/stream",
        json={"message": "Coach?", "history": []},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert "hello" in res.text

    assert messages_today(user.id) == 3


def test_a_stream_that_breaks_midway_does_not_consume_the_quota(monkeypatch):
    import app.main as main_module

    async def broken_stream(**kwargs):
        yield "data: partial\n\n"
        raise RuntimeError("provider dropped the connection")

    monkeypatch.setattr(main_module.ai_chat, "stream_chat_with_coach", broken_stream)
    user, token = make_user(messages_today=2)

    with pytest.raises(RuntimeError):
        client.post(
            "/chat/stream",
            json={"message": "Coach?", "history": []},
            headers={"Authorization": f"Bearer {token}"},
        )

    # The user got half an answer, so they were not charged for it.
    assert messages_today(user.id) == 2


def test_the_stream_refuses_when_the_quota_is_gone(monkeypatch):
    import app.main as main_module

    async def healthy_stream(**kwargs):
        yield "data: hello\n\n"

    monkeypatch.setattr(main_module.ai_chat, "stream_chat_with_coach", healthy_stream)
    user, token = make_user(messages_today=5)

    res = client.post(
        "/chat/stream",
        json={"message": "Coach?", "history": []},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403
    assert messages_today(user.id) == 5
