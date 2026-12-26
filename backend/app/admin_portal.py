"""The admin console: real numbers, the queue, every account, every code.

Everything here is behind users.is_admin (or an email on ADMIN_EMAILS, which
sets that flag on first sign-in). Nothing here touches a password.
"""
import csv
import io
import logging
import secrets
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from . import app_settings, clock, models, notifications
from .coach_billing import require_admin
from .database import get_db

router = APIRouter(prefix="/admin", tags=["Admin"])

logger = logging.getLogger(__name__)

# How many days before expiry the coach hears about it.
EXPIRY_WARNING_DAYS = 7


def _coach_emails(db: Session, ids: List[int]) -> dict:
    if not ids:
        return {}
    return {
        user.id: user.email
        for user in db.query(models.User).filter(models.User.id.in_(ids)).all()
    }


# --- overview ---------------------------------------------------------------


@router.get("/overview")
def overview(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    """The numbers the owner wants at a glance, counted from the database."""
    active_coaches = (
        db.query(models.User)
        .filter(
            models.User.role == "coach",
            models.User.is_coach_active.is_(True),
            models.User.is_suspended.is_(False),
        )
        .count()
    )
    inactive_coaches = (
        db.query(models.User)
        .filter(
            models.User.role == "coach",
            models.User.is_coach_active.is_(False),
            models.User.is_suspended.is_(False),
        )
        .count()
    )
    trainees = (
        db.query(models.User)
        .filter(
            models.User.role == "client",
            models.User.is_admin.is_(False),
            models.User.is_suspended.is_(False),
        )
        .count()
    )
    # Two tables carry money: the old coach-activation requests and the live
    # InstaPay requests (trainee plans and coach licenses). The dashboard used
    # to count only the old one, so real payments showed up as zero here while
    # the payments tab listed them.
    pending = (
        db.query(models.CoachPaymentRequest)
        .filter(models.CoachPaymentRequest.status == "pending")
        .count()
        + db.query(models.PlanPaymentRequest)
        .filter(models.PlanPaymentRequest.status == "pending")
        .count()
    )
    approved_total = int(
        db.query(func.coalesce(func.sum(models.CoachPaymentRequest.amount_egp), 0))
        .filter(models.CoachPaymentRequest.status == "approved")
        .scalar()
        or 0
    ) + int(
        db.query(func.coalesce(func.sum(models.PlanPaymentRequest.amount_egp), 0))
        .filter(models.PlanPaymentRequest.status == "approved")
        .scalar()
        or 0
    )
    today = clock.app_today()
    month_start = today.replace(day=1)
    month_start_at = datetime.combine(month_start, datetime.min.time())
    month_rows = (
        db.query(models.CoachPaymentRequest)
        .filter(
            models.CoachPaymentRequest.status == "approved",
            models.CoachPaymentRequest.reviewed_at.isnot(None),
            models.CoachPaymentRequest.reviewed_at >= month_start_at,
        )
        .all()
    )
    month_plan_rows = (
        db.query(models.PlanPaymentRequest)
        .filter(
            models.PlanPaymentRequest.status == "approved",
            models.PlanPaymentRequest.reviewed_at.isnot(None),
            models.PlanPaymentRequest.reviewed_at >= month_start_at,
        )
        .all()
    )
    soon = today + timedelta(days=EXPIRY_WARNING_DAYS)
    expiring = (
        db.query(models.User)
        .filter(
            models.User.role == "coach",
            models.User.is_coach_active.is_(True),
            models.User.subscription_expires_at.isnot(None),
            models.User.subscription_expires_at <= soon,
        )
        .order_by(models.User.subscription_expires_at.asc())
        .all()
    )
    cap = app_settings.as_int(db, "TRAINEE_CAP")
    per_coach = (
        db.query(models.User.coach_id, func.count(models.User.id))
        .filter(models.User.role == "client", models.User.coach_id.isnot(None))
        .group_by(models.User.coach_id)
        .all()
    )
    counts = {coach_id: count for coach_id, count in per_coach}

    return {
        "active_coaches": active_coaches,
        "inactive_coaches": inactive_coaches,
        "trainees": trainees,
        "pending_requests": pending,
        "approved_total_egp": int(approved_total or 0),
        "coach_license_price_egp": app_settings.as_int(db, "PLAN_PRICE_EGP"),
        "launch_price_egp": app_settings.as_int(db, "LAUNCH_PRICE_EGP"),
        "launch_slots": app_settings.as_int(db, "LAUNCH_SLOTS"),
        "trainee_cap": cap,
        "month_revenue_egp": sum(row.amount_egp for row in month_rows)
        + sum(row.amount_egp or 0 for row in month_plan_rows),
        "month_revenue_count": len(month_rows) + len(month_plan_rows),
        "month": month_start.isoformat(),
        "expiring_licenses": [
            {
                "coach_id": coach.id,
                "coach_email": coach.email,
                "coach_name": coach.full_name or None,
                "expires_at": str(coach.subscription_expires_at),
                "days_left": (coach.subscription_expires_at - today).days,
            }
            for coach in expiring
        ],
        "coach_capacity": [
            {
                "coach_id": coach.id,
                "coach_email": coach.email,
                "coach_name": coach.full_name or None,
                "is_coach_active": bool(coach.is_coach_active),
                "trainees": counts.get(coach.id, 0),
                "cap": cap,
                "left": max(cap - counts.get(coach.id, 0), 0),
                "over_cap": counts.get(coach.id, 0) > cap,
            }
            for coach in db.query(models.User).filter(models.User.role == "coach").all()
        ],
    }


# --- the payment queue ------------------------------------------------------


def _request_row(db: Session, row: models.CoachPaymentRequest) -> dict:
    coach = db.query(models.User).filter(models.User.id == row.coach_id).first()
    reviewer = (
        db.query(models.User).filter(models.User.id == row.reviewed_by).first()
        if row.reviewed_by
        else None
    )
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
        "coach_email": coach.email if coach else None,
        "coach_name": (coach.full_name if coach else None) or None,
        "reviewed_by_email": reviewer.email if reviewer else None,
    }


