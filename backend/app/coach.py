import json
import logging
import secrets
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from . import app_settings, models, schemas, database, auth
from . import clock

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/coach", tags=["Coach Portal"])


def get_current_coach(current_user: models.User = Depends(auth.get_current_user)) -> models.User:
    if current_user.role != "coach":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="الصفحة دي لحسابات الكوتش بس."
        )
    return current_user

@router.api_route("/invite-code", methods=["GET", "POST"])
def get_or_generate_invite_code(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach)
):
    if coach.invite_code:
        return {"invite_code": coach.invite_code, "is_active": True}

    if not coach.is_coach_active:
        return {
            "invite_code": None,
            "is_active": False,
            "message": "يتطلب تفعيل اشتراك ورخصة المدرب لإصدار كود المتدربين الخاص بك."
        }

    while True:
        code = f"COACH-{secrets.token_hex(4).upper()}"
        existing = db.query(models.User).filter(models.User.invite_code == code).first()
        if not existing:
            break
    coach.invite_code = code
    db.commit()
    db.refresh(coach)
    return {"invite_code": coach.invite_code, "is_active": True}

def _new_invite_code(db: Session) -> str:
    """A code nobody else holds, in the same shape the old one had."""
    while True:
        code = f"COACH-{secrets.token_hex(4).upper()}"
        if not db.query(models.CoachInvite).filter(models.CoachInvite.code == code).first():
            return code


def _new_license_code(db: Session) -> str:
    """A license code nobody has held before, short enough to type by hand."""
    while True:
        code = f"APEX-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        if not db.query(models.CoachLicenseCode).filter(models.CoachLicenseCode.code == code).first():
            return code


def last_activity_on(db: Session, user_id: int) -> Optional[date]:
    """The most recent day the trainee did anything the coach can see.

    Training, a meal, or a check-in all count; a card that says "no activity"
    when the person logged lunch is a card the coach stops trusting.
    """
    days = []
    last_log = (
        db.query(func.max(models.WorkoutLog.logged_at))
        .filter(models.WorkoutLog.user_id == user_id)
        .scalar()
    )
    if last_log is not None:
        days.append(clock.to_app_date(last_log))
    last_check = (
        db.query(func.max(models.CheckIn.logged_at))
        .filter(models.CheckIn.user_id == user_id)
        .scalar()
    )
    if last_check is not None:
        days.append(clock.to_app_date(last_check))
    last_meal = db.query(func.max(models.Meal.date)).filter(models.Meal.user_id == user_id).scalar()
    if last_meal is not None:
        days.append(last_meal)
    return max(days) if days else None


