"""What a coach can read about one client, built only from what the client did.

Every number here is counted from stored rows, and a number that cannot be
counted is `null` rather than a zero: "no weigh-in yet" and "weighed in and did
not change" are different facts, and a coach who reads them the same way makes a
wrong call.
"""
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import clock, models

logger = logging.getLogger(__name__)


ANALYTICS = {
    # Weight change is judged over four weeks: shorter is noise, longer hides it.
    "weight_change_window_days": 28,
    # How far back the meal-logging ratio counts.
    "meal_logging_window_days": 14,
    # How far back "did they train" counts.
    "workout_window_days": 7,
    # How much weight history the single-client chart gets.
    "weight_series_days": 90,
}


def window_payload() -> Dict[str, int]:
    return dict(ANALYTICS)


def latest_weigh_in(db: Session, user_id: int) -> Optional[models.WeightEntry]:
    return (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == user_id)
        .order_by(models.WeightEntry.measured_on.desc())
        .first()
    )


def weight_summary(db: Session, user: models.User, today: date) -> Dict[str, Any]:
    """Current weight, and the change over the window, or null where unknown."""
    latest = latest_weigh_in(db, user.id)
    window_start = today - timedelta(days=ANALYTICS["weight_change_window_days"])

    if latest is not None:
        current = float(latest.weight_kg)
        source = "weigh_in"
        as_of = latest.measured_on
    elif user.weight_kg:
        current = float(user.weight_kg)
        source = "profile"
        as_of = None
    else:
        return {
            "current_kg": None,
            "as_of": None,
            "source": None,
            "change_kg": None,
            "readings_in_window": 0,
        }

    readings = (
        db.query(models.WeightEntry)
        .filter(
            models.WeightEntry.user_id == user.id,
            models.WeightEntry.measured_on >= window_start,
            models.WeightEntry.measured_on <= today,
        )
        .order_by(models.WeightEntry.measured_on.asc())
        .all()
    )

    change = None
    if len(readings) >= 2:
        change = round(float(readings[-1].weight_kg) - float(readings[0].weight_kg), 1)

    return {
        "current_kg": round(current, 1),
        "as_of": as_of.isoformat() if as_of else None,
        "source": source,
        "change_kg": change,
        "readings_in_window": len(readings),
    }


def weight_series(db: Session, user_id: int, today: date) -> List[Dict[str, Any]]:
    start = today - timedelta(days=ANALYTICS["weight_series_days"])
    rows = (
        db.query(models.WeightEntry)
        .filter(
            models.WeightEntry.user_id == user_id,
            models.WeightEntry.measured_on >= start,
            models.WeightEntry.measured_on <= today,
        )
        .order_by(models.WeightEntry.measured_on.asc())
        .all()
    )
    return [{"date": row.measured_on.isoformat(), "weight_kg": round(float(row.weight_kg), 1)} for row in rows]


def workout_summary(db: Session, user_id: int, today: date) -> Dict[str, Any]:
    """Sessions and sets over the window; a day counts once however many sets."""
    window_start = today - timedelta(days=ANALYTICS["workout_window_days"] - 1)
    start_utc, _ = clock.app_day_bounds_utc(window_start)
    _, end_utc = clock.app_day_bounds_utc(today)

    logs = (
        db.query(models.WorkoutLog)
        .filter(
            models.WorkoutLog.user_id == user_id,
            models.WorkoutLog.logged_at >= start_utc,
            models.WorkoutLog.logged_at < end_utc,
        )
        .all()
    )
    if not logs:
        return {"days_trained": 0, "sets_logged": 0, "last_trained_on": None}

    trained_days = {clock.to_app_date(log.logged_at) for log in logs}
    return {
        "days_trained": len(trained_days),
        "sets_logged": len(logs),
        "last_trained_on": max(trained_days).isoformat(),
    }


def meal_summary(db: Session, user_id: int, today: date) -> Dict[str, Any]:
    """What share of the window's days has at least one meal logged."""
    days = ANALYTICS["meal_logging_window_days"]
    window_start = today - timedelta(days=days - 1)

    logged_days = (
        db.query(func.count(func.distinct(models.Meal.date)))
        .filter(
            models.Meal.user_id == user_id,
            models.Meal.date >= window_start,
            models.Meal.date <= today,
        )
        .scalar()
        or 0
    )
    last_logged = (
        db.query(func.max(models.Meal.date)).filter(models.Meal.user_id == user_id).scalar()
    )

    return {
        "days_logged": int(logged_days),
        "days_in_window": days,
        "ratio": round(int(logged_days) / days, 2),
        "last_logged_on": last_logged.isoformat() if last_logged else None,
    }


def last_check_in(db: Session, user_id: int) -> Optional[Dict[str, Any]]:
    row = (
        db.query(models.CheckIn)
        .filter(models.CheckIn.user_id == user_id)
        .order_by(models.CheckIn.logged_at.desc())
        .first()
    )
    if row is None:
        return None
    return {
        "logged_at": clock.to_app_datetime(row.logged_at).isoformat(),
        "weight_kg": row.weight_kg,
        "sleep_hours": row.sleep_hours,
        "energy_rating": row.energy_rating,
        "soreness_rating": row.soreness_rating,
        "notes": row.client_notes,
    }


def client_analytics(
    db: Session,
    user: models.User,
    today: Optional[date] = None,
    include_series: bool = False,
) -> Dict[str, Any]:
    today = today or clock.app_today()
    payload = {
        "client_id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "goal": user.goal,
        "weight": weight_summary(db, user, today),
        "workouts": workout_summary(db, user.id, today),
        "meals": meal_summary(db, user.id, today),
        "last_check_in": last_check_in(db, user.id),
    }
    if include_series:
        payload["weight_series"] = weight_series(db, user.id, today)
    return payload
