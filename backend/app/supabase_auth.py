"""Verification of Supabase Auth access tokens.

Supabase projects sign access tokens with an asymmetric key (ES256 by default)
and publish the public half at /auth/v1/.well-known/jwks.json, so the API can
verify a token without ever holding a shared secret. When a project still signs
symmetric tokens, we fall back to asking Supabase's own /auth/v1/user endpoint
with the service (secret) key, which the server already holds.
"""

import logging
import os
import time
from typing import Any, Dict, Optional

import httpx
from jose import jwt, jwk
from jose.exceptions import JOSEError, JWTError

logger = logging.getLogger(__name__)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "")

JWKS_TTL_SECONDS = 600
_jwks_cache: Dict[str, Any] = {"keys": None, "fetched_at": 0.0}


class SupabaseAuthError(Exception):
    """The bearer token is not a valid Supabase access token."""


def is_configured() -> bool:
    return bool(SUPABASE_URL)


def _fetch_jwks(force: bool = False) -> list:
    now = time.time()
    cached = _jwks_cache.get("keys")
    if not force and cached and now - _jwks_cache.get("fetched_at", 0.0) < JWKS_TTL_SECONDS:
        return cached

    response = httpx.get(f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json", timeout=10.0)
    response.raise_for_status()
    keys = response.json().get("keys") or []
    _jwks_cache["keys"] = keys
    _jwks_cache["fetched_at"] = now
    return keys


def _decode_with_jwks(token: str) -> Dict[str, Any]:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    algorithm = header.get("alg") or "ES256"

    keys = _fetch_jwks()
    key_data = next((k for k in keys if kid and k.get("kid") == kid), None)
    if key_data is None and len(keys) == 1:
        key_data = keys[0]
    if key_data is None:
        raise SupabaseAuthError("No matching signing key for this token")

    public_key = jwk.construct(key_data, algorithm=algorithm)
    return jwt.decode(
        token,
        public_key,
        algorithms=[algorithm],
        audience="authenticated",
        issuer=f"{SUPABASE_URL}/auth/v1",
    )


def _introspect(token: str) -> Dict[str, Any]:
    if not SUPABASE_SECRET_KEY:
        raise SupabaseAuthError("SUPABASE_SECRET_KEY is required to introspect tokens")

    response = httpx.get(
        f"{SUPABASE_URL}/auth/v1/user",
        headers={
            "Authorization": f"Bearer {token}",
            "apikey": SUPABASE_SECRET_KEY,
        },
        timeout=10.0,
    )
    if response.status_code != 200:
        raise SupabaseAuthError(f"Supabase rejected the token ({response.status_code})")
    return response.json()


def verify_token(token: str) -> Dict[str, Optional[str]]:
    """Returns {"sub": ..., "email": ...} for a valid Supabase access token."""
    if not is_configured():
        raise SupabaseAuthError("Supabase is not configured (SUPABASE_URL is empty)")

    claims: Optional[Dict[str, Any]] = None
    try:
        claims = _decode_with_jwks(token)
    except SupabaseAuthError as exc:
        logger.info("JWKS verification failed: %s", exc)
    except (JOSEError, httpx.HTTPError, ValueError) as exc:
        # JOSEError, not just JWTError: a token signed with another algorithm
        # (our own HS256 one, say) fails inside the key constructor with
        # JWKError, and letting that escape turned every request carrying a
        # locally issued token into a 500 instead of the local fallback.
        logger.info("JWKS verification failed (%s); trying introspection", exc)

    if claims:
        return {
            "sub": claims.get("sub"),
            "email": (claims.get("email") or "").strip().lower() or None,
        }

    if _looks_locally_issued(token):
        # Our own token. Supabase cannot verify it, so asking costs a network
        # round trip and always comes back a rejection.
        raise SupabaseAuthError("Token was not issued by Supabase")

    user = _introspect(token)
    return {
        "sub": user.get("id"),
        "email": (user.get("email") or "").strip().lower() or None,
    }


def _looks_locally_issued(token: str) -> bool:
    """True for the symmetric tokens this API issues itself."""
    try:
        header = jwt.get_unverified_header(token)
    except JWTError:
        return False
    return str(header.get("alg") or "").upper().startswith("HS")
