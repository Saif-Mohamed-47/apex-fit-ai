"""The coach license, bought from inside the app.

A coach pays the same way a trainee does: pick a plan, transfer the price to the
InstaPay number the owner published, upload a screenshot of the transfer, and
wait for an admin to approve it. Approval is the only path that turns a license
on, and the price and the duration are read here, on the server, from the plan
the coach picked — never from the request body.

Three plans: a monthly license, a yearly one, and a launch price for the first
three months. The launch row is shown only to a coach who has never had a
license payment approved, and it is refused if such a coach sends it anyway
after their first purchase.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from .. import app_settings, clock, models
from ..coach_billing import get_current_coach
from ..database import get_db
from . import plans
from .plan_payments import (
    ALREADY_PENDING,
    EMPTY_FILE,
    MAX_PROOF_BYTES,
    TOO_BIG,
    WRONG_FILE,
    _serialize,
    _sniff_image,
    coach_bought_before,
    coach_plan,
    coach_plan_catalog,
)

router = APIRouter(tags=["Coach License Payments"])

NO_NUMBER = "الدفع مش متاح دلوقتي. كلم الدعم وهنرجعلك."
LAUNCH_USED = "عرض الإطلاق لأول اشتراك بس، وانت استخدمته خلاص. اختار باقة من اللي تحت."
NOT_A_COACH_PLAN = "الباقة دي مش باقة رخصة كوتش."


def _my_requests(db: Session, coach: models.User) -> List[dict]:
    rows = (
        db.query(models.PlanPaymentRequest)
        .filter(
            models.PlanPaymentRequest.user_id == coach.id,
            models.PlanPaymentRequest.plan_id.in_(plans.COACH_PLAN_IDS),
        )
        .order_by(models.PlanPaymentRequest.id.desc())
        .all()
    )
    return [_serialize(row) for row in rows]


def _current_license(db: Session, coach: models.User) -> dict:
    """The license in force, and how full the roster is."""
    today = clock.app_today()
    expires = coach.subscription_expires_at
    active = bool(coach.is_coach_active) and (expires is None or expires >= today)
    cap = app_settings.as_int(db, "TRAINEE_CAP")
    used = (
        db.query(models.User)
        .filter(models.User.coach_id == coach.id, models.User.role == "client")
        .count()
    )
    return {
        "active": active,
        "label": "رخصة كوتش",
        "expires_at": str(expires) if expires else None,
        "trainees": used,
        "cap": cap,
        "trainees_left": max(cap - used, 0),
    }


@router.get("/coach/license-offer")
def license_offer(
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    """The plans, where to send the money, and what happened to my last ask."""
    number = app_settings.raw(db, "PLAN_INSTAPAY_NUMBER").strip()
    launch_available = not coach_bought_before(db, coach.id)
    catalog = [
        plan
        for plan in coach_plan_catalog(db)
        if launch_available or not plan["launch_only"]
    ]
    requests = _my_requests(db, coach)
    return {
        "instapay_number": number,
        "available": bool(number),
        "message": None if number else NO_NUMBER,
        "currency": "EGP",
        "plans": catalog,
        "launch_available": launch_available,
        "launch_note": (
            "عرض الإطلاق: أول ٣ شهور بسعر أقل، وبيختفي بعد أول اشتراك." if launch_available else None
        ),
        "current": _current_license(db, coach),
        "requests": requests,
        "pending": next((row for row in requests if row["status"] == "pending"), None),
        "steps": [
            "اختار الباقة اللي عايزها.",
            "حوّل المبلغ على رقم إنستاباي اللي فوق.",
            "خد سكرين شوت من التحويل باين فيه المبلغ والتاريخ.",
            "ارفع الصورة هنا وابعت الطلب.",
            "نراجع التحويل ونفعّل الرخصة، وهيوصلك إشعار في الجرس.",
        ],
    }


@router.get("/coach/license-requests")
def list_my_license_requests(
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    return _my_requests(db, coach)


@router.post("/coach/license-requests")
async def submit_license_request(
    plan_id: str = Form(...),
    note: Optional[str] = Form(None),
    proof: UploadFile = File(...),
    db: Session = Depends(get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Records the transfer the coach says they made. Grants nothing by itself."""
    if not app_settings.raw(db, "PLAN_INSTAPAY_NUMBER").strip():
        raise HTTPException(status_code=503, detail=NO_NUMBER)

    plan = coach_plan(db, (plan_id or "").strip())
    if plan is None:
        raise HTTPException(status_code=400, detail=NOT_A_COACH_PLAN)
    if plan["launch_only"] and coach_bought_before(db, coach.id):
        # The launch row is a first-purchase price, not a permanent one.
        raise HTTPException(status_code=400, detail=LAUNCH_USED)

    pending = (
        db.query(models.PlanPaymentRequest)
        .filter(
            models.PlanPaymentRequest.user_id == coach.id,
            models.PlanPaymentRequest.plan_id.in_(plans.COACH_PLAN_IDS),
            models.PlanPaymentRequest.status == "pending",
        )
        .first()
    )
    if pending is not None:
        raise HTTPException(status_code=409, detail=ALREADY_PENDING)

    data = await proof.read(MAX_PROOF_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail=EMPTY_FILE)
    if len(data) > MAX_PROOF_BYTES:
        raise HTTPException(status_code=413, detail=TOO_BIG)

    mime = _sniff_image(data)
    if mime is None:
        raise HTTPException(status_code=400, detail=WRONG_FILE)

    row = models.PlanPaymentRequest(
        user_id=coach.id,
        plan_id=plan["plan_id"],
        plan_label=plan["label"],
        amount_egp=plan["amount_egp"],
        months=plan["months"],
        status="pending",
        proof_image=data,
        proof_mime=mime,
        proof_filename=(proof.filename or "")[:200] or None,
        proof_size=len(data),
        note=(note or "").strip()[:500] or None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)
