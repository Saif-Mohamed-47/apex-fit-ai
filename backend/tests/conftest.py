import pytest

from app import ratelimit


@pytest.fixture(autouse=True)
def reset_rate_limiters():
    """Rate limiters are process-wide; every test starts with empty windows."""
    for limiter in (
        ratelimit.login_limiter,
        ratelimit.signup_limiter,
        ratelimit.password_reset_limiter,
    ):
        limiter.reset()
    yield
    for limiter in (
        ratelimit.login_limiter,
        ratelimit.signup_limiter,
        ratelimit.password_reset_limiter,
    ):
        limiter.reset()
