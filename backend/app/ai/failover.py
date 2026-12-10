"""Provider failover: error classification, retry policy, circuit breaker, logging.

One provider is not enough once real users depend on the coach. A free tier can
cap out mid-day, a provider can rate-limit a burst, and neither may turn into a
made-up coach answer. Every request walks a chain of providers instead, and each
provider in the chain receives the exact same messages: the product's voice, the
safety rules and the user's own numbers are not allowed to change just because a
different provider answered.

Rules, in the order the chain applies them:

* 429 with a daily quota, or 402 out of credit -> move on at once. Nothing to
  wait for today.
* 429 per-minute -> wait when the provider asks for 5 seconds or less, otherwise
  move on.
* 5xx or a timeout -> one retry on the same provider, then move on.
* Any other 4xx -> stop. A malformed request is our bug, and another provider
  would only hide it behind a different error.
* Three failures in a row on one provider open its breaker for 90 seconds, so a
  dead provider costs one round trip, not one per message.
"""
import asyncio
import logging
import os
import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple

import httpx

from .providers.base import BaseLLMProvider, GeminiContentBlockedError, LLMProviderError

logger = logging.getLogger(__name__)

# Said to the user only when the stream broke after part of the answer was
# already on screen. Switching provider mid-answer would splice two voices into
# one reply, so the answer stops here and the question is asked again.
STREAM_INTERRUPTED_MESSAGE = (
    "\n\nحصلت مشكلة في الاتصال وسّط الرد، فمش هينفع أكمّل من هنا. "
    "ابعت السؤال تاني وأنا أجاوبك من الأول."
)

# Said when the only thing that went wrong is a free tier running out. "تعذر
# الوصول" reads as a broken app; this reads as "come back in a bit", which is
# what actually happened.
QUOTA_EXHAUSTED_MESSAGE = (
    "المدرب الذكي وصل لحد الرسائل المجاني دلوقتي، جرّب بعد شوية."
)

RETRY_AFTER_WAIT_LIMIT_SECONDS = 5.0
TRANSIENT_RETRY_BACKOFF_SECONDS = 0.5


class ErrorKind(str, Enum):
    """What a provider failure means for the chain."""

    QUOTA = "quota"
    RATE_LIMIT = "rate_limit"
    TRANSIENT = "transient"
    REQUEST = "request"


@dataclass(frozen=True)
class Classification:
    kind: ErrorKind
    retry_after: Optional[float] = None
    status_code: Optional[int] = None


class AllProvidersFailedError(LLMProviderError):
    """Every provider in the chain failed, was rate-limited, or is circuit-broken."""

    def __init__(self, failures: Optional[List[Tuple[str, str]]] = None):
        self.failures = failures or []
        summary = "; ".join(f"{name}={reason}" for name, reason in self.failures) or "no provider tried"
        super().__init__(f"Every LLM provider failed ({summary}).")


def failures_are_all_quota(exc: AllProvidersFailedError) -> bool:
    """True when every provider that was actually asked had run out of quota.

    A circuit-broken provider is not a quota failure: it was never asked, so the
    day's quota is not what stopped this answer.
    """
    reasons = [reason for _, reason in exc.failures]
    return bool(reasons) and all(reason == ErrorKind.QUOTA.value for reason in reasons)


_RETRY_DELAY_JSON_RE = re.compile(r'"retryDelay"\s*:\s*"?([\d.]+)s"?')
_RETRY_IN_TEXT_RE = re.compile(r"retry in\s+(?:(\d+)h)?(?:(\d+)m)?(?:([\d.]+)s)?", re.IGNORECASE)

_DAILY_QUOTA_MARKERS = (
    "per day",
    "daily",
    "insufficient_quota",
    "free_tier_requests",
    "quota exceeded for metric",
    "billing",
    "credit balance",
)


