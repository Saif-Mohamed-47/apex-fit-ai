"""What the coach says on its own: a nudge, a comeback, and never at night.

Every sentence is built from the user's own day: the calories still left, the
split they train today, how long they have been away. Nothing is a fixed
sentence with a made-up number in it.

Three rules, and they are deliberately few:

* nothing logged to eat after MEAL_CHECK_AFTER_HOUR -> one nudge with what is left
* a training day with no set logged after WORKOUT_CHECK_AFTER_HOUR -> one nudge
* COMEBACK_AFTER_DAYS of silence -> one message back, not a chain of them

And three limits that outrank them: one message a day, nothing between
QUIET_START_HOUR and QUIET_END_HOUR, and a user who asked to be left alone is
never written to again.
"""
import json
import logging
import os
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from . import auth, clock, models, workout
from .targets import daily_targets
from .database import get_db
from .nutrition_parse import normalize

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["Coach Messages"])


# --- the rules --------------------------------------------------------------

NOTIFICATION_RULES = {
    # Nothing arrives while the user is asleep: 22:00 to 08:00 local.
    "quiet_start_hour": 22,
    "quiet_end_hour": 8,
    # However many rules want to speak, the user hears from the coach once a day.
    "max_messages_per_day": 1,
    # "You did not log your food today", after this hour.
    "meal_check_after_hour": 20,
    # "Today is a training day and nothing is logged", after this hour.
    "workout_check_after_hour": 19,
    # This many days without a single entry gets one message back.
    "comeback_after_days": 3,
}

# Python weekday numbers, Saturday first: the Egyptian week starts on Saturday.
SATURDAY, SUNDAY, MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY = 5, 6, 0, 1, 2, 3, 4

# Which days a plan trains on, spread from Saturday. A user with no days set
# trains on none of them, so they get no workout nudge rather than a guess.
TRAINING_DAY_PATTERN = {
    0: (),
    1: (SATURDAY,),
    2: (SATURDAY, WEDNESDAY),
    3: (SATURDAY, MONDAY, WEDNESDAY),
    4: (SATURDAY, MONDAY, WEDNESDAY, THURSDAY),
    5: (SATURDAY, SUNDAY, MONDAY, WEDNESDAY, THURSDAY),
    6: (SATURDAY, SUNDAY, MONDAY, TUESDAY, WEDNESDAY, THURSDAY),
    7: (SATURDAY, SUNDAY, MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY),
}

KIND_MEAL = "meal_missing"
KIND_WORKOUT = "workout_missing"
KIND_COMEBACK = "comeback"

# When two rules fire on the same day, the one that knows the user best wins.
PRIORITY = {KIND_COMEBACK: 0, KIND_WORKOUT: 1, KIND_MEAL: 2}

STATUS_PENDING = "pending"
STATUS_SENT = "sent"
STATUS_CANCELLED = "cancelled"


def trainee_joined_message(
    coach: models.User, trainee: models.User, invite_id: int
) -> models.CoachMessage:
    """The coach's notice that one of their codes just brought someone in.

    Built here so the row is shaped like everything else the bell shows: sent,
    dated today, unread. The caller adds it to the same transaction that links
    the trainee, so a join that rolls back leaves no notice claiming it
    happened. The code's id keys it, so two trainees never collapse into one.
    """
    name = (trainee.full_name or "").strip() or trainee.email
    now = datetime.utcnow()
    return models.CoachMessage(
        user_id=coach.id,
        kind="trainee_joined",
        status=STATUS_SENT,
        body=f"متدرب جديد انضم: {name}",
        reason="trainee_joined",
        data=json.dumps(
            {"trainee_id": trainee.id, "invite_id": invite_id}, ensure_ascii=False
        ),
        for_date=clock.app_today(),
        scheduled_for=now,
        sent_at=now,
        dedupe_key=f"trainee_joined:{invite_id}",
    )

CANCEL_EXPIRED = "expired"
CANCEL_DAILY_LIMIT = "daily_limit"
CANCEL_OPTED_OUT = "opted_out"