@router.post("/invites", response_model=schemas.CoachInviteOut)
def create_coach_invite(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Issues one code for one trainee.

    Codes are a paid feature, so an inactive license cannot mint them. Each code
    is single use, which is what makes the coach's list mean something.
    """
    if not coach.is_coach_active:
        raise HTTPException(
            status_code=403,
            detail="إصدار كود متدرب محتاج رخصة مدرب مفعّلة.",
        )

    cap = app_settings.as_int(db, "TRAINEE_CAP")
    used = (
        db.query(models.User)
        .filter(models.User.coach_id == coach.id, models.User.role == "client")
        .count()
    )
    if cap and used >= cap:
        raise HTTPException(
            status_code=403,
            detail=f"وصلت لحد الخطة: {cap} متدرب. مش هينفع تصدر كود جديد غير لما يفضل مكان.",
        )

    invite = models.CoachInvite(
        coach_id=coach.id,
        code=_new_invite_code(db),
        status="unused",
        created_by=coach.id,
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return schemas.CoachInviteOut(
        id=invite.id, code=invite.code, status=invite.status, created_at=invite.created_at
    )


@router.get("/invites", response_model=List[schemas.CoachInviteOut])
def list_coach_invites(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    invites = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.coach_id == coach.id)
        .order_by(models.CoachInvite.created_at.desc())
        .all()
    )
    used_by = {
        user.id: user.email
        for user in db.query(models.User)
        .filter(models.User.id.in_([i.used_by_user_id for i in invites if i.used_by_user_id]))
        .all()
    }
    return [
        schemas.CoachInviteOut(
            id=i.id,
            code=i.code,
            status=i.status,
            created_at=i.created_at,
            used_at=i.used_at,
            used_by_email=used_by.get(i.used_by_user_id),
        )
        for i in invites
    ]


@router.post("/invites/{invite_id}/revoke", response_model=schemas.CoachInviteOut)
def revoke_coach_invite(
    invite_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    invite = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.id == invite_id, models.CoachInvite.coach_id == coach.id)
        .first()
    )
    if invite is None:
        raise HTTPException(status_code=404, detail="الكود مش موجود في قايمتك.")
    if invite.status == "used":
        # Revoking a used code would leave the trainee linked to a code that
        # claims it never happened.
        raise HTTPException(status_code=400, detail="الكود ده اتستخدم خلاص، مش هينفع يتلغي.")
    invite.status = "revoked"
    db.commit()
    db.refresh(invite)
    return schemas.CoachInviteOut(id=invite.id, code=invite.code, status=invite.status, created_at=invite.created_at)


@router.post("/join")
def join_coach(
    payload: schemas.CoachJoinRequest,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Lets an existing trainee join a coach with the coach's invite code.

    Onboarding is the only place a code used to fit, so anyone who skipped it
    could never join a coach. The linking rule is the same one signup uses: the
    code belongs to a coach, and the trainee gets that coach for 30 days.
    """
    if current_user.role != "client":
        raise HTTPException(status_code=400, detail="الكود ده للمتدربين بس.")

    if current_user.coach_id:
        # Changing coaches silently is worse than saying no: the old coach keeps
        # seeing a trainee who is no longer theirs.
        raise HTTPException(
            status_code=400,
            detail="إنت متسجل مع مدرب بالفعل. كلم الدعم لتغيير المدرب.",
        )

    code = (payload.code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="اكتب كود المدرب الأول.")

    invite = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.code == code, models.CoachInvite.status == "unused")
        .first()
    )
    if invite is None:
        raise HTTPException(
            status_code=400,
            detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.",
        )

    coach = db.query(models.User).filter(models.User.id == invite.coach_id).first()
    if coach is None:
        raise HTTPException(
            status_code=400,
            detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.",
        )

    # The code is spent in the same transaction that links the trainee, so a
    # code cannot be handed to two people.
    invite.status = "used"
    invite.used_by_user_id = current_user.id
    invite.used_at = datetime.utcnow()

    current_user.coach_id = coach.id
    current_user.coach_joined_date = clock.app_today()
    current_user.subscription_expires_at = clock.add_months(clock.app_today(), 1)
    # The coach hears about it in the same transaction that links the trainee,
    # so a link that fails leaves no notice saying someone joined.
    db.add(notifications.trainee_joined_message(coach, current_user, invite.id))
    db.commit()
    db.refresh(current_user)

    return {
        "message": "تم، إنت مع مدربك دلوقتي.",
        "coach_id": coach.id,
        "coach_name": coach.full_name,
        "subscription_expires_at": str(current_user.subscription_expires_at),
    }


@router.put("/profile")
def update_coach_profile(
    req: schemas.CoachProfileUpdate,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach)
):
    if req.bio is not None:
        coach.coach_bio = req.bio.strip()
    if req.avatar_url is not None:
        coach.coach_avatar_url = req.avatar_url.strip()
    db.commit()
    db.refresh(coach)
    return {"message": "تم تحديث الملف الشخصي للكوتش بنجاح"}

