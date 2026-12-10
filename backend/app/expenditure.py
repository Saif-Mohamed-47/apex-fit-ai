"""Measured expenditure: what the user's own data says their body burns.

The equations are wrong by a couple of hundred calories for most people, so the
app measures instead of guessing. The estimate comes from two things the user
already produces: a body-weight history and logged meals.

    measured expenditure = mean daily intake - (weight trend in kg/day x 7700)

Losing weight while eating a known amount means burning more than that amount,
so a falling trend raises the expenditure rather than lowering it.

Two data problems would quietly poison that number, so both are handled here
rather than in the caller:

* A day with no meals logged is missing data, not a zero-calorie day. Those days
  never enter the average, and never count towards the intake guard.
* A single weigh-in several kilos away from the rest is a typo or a different
  scale, not a trend. Those are excluded from the line and reported.

When the guards are not met there is no number at all: the caller keeps the
estimate and the response says what is missing.
"""

import logging
import statistics
from datetime import timedelta

from . import clock, models
from .nutrition import KCAL_PER_KG_BODYWEIGHT

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# TARGETS - the numbers to change.
# ---------------------------------------------------------------------------

# How far back the estimate looks, and the shortest span it will accept.
WINDOW_DAYS = 21
MIN_WINDOW_DAYS = 14

# Guards: below any of these there is no measurement, only an estimate.
MIN_WEIGHT_ENTRIES = 4
MIN_INTAKE_DAYS = 10

# A day's logged intake outside this band is treated as incomplete logging, not
# as a real day, and is left out of the average.
MIN_INTAKE_KCAL_PER_DAY = 800
MAX_INTAKE_KCAL_PER_DAY = 6000

# A reading this far from the previous one on the same scale is refused at write
# time rather than stored and filtered later.
MAX_DAILY_WEIGHT_JUMP_KG = 3.0

# Readings further than this many median absolute deviations from the median are
# left out of the trend.
OUTLIER_MAD_MULTIPLIER = 3.5

# What "high confidence" needs, on top of the guards.
HIGH_CONFIDENCE_WEIGHT_ENTRIES = 6
HIGH_CONFIDENCE_INTAKE_DAYS = 14

CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_INSUFFICIENT = "insufficient"


def _weight_entries(db, user_id, start, end):
    return (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == user_id)
        .filter(models.WeightEntry.measured_on >= start)
        .filter(models.WeightEntry.measured_on <= end)
        .order_by(models.WeightEntry.measured_on.asc())
        .all()
    )


def drop_weight_outliers(entries):
    """Split readings into the ones the trend can use and the ones it cannot.

    Uses the median absolute deviation, so one bad weigh-in cannot drag the line
    or hide behind the others.
    """
    if len(entries) < 3:
        return list(entries), []

    weights = [entry.weight_kg for entry in entries]
    median = statistics.median(weights)
    deviations = [abs(weight - median) for weight in weights]
    mad = statistics.median(deviations)

    if mad == 0:
        # Everything sits on the median: anything off it is the outlier.
        kept = [e for e in entries if e.weight_kg == median]
        dropped = [e for e in entries if e.weight_kg != median]
        return kept, dropped

    limit = OUTLIER_MAD_MULTIPLIER * mad
    kept = [e for e in entries if abs(e.weight_kg - median) <= limit]
    dropped = [e for e in entries if abs(e.weight_kg - median) > limit]
    return kept, dropped


def weight_trend(entries):
    """Least-squares slope in kg per day over the readings."""
    if len(entries) < 2:
        return None
    first_day = entries[0].measured_on
    xs = [(entry.measured_on - first_day).days for entry in entries]
    ys = [entry.weight_kg for entry in entries]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denominator = sum((x - mean_x) ** 2 for x in xs)
    if denominator == 0:
        return None
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    return numerator / denominator


def daily_intake(db, user_id, start, end):
    """Calories per app-local day, for days that actually have intake logged.

    Returns (days_with_intake, excluded_days) where excluded_days are days whose
    total is outside the plausible band.
    """
    meals = (
        db.query(models.Meal)
        .filter(models.Meal.user_id == user_id)
        .filter(models.Meal.date >= start)
        .filter(models.Meal.date <= end)
        .all()
    )

    totals = {}
    for meal in meals:
        totals[meal.date] = totals.get(meal.date, 0) + (meal.calories or 0)

    counted = {
        day: kcal for day, kcal in totals.items()
        if MIN_INTAKE_KCAL_PER_DAY <= kcal <= MAX_INTAKE_KCAL_PER_DAY
    }
    excluded = sorted(day for day, kcal in totals.items() if day not in counted)
    return counted, excluded