@router.get("/activations")
def list_activations(
    status: str = Query("pending"),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """The queue. Pending first, then the reviewed ones, newest last."""
    query = db.query(models.CoachPaymentRequest)
    if status and status != "all":
        query = query.filter(models.CoachPaymentRequest.status == status)
    rows = query.order_by(
        # pending first, then everything else, each oldest first
        (models.CoachPaymentRequest.status != "pending"),
        models.CoachPaymentRequest.id.asc(),
    ).all()
    return [_request_row(db, row) for row in rows]


# --- accounts ---------------------------------------------------------------


def _signup_dates(db: Session, emails: list) -> dict:
    """Signup dates from the auth table, keyed by lower-cased email.

    users.created_at does not exist in this schema, so the column the admin list
    showed was always empty. auth.users.created_at is the real signup moment.
    """
    wanted = [e for e in {(email or "").strip().lower() for email in emails} if e]
    if not wanted:
        return {}
    try:
        rows = db.execute(
            text("select lower(email) as email, created_at from auth.users where lower(email) = any(:emails)"),
            {"emails": wanted},
        ).fetchall()
    except Exception:
        logger.exception("signup dates could not be read")
        return {}
    return {row[0]: row[1] for row in rows if row[0] and row[1]}


def _user_row(db: Session, user: models.User, coach_emails: dict, signup_dates: dict = None) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.full_name or None,
        "role": user.role,
        "is_coach_active": bool(user.is_coach_active),
        "is_suspended": bool(user.is_suspended),
        "is_admin": bool(user.is_admin),
        "coach_email": coach_emails.get(user.coach_id) if user.coach_id else None,
        # What the cancel button acts on: a paid tier, and the date it ends.
        "subscription_tier": (user.subscription_tier or "free"),
        "plan_expires_at": str(user.plan_expires_at) if getattr(user, "plan_expires_at", None) else None,
        "created_at": (
            clock.to_app_datetime((signup_dates or {}).get((user.email or "").lower())).isoformat()
            if (signup_dates or {}).get((user.email or "").lower())
            else None
        ),
        "last_seen_at": clock.to_app_datetime(user.last_seen_at).isoformat() if user.last_seen_at else None,
    }