OPT_OUT_REPLY = (
    "تمام، وقفت الرسايل. مش هبعتلك أي تنبيه من عندي تاني. "
    "لو غيرت رأيك قولي «رجّع التنبيهات» وأنا أرجّعها."
)
OPT_IN_REPLY = "رجّعت التنبيهات. هرجع أبعتلك تنبيه واحد بس في اليوم، ومش بالليل."
OPT_IN_ALREADY_REPLY = "التنبيهات شغالة عندك أصلاً، مش محتاجة تترجع."

# How people actually ask to be left alone, folded by normalize() first.
STOP_PHRASES = (
    "بطل تبعتلي", "بلاش تبعتلي", "متعتليش", "متبعتليش", "متعتلي",
    "وقف التنبيهات", "قفل التنبيهات", "بلاش تنبيهات", "بلاش رسايل",
    "مش عايز رسايل", "مش عايزه رسايل", "مش عاوز رسايل", "مش عاوزه رسايل",
    "stop messaging me", "stop sending me", "stop notifications",
)
RESUME_PHRASES = (
    "رجع التنبيهات", "فعل التنبيهات", "شغل التنبيهات", "رجعلي التنبيهات",
    "resume notifications", "start notifications",
)


# --- the clock --------------------------------------------------------------

def local_now(now: Optional[datetime] = None) -> datetime:
    """The moment the rules are judged at, in the app timezone."""
    if now is None:
        return clock.app_now()
    return clock.to_app_datetime(now)


def in_quiet_hours(moment: datetime) -> bool:
    start = NOTIFICATION_RULES["quiet_start_hour"]
    end = NOTIFICATION_RULES["quiet_end_hour"]
    if start == end:
        return False
    if start > end:
        return moment.hour >= start or moment.hour < end
    return start <= moment.hour < end


def next_allowed_time(moment: datetime) -> datetime:
    """When a message held back by quiet hours may be sent."""
    if not in_quiet_hours(moment):
        return moment
    end = NOTIFICATION_RULES["quiet_end_hour"]
    start = moment.replace(hour=end, minute=0, second=0, microsecond=0)
    if moment.hour >= NOTIFICATION_RULES["quiet_start_hour"]:
        start += timedelta(days=1)
    return start


# --- what the user's day looks like ----------------------------------------

def training_weekdays(days_per_week: Optional[int]) -> Tuple[int, ...]:
    try:
        days = int(days_per_week or 0)
    except (TypeError, ValueError):
        return ()
    return TRAINING_DAY_PATTERN.get(max(0, min(7, days)), ())


def is_training_day(user: models.User, day: date) -> bool:
    return day.weekday() in training_weekdays(getattr(user, "days_per_week", None))


def meals_logged(db: Session, user_id: int, day: date) -> int:
    return db.query(models.Meal).filter(
        models.Meal.user_id == user_id, models.Meal.date == day
    ).count()


def eaten_kcal(db: Session, user_id: int, day: date) -> float:
    total = db.query(func.coalesce(func.sum(models.Meal.calories), 0)).filter(
        models.Meal.user_id == user_id, models.Meal.date == day
    ).scalar()
    return float(total or 0)


def workout_logged(db: Session, user_id: int, day: date) -> bool:
    start, end = clock.app_day_bounds_utc(day)
    return db.query(models.WorkoutLog).filter(
        models.WorkoutLog.user_id == user_id,
        models.WorkoutLog.logged_at >= start,
        models.WorkoutLog.logged_at < end,
    ).count() > 0


def last_activity_date(db: Session, user_id: int, today: date) -> Optional[date]:
    """The last day the user put anything into the app, or None if never."""
    days: List[date] = []

    meal_day = db.query(func.max(models.Meal.date)).filter(models.Meal.user_id == user_id).scalar()
    if meal_day:
        days.append(meal_day)

    for model in (models.WorkoutLog, models.CheckIn):
        moment = db.query(func.max(model.logged_at)).filter(model.user_id == user_id).scalar()
        if moment:
            days.append(clock.to_app_date(moment))

    weighed = db.query(func.max(models.WeightEntry.measured_on)).filter(
        models.WeightEntry.user_id == user_id
    ).scalar()
    if weighed:
        days.append(weighed)

    if not days:
        return None
    return max(day for day in days if day <= today) if any(day <= today for day in days) else None


