"""One answer to "what are my targets today?".

The dashboard, the food log and the coach's messages all say the same numbers
because they all ask here. A custom coach override wins, a measured expenditure
replaces the estimate when its guards pass, and a stored profile that cannot
produce a target returns None instead of a made-up number.
"""
import logging
from typing import Dict, Optional

from sqlalchemy.orm import Session

from . import expenditure, models, nutrition, user_level

logger = logging.getLogger(__name__)


def daily_targets(db: Session, user: models.User) -> Optional[Dict[str, float]]:
    """Today's calories and macros for this user, or None when unknown."""
    if user.custom_calories and user.custom_protein_g:
        return {
            "kcal": float(round(user.custom_calories)),
            "protein_g": float(round(user.custom_protein_g)),
            "carbs_g": float(round(user.custom_carbs_g or 0)),
            "fat_g": float(round(user.custom_fat_g or 0)),
        }

    if not all([user.weight_kg, user.age, user.height_cm, user.gender]):
        logger.info("no targets for user %s: the profile is incomplete", user.id)
        return None

    try:
        level = user_level.compute_user_level(user, db)
        measured = expenditure.estimate_measured_expenditure(db, user)
        macros = nutrition.safe_calculate_macros(
            user.weight_kg,
            user.age,
            user.height_cm,
            user.gender,
            user.activity_level,
            user.goal,
            user_id=getattr(user, "id", None),
            level=level["level"],
            days_per_week=user.days_per_week or 0,
            lifestyle_activity=user.lifestyle_activity,
            session_minutes=user.session_minutes,
            measured_expenditure_kcal=(
                measured["expenditure_kcal"] if measured.get("available") else None
            ),
        )
    except (TypeError, ValueError, KeyError) as exc:
        logger.warning("no targets for user %s: %s", user.id, exc)
        return None

    if not macros.get("target_calories"):
        return None
    return {
        "kcal": float(macros["target_calories"]),
        "protein_g": float(macros.get("protein_g") or 0),
        "carbs_g": float(macros.get("carbs_g") or 0),
        "fat_g": float(macros.get("fat_g") or 0),
    }
