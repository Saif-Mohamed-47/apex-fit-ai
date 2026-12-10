import json
import logging

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.ai.context_builder import build_coach_messages
from app.ai.failover import (
    AllProvidersFailedError,
    failures_are_all_quota,
    CircuitBreaker,
    ErrorKind,
    FallbackLLMProvider,
    STREAM_INTERRUPTED_MESSAGE,
    classify_exception,
    classify_status,
    estimate_cost,
)
from app.ai.factory import get_llm_provider, parse_provider_spec
from app.ai.providers.base import BaseLLMProvider, LLMProviderError
from app.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.database import Base


DAILY_QUOTA_BODY = json.dumps({
    "error": {
        "code": 429,
        "status": "RESOURCE_EXHAUSTED",
        "message": (
            "You exceeded your current quota. Quota exceeded for metric: "
            "generate_content_free_tier_requests, limit: 20, model: gemini-4-hydrogen, "
            "description: Generate content requests per day limit exceeded on Free Tier. "
            "Please retry in 6h14m51s."
        ),
        "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "22491s"}],
    }
})


def status_error(code, body="", headers=None):
    request = httpx.Request("POST", "https://provider.test/chat")
    response = httpx.Response(code, request=request, text=body, headers=headers or {})
    return httpx.HTTPStatusError(f"HTTP {code}", request=request, response=response)


class FakeProvider(BaseLLMProvider):
    """A provider whose answers, failures and delays are scripted by the test."""

    def __init__(self, label, outcomes):
        self.name = f"fake_{label}"
        self.model = f"model_{label}"
        self._outcomes = list(outcomes)
        self.calls = []
        self.last_usage = None

    def _next(self):
        outcome = self._outcomes.pop(0) if len(self._outcomes) > 1 else self._outcomes[0]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    async def generate_response(self, messages):
        self.calls.append(list(messages))
        return self._next()

    async def stream_response(self, messages):
        self.calls.append(list(messages))
        outcome = self._next()
        for chunk in outcome:
            yield chunk


@pytest.fixture
def slept():
    waits = []

    async def fake_sleep(seconds):
        waits.append(seconds)

    return waits, fake_sleep


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture
def dummy_user():
    return models.User(
        id=1, email="athlete@test.com", password_hash="hashed", age=25,
        weight_kg=75.0, height_cm=175.0, gender="male", goal="gain_muscle",
        activity_level="moderate", training_experience_months=12, days_per_week=4,
    )


# --- classification ---------------------------------------------------------

def test_daily_quota_429_is_a_quota_failure():
    classification = classify_status(429, {}, DAILY_QUOTA_BODY)

    assert classification.kind is ErrorKind.QUOTA
    assert classification.retry_after == pytest.approx(22491.0)


def test_short_retry_after_429_is_a_rate_limit():
    classification = classify_status(429, {"retry-after": "2"}, "slow down")

    assert classification.kind is ErrorKind.RATE_LIMIT
    assert classification.retry_after == pytest.approx(2.0)


def test_429_without_a_hint_defaults_to_rate_limit():
    assert classify_status(429, {}, "too many requests").kind is ErrorKind.RATE_LIMIT


def test_402_is_a_quota_failure():
    assert classify_status(402, {}, "insufficient credit").kind is ErrorKind.QUOTA


def test_5xx_and_timeouts_are_transient():
    assert classify_status(500, {}, "").kind is ErrorKind.TRANSIENT
    assert classify_status(503, {}, "").kind is ErrorKind.TRANSIENT
    assert classify_exception(httpx.ReadTimeout("slow")).kind is ErrorKind.TRANSIENT
    assert classify_exception(httpx.ConnectError("down")).kind is ErrorKind.TRANSIENT


def test_other_4xx_is_a_request_bug():
    assert classify_status(400, {}, "bad body").kind is ErrorKind.REQUEST
    assert classify_status(422, {}, "bad body").kind is ErrorKind.REQUEST