def split_name(user: models.User) -> Optional[str]:
    try:
        recommendation = workout.get_workout_recommendation(
            user.training_experience_months, user.days_per_week or 0, getattr(user, "gender", "male")
        )
    except (TypeError, ValueError) as exc:
        logger.warning("no split for user %s: %s", user.id, exc)
        return None
    return recommendation.get("split")


# --- what the coach says ----------------------------------------------------

def meal_message(remaining_kcal: float, target_kcal: float) -> str:
    left = int(round(max(remaining_kcal, 0)))
    target = int(round(target_kcal))
    return (
        f"انت مسجلتش أكلك النهاردة، وفاضلك {left} سعرة من هدف {target}. "
        "اكتبلي أكلت إيه وأنا أحسبه وأقولك الباقي."
    )


def workout_message(split: Optional[str]) -> str:
    day = f"تمرين {split}" if split else "تمرين"
    return (
        f"النهاردة يوم {day} ومفيش ولا سيت متسجل. "
        "لو لسه رايح الجيم ابدأ، ولو الدنيا زحمة قولي وأنا أظبط اليوم على اللي تقدر عليه."
    )


def comeback_message(days_away: int) -> str:
    return (
        f"بقالك {days_away} أيام من غير أي تسجيل. مش لازم تبدأ من الأول: "
        "سجّل أكلك النهاردة ولو تمرينة واحدة، وأنا مكمّل معاك."
    )


# --- the rules firing -------------------------------------------------------

def _fired_rules(db: Session, user: models.User, moment: datetime) -> List[Dict[str, Any]]:
    """Which messages this user's day earns, most informed first."""
    today = moment.date()
    fired: List[Dict[str, Any]] = []

    last = last_activity_date(db, user.id, today)
    if last is not None:
        days_away = (today - last).days
        if days_away >= NOTIFICATION_RULES["comeback_after_days"]:
            fired.append({
                "kind": KIND_COMEBACK,
                "body": comeback_message(days_away),
                "reason": "silent_days",
                "key": f"{KIND_COMEBACK}:{last.isoformat()}",
                "data": {"days_away": days_away, "last_activity": last.isoformat()},
            })

    if (
        moment.hour >= NOTIFICATION_RULES["workout_check_after_hour"]
        and is_training_day(user, today)
        and not workout_logged(db, user.id, today)
    ):
        split = split_name(user)
        fired.append({
            "kind": KIND_WORKOUT,
            "body": workout_message(split),
            "reason": "training_day_without_a_set",
            "key": f"{KIND_WORKOUT}:{today.isoformat()}",
            "data": {"date": today.isoformat(), "split": split},
        })

    if moment.hour >= NOTIFICATION_RULES["meal_check_after_hour"] and not meals_logged(db, user.id, today):
        targets = daily_targets(db, user)
        if targets is None:
            logger.info("meal nudge skipped for user %s: no targets", user.id)
        else:
            eaten = eaten_kcal(db, user.id, today)
            remaining = targets["kcal"] - eaten
            fired.append({
                "kind": KIND_MEAL,
                "body": meal_message(remaining, targets["kcal"]),
                "reason": "no_food_logged",
                "key": f"{KIND_MEAL}:{today.isoformat()}",
                "data": {
                    "date": today.isoformat(),
                    "target_kcal": round(targets["kcal"], 1),
                    "eaten_kcal": round(eaten, 1),
                    "remaining_kcal": round(remaining, 1),
                },
            })

    return fired


def _used_keys(db: Session, user_id: int) -> set:
    """Keys this user has already used.

    Every key carries its own scope (a day, or one stretch of silence), so a
    global check is what stops a second message for the same reason.
    """
    rows = db.query(models.CoachMessage.dedupe_key).filter(
        models.CoachMessage.user_id == user_id,
    ).all()
    return {row[0] for row in rows}