@router.post("/license/redeem")
def redeem_license_code(
    payload: schemas.LicenseRedeemRequest,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Switches the coach license on with a one-time code from the owner.

    The code is spent in the same transaction that turns the license on, so one
    code can never switch on two accounts, and a code that fails leaves nothing
    half-done behind it.
    """
    if coach.is_coach_active:
        raise HTTPException(
            status_code=400,
            detail="رخصتك مفعّلة بالفعل. لو عايز تمدّدها كلّم إدارة أبيكس فيت.",
        )

    code = (payload.code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="اكتب كود الرخصة الأول.")

    row = (
        db.query(models.CoachLicenseCode)
        .filter(models.CoachLicenseCode.code == code)
        .first()
    )
    if row is None or row.status != "unused":
        raise HTTPException(
            status_code=400,
            detail="الكود غلط أو اتستخدم قبل كده. راجع الحروف، ولو لسه مش شغال اطلب كود جديد.",
        )

    months = row.plan_months or 1
    today = clock.app_today()
    expires = clock.add_months(today, months)

    row.status = "used"
    row.used_by_coach_id = coach.id
    row.used_at = datetime.utcnow()

    coach.is_coach_active = True
    coach.coach_joined_date = coach.coach_joined_date or today
    coach.subscription_expires_at = expires

    db.add(
        models.CoachLicenseLog(
            coach_id=coach.id,
            action="activate",
            months=months,
            reason=f"license code {code}",
            admin_id=None,
            expires_at=expires,
        )
    )
    db.commit()
    db.refresh(coach)

    return {
        "activated": True,
        "plan_months": months,
        "expires_at": str(expires),
        "message": "رخصتك اتفعّلت. تقدر تصدر كود متدربين من زرار إضافة متدرب.",
    }


@router.get("/clients", response_model=List[schemas.ClientSummary])
def get_coach_clients(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach)
):
    clients = db.query(models.User).filter(models.User.coach_id == coach.id).all()
    summaries = []
    for client in clients:
        latest_log = (
            db.query(models.WorkoutLog)
            .filter(models.WorkoutLog.user_id == client.id)
            .order_by(models.WorkoutLog.logged_at.desc())
            .first()
        )
        last_date = str(latest_log.logged_at.date()) if latest_log else None

        latest_weight = analytics.latest_weigh_in(db, client.id)
        activity = last_activity_on(db, client.id)

        joined_str = str(client.coach_joined_date) if client.coach_joined_date else str(clock.app_today())
        expiry_str = str(client.subscription_expires_at) if client.subscription_expires_at else str(clock.add_months(clock.app_today(), 1))

        summaries.append(
            schemas.ClientSummary(
                id=client.id,
import logging
import secrets
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from . import app_settings, models, schemas, database, auth
from . import clock

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/coach", tags=["Coach Portal"])


def get_current_coach(current_user: models.User = Depends(auth.get_current_user)) -> models.User:
    if current_user.role != "coach":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="الصفحة دي لحسابات الكوتش بس."
        )
    return current_user


def require_active_coach(coach: models.User = Depends(get_current_coach)) -> models.User:
    """The coach work itself, which an unpaid account never gets to do.

    A coach account without a license can sign in, read its own profile, and
    activate the license. Trainees, their details, and the analytics behind them
    stay shut, so a license that lapses closes the same door it opened. The
    refusal carries a code the screens read, so a locked door never looks like a
    broken session.
    """
    if not coach.is_coach_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "license_required",
                "message": "فعّل رخصة المدرب الأول عشان تفتح متدربينك وتحليلاتهم.",
            },
        )
    return coach


@router.api_route("/invite-code", methods=["GET", "POST"])
def get_or_generate_invite_code(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach)
):
    if coach.invite_code:
        return {"invite_code": coach.invite_code, "is_active": True}

    if not coach.is_coach_active:
        return {
            "invite_code": None,
            "is_active": False,
            "message": "يتطلب تفعيل اشتراك ورخصة المدرب لإصدار كود المتدربين الخاص بك."
        }

    while True:
        code = f"COACH-{secrets.token_hex(4).upper()}"
        existing = db.query(models.User).filter(models.User.invite_code == code).first()
        if not existing:
            break
    coach.invite_code = code
    db.commit()
    db.refresh(coach)
    return {"invite_code": coach.invite_code, "is_active": True}

def _new_invite_code(db: Session) -> str:
    """A code nobody else holds, in the same shape the old one had."""
    while True:
        code = f"COACH-{secrets.token_hex(4).upper()}"
        if not db.query(models.CoachInvite).filter(models.CoachInvite.code == code).first():
            return code


def _new_license_code(db: Session) -> str:
    """A license code nobody has held before, short enough to type by hand."""
    while True:
        code = f"APEX-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        if not db.query(models.CoachLicenseCode).filter(models.CoachLicenseCode.code == code).first():
            return code


def last_activity_on(db: Session, user_id: int) -> Optional[date]:
    """The most recent day the trainee did anything the coach can see.

    Training, a meal, or a check-in all count; a card that says "no activity"
    when the person logged lunch is a card the coach stops trusting.
    """
    days = []
    last_log = (
        db.query(func.max(models.WorkoutLog.logged_at))
        .filter(models.WorkoutLog.user_id == user_id)
        .scalar()
    )
    if last_log is not None:
        days.append(clock.to_app_date(last_log))
    last_check = (
        db.query(func.max(models.CheckIn.logged_at))
        .filter(models.CheckIn.user_id == user_id)
        .scalar()
    )
    if last_check is not None:
        days.append(clock.to_app_date(last_check))
    last_meal = db.query(func.max(models.Meal.date)).filter(models.Meal.user_id == user_id).scalar()
    if last_meal is not None:
        days.append(last_meal)
    return max(days) if days else None


@router.post("/invites", response_model=schemas.CoachInviteOut)
def create_coach_invite(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Issues one code for one trainee.

    Codes are a paid feature, so an inactive license cannot mint them. Each code
    is single use, which is what makes the coach's list mean something.
    """
    if not coach.is_coach_active:
        raise HTTPException(
            status_code=403,
            detail="إصدار كود متدرب محتاج رخصة مدرب مفعّلة.",
        )

    cap = app_settings.as_int(db, "TRAINEE_CAP")
    used = (
        db.query(models.User)
        .filter(models.User.coach_id == coach.id, models.User.role == "client")
        .count()
    )
    if cap and used >= cap:
        raise HTTPException(
            status_code=403,
            detail=f"وصلت لحد الخطة: {cap} متدرب. مش هينفع تصدر كود جديد غير لما يفضل مكان.",
        )

    invite = models.CoachInvite(
        coach_id=coach.id,
        code=_new_invite_code(db),
        status="unused",
        created_by=coach.id,
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return schemas.CoachInviteOut(
        id=invite.id, code=invite.code, status=invite.status, created_at=invite.created_at
    )


@router.get("/invites", response_model=List[schemas.CoachInviteOut])
def list_coach_invites(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    invites = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.coach_id == coach.id)
        .order_by(models.CoachInvite.created_at.desc())
        .all()
    )
    used_by = {
        user.id: user.email
        for user in db.query(models.User)
        .filter(models.User.id.in_([i.used_by_user_id for i in invites if i.used_by_user_id]))
        .all()
    }
    return [
        schemas.CoachInviteOut(
            id=i.id,
            code=i.code,
            status=i.status,
            created_at=i.created_at,
            used_at=i.used_at,
            used_by_email=used_by.get(i.used_by_user_id),
        )
        for i in invites
    ]


@router.post("/invites/{invite_id}/revoke", response_model=schemas.CoachInviteOut)
def revoke_coach_invite(
    invite_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    invite = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.id == invite_id, models.CoachInvite.coach_id == coach.id)
        .first()
    )
    if invite is None:
        raise HTTPException(status_code=404, detail="الكود مش موجود في قايمتك.")
    if invite.status == "used":
        # Revoking a used code would leave the trainee linked to a code that
        # claims it never happened.
        raise HTTPException(status_code=400, detail="الكود ده اتستخدم خلاص، مش هينفع يتلغي.")
    invite.status = "revoked"
    db.commit()
    db.refresh(invite)
    return schemas.CoachInviteOut(id=invite.id, code=invite.code, status=invite.status, created_at=invite.created_at)


