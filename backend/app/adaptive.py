from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models
from . import exercise_format
from .data.exercises import EXERCISES

# ISSUE-001: Adaptive Overload Increment Tuning
# Fixed +2.5kg increment for all exercises causes excessive jumps (+25%+) on small isolation movements
# (e.g. Lateral Raises, Bicep Curls). Isolation lifts use micro-increments (1.0kg), while compound lifts use 2.5kg.
ISOLATION_EXERCISES = {
    "Lateral Raises",
    "Bicep Curls",
    "Triceps Pushdowns",
    "Calf Raises",
    "Rear Delt Fly",
    "Hammer Curls",
}

def find_exercise(exercise_name: str):
    """The library entry for an exercise, or None."""
    for category in EXERCISES.values():
        for ex in category:
            if ex["exercise_name"] == exercise_name:
                return ex
    return None


def rep_target_for(exercise_name: str, logs=None) -> Optional[int]:
    """The rep count the last session aimed at.

    Prefers what the logger recorded (`target_reps`); older logs do not carry it,
    so the exercise library's rep range is the fallback.
    """
    if logs:
        for log in reversed(logs):
            if log.target_reps:
                return int(log.target_reps)

    exercise = find_exercise(exercise_name)
    if exercise:
        return exercise_format.upper_rep_target(exercise.get("sets_reps", ""))
    return None


def get_weight_increment(exercise_name: str, current_weight_kg: float) -> float:
    """Returns progressive overload weight increment in kg based on exercise type."""
    if exercise_name in ISOLATION_EXERCISES:
        return 1.0
    return 2.5

def get_adaptive_recommendation(user_id: int, exercise_name: str, db: Session) -> Dict[str, Any]:

    # 1. Find the most recent session date
    latest_log = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == user_id)
        .filter(models.WorkoutLog.exercise_name == exercise_name)
        .order_by(models.WorkoutLog.logged_at.desc())
        .first()
    )

    # 2. No history case
    if not latest_log:
        exercise = find_exercise(exercise_name)
        note = exercise.get("starting_weight_note") if exercise else None
        return {
            "recommended_weight_kg": None,
            "reasoning": note or "Start light and focus on form.",
            "has_history": False,
            "target_reps": exercise_format.upper_rep_target(exercise.get("sets_reps", "")) if exercise else None,
        }

    # 3. Query all logs for that specific session date
    latest_date = latest_log.logged_at.date()
    logs = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == user_id)
        .filter(models.WorkoutLog.exercise_name == exercise_name)
        .filter(func.date(models.WorkoutLog.logged_at) == latest_date)
        .order_by(models.WorkoutLog.logged_at.asc(), models.WorkoutLog.set_number.asc())
        .all()
    )


    # Use the weight from the last set of the session
    latest_weight = logs[-1].actual_weight_kg
    
    # Analyze session difficulties
    difficulties = [log.difficulty_rating for log in logs]
    
    if "failed" in difficulties:
        new_weight = max(0, latest_weight * 0.9)
        return {
            "recommended_weight_kg": round(new_weight, 2),
            "reasoning": "Some sets failed, reducing weight by 10% to prioritize form.",
            "has_history": True,
            "target_reps": rep_target_for(exercise_name, logs),
        }
    
    if "hard" in difficulties:
        return {
            "recommended_weight_kg": latest_weight,
            "reasoning": "You found the last session hard. Sticking with same weight to solidify.",
            "has_history": True,
            "target_reps": rep_target_for(exercise_name, logs),
        }
    
    # Otherwise easy/moderate: the weight only goes up when the target reps were
    # actually completed on every set. Feeling fine on 2 of 12 reps is not a green
    # light for more weight.
    target_reps = rep_target_for(exercise_name, logs)
    if latest_weight > 0:
        if target_reps and any((log.actual_reps or 0) < target_reps for log in logs):
            missed = [f"{log.actual_reps}/{target_reps}" for log in logs if (log.actual_reps or 0) < target_reps]
            return {
                "recommended_weight_kg": latest_weight,
                "reasoning": (
                    f"You didn't hit {target_reps} reps on every set last session "
                    f"(missed: {', '.join(missed)}). Stay at {latest_weight}kg and add reps first."
                ),
                "has_history": True,
                "target_reps": target_reps,
            }

        increment = get_weight_increment(exercise_name, latest_weight)
        new_weight = latest_weight + increment
        return {
            "recommended_weight_kg": round(new_weight, 2),
            "reasoning": f"You crushed the last session! Increasing weight by {increment}kg.",
            "has_history": True,
            "target_reps": target_reps,
        }
    else:
        return {
            "recommended_weight_kg": 0,
            "reasoning": "Bodyweight exercise. Focus on adding more reps this session.",
            "has_history": True,
            "target_reps": target_reps,
        }