def test_classification_looks_through_a_wrapping_provider_error():
    """Ollama wraps every failure, so the status code hides one level down."""
    inner = status_error(429, DAILY_QUOTA_BODY)
    wrapped = LLMProviderError("Ollama request failed")
    wrapped.__cause__ = inner

    assert classify_exception(wrapped).kind is ErrorKind.QUOTA


# --- failover behaviour -----------------------------------------------------

@pytest.mark.asyncio
async def test_daily_quota_moves_to_the_next_provider_at_once(slept):
    waits, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, DAILY_QUOTA_BODY)])
    backup = FakeProvider("backup", ["أهلاً يا بطل"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    reply = await chain.generate_response([{"role": "user", "content": "hi"}])

    assert reply == "أهلاً يا بطل"
    assert len(primary.calls) == 1 and len(backup.calls) == 1
    assert waits == []


@pytest.mark.asyncio
async def test_request_error_does_not_switch_providers(slept):
    _, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(400, "bad request body")])
    backup = FakeProvider("backup", ["never used"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    with pytest.raises(httpx.HTTPStatusError):
        await chain.generate_response([{"role": "user", "content": "hi"}])

    assert backup.calls == []


@pytest.mark.asyncio
async def test_short_rate_limit_waits_and_retries_the_same_provider(slept):
    waits, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, "", {"retry-after": "2"}), "تم"])
    backup = FakeProvider("backup", ["never used"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    reply = await chain.generate_response([{"role": "user", "content": "hi"}])

    assert reply == "تم"
    assert waits == [pytest.approx(2.0)]
    assert backup.calls == []


@pytest.mark.asyncio
async def test_long_rate_limit_switches_instead_of_waiting(slept):
    waits, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, "", {"retry-after": "60"})])
    backup = FakeProvider("backup", ["من المزوّد التاني"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    assert await chain.generate_response([{"role": "user", "content": "hi"}]) == "من المزوّد التاني"
    assert waits == []


@pytest.mark.asyncio
async def test_transient_failure_gets_one_retry_then_switches(slept):
    waits, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(500), status_error(500)])
    backup = FakeProvider("backup", ["من المزوّد التاني"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    assert await chain.generate_response([{"role": "user", "content": "hi"}]) == "من المزوّد التاني"
    assert len(primary.calls) == 2
    assert waits == [pytest.approx(0.5)]


@pytest.mark.asyncio
async def test_three_failures_open_the_breaker_and_skip_the_provider(slept):
    _, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, DAILY_QUOTA_BODY)])
    backup = FakeProvider("backup", ["من المزوّد التاني"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    for _ in range(3):
        await chain.generate_response([{"role": "user", "content": "hi"}])
    assert len(primary.calls) == 3
    assert chain.breakers[0].is_open

    await chain.generate_response([{"role": "user", "content": "hi"}])
    assert len(primary.calls) == 3, "an open breaker must not be tried again"


def test_breaker_reopens_after_the_cooldown():
    now = [1000.0]
    breaker = CircuitBreaker(failure_threshold=3, cooldown_seconds=90, clock=lambda: now[0])

    for _ in range(3):
        breaker.record_failure()
    assert breaker.is_open and not breaker.allow()

    now[0] += 91
    assert breaker.allow()

    breaker.record_failure()
    assert breaker.is_open, "a failed trial must close the breaker again"


@pytest.mark.asyncio
async def test_every_provider_failing_raises_the_busy_error(slept):
    _, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, DAILY_QUOTA_BODY)])
    backup = FakeProvider("backup", [status_error(503)])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    with pytest.raises(AllProvidersFailedError) as caught:
        await chain.generate_response([{"role": "user", "content": "hi"}])

    assert [reason for _, reason in caught.value.failures] == ["quota", "transient"]


