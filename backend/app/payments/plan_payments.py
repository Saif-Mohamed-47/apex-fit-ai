"""Trainee plans, paid by hand through InstaPay.

There is no gateway and no card field anywhere. The trainee picks a plan,
transfers the price to the InstaPay number the owner published, uploads a
screenshot of the transfer, and an admin approves it from the console. Approval
is the only path that turns a plan on: it sets the tier, the expiry date, and a
row in the subscription log, so months later the owner can still see who paid,
how much, and who said yes.

The screenshot is proof of payment, not a public file. It is stored in this
database and served only to its owner or an admin through an authenticated
endpoint; no other account can read it.
"""
from datetime import date, datetime, timedelta
from typing import List, Optional

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Session

from .. import app_settings, auth, clock, entitlements, models, notifications
from ..coach_billing import require_admin
from ..database import get_db
from . import plans

router = APIRouter(tags=["Plan Payments"])

# One month of plan, counted in days: the owner asked for 30 days from the
# moment of approval, not a calendar month that can end on the 28th.
PLAN_DAYS = 30

MAX_PROOF_BYTES = 5 * 1024 * 1024

# What each plan is called in a sentence a trainee reads. The English names in
# plans.py are the product names; these are the words on the price list.
PLAN_LABELS = {
    "pro": "كوتش ذكي — شهري",
    "vip_coach": "كوتش خاص — شهري",
}

NO_NUMBER = "الدفع مش متاح دلوقتي. كلم الدعم وهنرجعلك."
ALREADY_PENDING = "عندك طلب تحت المراجعة بالفعل. استنى لحد ما نراجعه."
WRONG_FILE = "الملف لازم يكون صورة jpg أو png."
TOO_BIG = "الصورة أكبر من 5 ميجا. صغّرها وارفعها تاني."
EMPTY_FILE = "ارفع صورة إثبات التحويل الأول."

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


# --- the price list ---------------------------------------------------------


def plan_catalog() -> List[dict]:
    """The plans a trainee can buy, with the amount in whole pounds."""
    out = []
    for plan_id, plan in plans.PLANS.items():
        out.append(
            {
                "plan_id": plan_id,
                "label": PLAN_LABELS.get(plan_id, plan["label"]),
                "product_name": plan["label"],
                "amount_egp": plan["amount_cents"] // 100,
                "months": 1,
                "days": PLAN_DAYS,
            }
        )
    return out


def _plan(plan_id: str) -> Optional[dict]:
    for item in plan_catalog():
        if item["plan_id"] == plan_id:
            return item
    return None


# --- the coach license, sold through the same queue -------------------------

COACH_LAUNCH_NOTE = "عرض الإطلاق: أول ٣ شهور بسعر أقل، وبينزل من الصفحة بعد أول اشتراك."


def coach_plan_catalog(db: Session) -> List[dict]:
    """The coach license prices, read on the server from the admin settings.

    The client never sends an amount: it picks a plan id, and the price and the
    duration come from here, so a tampered request cannot buy a year for 399.
    """
    out = []
    for plan_id, plan in plans.COACH_PLANS.items():
        amount = app_settings.as_int(db, plan["setting"])
        out.append(
            {
                "plan_id": plan_id,
                "label": plan["label"],
                "amount_egp": amount if amount > 0 else plan["amount_egp"],
                "months": plan["months"],
                "days": plan["days"],
                "launch_only": bool(plan.get("launch_only")),
                "note": plan.get("note"),
            }
        )
    return out


def coach_plan(db: Session, plan_id: str) -> Optional[dict]:
    for item in coach_plan_catalog(db):
        if item["plan_id"] == plan_id:
            return item
    return None


def coach_bought_before(db: Session, coach_id: int) -> bool:
    """Whether this coach ever had a license payment approved.

    The launch price is for a first purchase only, so the answer decides
    whether that row appears on their screen at all.
    """
    return (
        db.query(models.PlanPaymentRequest)
        .filter(
            models.PlanPaymentRequest.user_id == coach_id,
            models.PlanPaymentRequest.plan_id.in_(plans.COACH_PLAN_IDS),
            models.PlanPaymentRequest.status == "approved",
        )
        .first()
        is not None
    )


def _instapay_number(db: Session) -> str:
    return app_settings.raw(db, "PLAN_INSTAPAY_NUMBER").strip()


def _sniff_image(data: bytes) -> Optional[str]:
    """The real type of the file, read from its bytes rather than its name.

    A browser label is a claim; the first bytes of a PNG or a JPEG are not. A
    file that is neither is refused instead of being stored and served back
    with a made-up content type.
    """
    if data.startswith(PNG_MAGIC):
        return "image/png"
    if data.startswith(JPEG_MAGIC):
        return "image/jpeg"
    return None


