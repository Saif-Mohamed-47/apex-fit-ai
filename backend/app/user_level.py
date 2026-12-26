"""Reads a user's logged training and turns it into their level.

The rules live in training_level.py; this module only gathers the evidence:
best estimated one-rep max per lift, sessions per week, and how long it has been
since the last session.
"""

from datetime import timedelta

from sqlalchemy import func

from . import clock, models
from . import training_level as levels

# How far back to look for a best lift. Old personal bests still say something
# about strength, so this is generous.
ONE_REP_MAX_LOOKBACK_DAYS = 365

# How many recent sets to read when looking for those lifts.
ONE_REP_MAX_LOG_LIMIT = 500


def one_rep_maxes(db, user_id, today=None):
    """Best estimated one-rep max per standard lift, from logged sets."""
    today = today or clock.app_today()
    since = today - timedelta(days=ONE_REP_MAX_LOOKBACK_DAYS)

    logs = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == user_id)
        .filter(models.WorkoutLog.logged_at >= since)
        .order_by(models.WorkoutLog.logged_at.desc())
        .limit(ONE_REP_MAX_LOG_LIMIT)
        .all()
    )

    best = {}
    for log in logs:
        lift = levels.lift_for_exercise(log.exercise_name)
        if lift is None:
            continue
        estimate = levels.estimate_one_rep_max(log.actual_weight_kg, log.actual_reps)
        if estimate is None:
            continue
        if estimate > best.get(lift, 0):
            best[lift] = estimate
    return best


def sessions_per_week(db, user_id, today=None, weeks=None):
    """Distinct training days per week over the recent window.

    Returns None when there is nothing to judge: no logged sessions at all, or
    a training history shorter than the window itself. A person who signed up
    yesterday and logged their first session has not been inconsistent for four
    weeks; telling them so is a claim about weeks that happened before they
    arrived. The window only counts once a full one has been lived.
    """
    today = today or clock.app_today()
    weeks = weeks or levels.CONSISTENCY_WINDOW_WEEKS
    since = today - timedelta(weeks=weeks)

    sessions = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == user_id)
        .all()
    )
    if not sessions:
        return None

    days = {clock.to_app_date(log.logged_at) for log in sessions}
    first_day = min(days)
    if (today - first_day).days < weeks * 7:
        return None

    recent = [day for day in days if day >= since]
    if not recent:
        # Nothing at all inside the window: there is no rate to compute, and the
        # long-gap rule already owns a trainee who has stopped showing up.
        return None

    return round(len(recent) / float(weeks), 2)


def days_since_last_session(db, user_id, today=None):
    """Days since the most recent logged set, or None when there are none."""
    today = today or clock.app_today()
    last_logged_at = (
        db.query(func.max(models.WorkoutLog.logged_at))
        .filter(models.WorkoutLog.user_id == user_id)
        .scalar()
    )
    if last_logged_at is None:
        return None
    return (today - clock.to_app_date(last_logged_at)).days


def compute_user_level(user, db, today=None):
    """The user-facing level for a stored user, with its basis and evidence."""
    return levels.user_level(
        experience_months=user.training_experience_months,
        gender=user.gender,
        bodyweight_kg=user.weight_kg,
        one_rep_max_kg=one_rep_maxes(db, user.id, today=today),
        sessions_per_week=sessions_per_week(db, user.id, today=today),
        days_since_last_session=days_since_last_session(db, user.id, today=today),
    )