@pytest.mark.asyncio
async def test_the_fallback_gets_the_same_system_instructions(slept, db_session, dummy_user):
    """The product's voice, the safety rules and the user's numbers must not change."""
    _, fake_sleep = slept
    messages = build_coach_messages(
        user=dummy_user, db=db_session,
        user_message="عايز أخس، آكل إيه بعد التمرين؟", raw_history=[],
    )
    primary = FakeProvider("primary", [status_error(429, DAILY_QUOTA_BODY)])
    backup = FakeProvider("backup", ["تم"])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    await chain.generate_response(messages)

    assert backup.calls[0] == messages
    system_text = "\n\n".join(m["content"] for m in backup.calls[0] if m["role"] == "system")
    assert "Your name is Apex Fit AI." in system_text
    assert "CORE RULES:" in system_text
    assert "MANDATORY in every reply that touches pain or injury" in system_text
    assert "<USER_CONTEXT>" in system_text
    assert "Daily Nutrition Targets:" in system_text
    assert "العامية المصرية" in system_text


@pytest.mark.asyncio
async def test_stream_switches_provider_before_the_first_token(slept):
    _, fake_sleep = slept
    primary = FakeProvider("primary", [status_error(429, DAILY_QUOTA_BODY)])
    backup = FakeProvider("backup", [["أهلاً ", "يا بطل"]])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    chunks = [chunk async for chunk in chain.stream_response([{"role": "user", "content": "hi"}])]

    assert chunks == ["أهلاً ", "يا بطل"]


@pytest.mark.asyncio
async def test_stream_does_not_switch_once_a_token_was_sent(slept):
    _, fake_sleep = slept

    class BreakingProvider(FakeProvider):
        async def stream_response(self, messages):
            self.calls.append(list(messages))
            yield "أول جزء"
            raise status_error(500)

    primary = BreakingProvider("primary", [[]])
    backup = FakeProvider("backup", [["مش المفروض"]])
    chain = FallbackLLMProvider([primary, backup], sleep=fake_sleep)

    chunks = [chunk async for chunk in chain.stream_response([{"role": "user", "content": "hi"}])]

    assert chunks == ["أول جزء", STREAM_INTERRUPTED_MESSAGE]
    assert backup.calls == []


@pytest.mark.asyncio
async def test_request_log_carries_provider_model_tokens_and_cost(slept, monkeypatch, caplog):
    _, fake_sleep = slept
    monkeypatch.setenv("LLM_PRICE_INPUT_PER_1M", "1.0")
    monkeypatch.setenv("LLM_PRICE_OUTPUT_PER_1M", "2.0")
    primary = FakeProvider("primary", ["تم"])

    async def with_usage(messages):
        primary.calls.append(list(messages))
        primary.last_usage = {"prompt_tokens": 1_000_000, "completion_tokens": 500_000}
        return "تم"

    primary.generate_response = with_usage
    chain = FallbackLLMProvider([primary], sleep=fake_sleep)

    with caplog.at_level(logging.INFO, logger="app.ai.failover"):
        await chain.generate_response([{"role": "user", "content": "hi"}])

    line = next(record.getMessage() for record in caplog.records if "llm_request" in record.getMessage())
    assert "provider=fake_primary" in line
    assert "model=model_primary" in line
    assert "prompt_tokens=1000000" in line
    assert "completion_tokens=500000" in line
    assert "cost_usd=2.000000" in line


def test_cost_is_unknown_without_a_configured_price(monkeypatch):
    monkeypatch.delenv("LLM_PRICE_INPUT_PER_1M", raising=False)
    monkeypatch.delenv("LLM_PRICE_OUTPUT_PER_1M", raising=False)

    assert estimate_cost({"prompt_tokens": 10, "completion_tokens": 10}) is None


# --- factory ----------------------------------------------------------------

def test_chain_is_built_from_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "dummy")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_PRIMARY", "gemini:gemini-4-hydrogen")
    monkeypatch.setenv("LLM_FALLBACKS", "openai_compatible:llama-3.3-70b-versatile")

    chain = get_llm_provider()

    assert isinstance(chain, FallbackLLMProvider)
    assert [type(p).__name__ for p in chain.providers] == ["GeminiProvider", "OpenAICompatibleProvider"]
    assert chain.providers[1].model == "llama-3.3-70b-versatile"


def test_without_a_primary_the_single_provider_is_untouched(monkeypatch):
    monkeypatch.delenv("LLM_PRIMARY", raising=False)
    monkeypatch.delenv("LLM_FALLBACKS", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "ollama")

    provider = get_llm_provider()

    assert type(provider).__name__ == "OllamaProvider"