def _iso(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return clock.to_app_datetime(value).isoformat()
    return str(value)


def _serialize(row: models.PlanPaymentRequest) -> dict:
    return {
        "id": row.id,
        "plan_id": row.plan_id,
        "plan_label": row.plan_label,
        "amount_egp": row.amount_egp,
        "months": row.months,
        "status": row.status,
        "note": row.note,
        "has_proof": bool(row.proof_image),
        "proof_size": row.proof_size,
        "created_at": _iso(row.created_at),
        "reviewed_at": _iso(row.reviewed_at),
        "rejection_reason": row.rejection_reason,
        "starts_at": _iso(row.starts_at),
        "expires_at": _iso(row.expires_at),
    }


def _my_requests(db: Session, user: models.User) -> List[dict]:
    rows = (
        db.query(models.PlanPaymentRequest)
        .filter(models.PlanPaymentRequest.user_id == user.id)
        .order_by(models.PlanPaymentRequest.id.desc())
        .all()
    )
    return [_serialize(row) for row in rows]


def _current_plan(db: Session, user: models.User) -> dict:
    """The plan in force, from the same place every gated endpoint asks."""
    state = entitlements.subscription_state(user)
    plan = _plan((user.subscription_tier or "").strip().lower())
    state["label"] = plan["label"] if plan and state["active"] else state.get("label")
    state["amount_egp"] = plan["amount_egp"] if plan else None
    state["plan_id"] = plan["plan_id"] if plan else None
    state["features"] = entitlements.features_for(user)
    return state


# --- the trainee's side -----------------------------------------------------


@router.get("/payments/plan-offer")
def plan_offer(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Where to send the money, what it costs, and what happened to my last ask."""
    number = _instapay_number(db)
    requests = _my_requests(db, current_user)
    return {
        "instapay_number": number,
        "available": bool(number),
        "message": None if number else NO_NUMBER,
        "currency": "EGP",
        "plans": plan_catalog(),
        "current": _current_plan(db, current_user),
        "requests": requests,
        "pending": next((row for row in requests if row["status"] == "pending"), None),
        "steps": [
            "اختار الباقة اللي عايزها من تحت.",
            "حوّل المبلغ على رقم إنستاباي اللي فوق.",
            "خد سكرين شوت من التحويل باين فيه المبلغ والتاريخ.",
            "ارفع الصورة هنا وابعت الطلب.",
            "نراجع التحويل ونفعّل الباقة، وهيوصلك إشعار في الجرس.",
        ],
    }


@router.get("/payments/plan-requests")
def list_my_plan_requests(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return _my_requests(db, current_user)


@router.post("/payments/plan-requests")
async def submit_plan_request(
    plan_id: str = Form(...),
    note: Optional[str] = Form(None),
    proof: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Records the transfer the trainee says they made. Grants nothing by itself."""
    if not _instapay_number(db):
        raise HTTPException(status_code=503, detail=NO_NUMBER)

    plan = _plan((plan_id or "").strip())
    if plan is None:
        raise HTTPException(status_code=400, detail="اختار باقة من اللي معروضة.")

    pending = (
        db.query(models.PlanPaymentRequest)
        .filter(
            models.PlanPaymentRequest.user_id == current_user.id,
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
        user_id=current_user.id,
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


@router.get("/payments/plan-requests/{request_id}/proof")
def plan_request_proof(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """The screenshot itself, for the person who sent it or an admin."""
    row = db.query(models.PlanPaymentRequest).filter(models.PlanPaymentRequest.id == request_id).first()
    is_admin = bool(getattr(current_user, "is_admin", False))
    # Somebody else's request is answered as missing, not as forbidden: the
    # refusal must not confirm that a proof exists at that number.
    if row is None or (row.user_id != current_user.id and not is_admin):
        raise HTTPException(status_code=404, detail="الطلب ده مش موجود.")
    if not row.proof_image:
        raise HTTPException(status_code=404, detail="مفيش صورة مع الطلب ده.")
    return Response(
        content=row.proof_image,
        media_type=row.proof_mime or "application/octet-stream",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'inline; filename="proof-{row.id}"',
        },
    )


# --- the owner's side -------------------------------------------------------


def _admin_row(db: Session, row: models.PlanPaymentRequest, users: dict, admins: dict) -> dict:
    user = users.get(row.user_id)
    item = _serialize(row)
    is_coach = plans.is_coach_plan(row.plan_id)
    item.update(
        {
            "kind": "coach_license" if is_coach else "trainee_plan",
            "user_email": user.email if user else None,
            "user_name": (user.full_name if user else None) or None,
            "user_role": (user.role if user else None),
            "user_tier": (user.subscription_tier if user else None) or "free",
            "user_plan_expires_at": str(getattr(user, "plan_expires_at", None)) if user else None,
            # A coach row is read by the owner as "what happens to the license
            # when I press approve", so the license it would land on travels
            # with the row.
            "coach_license_active": bool(user.is_coach_active) if user is not None and user.role == "coach" else None,
            "coach_license_expires_at": (
                str(user.subscription_expires_at)
                if user is not None and user.subscription_expires_at
                else None
            ),
            "reviewed_by_email": admins.get(row.reviewed_by) if row.reviewed_by else None,
        }
    )
    return item


@router.get("/admin/plan-payments")
def list_plan_payments(
    status_filter: str = Query("pending", alias="status"),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """The payments queue: pending first, then the reviewed ones, oldest first."""
    query = db.query(models.PlanPaymentRequest)
    if status_filter and status_filter != "all":
        query = query.filter(models.PlanPaymentRequest.status == status_filter)
    rows = query.order_by(
        (models.PlanPaymentRequest.status != "pending"),
        models.PlanPaymentRequest.id.asc(),
    ).all()

    user_ids = {row.user_id for row in rows}
    users = {
        user.id: user
        for user in db.query(models.User).filter(models.User.id.in_(user_ids)).all()
    } if user_ids else {}
    admin_ids = {row.reviewed_by for row in rows if row.reviewed_by}
    admins = {
        user.id: user.email
        for user in db.query(models.User).filter(models.User.id.in_(admin_ids)).all()
    } if admin_ids else {}

    return [_admin_row(db, row, users, admins) for row in rows]


def _approve_coach_license(db: Session, row: models.PlanPaymentRequest, admin: models.User) -> dict:
    """Approval of a coach license: the only path that turns one on.

    The days come from the plan the coach picked, counted from today when the
    license is not running and from its end when it is, so renewing early never
    burns the days left.
    """
    coach = db.query(models.User).filter(models.User.id == row.user_id).first()
    if coach is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")
    if coach.role != "coach":
        raise HTTPException(status_code=400, detail="الطلب ده مش تابع لحساب كوتش.")

    plan = coach_plan(db, row.plan_id)
    days = plan["days"] if plan else 30
    months = plan["months"] if plan else 1

    today = clock.app_today()
    running = bool(coach.subscription_expires_at and coach.subscription_expires_at >= today)
    start = coach.subscription_expires_at if running else today
    expires = start + timedelta(days=days)

    coach.is_coach_active = True
    coach.subscription_expires_at = expires

    row.status = "approved"
    row.starts_at = start
    row.expires_at = expires
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id

    # The license history is what the owner reads months later, so a paid
    # approval leaves the same kind of row the manual path does.
    db.add(
        models.CoachLicenseLog(
            coach_id=coach.id,
            action="extend" if running else "activate",
            months=months,
            reason=f"موافقة على طلب دفع #{row.id} — {row.plan_label}",
            admin_id=admin.id,
            expires_at=expires,
        )
    )
    db.add(
        _notify(
            coach.id,
            "coach_license_approved",
            f"تم تفعيل رخصة الكوتش لحد {clock.arabic_date(expires)}. تقدر تصدر أكواد لمتدربينك من دلوقتي.",
            f"coach_license_approved:{row.id}",
        )
    )
    db.commit()
    db.refresh(row)
    db.refresh(coach)

    return {
        "kind": "coach_license",
        "request": _serialize(row),
        "is_coach_active": bool(coach.is_coach_active),
        "subscription_expires_at": str(coach.subscription_expires_at),
    }


def _pending_or_404(db: Session, request_id: int) -> models.PlanPaymentRequest:
    row = db.query(models.PlanPaymentRequest).filter(models.PlanPaymentRequest.id == request_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="الطلب مش موجود.")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail="الطلب ده اتراجع خلاص.")
    return row


def _notify(user_id: int, kind: str, body: str, dedupe: str) -> models.CoachMessage:
    """The bell the trainee already has, so nobody has to guess the outcome."""
    now = datetime.utcnow()
    return models.CoachMessage(
        user_id=user_id,
        kind=kind,
        status=notifications.STATUS_SENT,
        body=body,
        reason=kind,
        for_date=clock.app_today(),
        dedupe_key=dedupe,
        scheduled_for=now,
        sent_at=now,
    )


@router.post("/admin/plan-payments/{request_id}/approve")
def approve_plan_payment(
    request_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Turns the plan on for the time the transfer paid for."""
    row = _pending_or_404(db, request_id)
    if plans.is_coach_plan(row.plan_id):
        return _approve_coach_license(db, row, admin)

    user = db.query(models.User).filter(models.User.id == row.user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")

    today = clock.app_today()
    running = bool(user.plan_expires_at and user.plan_expires_at >= today)
    start = user.plan_expires_at if running else today
    months = max(row.months or 1, 1)
    expires = start + timedelta(days=PLAN_DAYS * months)

    user.subscription_tier = row.plan_id
    user.plan_expires_at = expires
    # A trainee's plan also lands in subscription_expires_at, the column the
    # rest of the app already reads. A coach's row there is their license, so
    # their plan (if they ever buy one) stays in plan_expires_at alone.
    if user.role != "coach":
        user.subscription_expires_at = expires

    row.status = "approved"
    row.starts_at = start
    row.expires_at = expires
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id

    db.add(
        models.PlanSubscriptionLog(
            user_id=user.id,
            plan_id=row.plan_id,
            plan_label=row.plan_label,
            action="extend" if running else "activate",
            months=months,
            amount_egp=row.amount_egp,
            reason=f"موافقة على طلب دفع #{row.id} — إنستاباي",
            admin_id=admin.id,
            payment_request_id=row.id,
            starts_at=start,
            expires_at=expires,
        )
    )
    db.add(
        _notify(
            user.id,
            "plan_payment_approved",
            f"تم تفعيل باقة {row.plan_label} لحد {clock.arabic_date(expires)}. استمتع!",
            f"plan_payment_approved:{row.id}",
        )
    )
    db.commit()
    db.refresh(row)
    db.refresh(user)

    return {
        "request": _serialize(row),
        "subscription_tier": user.subscription_tier,
        "plan_expires_at": str(user.plan_expires_at),
    }


@router.post("/admin/plan-payments/{request_id}/reject")
def reject_plan_payment(
    request_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Says no, and says why: the trainee reads the reason in the bell."""
    reason = str((payload or {}).get("reason") or "").strip()
    if len(reason) < 3:
        raise HTTPException(status_code=400, detail="اكتب سبب الرفض، المستخدم هيشوفه.")

    row = _pending_or_404(db, request_id)
    user = db.query(models.User).filter(models.User.id == row.user_id).first()

    row.status = "rejected"
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id
    row.rejection_reason = reason

    if user is not None:
        if plans.is_coach_plan(row.plan_id):
            db.add(
                _notify(
                    user.id,
                    "coach_license_rejected",
                    f"طلب رخصة الكوتش ({row.plan_label}) اترفض. السبب: {reason}. لو في حاجة غلط في التحويل، ارفع صورة تانية.",
                    f"coach_license_rejected:{row.id}",
                )
            )
        else:
            db.add(
                _notify(
                    user.id,
                    "plan_payment_rejected",
                    f"طلب دفع باقة {row.plan_label} اترفض. السبب: {reason}. لو في حاجة غلط في التحويل، ارفع صورة تانية.",
                    f"plan_payment_rejected:{row.id}",
                )
            )
    db.commit()
    db.refresh(row)
    return _serialize(row)

@router.post("/admin/plan-payments/users/{user_id}/cancel")
def cancel_plan(
    user_id: int,
    payload: Optional[dict] = Body(None),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Ends a plan now, by the owner's hand: the account is free again.

    A transfer that was refunded, a plan given by mistake, or a test: the date
    is cleared and the tier is free, and the log says who did it and why. The
    requests already approved stay in the history; this only stops the plan.
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")

    was = (user.subscription_tier or "free").strip().lower()
    reason = str((payload or {}).get("reason") or "").strip() or "إلغاء من صفحة الإدارة"

    user.subscription_tier = "free"
    user.plan_expires_at = None
    # A coach's subscription_expires_at is their license; a trainee's is their
    # plan, and both go back to nothing when the plan is cancelled.
    if user.role != "coach":
        user.subscription_expires_at = None

    db.add(
        models.PlanSubscriptionLog(
            user_id=user.id,
            plan_id=was,
            plan_label=PLAN_LABELS.get(was, was),
            action="cancel",
            months=None,
            amount_egp=None,
            reason=reason,
            admin_id=admin.id,
            payment_request_id=None,
            starts_at=None,
            expires_at=None,
        )
    )
    db.add(
        _notify(
            user.id,
            "plan_cancelled",
            "تم إلغاء الاشتراك. رجعت للباقة المجانية، وتقدر تشترك تاني في أي وقت.",
            f"plan_cancelled:{user.id}:{int(datetime.utcnow().timestamp())}",
        )
    )
    db.commit()
    return {
        "user_id": user.id,
        "subscription_tier": user.subscription_tier,
        "plan_expires_at": None,
    }