def parse_retry_after(value: Any) -> Optional[float]:
    """Read a retry hint in seconds. HTTP-date hints are ignored rather than guessed."""
    if value is None:
        return None
    try:
        return max(0.0, float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def retry_after_from_body(body: str) -> Optional[float]:
    """Pull the provider's own retry hint out of a 429 body."""
    if not body:
        return None
    match = _RETRY_DELAY_JSON_RE.search(body)
    if match:
        return parse_retry_after(match.group(1))
    match = _RETRY_IN_TEXT_RE.search(body)
    if match:
        hours, minutes, seconds = match.groups()
        total = 0.0
        if hours:
            total += float(hours) * 3600
        if minutes:
            total += float(minutes) * 60
        if seconds:
            total += float(seconds)
        return total or None
    return None


def looks_like_daily_quota(body: str) -> bool:
    lowered = (body or "").lower()
    return any(marker in lowered for marker in _DAILY_QUOTA_MARKERS)


def classify_status(status_code: int, headers: Any = None, body: str = "") -> Classification:
    """Decide what one HTTP failure means for the chain."""
    if status_code == 402:
        return Classification(ErrorKind.QUOTA, None, status_code)

    if status_code == 429:
        header_value = None
        if headers is not None:
            try:
                header_value = headers.get("retry-after")
            except AttributeError:
                header_value = None
        retry_after = parse_retry_after(header_value)
        if retry_after is None:
            retry_after = retry_after_from_body(body)
        if retry_after is not None:
            # A per-minute limit never asks for minutes; anything longer is the
            # day's quota and waiting inside the request would not help.
            kind = ErrorKind.QUOTA if retry_after > RETRY_AFTER_WAIT_LIMIT_SECONDS else ErrorKind.RATE_LIMIT
            return Classification(kind, retry_after, status_code)
        kind = ErrorKind.QUOTA if looks_like_daily_quota(body) else ErrorKind.RATE_LIMIT
        return Classification(kind, None, status_code)

    if 500 <= status_code <= 599:
        return Classification(ErrorKind.TRANSIENT, None, status_code)
    if 400 <= status_code <= 499:
        return Classification(ErrorKind.REQUEST, None, status_code)
    return Classification(ErrorKind.TRANSIENT, None, status_code)


def _unwrap(exc: BaseException, depth: int = 4) -> List[BaseException]:
    chain: List[BaseException] = []
    current: Optional[BaseException] = exc
    while current is not None and len(chain) < depth:
        chain.append(current)
        current = current.__cause__ or current.__context__
    return chain


def classify_exception(exc: BaseException) -> Classification:
    """Classify whatever a provider raised, looking through its wrapping."""
    for candidate in _unwrap(exc):
        if isinstance(candidate, httpx.HTTPStatusError):
            response = candidate.response
            body = ""
            try:
                body = response.text or ""
            except Exception:  # pragma: no cover - defensive, body may be unreadable
                body = ""
            return classify_status(response.status_code, response.headers, body)
        if isinstance(candidate, httpx.TimeoutException):
            return Classification(ErrorKind.TRANSIENT)
        if isinstance(candidate, httpx.TransportError):
            return Classification(ErrorKind.TRANSIENT)
        if isinstance(candidate, GeminiContentBlockedError):
            # A safety stop is an answer, not a broken provider. Another provider
            # would only repeat the block.
            return Classification(ErrorKind.REQUEST)
    return Classification(ErrorKind.TRANSIENT)


class CircuitBreaker:
    """Stops hammering a provider that just failed repeatedly."""

    def __init__(
        self,
        failure_threshold: int = 3,
        cooldown_seconds: float = 90.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._clock = clock
        self.failures = 0
        self.opened_at: Optional[float] = None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        return (self._clock() - self.opened_at) >= self.cooldown_seconds

    @property
    def is_open(self) -> bool:
        return self.opened_at is not None and not self.allow()

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = self._clock()


def price_per_million() -> Optional[Tuple[float, float]]:
    """USD per 1M tokens as (input, output).

    Prices change and differ per plan, so they come from the deployment's own env
    rather than a table baked in here: guessing a price in a log is worse than
    logging that it is unknown.
    """
    raw_input = os.getenv("LLM_PRICE_INPUT_PER_1M")
    raw_output = os.getenv("LLM_PRICE_OUTPUT_PER_1M")
    if raw_input is None or raw_output is None:
        return None
    try:
        return float(raw_input), float(raw_output)
    except ValueError:
        return None


def estimate_cost(usage: Optional[Dict[str, Any]]) -> Optional[float]:
    price = price_per_million()
    if price is None or not usage:
        return None
    prompt_tokens = usage.get("prompt_tokens")
    completion_tokens = usage.get("completion_tokens")
    if prompt_tokens is None and completion_tokens is None:
        return None
    return (
        (prompt_tokens or 0) / 1_000_000 * price[0]
        + (completion_tokens or 0) / 1_000_000 * price[1]
    )


class FallbackLLMProvider(BaseLLMProvider):
    """Walks a chain of providers, all of which see the same messages."""

    def __init__(
        self,
        providers: List[BaseLLMProvider],
        failure_threshold: int = 3,
        cooldown_seconds: float = 90.0,
        sleep: Callable[[float], Any] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        if not providers:
            raise ValueError("FallbackLLMProvider needs at least one provider.")
        self.providers = list(providers)
        self._sleep = sleep
        self._clock = clock
        self.breakers = [
            CircuitBreaker(failure_threshold, cooldown_seconds, clock) for _ in self.providers
        ]

    @property
    def model(self) -> str:
        return ",".join(self._label(provider) for provider in self.providers)

    @staticmethod
    def _label(provider: BaseLLMProvider) -> str:
        name = getattr(provider, "name", None) or provider.__class__.__name__
        model = getattr(provider, "model", None)
        return f"{name}:{model}" if model else str(name)

    def _log_success(self, provider: BaseLLMProvider, started: float) -> None:
        usage = getattr(provider, "last_usage", None) or {}
        cost = estimate_cost(usage)
        logger.info(
            "llm_request provider=%s model=%s outcome=ok prompt_tokens=%s completion_tokens=%s cost_usd=%s latency_ms=%s",
            getattr(provider, "name", provider.__class__.__name__),
            getattr(provider, "model", "unknown"),
            usage.get("prompt_tokens", "unknown"),
            usage.get("completion_tokens", "unknown"),
            "unknown" if cost is None else f"{cost:.6f}",
            int((self._clock() - started) * 1000),
        )

    def _log_failure(
        self, provider: BaseLLMProvider, exc: BaseException, classification: Classification
    ) -> None:
        logger.warning(
            "llm_request provider=%s model=%s outcome=%s status=%s error=%s",
            getattr(provider, "name", provider.__class__.__name__),
            getattr(provider, "model", "unknown"),
            classification.kind.value,
            classification.status_code,
            type(exc).__name__,
        )

    def _should_wait_and_retry(self, classification: Classification, attempts: int) -> Optional[float]:
        """Seconds to wait before retrying the same provider, or None to move on."""
        if attempts > 1:
            return None
        if classification.kind is ErrorKind.RATE_LIMIT:
            if classification.retry_after is not None and classification.retry_after <= RETRY_AFTER_WAIT_LIMIT_SECONDS:
                return classification.retry_after
            return None
        if classification.kind is ErrorKind.TRANSIENT:
            return TRANSIENT_RETRY_BACKOFF_SECONDS
        return None

    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        failures: List[Tuple[str, str]] = []

        for index, provider in enumerate(self.providers):
            breaker = self.breakers[index]
            label = self._label(provider)
            if not breaker.allow():
                logger.info("llm_skip provider=%s reason=circuit_open", label)
                failures.append((label, "circuit_open"))
                continue

            attempts = 0
            while True:
                attempts += 1
                started = self._clock()
                try:
                    text = await provider.generate_response(messages)
                except Exception as exc:
                    classification = classify_exception(exc)
                    self._log_failure(provider, exc, classification)
                    if classification.kind is ErrorKind.REQUEST:
                        # Our bug, not the provider's: another provider would only
                        # answer with a different error and hide the cause.
                        raise
                    wait = self._should_wait_and_retry(classification, attempts)
                    if wait is not None:
                        await self._sleep(wait)
                        continue
                    breaker.record_failure()
                    failures.append((label, classification.kind.value))
                    break
                else:
                    breaker.record_success()
                    self._log_success(provider, started)
                    return text

        raise AllProvidersFailedError(failures)

    async def stream_response(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        failures: List[Tuple[str, str]] = []

        for index, provider in enumerate(self.providers):
            breaker = self.breakers[index]
            label = self._label(provider)
            if not breaker.allow():
                logger.info("llm_skip provider=%s reason=circuit_open", label)
                failures.append((label, "circuit_open"))
                continue

            started = self._clock()
            attempts = 0
            started_stream = None
            while True:
                attempts += 1
                generator = provider.stream_response(messages)
                try:
                    first_chunk = await generator.__anext__()
                except StopAsyncIteration:
                    await generator.aclose()
                    breaker.record_failure()
                    failures.append((label, "empty"))
                    break
                except Exception as exc:
                    await generator.aclose()
                    classification = classify_exception(exc)
                    self._log_failure(provider, exc, classification)
                    if classification.kind is ErrorKind.REQUEST:
                        raise
                    wait = self._should_wait_and_retry(classification, attempts)
                    if wait is not None:
                        await self._sleep(wait)
                        continue
                    breaker.record_failure()
                    failures.append((label, classification.kind.value))
                    break
                else:
                    started_stream = (generator, first_chunk)
                    break

            if started_stream is None:
                continue

            generator, first_chunk = started_stream
            # The provider is committed from here: a token is already on its way
            # to the user, and swapping voices mid-answer would be worse than a
            # short apology.
            yield first_chunk
            try:
                async for chunk in generator:
                    yield chunk
            except Exception as exc:
                logger.warning(
                    "llm_stream_interrupted provider=%s model=%s error=%s",
                    getattr(provider, "name", provider.__class__.__name__),
                    getattr(provider, "model", "unknown"),
                    type(exc).__name__,
                )
                breaker.record_failure()
                yield STREAM_INTERRUPTED_MESSAGE
                return

            breaker.record_success()
            self._log_success(provider, started)
            return

        raise AllProvidersFailedError(failures)

    async def close(self) -> None:
        for provider in self.providers:
            try:
                await provider.close()
            except Exception:  # pragma: no cover - cleanup must not raise
                logger.debug("Closing %s failed", self._label(provider), exc_info=True)