@router.get("/users")
def list_users(
    search: str = Query(""),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    query = db.query(models.User)
    needle = (search or "").strip().lower()
    if needle:
        query = query.filter(
            func.lower(models.User.email).contains(needle)
            | func.lower(func.coalesce(models.User.full_name, "")).contains(needle)
        )
    users = query.order_by(models.User.id.desc()).all()
    coach_emails = _coach_emails(db, [user.coach_id for user in users if user.coach_id])
    signup_dates = _signup_dates(db, [user.email for user in users])
    return [_user_row(db, user, coach_emails, signup_dates) for user in users]


class AccountStateIn(BaseModel):
    suspended: bool
    reason: Optional[str] = None


@router.post("/users/{user_id}/state")
def set_account_state(
    user_id: int,
    payload: AccountStateIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Stops or restores an account. It never touches the password."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")
    if user.id == admin.id and payload.suspended:
        raise HTTPException(status_code=400, detail="مش ممكن توقف حسابك انت.")

    user.is_suspended = bool(payload.suspended)
    db.commit()
    db.refresh(user)
    coach_emails = _coach_emails(db, [user.coach_id] if user.coach_id else [])
    return _user_row(db, user, coach_emails, _signup_dates(db, [user.email]))


@router.get("/users.csv")
def export_users(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    """Every account as a CSV the owner can open in Excel."""
    users = db.query(models.User).order_by(models.User.id.asc()).all()
    coach_emails = _coach_emails(db, [user.coach_id for user in users if user.coach_id])

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "الاسم", "الإيميل", "الدور", "مدرب مفعّل", "متدرب مع", "موقوف", "مشرف", "آخر دخول", "تاريخ التسجيل"]
    )
    for user in users:
        row = _user_row(db, user, coach_emails, _signup_dates(db, [user.email]))
        writer.writerow(
            [
                row["id"],
                row["name"] or "",
                row["email"],
                row["role"],
                "نعم" if row["is_coach_active"] else "لأ",
                row["coach_email"] or "",
                "نعم" if row["is_suspended"] else "لأ",
                "نعم" if row["is_admin"] else "لأ",
                row["last_seen_at"] or "",
                row["created_at"] or "",
            ]
        )

    # The BOM keeps Arabic readable when Excel opens the file.
    body = "\ufeff" + buffer.getvalue()
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="apex-fit-users.csv"'},
    )


# --- invite codes -----------------------------------------------------------


