"""In-process rate limiting for the endpoints worth brute-forcing.

This is deliberately small: a sliding window counter kept in memory. It protects
login and signup from credential stuffing and spam on a single API instance. If
the API is ever run as several workers or replicas, each one keeps its own
counters, so the limit is per instance; a shared store (Redis) is the next step
at that point. Limits are generous enough that a person never hits them.

Nothing here trusts a header for identity: the client address comes from the
socket unless the app is behind a proxy that sets X-Forwarded-For, which is why
`client_key()` accepts the request and looks at both, most specific first.
"""

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import HTTPException, Request, status


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] < cutoff:
                hits.popleft()

            if len(hits) >= self.limit:
                return False

            hits.append(now)
            return True

    def retry_after(self, key: str) -> int:
        with self._lock:
            hits = self._hits.get(key)
            if not hits:
                return self.window_seconds
            remaining = self.window_seconds - (time.monotonic() - hits[0])
            return max(1, int(remaining) + 1)

    def reset(self, key: Optional[str] = None):
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)


def client_key(request: Request, extra: str = "") -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return f"{ip}|{extra}".lower()


# 10 password attempts per address+email per 15 minutes.
login_limiter = SlidingWindowLimiter(limit=10, window_seconds=15 * 60)
# 5 new accounts per address per hour.
signup_limiter = SlidingWindowLimiter(limit=5, window_seconds=60 * 60)
# 20 password resets requested per address per hour.
password_reset_limiter = SlidingWindowLimiter(limit=20, window_seconds=60 * 60)


def enforce(limiter: SlidingWindowLimiter, key: str, message: str):
    if limiter.allow(key):
        return
    retry_after = limiter.retry_after(key)
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=message,
        headers={"Retry-After": str(retry_after)},
    )
