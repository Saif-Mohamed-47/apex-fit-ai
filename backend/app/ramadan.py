"""Ramadan mode: a fasting day's numbers, and a coach that knows it is fasting.

The mode is off until the user turns it on. When it is on, the day's targets are
split over the two meals that carry it (iftar and suhoor) and the window between
them, the coach is told the user is fasting so it stops offering food during the
fast, and training is placed before or after iftar by the user's own choice.

Nothing here invents a time: the user sets suhoor, fajr and iftar, and the fast
length is checked against the bounds below instead of assumed.
"""
import logging
from datetime import datetime, time, timedelta
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import auth, clock, models
from .database import get_db
from .targets import daily_targets

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ramadan", tags=["Ramadan"])


# --- the numbers the split is built on --------------------------------------

RAMADAN_TARGETS = {
    # A fast is broken at iftar, so iftar carries the biggest share of the day.
    "iftar_share": 0.45,
    "suhoor_share": 0.30,
    "between_share": 0.25,
    # A fast shorter than this is not a Ramadan fast, and a longer one means the
    # times are wrong: both are rejected instead of planned around.
    "min_fasting_hours": 8.0,
    "max_fasting_hours": 20.0,
}

DEFAULT_SUHOOR = time(3, 30)
DEFAULT_FAJR = time(4, 0)
DEFAULT_IFTAR = time(18, 0)

TRAINING_BEFORE_IFTAR = "before_iftar"
TRAINING_AFTER_IFTAR = "after_iftar"
TRAINING_CHOICES = (TRAINING_BEFORE_IFTAR, TRAINING_AFTER_IFTAR)

TRAINING_ADVICE = {
    TRAINING_BEFORE_IFTAR: (
        "تمرّن قبل الفطار، وخلي آخر مجموعة قبل الأذان بنص ساعة على الأقل، "
        "وبعد الأذان افطر على تمر وماية قبل الوجبة."
    ),
    TRAINING_AFTER_IFTAR: (
        "تمرّن بعد الفطار بساعتين لتلاتة، وبعد التمرين خد حصة البروتين من وجبة الفطار."
    ),
}

BAD_TIME = "الوقت لازم يكون بالشكل ده: 04:30 (ساعة:دقيقة بنظام 24 ساعة)."
BAD_ORDER = "وقت السحور لازم يكون قبل الفجر، والفجر قبل الفطار."
BAD_FAST = (
    "مدة الصيام اللي طلعت من الأوقات دي مش منطقية. "
    f"لازم تكون بين {RAMADAN_TARGETS['min_fasting_hours']:.0f} و"
    f"{RAMADAN_TARGETS['max_fasting_hours']:.0f} ساعة."
)
BAD_TRAINING = "اختار تمرين قبل الفطار أو بعده."


class RamadanUpdate(BaseModel):
    enabled: bool = True
    fasting: bool = True
    suhoor_time: Optional[str] = None
    fajr_time: Optional[str] = None
    iftar_time: Optional[str] = None
    training_timing: Optional[str] = None


# --- times ------------------------------------------------------------------

def parse_time(value: Any, fallback: time) -> time:
    """Accepts "04:30" (or a real time) and rejects anything else loudly."""
    if value is None or value == "":
        return fallback
    if isinstance(value, time):
        return value
    text = str(value).strip()
    try:
        parsed = time.fromisoformat(text)
    except ValueError:
        raise ValueError(BAD_TIME)
    return parsed.replace(second=0, microsecond=0)


def fasting_hours(fajr: time, iftar: time) -> float:
    start = datetime.combine(datetime(2000, 1, 1).date(), fajr)
    end = datetime.combine(datetime(2000, 1, 1).date(), iftar)
    if end <= start:
        end += timedelta(days=1)
    return (end - start).total_seconds() / 3600.0


def check_times(suhoor: time, fajr: time, iftar: time) -> None:
    """A suhoor after fajr is not a suhoor, and a one-hour fast is not a fast."""
    if not (suhoor <= fajr < iftar):
        raise ValueError(BAD_ORDER)
    hours = fasting_hours(fajr, iftar)
    if not (RAMADAN_TARGETS["min_fasting_hours"] <= hours <= RAMADAN_TARGETS["max_fasting_hours"]):
        raise ValueError(BAD_FAST)