def evaluate(db: Session, now: Optional[datetime] = None) -> List[models.CoachMessage]:
    """Creates the messages this moment earns. Sending is deliver()'s job."""
    moment = local_now(now)
    today = moment.date()
    created: List[models.CoachMessage] = []

    users = db.query(models.User).filter(
        or_(models.User.role.is_(None), models.User.role != "coach")
    ).all()

    for user in users:
        if user.coach_notifications_opted_out_at is not None:
            continue
        existing = _used_keys(db, user.id)
        for rule in _fired_rules(db, user, moment):
            if rule["key"] in existing:
                continue
            message = models.CoachMessage(
                user_id=user.id,
                kind=rule["kind"],
                status=STATUS_PENDING,
                body=rule["body"],
                reason=rule["reason"],
                data=json.dumps(rule["data"], ensure_ascii=False),
                for_date=today,
                scheduled_for=datetime.utcnow(),
                dedupe_key=rule["key"],
            )
            db.add(message)
            created.append(message)
            existing.add(rule["key"])

    db.commit()
    for message in created:
        db.refresh(message)
    return created


def deliver(db: Session, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Sends what may be sent now, and cancels what no longer should be.

    The daily limit is counted per user: one person's message is not another
    person's reason to stay quiet.
    """
    moment = local_now(now)
    today = moment.date()
    sent: List[models.CoachMessage] = []
    cancelled: List[models.CoachMessage] = []

    stale = db.query(models.CoachMessage).filter(
        models.CoachMessage.status == STATUS_PENDING,
        models.CoachMessage.for_date < today,
    ).all()
    for message in stale:
        message.status = STATUS_CANCELLED
        message.cancelled_reason = CANCEL_EXPIRED
        cancelled.append(message)

    if in_quiet_hours(moment):
        db.commit()
        return {"sent": [], "cancelled": cancelled, "quiet_hours": True}

    pending = db.query(models.CoachMessage).filter(
        models.CoachMessage.status == STATUS_PENDING,
        models.CoachMessage.for_date == today,
    ).order_by(models.CoachMessage.id.asc()).all()

    by_user: Dict[int, List[models.CoachMessage]] = {}
    for message in pending:
        by_user.setdefault(message.user_id, []).append(message)

    for user_id, messages in by_user.items():
        already_sent = db.query(models.CoachMessage).filter(
            models.CoachMessage.user_id == user_id,
            models.CoachMessage.status == STATUS_SENT,
            models.CoachMessage.for_date == today,
        ).count()
        room = NOTIFICATION_RULES["max_messages_per_day"] - already_sent

        messages.sort(key=lambda message: (PRIORITY.get(message.kind, 99), message.id or 0))
        for message in messages:
            if room <= 0:
                message.status = STATUS_CANCELLED
                message.cancelled_reason = CANCEL_DAILY_LIMIT
                cancelled.append(message)
                continue
            message.status = STATUS_SENT
            message.sent_at = datetime.utcnow()
            sent.append(message)
            room -= 1

    db.commit()
    return {"sent": sent, "cancelled": cancelled, "quiet_hours": False}


# How many days before the license ends the coach hears about it.
LICENSE_WARNING_DAYS = 7


def coach_license_notices(db: Session, now: Optional[datetime] = None) -> List[models.CoachMessage]:
    """One reminder a day for a coach whose license ends within a week.

    Its own rule rather than part of `evaluate`: a license reminder is about the
    coach's account, not about the trainee's meals and workouts, and it should
    not be cancelled by the once-a-day limit on coaching messages.
    """
    moment = now or clock.app_now()
    today = moment.date()
    soon = today + timedelta(days=LICENSE_WARNING_DAYS)
    coaches = (
        db.query(models.User)
        .filter(
            models.User.role == "coach",
            models.User.is_coach_active.is_(True),
            models.User.subscription_expires_at.isnot(None),
            models.User.subscription_expires_at <= soon,
        )
        .all()
    )

    created: List[models.CoachMessage] = []
    for coach in coaches:
        key = f"license_expiring:{coach.id}:{today.isoformat()}"
        already = (
            db.query(models.CoachMessage)
            .filter(
                models.CoachMessage.user_id == coach.id,
                models.CoachMessage.dedupe_key == key,
            )
            .first()
        )
        if already is not None:
            continue
        days = (coach.subscription_expires_at - today).days
        created.append(
            models.CoachMessage(
                user_id=coach.id,
                kind="license_expiring",
                status=STATUS_SENT,
                body=f"رخصتك بتنتهي بعد {days} يوم ({coach.subscription_expires_at}). جددها عشان أكوادك تفضل شغالة.",
                reason="license_expiring",
                for_date=today,
                scheduled_for=moment,
                sent_at=moment,
                dedupe_key=key,
            )
        )
    if created:
        for message in created:
            db.add(message)
        db.commit()
    return created


def run(db: Session, now: Optional[datetime] = None) -> Dict[str, Any]:
    """One scheduler tick: decide, then send what is allowed."""
    created = evaluate(db, now)
    created = created + coach_license_notices(db, now)
    result = deliver(db, now)
    result["created"] = created
    return result


# --- the user's own switch --------------------------------------------------

def opt_out(db: Session, user: models.User) -> int:
    """Stops every coach message for this user and drops what was queued."""
    user.coach_notifications_opted_out_at = datetime.utcnow()
    pending = db.query(models.CoachMessage).filter(
        models.CoachMessage.user_id == user.id,
        models.CoachMessage.status == STATUS_PENDING,
    ).all()
    for message in pending:
        message.status = STATUS_CANCELLED
        message.cancelled_reason = CANCEL_OPTED_OUT
    db.commit()
    return len(pending)


def opt_in(db: Session, user: models.User) -> None:
    user.coach_notifications_opted_out_at = None
    db.commit()


def detect_opt_out(text: Any) -> bool:
    folded = normalize(text)
    return any(normalize(phrase) in folded for phrase in STOP_PHRASES)


def detect_opt_in(text: Any) -> bool:
    folded = normalize(text)
    return any(normalize(phrase) in folded for phrase in RESUME_PHRASES)


def handle_control_phrase(db: Session, user: models.User, text: Any) -> Optional[str]:
    """"بطّل تبعتلي" has to work before any model is called, and for good."""
    if detect_opt_out(text):
        if user.coach_notifications_opted_out_at is None:
            opt_out(db, user)
        return OPT_OUT_REPLY
    if detect_opt_in(text):
        if user.coach_notifications_opted_out_at is not None:
            opt_in(db, user)
            return OPT_IN_REPLY
        return OPT_IN_ALREADY_REPLY
    return None


# --- what the API returns ---------------------------------------------------

def message_data(message: models.CoachMessage) -> Dict[str, Any]:
    """The message's payload as an object, whatever the row holds.

    The column is text, so one row written by an older path (or by hand) with
    something that is not JSON would raise inside the feed and take the whole
    screen down. A row we cannot read is served as an empty object and logged,
    so the rest of the feed still arrives and the bad row is findable.
    """
    raw = message.data
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        logger.warning(
            "coach message %s has data that is not JSON; serving an empty object: %r",
            message.id,
            str(raw)[:120],
        )
        return {}
    if not isinstance(value, dict):
        logger.warning(
            "coach message %s has JSON data that is not an object; serving an empty object",
            message.id,
        )
        return {}
    return value


def serialize(message: models.CoachMessage) -> Dict[str, Any]:
    return {
        "id": message.id,
        "kind": message.kind,
        "status": message.status,
        "body": message.body,
        "reason": message.reason,
        "for_date": message.for_date.isoformat() if message.for_date else None,
        "scheduled_for": clock.to_app_datetime(message.scheduled_for).isoformat()
        if message.scheduled_for else None,
        "sent_at": clock.to_app_datetime(message.sent_at).isoformat() if message.sent_at else None,
        "read_at": clock.to_app_datetime(message.read_at).isoformat() if message.read_at else None,
        "cancelled_reason": message.cancelled_reason,
        "data": message_data(message),
    }


@router.get("/")
def list_messages(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """The user's own feed: what the coach sent, and the switch to stop it."""
    messages = (
        db.query(models.CoachMessage)
        .filter(models.CoachMessage.user_id == current_user.id)
        .order_by(models.CoachMessage.id.desc())
        .limit(limit)
        .all()
    )
    moment = clock.app_now()
    today = moment.date()
    sent_today = db.query(models.CoachMessage).filter(
        models.CoachMessage.user_id == current_user.id,
        models.CoachMessage.status == STATUS_SENT,
        models.CoachMessage.for_date == today,
    ).count()
    unread_count = db.query(models.CoachMessage).filter(
        models.CoachMessage.user_id == current_user.id,
        models.CoachMessage.read_at.is_(None),
    ).count()
    return {
        "enabled": current_user.coach_notifications_opted_out_at is None,
        "today": today.isoformat(),
        "now": moment.isoformat(),
        "quiet_hours": {
            "start_hour": NOTIFICATION_RULES["quiet_start_hour"],
            "end_hour": NOTIFICATION_RULES["quiet_end_hour"],
        },
        "quiet_now": in_quiet_hours(moment),
        "next_allowed_at": next_allowed_time(moment).isoformat(),
        "max_per_day": NOTIFICATION_RULES["max_messages_per_day"],
        "sent_today": sent_today,
        "unread_count": unread_count,
        "count": len(messages),
        "messages": [serialize(message) for message in messages],
    }


class ReadRequest(BaseModel):
    """Which messages the user just looked at. `null` means all of them."""

    ids: Optional[List[int]] = None


@router.post("/read")
def mark_read(
    payload: ReadRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Marks the user's own messages as read and answers with what is left."""
    query = db.query(models.CoachMessage).filter(
        models.CoachMessage.user_id == current_user.id,
        models.CoachMessage.read_at.is_(None),
    )
    if payload.ids is not None:
        if not payload.ids:
            # An empty list is "nothing", not "everything".
            return {"unread_count": _unread_count(db, current_user.id), "marked": 0}
        query = query.filter(models.CoachMessage.id.in_(payload.ids))

    marked = query.update({models.CoachMessage.read_at: clock.app_now()}, synchronize_session=False)
    db.commit()
    return {"unread_count": _unread_count(db, current_user.id), "marked": marked}


def _unread_count(db: Session, user_id: int) -> int:
    return db.query(models.CoachMessage).filter(
        models.CoachMessage.user_id == user_id,
        models.CoachMessage.read_at.is_(None),
    ).count()


@router.post("/opt-out")
def stop_messages(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    cancelled = opt_out(db, current_user)
    return {"enabled": False, "cancelled": cancelled, "message": OPT_OUT_REPLY}


@router.post("/opt-in")
def resume_messages(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    opt_in(db, current_user)
    return {"enabled": True, "message": OPT_IN_REPLY}


def require_run_token(x_notifications_token: Optional[str] = Header(None)):
    """The scheduler's own door: only a caller holding the shared token gets in."""
    expected = os.getenv("NOTIFICATIONS_RUN_TOKEN")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Notifications are not configured on this server: NOTIFICATIONS_RUN_TOKEN is unset.",
        )
    if not x_notifications_token or not secrets.compare_digest(x_notifications_token, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bad notifications runner token.",
        )


@router.post("/run", dependencies=[Depends(require_run_token)])
def run_now(db: Session = Depends(get_db)):
    """Called by the scheduler. Safe to call as often as you like."""
    result = run(db)
    return {
        "created": [serialize(message) for message in result["created"]],
        "sent": [serialize(message) for message in result["sent"]],
        "cancelled": [serialize(message) for message in result["cancelled"]],
        "quiet_hours": result["quiet_hours"],
    }