def test_gemini_keeps_the_default_chain_without_env(monkeypatch):
    """A restart that forgets LLM_PRIMARY must not leave the coach on one model."""
    monkeypatch.delenv("LLM_PRIMARY", raising=False)
    monkeypatch.delenv("LLM_FALLBACKS", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")

    chain = get_llm_provider()

    assert isinstance(chain, FallbackLLMProvider)
    assert [provider.model for provider in chain.providers] == [
        "gemini-flash-latest",
        "gemini-3.5-flash",
        "gemini-flash-lite-latest",
    ]


def test_default_chain_is_skipped_without_a_gemini_key(monkeypatch):
    """No key is a configuration error, and the single provider reports it plainly."""
    monkeypatch.delenv("LLM_PRIMARY", raising=False)
    monkeypatch.delenv("LLM_FALLBACKS", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GEMINI_API_KEY environment variable"):
        get_llm_provider()


def test_failures_are_all_quota_only_when_every_provider_ran_out():
    quota = AllProvidersFailedError([("gemini:gemini-flash-latest", "quota"), ("gemini:gemini-3.5-flash", "quota")])
    mixed = AllProvidersFailedError([("gemini:gemini-flash-latest", "quota"), ("gemini:gemini-3.5-flash", "transient")])
    skipped = AllProvidersFailedError([("gemini:gemini-flash-latest", "quota"), ("gemini:gemini-3.5-flash", "circuit_open")])

    assert failures_are_all_quota(quota) is True
    assert failures_are_all_quota(mixed) is False
    # A provider nobody asked cannot be the one that ran out of quota.
    assert failures_are_all_quota(skipped) is False
    assert failures_are_all_quota(AllProvidersFailedError([])) is False


def test_provider_spec_parsing():
    assert parse_provider_spec("gemini:gemini-4-hydrogen") == ("gemini", "gemini-4-hydrogen")
    assert parse_provider_spec(" ollama ") == ("ollama", None)


# --- the OpenAI-compatible adapter ------------------------------------------

def build_openai_provider(handler):
    provider = OpenAICompatibleProvider(
        base_url="https://api.example.test/v1", api_key="dummy", model="some-model",
    )
    provider._client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        headers={"Authorization": "Bearer dummy"},
    )
    return provider


def test_openai_compatible_keeps_every_system_message():
    provider = OpenAICompatibleProvider(
        base_url="https://api.example.test/v1", api_key="dummy", model="some-model",
    )
    converted = provider._convert_messages([
        {"role": "system", "content": "persona"},
        {"role": "system", "content": "<USER_CONTEXT>targets</USER_CONTEXT>"},
        {"role": "user", "content": "hi"},
    ])

    assert converted == [
        {"role": "system", "content": "persona"},
        {"role": "system", "content": "<USER_CONTEXT>targets</USER_CONTEXT>"},
        {"role": "user", "content": "hi"},
    ]


@pytest.mark.asyncio
async def test_openai_compatible_parses_a_reply_and_its_usage():
    def handler(request):
        body = json.loads(request.content)
        assert body["model"] == "some-model"
        assert body["messages"][0]["role"] == "system"
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "أهلاً يا بطل"}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 40},
        })

    provider = build_openai_provider(handler)
    reply = await provider.generate_response([{"role": "system", "content": "persona"}])
    await provider.close()

    assert reply == "أهلاً يا بطل"
    assert provider.last_usage == {"prompt_tokens": 120, "completion_tokens": 40}


@pytest.mark.asyncio
async def test_openai_compatible_streams_sse_deltas():
    def handler(request):
        assert json.loads(request.content)["stream"] is True
        body = (
            'data: {"choices":[{"delta":{"content":"أهلاً "}}]}\n\n'
            'data: {"choices":[{"delta":{"content":"يا بطل"}}]}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, text=body)

    provider = build_openai_provider(handler)
    chunks = [chunk async for chunk in provider.stream_response([{"role": "user", "content": "hi"}])]
    await provider.close()

    assert chunks == ["أهلاً ", "يا بطل"]