# --- storage ----------------------------------------------------------------

def get_settings(db: Session, user_id: int) -> Optional[models.RamadanSettings]:
    return db.query(models.RamadanSettings).filter(
        models.RamadanSettings.user_id == user_id
    ).first()


def active_settings(db: Session, user_id: int) -> Optional[models.RamadanSettings]:
    """The settings only when the mode is on. Off means off everywhere."""
    settings = get_settings(db, user_id)
    if settings is None or not settings.enabled:
        return None
    return settings


def save_settings(db: Session, user: models.User, update: RamadanUpdate) -> models.RamadanSettings:
    settings = get_settings(db, user.id)
    if settings is None:
        settings = models.RamadanSettings(
            user_id=user.id,
            suhoor_time=DEFAULT_SUHOOR,
            fajr_time=DEFAULT_FAJR,
            iftar_time=DEFAULT_IFTAR,
            training_timing=TRAINING_AFTER_IFTAR,
        )
        db.add(settings)

    try:
        suhoor = parse_time(update.suhoor_time, settings.suhoor_time or DEFAULT_SUHOOR)
        fajr = parse_time(update.fajr_time, settings.fajr_time or DEFAULT_FAJR)
        iftar = parse_time(update.iftar_time, settings.iftar_time or DEFAULT_IFTAR)
        check_times(suhoor, fajr, iftar)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    timing = update.training_timing or settings.training_timing or TRAINING_AFTER_IFTAR
    if timing not in TRAINING_CHOICES:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=BAD_TRAINING)

    settings.enabled = bool(update.enabled)
    settings.fasting = bool(update.fasting)
    settings.suhoor_time = suhoor
    settings.fajr_time = fajr
    settings.iftar_time = iftar
    settings.training_timing = timing
    db.commit()
    db.refresh(settings)
    return settings


# --- the day ----------------------------------------------------------------

def share_of(targets: Dict[str, float], share: float) -> Dict[str, float]:
    return {
        "kcal": round(targets["kcal"] * share, 1),
        "protein_g": round(targets["protein_g"] * share, 1),
        "carbs_g": round(targets["carbs_g"] * share, 1),
        "fat_g": round(targets["fat_g"] * share, 1),
        "share": share,
    }


def meal_plan(targets: Dict[str, float]) -> Dict[str, Any]:
    """The day's targets split over iftar, the window between, and suhoor."""
    plan = {
        "iftar": share_of(targets, RAMADAN_TARGETS["iftar_share"]),
        "between": share_of(targets, RAMADAN_TARGETS["between_share"]),
        "suhoor": share_of(targets, RAMADAN_TARGETS["suhoor_share"]),
    }
    plan["total"] = {
        "kcal": round(targets["kcal"], 1),
        "protein_g": round(targets["protein_g"], 1),
        "carbs_g": round(targets["carbs_g"], 1),
        "fat_g": round(targets["fat_g"], 1),
    }
    return plan


def is_fasting_at(settings: models.RamadanSettings, moment: datetime) -> bool:
    """True between fajr and iftar, on a day the user says they are fasting."""
    if not settings.fasting:
        return False
    now = moment.time()
    return settings.fajr_time <= now < settings.iftar_time


WINDOW_LABELS = {
    "iftar": "الفطار",
    "suhoor": "السحور",
    "fajr": "الفجر (بداية الصيام)",
}


def next_window(settings: models.RamadanSettings, moment: datetime) -> Dict[str, Any]:
    """The next moment of the day that matters, and how long until it."""
    if moment.time() < settings.fajr_time:
        kind, at_time, day_offset = "fajr", settings.fajr_time, 0
    elif moment.time() < settings.iftar_time:
        kind, at_time, day_offset = "iftar", settings.iftar_time, 0
    else:
        kind, at_time, day_offset = "suhoor", settings.suhoor_time, 1

    at = datetime.combine(moment.date() + timedelta(days=day_offset), at_time, tzinfo=moment.tzinfo)
    return {
        "kind": kind,
        "label": WINDOW_LABELS[kind],
        "at": at_time.strftime("%H:%M"),
        "minutes_until": max(int(round((at - moment).total_seconds() / 60.0)), 0),
    }


