"""Subscription checkout: Paymob intention, hosted checkout, signed webhook."""

import json
import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from . import paymob, plans

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("/plans")
def list_plans():
    return {
        "currency": plans.CURRENCY,
        "plans": [
            {"plan_id": plan_id, "label": plan["label"], "amount_cents": plan["amount_cents"]}
            for plan_id, plan in plans.PLANS.items()
        ],
    }


@router.get("/transactions", response_model=list[schemas.TransactionOut])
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


@router.post("/checkout")
def checkout_subscription(
    req: schemas.CheckoutRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Creates a Paymob intention and returns the hosted checkout URL.

    The plan is only activated by the signed webhook, never by this call.
    """
    plan = plans.get_plan(req.plan_id)
    if plan is None:
        raise HTTPException(status_code=400, detail="Unknown plan_id. Expected 'pro' or 'vip_coach'.")

    if not paymob.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="بوابة الدفع غير مهيأة على السيرفر. لم يتم تفعيل أي باقة ولم يتم خصم أي مبلغ.",
        )

    txn = models.Transaction(
        user_id=current_user.id,
        plan_id=req.plan_id,
        amount_cents=plan["amount_cents"],
        currency=plans.CURRENCY,
        provider="paymob",
        status="pending",
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)

    full_name = (current_user.full_name or "Apex Athlete").strip()
    billing_data = {
        "first_name": (full_name.split(" ")[0] or "Apex")[:50],
        "last_name": (full_name.split(" ")[-1] or "Athlete")[:50],
        "email": current_user.email,
        "phone_number": current_user.phone_number or "01000000000",
        "country": "EG",
        "city": "NA",
        "street": "NA",
        "building": "NA",
        "floor": "NA",
        "apartment": "NA",
        "state": "NA",
    }

    try:
        intention = paymob.create_intention(
            amount_cents=txn.amount_cents,
            currency=txn.currency,
            reference=f"apex-txn-{txn.id}",
            item_name=f"{plan['label']} (monthly)",
            billing_data=billing_data,
            notification_url=os.getenv("PAYMOB_NOTIFICATION_URL") or None,
            redirection_url=os.getenv("PAYMOB_REDIRECTION_URL") or None,
        )
    except Exception as exc:
        logger.error("Paymob intention failed for transaction %s: %s", txn.id, exc)
        txn.status = "failed"
        txn.raw_payload = str(exc)[:2000]
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="تعذر إنشاء جلسة الدفع. لم يتم تفعيل أي باقة.",
        )

    txn.provider_order_id = str(intention.get("intention_order_id") or "")
    # Never persist the short-lived client secret.
    txn.raw_payload = json.dumps(
        {k: v for k, v in intention.items() if k != "client_secret"},
        ensure_ascii=False,
    )[:20000]
    db.commit()
    db.refresh(txn)

    return {
        "status": "pending",
        "transaction_id": txn.id,
        "plan_id": txn.plan_id,
        "amount_cents": txn.amount_cents,
        "currency": txn.currency,
        "checkout_url": paymob.checkout_url(intention["client_secret"]),
    }


@router.post("/webhook/paymob")
async def paymob_webhook(
    request: Request,
    hmac: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Paymob transaction callback. Only a valid HMAC can activate a plan."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    obj = body.get("obj", body) if isinstance(body, dict) else {}
    if not paymob.verify_hmac(obj, hmac or ""):
        raise HTTPException(status_code=401, detail="Invalid HMAC signature")

    reference = paymob.reference_from_callback(obj)
    txn_id = None
    if reference and reference.startswith("apex-txn-"):
        try:
            txn_id = int(reference.split("apex-txn-")[-1])
        except ValueError:
            txn_id = None

    txn = db.query(models.Transaction).filter(models.Transaction.id == txn_id).first() if txn_id else None
    if txn is None:
        raise HTTPException(status_code=404, detail="Unknown transaction reference")

    # Idempotent: a replayed callback must not re-apply the plan.
    if txn.status == "paid":
        return {"status": "already_processed"}

    txn.provider_txn_id = str(obj.get("id") or "")
    txn.raw_payload = json.dumps(body, ensure_ascii=False)[:20000]

    if not obj.get("success"):
        txn.status = "failed"
        db.commit()
        return {"status": "failed"}

    txn.status = "paid"
    user = db.query(models.User).filter(models.User.id == txn.user_id).first()
    if user is not None:
        user.subscription_tier = txn.plan_id
        user.ai_messages_today = 0
        if txn.plan_id == "vip_coach":
            coach = db.query(models.User).filter(models.User.role == "coach").first()
            if coach is not None:
                user.coach_id = coach.id
    db.commit()
    return {"status": "paid"}