@router.get("/invites")
def list_all_invites(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    rows = db.query(models.CoachInvite).order_by(models.CoachInvite.id.desc()).all()
    coaches = _coach_emails(db, [row.coach_id for row in rows])
    used_by = _coach_emails(db, [row.used_by_user_id for row in rows if row.used_by_user_id])
    return [
        {
            "id": row.id,
            "code": row.code,
            "status": row.status,
            "coach_email": coaches.get(row.coach_id),
            "created_at": clock.to_app_datetime(row.created_at).isoformat() if row.created_at else None,
            "used_by_email": used_by.get(row.used_by_user_id) if row.used_by_user_id else None,
            "used_at": clock.to_app_datetime(row.used_at).isoformat() if row.used_at else None,
        }
        for row in rows
    ]


# --- settings ---------------------------------------------------------------


@router.get("/settings")
def read_settings(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    return app_settings.sheet(db)


class SettingsIn(BaseModel):
    values: dict


@router.put("/settings")
def write_settings(
    payload: SettingsIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    try:
        return app_settings.update(db, payload.values, admin.id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# --- the license, by hand ---------------------------------------------------


class LicenseChangeIn(BaseModel):
    action: str  # activate / extend / cancel
    months: Optional[int] = None
    reason: str


@router.post("/coaches/{coach_id}/license")
def change_license(
    coach_id: int,
    payload: LicenseChangeIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Turns a license on, extends it, or takes it away, with a reason kept."""
    reason = (payload.reason or "").strip()
    if len(reason) < 3:
        raise HTTPException(status_code=400, detail="اكتب سبب التغيير، هيتسجل في السجل.")

    coach = db.query(models.User).filter(models.User.id == coach_id).first()
    if coach is None or coach.role != "coach":
        raise HTTPException(status_code=404, detail="المدرب مش موجود.")

    action = (payload.action or "").strip()
    today = clock.app_today()
    months = payload.months

    if action == "cancel":
        coach.is_coach_active = False
        expires_at = coach.subscription_expires_at
    elif action in {"activate", "extend"}:
        if action == "extend":
            if not months or months < 1:
                raise HTTPException(status_code=400, detail="اكتب عدد شهور التمديد.")
        else:
            months = months or 1
        start = (
            coach.subscription_expires_at
            if coach.subscription_expires_at and coach.subscription_expires_at > today
            else today
        )
        coach.is_coach_active = True
        coach.subscription_expires_at = clock.add_months(start, months)
        expires_at = coach.subscription_expires_at
    else:
        raise HTTPException(status_code=400, detail="الإجراء لازم يكون activate أو extend أو cancel.")

    log = models.CoachLicenseLog(
        coach_id=coach.id,
        action=action,
        months=months if action in {"activate", "extend"} else None,
        reason=reason,
        admin_id=admin.id,
        expires_at=expires_at,
    )
    db.add(log)

    if action == "cancel":
        body = "تم إيقاف رخصة المدرب. كلم الدعم لو ده حصل بالغلط."
    else:
        body = f"تم تفعيل رخصة المدرب لحد {expires_at}."
    db.add(
        models.CoachMessage(
            user_id=coach.id,
            kind="coach_license_changed",
            status=notifications.STATUS_SENT,
            body=body,
            reason="coach_license_changed",
            for_date=today,
            scheduled_for=datetime.utcnow(),
            sent_at=datetime.utcnow(),
            dedupe_key=f"coach_license_changed:{coach.id}:{datetime.utcnow().isoformat()}",
        )
    )
    db.commit()
    db.refresh(coach)

    return {
        "coach_id": coach.id,
        "is_coach_active": bool(coach.is_coach_active),
        "subscription_expires_at": str(coach.subscription_expires_at) if coach.subscription_expires_at else None,
        "action": action,
        "reason": reason,
    }


@router.get("/coaches/{coach_id}/license-log")
def license_log(
    coach_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    rows = (
        db.query(models.CoachLicenseLog)
        .filter(models.CoachLicenseLog.coach_id == coach_id)
        .order_by(models.CoachLicenseLog.id.desc())
        .all()
    )
    admins = _coach_emails(db, [row.admin_id for row in rows if row.admin_id])
    return [
        {
            "id": row.id,
            "action": row.action,
            "months": row.months,
            "reason": row.reason,
            "admin_email": admins.get(row.admin_id),
            "created_at": clock.to_app_datetime(row.created_at).isoformat() if row.created_at else None,
            "expires_at": str(row.expires_at) if row.expires_at else None,
        }
        for row in rows
    ]


# --- a message from the admin ----------------------------------------------


class AdminMessageIn(BaseModel):
    body: str


@router.post("/coaches/{coach_id}/message")
def message_coach(
    coach_id: int,
    payload: AdminMessageIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """A note from the owner that lands in the coach's own bell."""
    text = (payload.body or "").strip()
    if len(text) < 2:
        raise HTTPException(status_code=400, detail="اكتب الرسالة الأول.")

    coach = db.query(models.User).filter(models.User.id == coach_id).first()
    if coach is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")

    now = datetime.utcnow()
    db.add(
        models.CoachMessage(
            user_id=coach.id,
            kind="admin_message",
            status=notifications.STATUS_SENT,
            body=text,
            reason="admin_message",
            for_date=clock.app_today(),
            scheduled_for=now,
            sent_at=now,
            dedupe_key=f"admin_message:{coach.id}:{now.isoformat()}",
        )
    )
    db.commit()
    return {"sent": True, "to": coach.email}


class LicenseCodesIn(BaseModel):
    count: int = 1
    plan_months: int = 1
    note: Optional[str] = None


def _license_code_row(row: models.CoachLicenseCode, coach_email: Optional[str]) -> dict:
    return {
        "id": row.id,
        "code": row.code,
        "status": row.status,
        "plan_months": row.plan_months,
        "note": row.note,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "used_at": row.used_at.isoformat() if row.used_at else None,
        "used_by_email": coach_email,
    }


@router.get("/license-codes")
def list_license_codes(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    """Every license code the owner minted, newest first."""
    rows = (
        db.query(models.CoachLicenseCode)
        .order_by(models.CoachLicenseCode.created_at.desc(), models.CoachLicenseCode.id.desc())
        .limit(200)
        .all()
    )
    emails = _coach_emails(db, [row.used_by_coach_id for row in rows if row.used_by_coach_id])
    return [_license_code_row(row, emails.get(row.used_by_coach_id)) for row in rows]


@router.post("/license-codes")
def mint_license_codes(
    payload: LicenseCodesIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Mints license codes for the owner to hand to a coach.

    The code is the license: whoever spends it switches their own account on,
    once. That is why there is no email, no name and no coach id on the row
    until it is used.
    """
    count = max(1, min(int(payload.count or 1), 50))
    months = max(1, min(int(payload.plan_months or 1), 24))

    minted = []
    for _ in range(count):
        while True:
            code = f"APEX-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
            if not db.query(models.CoachLicenseCode).filter(models.CoachLicenseCode.code == code).first():
                break
        row = models.CoachLicenseCode(
            code=code,
            status="unused",
            plan_months=months,
            note=(payload.note or "").strip() or None,
            created_by_admin_id=admin.id,
        )
        db.add(row)
        minted.append(row)
    db.commit()
    for row in minted:
        db.refresh(row)
    return {"minted": [_license_code_row(row, None) for row in minted]}


class CoachRoleIn(BaseModel):
    enabled: bool
    reason: str


@router.post("/users/{user_id}/coach-role")
def set_coach_role(
    user_id: int,
    payload: CoachRoleIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Grants the coach role to a trainee, or takes it back.

    Signing up only creates trainees, so this is how a coach account comes to
    exist. The reason is kept in the license log beside the change, and the
    license itself is still switched on separately.
    """
    reason = (payload.reason or "").strip()
    if len(reason) < 3:
        raise HTTPException(status_code=400, detail="اكتب سبب التغيير، هيتسجل في السجل.")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="الحساب مش موجود.")
    if getattr(user, "is_admin", False):
        raise HTTPException(status_code=400, detail="حساب الإدارة مش بيتحول لكوتش.")

    if payload.enabled:
        user.role = "coach"
        user.coach_joined_date = user.coach_joined_date or clock.app_today()
        action = "grant"
    else:
        linked = db.query(models.User).filter(models.User.coach_id == user.id).count()
        if linked:
            raise HTTPException(
                status_code=400,
                detail="عند الكوتش ده متدربين مرتبطين بيه. انقلهم لكوتش تاني الأول.",
            )
        user.role = "client"
        user.is_coach_active = False
        action = "revoke"

    db.add(
        models.CoachLicenseLog(
            coach_id=user.id,
            action=action,
            months=None,
            reason=reason,
            admin_id=admin.id,
            expires_at=user.subscription_expires_at,
        )
    )
    db.commit()
    db.refresh(user)
    return {
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "is_coach_active": bool(user.is_coach_active),
        "action": action,
        "reason": reason,
    }