@router.post("/join")
def join_coach(
    payload: schemas.CoachJoinRequest,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Lets an existing trainee join a coach with the coach's invite code.

    Onboarding is the only place a code used to fit, so anyone who skipped it
    could never join a coach. The linking rule is the same one signup uses: the
    code belongs to a coach, and the trainee gets that coach for 30 days.
    """
    if current_user.role != "client":
        raise HTTPException(status_code=400, detail="الكود ده للمتدربين بس.")

    if current_user.coach_id:
        # Changing coaches silently is worse than saying no: the old coach keeps
        # seeing a trainee who is no longer theirs.
        raise HTTPException(
            status_code=400,
            detail="إنت متسجل مع مدرب بالفعل. كلم الدعم لتغيير المدرب.",
        )

    code = (payload.code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="اكتب كود المدرب الأول.")

    invite = (
        db.query(models.CoachInvite)
        .filter(models.CoachInvite.code == code, models.CoachInvite.status == "unused")
        .first()
    )
    if invite is None:
        raise HTTPException(
            status_code=400,
            detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.",
        )

    coach = db.query(models.User).filter(models.User.id == invite.coach_id).first()
    if coach is None:
        raise HTTPException(
            status_code=400,
            detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.",
        )

    # The code is spent in the same transaction that links the trainee, so a
    # code cannot be handed to two people.
    invite.status = "used"
    invite.used_by_user_id = current_user.id
    invite.used_at = datetime.utcnow()

    current_user.coach_id = coach.id
    current_user.coach_joined_date = clock.app_today()
    current_user.subscription_expires_at = clock.add_months(clock.app_today(), 1)
    # The coach hears about it in the same transaction that links the trainee,
    # so a link that fails leaves no notice saying someone joined.
    db.add(notifications.trainee_joined_message(coach, current_user, invite.id))
    db.commit()
    db.refresh(current_user)

    return {
        "message": "تم، إنت مع مدربك دلوقتي.",
        "coach_id": coach.id,
        "coach_name": coach.full_name,
        "subscription_expires_at": str(current_user.subscription_expires_at),
    }


@router.put("/profile")
def update_coach_profile(
    req: schemas.CoachProfileUpdate,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach)
):
    if req.bio is not None:
        coach.coach_bio = req.bio.strip()
    if req.avatar_url is not None:
        coach.coach_avatar_url = req.avatar_url.strip()
    db.commit()
    db.refresh(coach)
    return {"message": "تم تحديث الملف الشخصي للكوتش بنجاح"}

@router.post("/license/redeem")
def redeem_license_code(
    payload: schemas.LicenseRedeemRequest,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Switches the coach license on with a one-time code from the owner.

    The code is spent in the same transaction that turns the license on, so one
    code can never switch on two accounts, and a code that fails leaves nothing
    half-done behind it.
    """
    if coach.is_coach_active:
        raise HTTPException(
            status_code=400,
            detail="رخصتك مفعّلة بالفعل. لو عايز تمدّدها كلّم إدارة أبيكس فيت.",
        )

    code = (payload.code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="اكتب كود الرخصة الأول.")

    row = (
        db.query(models.CoachLicenseCode)
        .filter(models.CoachLicenseCode.code == code)
        .first()
    )
    if row is None or row.status != "unused":
        raise HTTPException(
            status_code=400,
            detail="الكود غلط أو اتستخدم قبل كده. راجع الحروف، ولو لسه مش شغال اطلب كود جديد.",
        )

    months = row.plan_months or 1
    today = clock.app_today()
    expires = clock.add_months(today, months)

    row.status = "used"
    row.used_by_coach_id = coach.id
    row.used_at = datetime.utcnow()

    coach.is_coach_active = True
    coach.coach_joined_date = coach.coach_joined_date or today
    coach.subscription_expires_at = expires

    db.add(
        models.CoachLicenseLog(
            coach_id=coach.id,
            action="activate",
            months=months,
            reason=f"license code {code}",
            admin_id=None,
            expires_at=expires,
        )
    )
    db.commit()
    db.refresh(coach)

    return {
        "activated": True,
        "plan_months": months,
        "expires_at": str(expires),
        "message": "رخصتك اتفعّلت. تقدر تصدر كود متدربين من زرار إضافة متدرب.",
    }


@router.post("/step-down")
def step_down_to_client(
    payload: schemas.StepDownRequest = schemas.StepDownRequest(),
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(get_current_coach),
):
    """Turns a coach account back into a trainee account, and leaves nothing behind.

    Someone who picked "coach" by mistake at signup is not stuck with it: the
    account becomes a trainee, the coach fields are cleared, unused invite codes
    are revoked, and any trainee still linked to this coach is unlinked the same
    way removing a trainee works. A coach that already carries trainees has to
    say so explicitly, so nobody drops a roster by accident.
    """
    trainees = (
        db.query(models.User).filter(models.User.coach_id == coach.id).all()
    )
    if trainees and not payload.confirm:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "has_trainees",
                "count": len(trainees),
                "message": "عندك متدربين مرتبطين بيك. حوّل الحساب هيفصلهم عنك — أكّد الأول.",
            },
        )

    for client in trainees:
        client.coach_id = None
        client.coach_joined_date = None
        client.subscription_expires_at = None
        client.custom_calories = None
        client.custom_protein_g = None
        client.custom_carbs_g = None
        client.custom_fat_g = None

    invites = (
        db.query(models.CoachInvite)
        .filter(
            models.CoachInvite.coach_id == coach.id,
            models.CoachInvite.status == "unused",
        )
        .all()
    )
    for invite in invites:
        invite.status = "revoked"

    # A pending transfer for a license that is no longer wanted would otherwise
    # sit in the owner's review queue forever.
    pending = (
        db.query(models.CoachPaymentRequest)
        .filter(
            models.CoachPaymentRequest.coach_id == coach.id,
            models.CoachPaymentRequest.status == "pending",
        )
        .all()
    )
    for row in pending:
        row.status = "rejected"
        row.rejection_reason = "الحساب اتحوّل لمتدرب، فطلب الرخصة اتقفل."
        row.reviewed_at = datetime.utcnow()

    coach.role = "client"
    coach.is_coach_active = False
    coach.invite_code = None
    coach.coach_bio = None
    coach.coach_avatar_url = None
    coach.subscription_expires_at = None
    coach.coach_joined_date = None
    db.commit()
    db.refresh(coach)

    return {
        "role": coach.role,
        "is_coach_active": coach.is_coach_active,
        "unlinked_trainees": len(trainees),
        "revoked_invites": len(invites),
        "cancelled_requests": len(pending),
        "message": "حسابك بقى حساب متدرب. تقدر تدخل على تمرينك وأكلك من دلوقتي.",
    }


