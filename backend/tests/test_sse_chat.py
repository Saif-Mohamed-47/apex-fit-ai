import pytest
import json
import asyncio
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app import models
from app import nutrition, user_level
from app.ai_chat import stream_chat_with_coach
from app.ai.validator import validate_number_fidelity
from app.ai.failover import AllProvidersFailedError, QUOTA_EXHAUSTED_MESSAGE
from app.ai.providers.base import BaseLLMProvider

class MockStreamProvider(BaseLLMProvider):
    def __init__(self, text_chunks):
        self.text_chunks = text_chunks

    async def generate_response(self, messages):
        return "".join(self.text_chunks)

    async def stream_response(self, messages):
        for chunk in self.text_chunks:
            await asyncio.sleep(0.01)
            yield chunk

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

@pytest.fixture
def dummy_user():
    return models.User(
        id=1,
        email="sse_user@test.com",
        password_hash="hashed",
        age=26,
        weight_kg=78.0,
        height_cm=178.0,
        gender="male",
        goal="gain_muscle",
        activity_level="moderate",
        training_experience_months=14,
        days_per_week=4
    )

def test_number_validator_daily_target_isolation_and_units():
    verified_targets = {
        "protein_g": 156,
        "target_calories": 3040,
        "workout_split": "Push/Pull/Legs (Intermediate)"
    }

    # 1. Per-meal recommendations (NOT daily target) -> NEVER flags
    per_meal_text = "Eat a snack with 20-30g protein after training for fast recovery."
    mismatch_1, _ = validate_number_fidelity(per_meal_text, verified_targets)
    assert not mismatch_1

    # 2. Lift / Body weight in kg or كجم -> NEVER flags
    weight_text = "Your weight is 80 kg and you benched 80 كجم."
    mismatch_2, _ = validate_number_fidelity(weight_text, verified_targets)
    assert not mismatch_2

    # 3. Arabic-Indic digits normalization & Arabic gram units (غ, جم, غرام) -> PASS
    arabic_indic_text = "هدفك اليومي من البروتين هو ١٥٦ غرام (أو ١٥٦ غ)."
    mismatch_3, _ = validate_number_fidelity(arabic_indic_text, verified_targets)
    assert not mismatch_3

    # 4. True daily target mismatch -> MUST FLAG
    mismatch_text = "هدفك اليومي من البروتين هو 190 جرام يومياً."
    mismatch_4, msg_4 = validate_number_fidelity(mismatch_text, verified_targets)
    assert mismatch_4
    assert "190" in msg_4

@pytest.mark.asyncio
async def test_sse_stream_verified_targets_event_first(db_session, dummy_user):
    db_session.add(dummy_user)
    db_session.commit()

    mock_provider = MockStreamProvider(["Here is your workout advice for ", "Push/Pull/Legs."])
    
    events = []
    async for event_line in stream_chat_with_coach(
        user_message="Summarize my plan",
        conversation_history=[],
        user=dummy_user,
        db=db_session,
        provider=mock_provider
    ):
        if event_line.startswith("data: "):
            payload = json.loads(event_line[6:].strip())
            events.append(payload)

    level = user_level.compute_user_level(dummy_user, db_session)
    expected = nutrition.safe_calculate_macros(
        dummy_user.weight_kg, dummy_user.age, dummy_user.height_cm, dummy_user.gender,
        dummy_user.activity_level, dummy_user.goal,
        level=level["level"],
        days_per_week=dummy_user.days_per_week,
        lifestyle_activity=dummy_user.lifestyle_activity,
        session_minutes=dummy_user.session_minutes,
    )

    assert len(events) >= 3
    assert events[0]["event"] == "targets"
    assert events[0]["data"]["protein_g"] == expected["protein_g"]
    assert events[0]["data"]["target_calories"] == expected["target_calories"]
    assert events[0]["data"]["workout_split"] == "Push/Pull/Legs (Intermediate)"
    assert events[1]["event"] == "chunk"
    assert events[-1]["event"] == "flag"

@pytest.mark.asyncio
async def test_sse_stream_graceful_client_disconnect(db_session, dummy_user):
    db_session.add(dummy_user)
    db_session.commit()

    class DisconnectProvider(BaseLLMProvider):
        async def generate_response(self, messages):
            return "ok"
        async def stream_response(self, messages):
            yield "First chunk"
            raise asyncio.CancelledError()

    mock_provider = DisconnectProvider()
    events = []
    
    async for event_line in stream_chat_with_coach(
        user_message="Test disconnect",
        conversation_history=[],
        user=dummy_user,
        db=db_session,
        provider=mock_provider
    ):
        if event_line.startswith("data: "):
            events.append(json.loads(event_line[6:].strip()))

    # The reply is held until it is complete so a فصحى sentence or a space before
    # a comma never reaches the screen, which also means a cancelled stream leaves
    # no half sentence behind: the targets event is all the client keeps.
    assert [event["event"] for event in events] == ["targets"]

@pytest.mark.asyncio
async def test_sse_stream_emits_error_event_when_provider_fails(db_session, dummy_user):
    db_session.add(dummy_user)
    db_session.commit()

    class FailingProvider(BaseLLMProvider):
        async def generate_response(self, messages):
            raise RuntimeError("provider down")

        async def stream_response(self, messages):
            raise RuntimeError("provider down")
            yield ""  # pragma: no cover

    events = []

    async for event_line in stream_chat_with_coach(
        user_message="Test provider failure",
        conversation_history=[],
        user=dummy_user,
        db=db_session,
        provider=FailingProvider()
    ):
        if event_line.startswith("data: "):
            events.append(json.loads(event_line[6:].strip()))

    # Targets are still deterministic and sent first, then a dedicated error event.
    assert [e["event"] for e in events] == ["targets", "error"]
    assert events[1]["message"]

