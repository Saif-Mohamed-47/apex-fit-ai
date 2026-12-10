"""The coach license, paid by hand.

There is no gateway and no card field anywhere. The coach transfers the price to
a number the owner published (InstaPay or Vodafone Cash), types the reference,
and an admin approves it. Until those numbers are set the activation screen says
the payment is not open instead of showing an empty number.

Prices and slots live here, in one place, read from the environment so the owner
can change them without a code change.
"""
import os
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import app_settings, auth, clock, models, notifications
from .database import get_db

router = APIRouter(tags=["Coach Billing"])

PAYMENT_NOT_OPEN = "الدفع مش متاح دلوقتي."
LAUNCH_NOTE = "سعر الإطلاق — أول 10 مدربين، مثبت 12 شهر"
ALREADY_PENDING = "عندك طلب تحت المراجعة بالفعل. استنى لحد ما نراجعه."


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def settings(db: Session) -> dict:
    """The whole price sheet: what the admin saved, else the environment."""
    return {
        "plan_price_egp": app_settings.as_int(db, "PLAN_PRICE_EGP"),
        "plan_annual_price_egp": app_settings.as_int(db, "PLAN_ANNUAL_PRICE_EGP"),
        "launch_price_egp": app_settings.as_int(db, "LAUNCH_PRICE_EGP"),
        "launch_slots": app_settings.as_int(db, "LAUNCH_SLOTS"),
        "launch_lock_months": app_settings.as_int(db, "LAUNCH_LOCK_MONTHS"),
        "instapay_number": app_settings.raw(db, "INSTAPAY_NUMBER").strip(),
        "vodafone_cash_number": app_settings.raw(db, "VODAFONE_CASH_NUMBER").strip(),
    }


def get_current_coach(current_user: models.User = Depends(auth.get_current_user)) -> models.User:
    if current_user.role != "coach":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to Coach accounts only.",
        )
    return current_user


def require_admin(current_user: models.User = Depends(auth.get_current_user)) -> models.User:
    if not getattr(current_user, "is_admin", False):
        raise HTTPException(status_code=403, detail="الصفحة دي للمشرفين بس.")
    return current_user


def active_coach_count(db: Session) -> int:
    return (
        db.query(models.User)
        .filter(models.User.role == "coach", models.User.is_coach_active.is_(True))
        .count()
    )


def offer(db: Session) -> dict:
    """What the coach sees on the activation screen right now."""
    conf = settings(db)
    active = active_coach_count(db)
    launch = active < conf["launch_slots"]
    amount = conf["launch_price_egp"] if launch else conf["plan_price_egp"]

    methods: List[dict] = []
    if conf["instapay_number"]:
        methods.append({"id": "instapay", "label": "InstaPay", "number": conf["instapay_number"]})
    if conf["vodafone_cash_number"]:
        methods.append(
            {"id": "vodafone_cash", "label": "فودافون كاش", "number": conf["vodafone_cash_number"]}
        )

    return {
        "available": bool(methods),
        "message": None if methods else PAYMENT_NOT_OPEN,
        "amount_egp": amount,
        "plan_months": 1,
        "launch": launch,
        "launch_note": LAUNCH_NOTE if launch else None,
        "launch_slots_left": max(conf["launch_slots"] - active, 0),
        "launch_lock_months": conf["launch_lock_months"] if launch else None,
        "regular_price_egp": conf["plan_price_egp"],
        "annual_price_egp": conf["plan_annual_price_egp"],
        "methods": methods,
        "steps": [
            "حوّل المبلغ على الرقم اللي فوق، من تطبيق InstaPay أو فودافون كاش.",
            "خد رقم العملية من التحويل (Reference).",
            "اكتب رقم العملية تحت وابعت الطلب.",
            "نراجع الطلب ونفعّل الرخصة، وهتلاقي إشعار في الجرس.",
        ],
    }


class PaymentRequestIn(BaseModel):
    method: str
    reference: str
    proof_url: Optional[str] = None


def _serialize(row: models.CoachPaymentRequest) -> dict:
    return {
        "id": row.id,
        "plan_months": row.plan_months,
        "amount_egp": row.amount_egp,
        "method": row.method,
        "reference": row.reference,
        "proof_url": row.proof_url,
        "status": row.status,
        "created_at": clock.to_app_datetime(row.created_at).isoformat() if row.created_at else None,
        "reviewed_at": clock.to_app_datetime(row.reviewed_at).isoformat() if row.reviewed_at else None,
        "rejection_reason": row.rejection_reason,
    }


def _my_requests(db: Session, coach: models.User) -> List[dict]:
    rows = (
        db.query(models.CoachPaymentRequest)
        .filter(models.CoachPaymentRequest.coach_id == coach.id)
        .order_by(models.CoachPaymentRequest.id.desc())
        .all()
    )
    return [_serialize(row) for row in rows]