@router.get("/clients", response_model=List[schemas.ClientSummary])
def get_coach_clients(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach)
):
    clients = db.query(models.User).filter(models.User.coach_id == coach.id).all()
    summaries = []
    for client in clients:
        latest_log = (
            db.query(models.WorkoutLog)
            .filter(models.WorkoutLog.user_id == client.id)
            .order_by(models.WorkoutLog.logged_at.desc())
            .first()
        )
        last_date = str(latest_log.logged_at.date()) if latest_log else None

        latest_weight = analytics.latest_weigh_in(db, client.id)
        activity = last_activity_on(db, client.id)

        joined_str = str(client.coach_joined_date) if client.coach_joined_date else str(clock.app_today())
        expiry_str = str(client.subscription_expires_at) if client.subscription_expires_at else str(clock.add_months(clock.app_today(), 1))

        summaries.append(
            schemas.ClientSummary(
                id=client.id,
                email=client.email,
                full_name=client.full_name,
                phone_number=client.phone_number,
                goal=client.goal,
                weight_kg=client.weight_kg,
                last_log_date=last_date,
                has_custom_macros=client.custom_calories is not None,
                gender=client.gender or "male",
                joined_date=joined_str,
                subscription_tier=client.subscription_tier or "vip_coach",
                subscription_expires_at=expiry_str,
                duration_days=max((client.subscription_expires_at - clock.app_today()).days, 0)
                if client.subscription_expires_at
                else None,
                last_weight_kg=float(latest_weight.weight_kg) if latest_weight else None,
                last_weight_on=str(latest_weight.measured_on) if latest_weight else None,
                last_activity_on=str(activity) if activity else None,
            )
        )
    return summaries