def estimate_measured_expenditure(db, user, today=None):
    """Measured expenditure from the user's weight history and logged intake."""
    today = today or clock.app_today()
    start = today - timedelta(days=WINDOW_DAYS - 1)

    entries = _weight_entries(db, user.id, start, today)
    kept, dropped = drop_weight_outliers(entries)
    intake_by_day, excluded_intake_days = daily_intake(db, user.id, start, today)

    span_days = (
        (kept[-1].measured_on - kept[0].measured_on).days if len(kept) >= 2 else 0
    )

    missing = []
    if len(kept) < MIN_WEIGHT_ENTRIES:
        missing.append(
            f"weight entries: {len(kept)} of {MIN_WEIGHT_ENTRIES} needed"
        )
    if span_days < MIN_WINDOW_DAYS:
        missing.append(
            f"days between weigh-ins: {span_days} of {MIN_WINDOW_DAYS} needed"
        )
    if len(intake_by_day) < MIN_INTAKE_DAYS:
        missing.append(
            f"days with intake logged: {len(intake_by_day)} of {MIN_INTAKE_DAYS} needed"
        )

    result = {
        "available": False,
        "expenditure_kcal": None,
        "confidence": CONFIDENCE_INSUFFICIENT,
        "window_days": WINDOW_DAYS,
        "span_days": span_days,
        "weight_entries": len(kept),
        "weight_entries_excluded": len(dropped),
        "intake_days": len(intake_by_day),
        "intake_days_excluded": len(excluded_intake_days),
        "mean_intake_kcal": None,
        "weight_change_kg": None,
        "weight_change_per_week_kg": None,
        "missing": missing,
        "notes": [],
    }

    if dropped:
        result["notes"].append(
            f"{len(dropped)} weigh-in(s) left out of the trend as outliers."
        )
    if excluded_intake_days:
        result["notes"].append(
            f"{len(excluded_intake_days)} day(s) of logged intake left out as implausible."
        )

    slope = weight_trend(kept)
    if missing or slope is None:
        result["notes"].append(
            "Not enough data to measure expenditure, so the estimate is still in use."
        )
        return result

    mean_intake = sum(intake_by_day.values()) / len(intake_by_day)
    # The sign matters: losing weight while eating X means burning more than X.
    # The slope is negative when weight falls, so it is subtracted.
    expenditure = mean_intake - (slope * KCAL_PER_KG_BODYWEIGHT)
    if expenditure <= 0:
        result["notes"].append(
            "The measured expenditure came out at or below zero, which is not usable; "
            "the estimate is still in use."
        )
        return result

    result.update({
        "available": True,
        "expenditure_kcal": round(expenditure),
        "confidence": (
            CONFIDENCE_HIGH
            if len(kept) >= HIGH_CONFIDENCE_WEIGHT_ENTRIES
            and len(intake_by_day) >= HIGH_CONFIDENCE_INTAKE_DAYS
            else CONFIDENCE_MEDIUM
        ),
        "mean_intake_kcal": round(mean_intake),
        "weight_change_kg": round(kept[-1].weight_kg - kept[0].weight_kg, 2),
        "weight_change_per_week_kg": round(slope * 7, 2),
        "missing": [],
    })
    return result


def check_new_weight_entry(db, user_id, weight_kg, measured_on):
    """Refuse a reading that looks like a typo instead of storing it.

    Compares with the nearest earlier reading, so one wrong number does not
    become part of the history at all.
    """
    previous = (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == user_id)
        .filter(models.WeightEntry.measured_on <= measured_on)
        .order_by(models.WeightEntry.measured_on.desc())
        .first()
    )
    if previous is None or previous.measured_on == measured_on:
        return None
    days = (measured_on - previous.measured_on).days
    if days <= 0:
        return None
    jump = abs(weight_kg - previous.weight_kg)
    if jump > MAX_DAILY_WEIGHT_JUMP_KG:
        return (
            f"الوزن المسجّل مختلف عن آخر قياس ({previous.weight_kg:g} كجم يوم "
            f"{previous.measured_on}) بفارق {jump:.1f} كجم. راجع الرقم قبل الحفظ."
        )
    return None
