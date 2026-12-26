"""Profile creation for users who signed up through Supabase Auth."""

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from . import models, schemas, auth
from .database import get_db
from . import clock, notifications

router = APIRouter(prefix="/auth", tags=["Supabase Auth"])


@router.post("/profile", response_model=schemas.User)
def create_supabase_profile(
    payload: schemas.ProfileCreate,
    identity: dict = Depends(auth.get_supabase_identity),
    db: Session = Depends(get_db),
):
    """Creates the app profile for a Supabase-authenticated user (idempotent)."""
    email = (identity.get("email") or "").strip().lower()
    sub = identity.get("sub")
    if not email:
        raise HTTPException(status_code=400, detail="The Supabase token carries no email address.")

    existing = auth.resolve_supabase_user(db, identity)
    if existing is not None:
        return existing

    wants_coach = (payload.role or "").strip().lower() == "coach"
    if wants_coach and payload.coach_invite_code and payload.coach_invite_code.strip():
        # An invite code belongs to a trainee joining a coach. Taking one on a
        # coach account would spend a code nobody will ever be trained by.
        raise HTTPException(
            status_code=400,
            detail="كود دعوة الكوتش للمتدربين بس. شيله لو بتسجل حساب كوتش.",
        )

    coach_id = None
    invite = None
    if payload.coach_invite_code and payload.coach_invite_code.strip():
        code_clean = payload.coach_invite_code.strip().upper()
        invite = db.query(models.CoachInvite).filter(
            models.CoachInvite.code == code_clean,
            models.CoachInvite.status == "unused",
        ).first()
        if not invite:
            raise HTTPException(
                status_code=400,
                detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.",
            )
        coach_id = invite.coach_id

    # A coach signs up as a coach. What the license gates is not the account but
    # the work: until a license code is spent the dashboard shows the activation
    # screen and no trainee can be linked.
    role = "coach" if wants_coach else "client"
    user_data = payload.dict(exclude={"coach_invite_code", "role"})

    new_user = models.User(
        email=email,
        supabase_user_id=sub,
        role=role,
        password_hash=None,
        **user_data,
    )
    if coach_id:
        new_user.coach_id = coach_id
        new_user.coach_joined_date = clock.app_today()
        new_user.subscription_expires_at = clock.add_months(clock.app_today(), 1)

    db.add(new_user)
    # Flushed, not committed: the code and the coach's notice are written in the
    # same transaction as the link, so a signup that fails halfway leaves
    # neither a spent code nor a notice claiming someone joined.
    db.flush()

    if invite is not None:
        # Spent on this person, in the same flow that linked them.
        invite.status = "used"
        invite.used_by_user_id = new_user.id
        invite.used_at = datetime.utcnow()
        coach = db.query(models.User).filter(models.User.id == invite.coach_id).first()
        if coach is not None:
            db.add(notifications.trainee_joined_message(coach, new_user, invite.id))

    db.commit()
    db.refresh(new_user)

    return new_user


@router.get("/whoami")
def whoami(user: models.User = Depends(auth.get_current_user)):
    """The role and the admin flag the browser needs to choose a landing screen."""
    return {"role": user.role, "is_admin": bool(user.is_admin)}


@router.get("/email-exists")
def email_exists(email: str, db: Session = Depends(get_db)):
    """Whether an address already has a login or an app profile.

    Used only to tell "no account with this email" apart from "wrong password"
    on the sign-in screen. It answers a yes/no about an address the visitor
    typed, and says nothing else about the account.
    """
    addr = (email or "").strip().lower()
    if not addr:
        return {"registered": False}
    in_auth = db.execute(
        text("select 1 from auth.users where lower(email) = :e limit 1"), {"e": addr}
    ).first()
    if in_auth is not None:
        return {"registered": True}
    in_app = db.query(models.User).filter(func.lower(models.User.email) == addr).first()
    return {"registered": in_app is not None}
