"""Paymob Accept integration: Create Intention, Unified Checkout, callback HMAC.

Everything secret comes from the environment. Nothing here is exercised until
PAYMOB_SECRET_KEY / PAYMOB_PUBLIC_KEY / PAYMOB_INTEGRATION_ID / PAYMOB_HMAC_SECRET
are set, so an unconfigured deployment refuses to sell instead of granting plans.

Docs used:
  https://developers.paymob.com/paymob-docs/developers/intention-apis/create-intention
  https://developers.paymob.com/paymob-docs/developers/checkout-experiences/unified-checkout-redirection
  https://developers.paymob.com/paymob-docs/developers/webhook-callbacks-and-hmac/hmac/hmac-transaction-callback
"""

import hashlib
import hmac
import logging
import os
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)

PAYMOB_SECRET_KEY = os.getenv("PAYMOB_SECRET_KEY", "")
PAYMOB_PUBLIC_KEY = os.getenv("PAYMOB_PUBLIC_KEY", "")
PAYMOB_INTEGRATION_ID = os.getenv("PAYMOB_INTEGRATION_ID", "")
PAYMOB_HMAC_SECRET = os.getenv("PAYMOB_HMAC_SECRET", "")

PAYMOB_BASE_URL = os.getenv("PAYMOB_BASE_URL", "https://accept.paymob.com").rstrip("/")
PAYMOB_CHECKOUT_BASE = os.getenv("PAYMOB_CHECKOUT_BASE", "https://eg.checkout.paymob.com").rstrip("/")

# Fields concatenated, in this exact order, to build the callback HMAC string.
HMAC_FIELDS = [
    "amount_cents",
    "created_at",
    "currency",
    "error_occured",
    "has_parent_transaction",
    "obj.id",
    "integration_id",
    "is_3d_secure",
    "is_auth",
    "is_capture",
    "is_refunded",
    "is_standalone_payment",
    "is_voided",
    "order.id",
    "owner",
    "pending",
    "source_data.pan",
    "source_data.sub_type",
    "source_data.type",
    "success",
]


class PaymobError(Exception):
    """Paymob refused the request or returned something unusable."""


def is_configured() -> bool:
    return bool(PAYMOB_SECRET_KEY and PAYMOB_PUBLIC_KEY and PAYMOB_INTEGRATION_ID)


def checkout_url(client_secret: str) -> str:
    return f"{PAYMOB_CHECKOUT_BASE}/?publicKey={PAYMOB_PUBLIC_KEY}&clientSecret={client_secret}"


def create_intention(
    amount_cents: int,
    currency: str,
    reference: str,
    item_name: str,
    billing_data: Dict[str, Any],
    notification_url: Optional[str] = None,
    redirection_url: Optional[str] = None,
    timeout: float = 20.0,
) -> Dict[str, Any]:
    """Creates a Paymob intention and returns the parsed response."""
    if not is_configured():
        raise PaymobError("Paymob is not configured")

    body: Dict[str, Any] = {
        "amount": amount_cents,
        "currency": currency,
        "payment_methods": [int(PAYMOB_INTEGRATION_ID)],
        "items": [{"name": item_name, "amount": amount_cents, "quantity": 1}],
        "billing_data": billing_data,
        "special_reference": reference,
    }
    if notification_url:
        body["notification_url"] = notification_url
    if redirection_url:
        body["redirection_url"] = redirection_url

    response = httpx.post(
        f"{PAYMOB_BASE_URL}/v1/intention/",
        headers={"Authorization": f"Token {PAYMOB_SECRET_KEY}"},
        json=body,
        timeout=timeout,
    )
    if response.status_code not in (200, 201):
        raise PaymobError(f"Paymob intention failed ({response.status_code}): {response.text[:300]}")

    payload = response.json()
    if not payload.get("client_secret"):
        raise PaymobError("Paymob intention response had no client_secret")
    return payload


def _get_path(payload: Dict[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def _stringify(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return str(value)


def compute_hmac(transaction: Dict[str, Any], secret: Optional[str] = None) -> str:
    """HMAC-SHA512 over the documented field order (values concatenated, no separators)."""
    secret = secret if secret is not None else PAYMOB_HMAC_SECRET
    concatenated = "".join(_stringify(_get_path(transaction, field)) for field in HMAC_FIELDS)
    return hmac.new(secret.encode("utf-8"), concatenated.encode("utf-8"), hashlib.sha512).hexdigest()


def verify_hmac(transaction: Dict[str, Any], received_hmac: str, secret: Optional[str] = None) -> bool:
    secret = secret if secret is not None else PAYMOB_HMAC_SECRET
    if not secret or not received_hmac:
        return False
    return hmac.compare_digest(compute_hmac(transaction, secret), received_hmac)


def reference_from_callback(transaction: Dict[str, Any]) -> Optional[str]:
    """Recovers our own special_reference (apex-txn-<id>) from a callback body."""
    order = transaction.get("order") or {}
    for candidate in (
        order.get("merchant_order_id"),
        transaction.get("payment_key_claims", {}).get("extra", {}).get("reference"),
        transaction.get("special_reference"),
    ):
        if candidate:
            return str(candidate)
    return None