@router.delete("/clients/{client_id}")
def remove_client(
    client_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach)
):
    client = db.query(models.User).filter(
        models.User.id == client_id,
        models.User.coach_id == coach.id
    ).first()
    if not client:
        raise HTTPException(status_code=404, detail="المتدرب غير موجود في قائمة تدريبك.")

    client.coach_id = None
    client.coach_joined_date = None
    client.subscription_expires_at = None
    client.custom_calories = None
    client.custom_protein_g = None
    client.custom_carbs_g = None
    client.custom_fat_g = None
    db.commit()
    return {"message": "تم إزالة المتدرب من قائمة تدريبك بنجاح.", "client_id": client_id}

@router.post("/clients/{client_id}/note")
def save_client_note(
    client_id: int,
    payload: schemas.CoachNoteRequest,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    """Saves the coach's plan and notes for one trainee.

    The row is per coach and client, so saving twice edits the same note instead
    of piling up versions nobody can tell apart.
    """
    client = db.query(models.User).filter(
        models.User.id == client_id, models.User.coach_id == coach.id
    ).first()
    if not client:
        raise HTTPException(status_code=404, detail="المتدرب مش في قائمة تدريبك.")

    note = (
        db.query(models.CoachNote)
        .filter(models.CoachNote.coach_id == coach.id, models.CoachNote.client_id == client.id)
        .first()
    )
    if note is None:
        note = models.CoachNote(coach_id=coach.id, client_id=client.id)
        db.add(note)
    if payload.plan is not None:
        note.plan = payload.plan.strip() or None
    if payload.note is not None:
        note.note = payload.note.strip() or None
    db.commit()
    db.refresh(note)
    return {
        "message": "تم حفظ ملاحظات المتدرب.",
        "plan": note.plan,
        "note": note.note,
        "updated_at": str(note.updated_at) if note.updated_at else None,
    }


@router.get("/clients/{client_id}")
def get_client_details(
    client_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach)
):
    client = db.query(models.User).filter(models.User.id == client_id, models.User.coach_id == coach.id).first()
    if not client:
        raise HTTPException(status_code=404, detail="المتدرب مش موجود أو مش تابع لك.")

    recent_workouts = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == client.id)
        .order_by(models.WorkoutLog.logged_at.desc())
        .limit(10)
        .all()
    )

    recent_checkins = (
        db.query(models.CheckIn)
        .filter(models.CheckIn.user_id == client.id)
        .order_by(models.CheckIn.logged_at.desc())
        .limit(5)
        .all()
    )

    coach_note = (
        db.query(models.CoachNote)
        .filter(models.CoachNote.coach_id == coach.id, models.CoachNote.client_id == client.id)
        .first()
    )

    # The fortnight the coach actually programs against: what was trained, what
    # was eaten, and how much of the plan was followed. A limit of "last 10
    # rows" answers none of those questions, because ten rows can be one session.
    today = clock.app_today()
    window_start = today - timedelta(days=13)
    start_utc, _ = clock.app_day_bounds_utc(window_start)
    _, end_utc = clock.app_day_bounds_utc(today)

    fortnight_logs = (
        db.query(models.WorkoutLog)
        .filter(
            models.WorkoutLog.user_id == client.id,
            models.WorkoutLog.logged_at >= start_utc,
            models.WorkoutLog.logged_at < end_utc,
        )
        .order_by(models.WorkoutLog.logged_at.desc())
        .all()
    )
    fortnight_meals = (
        db.query(models.Meal)
        .filter(
            models.Meal.user_id == client.id,
            models.Meal.date >= window_start,
            models.Meal.date <= today,
        )
        .order_by(models.Meal.date.desc())
        .all()
    )

    trained_days = {clock.to_app_date(row.logged_at) for row in fortnight_logs}
    planned_sessions = (client.days_per_week or 0) * 2

    sessions: dict = {}
    for row in fortnight_logs:
        day = clock.to_app_date(row.logged_at)
        bucket = sessions.get((day, row.exercise_name))
        if bucket is None:
            bucket = sessions[(day, row.exercise_name)] = {
                "date": str(day),
                "exercise_name": row.exercise_name,
                "sets": 0,
                "best_weight_kg": None,
                "reps": 0,
            }
        bucket["sets"] += 1
        if row.actual_weight_kg is not None and (
            bucket["best_weight_kg"] is None or row.actual_weight_kg > bucket["best_weight_kg"]
        ):
            bucket["best_weight_kg"] = row.actual_weight_kg
        if row.actual_reps:
            bucket["reps"] = max(bucket["reps"], row.actual_reps)

    meal_days: dict = {}
    for meal in fortnight_meals:
        bucket = meal_days.get(meal.date)
        if bucket is None:
            bucket = meal_days[meal.date] = {
                "date": str(meal.date),
                "meals": 0,
                "calories": 0.0,
                "protein_g": 0.0,
                "names": [],
            }
        bucket["meals"] += 1
        bucket["calories"] += float(meal.calories or 0)
        bucket["protein_g"] += float(meal.protein_g or 0)
        if meal.name:
            bucket["names"].append(meal.name)

    return {
        "coach_note": {
            "plan": coach_note.plan if coach_note else None,
            "note": coach_note.note if coach_note else None,
            "updated_at": str(coach_note.updated_at) if coach_note and coach_note.updated_at else None,
        },
        "client": {
            "id": client.id,
            "email": client.email,
            "full_name": client.full_name,
            "phone_number": client.phone_number,
            "gender": client.gender or "male",
            "age": client.age,
            "injuries": client.injuries,
            "available_equipment": client.available_equipment,
            "preferred_days": client.preferred_days,
            "preferred_times": client.preferred_times,
            "avatar_url": client.avatar_url,
            "weight_kg": client.weight_kg,
            "height_cm": client.height_cm,
            "goal": client.goal,
            "activity_level": client.activity_level,
            "training_experience_months": client.training_experience_months,
            "days_per_week": client.days_per_week,
            "custom_macros": {
                "calories": client.custom_calories,
                "protein_g": client.custom_protein_g,
                "carbs_g": client.custom_carbs_g,
                "fat_g": client.custom_fat_g,
            } if client.custom_calories else None
        },
        "recent_workouts": recent_workouts,
        "recent_checkins": recent_checkins,
        "adherence": {
            "window_days": 14,
            "trained_days": len(trained_days),
            "planned_sessions": planned_sessions,
            "ratio": round(len(trained_days) / planned_sessions, 2) if planned_sessions else None,
        },
        "workouts_14d": sorted(sessions.values(), key=lambda row: (row["date"], row["exercise_name"]), reverse=True),
        "meal_days": [meal_days[day] for day in sorted(meal_days.keys(), reverse=True)],
        "weight_series": analytics.weight_series(db, client.id, today),
    }