@router.post("/coach/activate")
def activation_screen(
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    """The price, where to send it, and what happens next. Never a charge."""
    screen = offer(db)
    screen["requests"] = _my_requests(db, coach)
    screen["pending"] = next((r for r in screen["requests"] if r["status"] == "pending"), None)
    screen["is_active"] = bool(coach.is_coach_active)
    cap = app_settings.as_int(db, "TRAINEE_CAP")
    used = (
        db.query(models.User)
        .filter(models.User.coach_id == coach.id, models.User.role == "client")
        .count()
    )
    screen["trainee_cap"] = cap
    screen["trainees"] = used
    screen["trainees_left"] = max(cap - used, 0)
    screen["expires_at"] = str(coach.subscription_expires_at) if coach.subscription_expires_at else None
    return screen


@router.get("/coach/payment-requests")
def list_my_requests(
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    return _my_requests(db, coach)


@router.post("/coach/payment-requests")
def submit_payment_request(
    payload: PaymentRequestIn,
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Records the transfer the coach says they made. Grants nothing by itself."""
    screen = offer(db)
    if not screen["available"]:
        # No number to transfer to means there is nothing to submit against.
        raise HTTPException(status_code=503, detail=PAYMENT_NOT_OPEN)

    method = (payload.method or "").strip()
    if method not in {m["id"] for m in screen["methods"]}:
        raise HTTPException(status_code=400, detail="اختار طريقة دفع من اللي متاحة.")

    reference = (payload.reference or "").strip()
    if len(reference) < 4:
        raise HTTPException(status_code=400, detail="اكتب رقم العملية زي ما هو في التحويل.")

    pending = (
        db.query(models.CoachPaymentRequest)
        .filter(
            models.CoachPaymentRequest.coach_id == coach.id,
            models.CoachPaymentRequest.status == "pending",
        )
        .first()
    )
    if pending is not None:
        raise HTTPException(status_code=409, detail=ALREADY_PENDING)

    row = models.CoachPaymentRequest(
        coach_id=coach.id,
        plan_months=screen["plan_months"],
        amount_egp=screen["amount_egp"],
        method=method,
        reference=reference,
        proof_url=(payload.proof_url or "").strip() or None,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/admin/activations")
def list_activations(
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    rows = (
        db.query(models.CoachPaymentRequest)
        .filter(models.CoachPaymentRequest.status == "pending")
        .order_by(models.CoachPaymentRequest.id.asc())
        .all()
    )
    coaches = {
        user.id: user
        for user in db.query(models.User)
        .filter(models.User.id.in_([row.coach_id for row in rows]))
        .all()
    }
    out = []
    for row in rows:
        coach = coaches.get(row.coach_id)
        item = _serialize(row)
        item["coach_email"] = coach.email if coach else None
        item["coach_name"] = (coach.full_name if coach else None) or None
        out.append(item)
    return out


@router.post("/admin/activations/{request_id}/approve")
def approve_activation(
    request_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    row = (
        db.query(models.CoachPaymentRequest)
        .filter(models.CoachPaymentRequest.id == request_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="الطلب مش موجود.")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail="الطلب ده اتراجع خلاص.")

    coach = db.query(models.User).filter(models.User.id == row.coach_id).first()
    if coach is None:
        raise HTTPException(status_code=404, detail="المدرب مش موجود.")

    today = clock.app_today()
    running = bool(coach.subscription_expires_at and coach.subscription_expires_at > today)
    start = coach.subscription_expires_at if running else today
    coach.is_coach_active = True
    months = max(row.plan_months, 1)
    coach.subscription_expires_at = clock.add_months(start, months)

    row.status = "approved"
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id

    # The license history is what the owner reads months later to see who turned
    # a license on and when, so an approval leaves the same row the manual path
    # does instead of a hole in it.
    db.add(
        models.CoachLicenseLog(
            coach_id=coach.id,
            # The screen that reads this log separates a first activation from an
            # extension, the same way the manual path does.
            action="extend" if running else "activate",
            months=months,
            reason=f"موافقة على طلب دفع #{row.id} — {row.method} {row.reference}",
            admin_id=admin.id,
            expires_at=coach.subscription_expires_at,
        )
    )

    # The coach hears it in the bell they already have.
    db.add(
        models.CoachMessage(
            user_id=coach.id,
            kind="coach_license_approved",
            status=notifications.STATUS_SENT,
            body="تم تفعيل رخصة المدرب. تقدر تصدر أكواد لمتدربينك من دلوقتي.",
            reason="coach_license_approved",
            for_date=today,
            scheduled_for=datetime.utcnow(),
            sent_at=datetime.utcnow(),
            dedupe_key=f"coach_license_approved:{row.id}",
        )
    )
    db.commit()
    db.refresh(row)
    db.refresh(coach)

    return {
        "request": _serialize(row),
        "is_coach_active": coach.is_coach_active,
        "subscription_expires_at": str(coach.subscription_expires_at),
    }


class RejectionIn(BaseModel):
    reason: str


@router.post("/admin/activations/{request_id}/reject")
def reject_activation(
    request_id: int,
    payload: RejectionIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    reason = (payload.reason or "").strip()
    if len(reason) < 3:
        raise HTTPException(status_code=400, detail="اكتب سبب الرفض، المدرب هيشوفه.")

    row = (
        db.query(models.CoachPaymentRequest)
        .filter(models.CoachPaymentRequest.id == request_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="الطلب مش موجود.")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail="الطلب ده اتراجع خلاص.")

    row.status = "rejected"
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id
    row.rejection_reason = reason
    db.commit()
    db.refresh(row)
    return _serialize(row)