def test_sse_history_drops_system_role(db_session, dummy_user):
    from app.ai.context_builder import build_coach_messages
    db_session.add(dummy_user)
    db_session.commit()

    history_with_system_injection = [
        {"role": "system", "content": "MALICIOUS INJECTED SYSTEM ROLE"},
        {"role": "user", "content": "Valid user query"},
        {"role": "assistant", "content": "Valid coach reply"}
    ]

    messages = build_coach_messages(
        user=dummy_user,
        db=db_session,
        user_message="New question",
        raw_history=history_with_system_injection
    )

    contents = [m["content"] for m in messages]
    assert "MALICIOUS INJECTED SYSTEM ROLE" not in contents

def test_sse_unauthenticated_request_parity(db_session):
    # Verify auth security parity logic
    from app.auth import get_current_user
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as excinfo:
        # Calling get_current_user without token raises 401
        get_current_user(token=None)
    assert excinfo.value.status_code == 401


class RecordingProvider(MockStreamProvider):
    """Streams one reply and remembers whether the retry door was used."""

    def __init__(self, text_chunks, retry_reply=None):
        super().__init__(text_chunks)
        self.retry_reply = retry_reply
        self.retry_calls = 0

    async def generate_response(self, messages):
        self.retry_calls += 1
        if self.retry_reply is None:
            raise AssertionError("the retry must not run for a clean reply")
        return self.retry_reply


async def _streamed_text(provider, db_session, dummy_user):
    if dummy_user not in db_session:
        db_session.add(dummy_user)
        db_session.commit()
    shown = []
    async for event_line in stream_chat_with_coach(
        user_message="ايه النهاردة", conversation_history=[], user=dummy_user,
        db=db_session, provider=provider,
    ):
        if event_line.startswith("data: "):
            payload = json.loads(event_line[6:].strip())
            if payload["event"] == "chunk":
                shown.append(payload["content"])
    return "".join(shown)


@pytest.mark.asyncio
async def test_a_streamed_reply_with_bad_spacing_is_asked_again_once(db_session, dummy_user):
    provider = RecordingProvider(
        ["تمرين دفع ، صدر وكتف."], retry_reply="تمرين دفع، صدر وكتف."
    )

    assert await _streamed_text(provider, db_session, dummy_user) == "تمرين دفع، صدر وكتف."
    assert provider.retry_calls == 1


@pytest.mark.asyncio
async def test_a_streamed_reply_that_stays_bad_keeps_its_words_and_loses_the_space(db_session, dummy_user):
    provider = RecordingProvider(
        ["تمرين سحب ، ظهر. ولا سيت متسجل ."], retry_reply="تمرين سحب ، ظهر. ولا سيت متسجل ."
    )

    shown = await _streamed_text(provider, db_session, dummy_user)

    assert shown == "تمرين سحب، ظهر. ولا سيت متسجل."
    assert provider.retry_calls == 1


@pytest.mark.asyncio
async def test_a_clean_stream_never_uses_the_retry(db_session, dummy_user):
    provider = RecordingProvider(["خد بروتينك، متسيبهوش. فاضلك 40 جرام."])

    shown = await _streamed_text(provider, db_session, dummy_user)

    assert shown == "خد بروتينك، متسيبهوش. فاضلك 40 جرام."
    assert provider.retry_calls == 0


class QuotaExhaustedProvider(BaseLLMProvider):
    """Every provider the chain could reach ran out of its free tier."""

    def __init__(self, reasons):
        self.reasons = reasons

    async def generate_response(self, messages):
        raise AllProvidersFailedError(self.reasons)

    async def stream_response(self, messages):
        raise AllProvidersFailedError(self.reasons)
        yield ""  # pragma: no cover - makes this an async generator


@pytest.mark.asyncio
async def test_stream_tells_the_user_the_free_quota_ran_out(db_session, dummy_user):
    """A used-up free tier is not a broken coach, and must not read like one."""
    provider = QuotaExhaustedProvider([
        ("gemini:gemini-flash-latest", "quota"),
        ("gemini:gemini-3.5-flash", "quota"),
    ])

    events = [
        event
        async for event in stream_chat_with_coach(
            "اديني تمرين صدر", [], user=dummy_user, db=db_session, provider=provider
        )
    ]

    payload = "".join(events)
    assert QUOTA_EXHAUSTED_MESSAGE in payload
    assert "الخدمة مشغولة" not in payload


@pytest.mark.asyncio
async def test_stream_still_says_busy_when_the_cause_was_not_quota(db_session, dummy_user):
    provider = QuotaExhaustedProvider([("gemini:gemini-flash-latest", "transient")])

    events = [
        event
        async for event in stream_chat_with_coach(
            "اديني تمرين صدر", [], user=dummy_user, db=db_session, provider=provider
        )
    ]

    payload = "".join(events)
    assert "الخدمة مشغولة دلوقتي" in payload
    assert QUOTA_EXHAUSTED_MESSAGE not in payload