@router.post("/clients/{client_id}/override-macros")
def override_client_macros(
    client_id: int,
    request: schemas.MacroOverrideRequest,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach)
):
    client = db.query(models.User).filter(models.User.id == client_id, models.User.coach_id == coach.id).first()
    if not client:
        raise HTTPException(status_code=404, detail="المتدرب مش موجود أو مش تابع لك.")

    client.custom_calories = request.custom_calories
    client.custom_protein_g = request.custom_protein_g
    client.custom_carbs_g = request.custom_carbs_g
    client.custom_fat_g = request.custom_fat_g

    db.commit()
    return {"message": "Custom macro plan applied successfully.", "client_id": client_id}

@router.delete("/clients/{client_id}/override-macros")
def reset_client_macros(
    client_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach)
):
    client = db.query(models.User).filter(models.User.id == client_id, models.User.coach_id == coach.id).first()
    if not client:
        raise HTTPException(status_code=404, detail="المتدرب مش موجود أو مش تابع لك.")

    client.custom_calories = None
    client.custom_protein_g = None
    client.custom_carbs_g = None
    client.custom_fat_g = None

    db.commit()
    return {"message": "Reset to automated AI macro calculations.", "client_id": client_id}


# --- what the coach reads and sends ----------------------------------------

from datetime import datetime  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from . import analytics, notifications  # noqa: E402
from .targets import daily_targets  # noqa: E402
from . import workout  # noqa: E402

WEEKDAY_ARABIC = {
    5: "السبت", 6: "الأحد", 0: "الاتنين", 1: "التلات",
    2: "الأربعاء", 3: "الخميس", 4: "الجمعة",
}

NOT_YOUR_CLIENT = "المتدرب ده مش في قائمتك، أو مش موجود."


class SendPlanRequest(BaseModel):
    note: Optional[str] = None


