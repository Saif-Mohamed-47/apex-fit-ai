"""Subscription checkout.

Payments are not available yet. There is no gateway, no card field anywhere in the
API, and no code path that grants a paid plan: every checkout answers 503 and the
user's account is untouched. The `transactions` table stays in place for the
payment work that comes later.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from . import plans

router = APIRouter(prefix="/payments", tags=["Payments"])

CHECKOUT_UNAVAILABLE = (
    "الدفع لسه مش متاح. الباقات المدفوعة هتفتح قريب، وحسابك مش هيتغير ومفيش أي مبلغ اتخصم."
)


class CheckoutRequest(BaseModel):
    plan_id: str


@router.get("/plans")
def list_plans():
    return {
        "currency": plans.CURRENCY,
        "payments_enabled": False,
        "message": CHECKOUT_UNAVAILABLE,
        "plans": [
            {"plan_id": plan_id, "label": plan["label"], "amount_cents": plan["amount_cents"]}
            for plan_id, plan in plans.PLANS.items()
        ],
    }


@router.post("/checkout")
def checkout(
    payload: CheckoutRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # No plan is granted here, and nothing is written: the only honest answer until
    # a payment method exists is "not yet".
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=CHECKOUT_UNAVAILABLE)


@router.get("/transactions", response_model=List[schemas.TransactionOut])
def list_my_transactions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return (
        db.query(models.Transaction)
        .filter(models.Transaction.user_id == current_user.id)
        .order_by(models.Transaction.created_at.desc())
        .all()
    )