def day_status(settings: models.RamadanSettings, moment: datetime) -> Dict[str, Any]:
    fasting_now = is_fasting_at(settings, moment)
    if fasting_now:
        iftar_today = datetime.combine(moment.date(), settings.iftar_time, tzinfo=moment.tzinfo)
        hours_to_iftar = round((iftar_today - moment).total_seconds() / 3600.0, 1)
        window = "iftar"
    elif moment.time() < settings.fajr_time:
        hours_to_iftar = None
        window = "suhoor"
    else:
        hours_to_iftar = None
        window = "between"

    return {
        "fasting_today": bool(settings.fasting),
        "fasting_now": fasting_now,
        "can_eat_now": not fasting_now,
        "window": window,
        "hours_to_iftar": hours_to_iftar,
        "suhoor_time": settings.suhoor_time.strftime("%H:%M"),
        "fajr_time": settings.fajr_time.strftime("%H:%M"),
        "iftar_time": settings.iftar_time.strftime("%H:%M"),
        "fasting_hours": round(fasting_hours(settings.fajr_time, settings.iftar_time), 1),
        "training_timing": settings.training_timing,
        "training_advice": TRAINING_ADVICE[settings.training_timing],
        "now": moment.isoformat(),
        "next_window": next_window(settings, moment),
        "food_rule": (
            "مفيش أكل ولا شرب دلوقتي لحد الفطار."
            if fasting_now
            else "تقدر تاكل دلوقتي، وخلي بالك من حصتك."
        ),
    }


def today_payload(db: Session, user: models.User, moment: Optional[datetime] = None) -> Dict[str, Any]:
    """What the app and the coach both read about this user's Ramadan day."""
    settings = active_settings(db, user.id)
    if settings is None:
        return {"enabled": False, "settings": None, "status": None, "plan": None}

    moment = moment or clock.app_now()
    targets = daily_targets(db, user)
    return {
        "enabled": True,
        "settings": {
            "enabled": True,
            "fasting": bool(settings.fasting),
            "suhoor_time": settings.suhoor_time.strftime("%H:%M"),
            "fajr_time": settings.fajr_time.strftime("%H:%M"),
            "iftar_time": settings.iftar_time.strftime("%H:%M"),
            "training_timing": settings.training_timing,
        },
        "status": day_status(settings, moment),
        "plan": meal_plan(targets) if targets else None,
        "today": moment.date().isoformat(),
    }


def coach_context(db: Session, user: models.User, moment: Optional[datetime] = None) -> str:
    """The paragraph the coach reads so it never offers food mid-fast."""
    payload = today_payload(db, user, moment)
    if not payload["enabled"]:
        return ""

    status_block = payload["status"]
    plan = payload["plan"]
    if status_block["fasting_now"]:
        eating_rule = (
            f"The user is fasting right now. Do not suggest eating or drinking before iftar at "
            f"{status_block['iftar_time']}. If they ask about food, tell them what to have at iftar."
        )
    else:
        eating_rule = (
            f"The user is not fasting at this moment (suhoor {status_block['suhoor_time']}, "
            f"fajr {status_block['fajr_time']}, iftar {status_block['iftar_time']})."
        )

    plan_text = ""
    if plan:
        plan_text = (
            f" Today's split: iftar {plan['iftar']['kcal']} kcal, "
            f"between iftar and suhoor {plan['between']['kcal']} kcal, "
            f"suhoor {plan['suhoor']['kcal']} kcal."
        )

    return (
        f"Ramadan mode is on for this user (fasting today: {status_block['fasting_today']}). "
        f"{eating_rule} Training is {status_block['training_timing'].replace('_', ' ')}: "
        f"{TRAINING_ADVICE[status_block['training_timing']]}{plan_text}\n"
    )


# --- the API ----------------------------------------------------------------

@router.get("/")
def read_ramadan(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return today_payload(db, current_user)


@router.put("/")
def set_ramadan(
    update: RamadanUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    save_settings(db, current_user, update)
    return today_payload(db, current_user)


@router.delete("/")
def stop_ramadan(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    settings = get_settings(db, current_user.id)
    if settings is not None:
        settings.enabled = False
        db.commit()
    return today_payload(db, current_user)