def owned_client(db: Session, coach: models.User, client_id: int) -> models.User:
    """The client, or a 404: one coach never reaches another coach's client."""
    client = db.query(models.User).filter(
        models.User.id == client_id,
        models.User.coach_id == coach.id,
    ).first()
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_YOUR_CLIENT)
    return client


def client_plan(db: Session, client: models.User) -> dict:
    """The plan the coach is sending: the split, the days, the targets."""
    split = None
    try:
        recommendation = workout.get_workout_recommendation(
            client.training_experience_months, client.days_per_week or 0,
            getattr(client, "gender", "male"),
        )
        split = recommendation.get("split")
    except (TypeError, ValueError) as exc:
        logger.warning("no split for client %s: %s", client.id, exc)

    targets = daily_targets(db, client)
    days = notifications.training_weekdays(client.days_per_week)

    return {
        "split": split,
        "days_per_week": client.days_per_week,
        "training_days": [WEEKDAY_ARABIC[day] for day in days],
        "targets": {
            "kcal": round(targets["kcal"], 1),
            "protein_g": round(targets["protein_g"], 1),
            "carbs_g": round(targets["carbs_g"], 1),
            "fat_g": round(targets["fat_g"], 1),
        } if targets else None,
    }


def plan_sentence(plan: dict) -> str:
    parts = ["الكوتش بتاعك بعتلك خطتك"]
    if plan.get("split"):
        parts.append(f"تمرين {plan['split']}")
    if plan.get("training_days"):
        parts.append("أيام " + "، ".join(plan["training_days"]))
    sentence = "، ".join(parts)
    if plan.get("targets"):
        sentence += (
            f". هدفك {int(round(plan['targets']['kcal']))} سعرة و"
            f"{int(round(plan['targets']['protein_g']))} جم بروتين في اليوم"
        )
    return sentence + "."


@router.get("/analytics")
def coach_analytics(
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    """Every client the coach has, with the numbers that say how it is going."""
    today = clock.app_today()
    clients = (
        db.query(models.User)
        .filter(models.User.coach_id == coach.id)
        .order_by(models.User.id.asc())
        .all()
    )
    rows = [analytics.client_analytics(db, client, today) for client in clients]

    # The three numbers a coach checks first, counted here so the screen never
    # has to guess them from a list that might be empty.
    adherence = []
    for client, row in zip(clients, rows):
        planned = client.days_per_week or 0
        if planned:
            adherence.append(min(row["workouts"]["days_trained"] / planned, 1.0))

    summary = {
        "clients": len(rows),
        "active_last_7_days": sum(1 for row in rows if row["workouts"]["days_trained"] > 0),
        "average_adherence": round(sum(adherence) / len(adherence), 2) if adherence else None,
        "workout_window_days": analytics.ANALYTICS["workout_window_days"],
    }

    return {
        "coach_id": coach.id,
        "generated_at": clock.app_now().isoformat(),
        "window": analytics.window_payload(),
        "count": len(clients),
        "summary": summary,
        "clients": rows,
    }


@router.get("/clients/{client_id}/analytics")
def client_analytics(
    client_id: int,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    client = owned_client(db, coach, client_id)
    today = clock.app_today()
    return {
        "coach_id": coach.id,
        "generated_at": clock.app_now().isoformat(),
        "window": analytics.window_payload(),
        **analytics.client_analytics(db, client, today, include_series=True),
    }


@router.post("/clients/{client_id}/send-plan")
def send_plan_to_client(
    client_id: int,
    request: Optional[SendPlanRequest] = None,
    db: Session = Depends(database.get_db),
    coach: models.User = Depends(require_active_coach),
):
    """Sends the client their plan, and leaves it in their own feed."""
    client = owned_client(db, coach, client_id)
    plan = client_plan(db, client)

    note = (request.note or "").strip() if request else ""
    sentence = plan_sentence(plan)
    body = f"{note}\n\n{sentence}" if note else sentence

    sent_at = datetime.utcnow()
    notification = models.CoachMessage(
        user_id=client.id,
        kind="coach_plan",
        status=notifications.STATUS_SENT,
        body=body,
        reason="coach_sent_plan",
        data=json.dumps({"plan": plan, "coach_id": coach.id, "note": note or None}, ensure_ascii=False),
        for_date=clock.app_today(),
        scheduled_for=sent_at,
        sent_at=sent_at,
        dedupe_key=f"coach_plan:{coach.id}:{sent_at.isoformat()}",
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    return {
        "sent": True,
        "client_id": client.id,
        "coach_id": coach.id,
        "sent_at": clock.to_app_datetime(sent_at).isoformat(),
        "notification_id": notification.id,
        "message": body,
        "plan": plan,
    }
