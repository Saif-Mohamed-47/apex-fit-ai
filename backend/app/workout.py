import copy
from .data.exercises import BODYWEIGHT_FOR_FOCUS, EXERCISES
from . import models
from sqlalchemy.orm import Session
from datetime import date
from . import clock
from . import cardio, exercise_format
from .training_level import LEVEL_ADVANCED, LEVEL_BEGINNER, LEVEL_EXPERIENCED, LEVEL_INTERMEDIATE, training_level

# A beginner trains the whole body every session, so a week of training is
# several different full-body sessions rather than the same one repeated. Each
# day leads with a different lift, so four days a week is four workouts and not
# one workout shown four times.
BEGINNER_FULL_BODY_DAYS = (
    ("Full Body A", (("legs", 0), ("push", 0), ("pull", 1), ("legs", 5))),
    ("Full Body B", (("legs", 2), ("push", 1), ("pull", 0), ("legs", 4))),
    ("Full Body C", (("legs", 1), ("push", 3), ("pull", 2), ("pull", 3))),
    ("Full Body D", (("legs", 0), ("push", 2), ("pull", 5), ("legs", 3), ("push", 5))),
)
BEGINNER_MAX_DAYS = 4


def beginner_schedule(days_per_week: int):
    """The beginner week: one session below three, three at three, four above."""
    if days_per_week < 3:
        return [{"day": "Full Body", "exercises": copy.deepcopy(EXERCISES["full_body"])}]
    count = 3 if days_per_week == 3 else BEGINNER_MAX_DAYS
    return [
        {
            "day": name,
            "exercises": [copy.deepcopy(EXERCISES[group][index]) for group, index in picks],
        }
        for name, picks in BEGINNER_FULL_BODY_DAYS[:count]
    ]


def _base_recommendation(experience_months: int, days_per_week: int, gender: str = "male"):
    clean_gender = str(gender).lower().strip() if gender else "male"
    level = training_level(experience_months)

    # Female Specific Workout Splits (Glute, Hamstring & Sculpting Focus)
    if clean_gender == "female":
        if days_per_week < 3:
            return {
                "split": "Female Full Body Sculpt",
                "level": level,
                "schedule": [
                    {"day": "Full Body Sculpt & Glute Activation", "exercises": copy.deepcopy(EXERCISES["female_full_body"])}
                ]
            }
        elif days_per_week == 3:
            return {
                "split": "Female Glute & Sculpt 3-Day Split",
                "level": level,
                "schedule": [
                    {"day": "Glute & Hamstring Focus", "exercises": copy.deepcopy(EXERCISES["female_glutes_lower"])},
                    {"day": "Upper Body & Core Sculpt", "exercises": copy.deepcopy(EXERCISES["female_upper_tone"])},
                    {"day": "Glute & Quad Shaping", "exercises": copy.deepcopy(EXERCISES["female_lower_quads"])}
                ]
            }
        elif days_per_week == 4:
            return {
                "split": "Glutes, Lower & Upper Tone (Female Focus)",
                "level": level,
                "schedule": [
                    {"day": "Glute & Hamstring Focus", "exercises": copy.deepcopy(EXERCISES["female_glutes_lower"])},
                    {"day": "Upper Body & Core Sculpt", "exercises": copy.deepcopy(EXERCISES["female_upper_tone"])},
                    {"day": "Glute & Quad Shaping", "exercises": copy.deepcopy(EXERCISES["female_lower_quads"])},
                    {"day": "Full Body Athletic Tone", "exercises": copy.deepcopy(EXERCISES["female_full_body"])}
                ]
            }
        else:
            return {
                "split": "Glute Hypertrophy & Sculpt Split (Female 5-Day)",
                "level": level,
                "schedule": [
                    {"day": "Glute & Hamstring Heavy", "exercises": copy.deepcopy(EXERCISES["female_glutes_lower"])},
                    {"day": "Upper Body & Posture", "exercises": copy.deepcopy(EXERCISES["female_upper_tone"])},
                    {"day": "Glute & Quad Focus", "exercises": copy.deepcopy(EXERCISES["female_lower_quads"])},
                    {"day": "Upper Tone & Core", "exercises": copy.deepcopy(EXERCISES["female_upper_tone"])},
                    {"day": "Glute Activation & Full Body Tone", "exercises": copy.deepcopy(EXERCISES["female_full_body"])}
                ]
            }

    # Male / Standard Workout Splits. The level comes from training_level so the
    # month thresholds live in one place. Beginner -> Full Body; Intermediate ->
    # Full Body or PPL; Advanced -> PPL with extra volume; Experienced -> Arnold split
    # at 6+ days.
    if level == LEVEL_BEGINNER:
        schedule = beginner_schedule(days_per_week)
        return {
            "split": "Full Body" if len(schedule) == 1 else f"Full Body ({len(schedule)}-Day)",
            "level": level,
            "schedule": schedule,
        }

    elif level == LEVEL_INTERMEDIATE:
        if days_per_week < 4:
            return {
                "split": "Full Body",
                "level": level,
                "schedule": [{"day": "Full Body", "exercises": copy.deepcopy(EXERCISES["full_body"])}]
            }
        else:
            return {
                "split": "Push/Pull/Legs (Intermediate)",
                "level": level,
                "schedule": [
                    {"day": "Push (Chest/Shoulders/Triceps)", "exercises": copy.deepcopy(EXERCISES["push"])},
                    {"day": "Pull (Back/Rear Delts/Biceps)", "exercises": copy.deepcopy(EXERCISES["pull"])},
                    {"day": "Legs & Core", "exercises": copy.deepcopy(EXERCISES["legs"])}
                ]
            }

    elif level == LEVEL_ADVANCED:
        ppl_schedule = [
            {"day": "Push (Chest/Shoulders/Triceps)", "exercises": copy.deepcopy(EXERCISES["push"])},
            {"day": "Pull (Back/Rear Delts/Biceps)", "exercises": copy.deepcopy(EXERCISES["pull"])},
            {"day": "Legs & Core", "exercises": copy.deepcopy(EXERCISES["legs"])}
        ]
        # Increase volume by adding one set to each exercise (4 sets)
        for day in ppl_schedule:
            for ex in day["exercises"]:
                ex["sets_reps"] = exercise_format.with_one_more_set(ex["sets_reps"])
        
        return {
            "split": "Push/Pull/Legs (Advanced)",
            "level": level,
            "schedule": ppl_schedule
        }

    else:  # LEVEL_EXPERIENCED
        if days_per_week >= 6:
            arnold_chest_back = copy.deepcopy(EXERCISES["push"][:3] + EXERCISES["pull"][:3])
            arnold_shoulders_arms = copy.deepcopy([EXERCISES["push"][3], EXERCISES["push"][4], EXERCISES["pull"][3]] + EXERCISES["pull"][4:] + EXERCISES["push"][5:])
            arnold_legs = copy.deepcopy(EXERCISES["legs"])
            return {
                "split": "Arnold Split (Pro)",
                "level": level,
                "schedule": [
                    {"day": "Chest & Back (Antagonist Focus)", "exercises": arnold_chest_back},
                    {"day": "Shoulders & Arms (Arnold Press Focus)", "exercises": arnold_shoulders_arms},
                    {"day": "Legs & Core", "exercises": arnold_legs}
                ]
            }
        else:
            ppl_schedule = [
                {"day": "Push (Chest/Shoulders/Triceps)", "exercises": copy.deepcopy(EXERCISES["push"])},
                {"day": "Pull (Back/Rear Delts/Biceps)", "exercises": copy.deepcopy(EXERCISES["pull"])},
                {"day": "Legs & Core", "exercises": copy.deepcopy(EXERCISES["legs"])}
            ]
            for day in ppl_schedule:
                for ex in day["exercises"]:
                    ex["sets_reps"] = exercise_format.with_one_more_set(ex["sets_reps"])
            return {
                "split": "Push/Pull/Legs (Advanced)",
                "level": level,
                "schedule": ppl_schedule
            }

def get_todays_focus_day_index(user_id: int, db: Session, schedule: list):
    # Get the most recent log
    last_log = db.query(models.WorkoutLog).filter(
        models.WorkoutLog.user_id == user_id
    ).order_by(models.WorkoutLog.logged_at.desc()).first()

    if not last_log:
        return 0

    # Try to find the day index of the last logged exercise
    last_day_index = -1
    for i, day in enumerate(schedule):
        if any(ex['exercise_name'] == last_log.exercise_name for ex in day['exercises']):
            last_day_index = i
            break
            
    # If exercise not found in current schedule (e.g., split change), fallback to 0
    if last_day_index == -1:
        return 0

    # If logged today, show that day
    if clock.to_app_date(last_log.logged_at) == clock.app_today():
        return last_day_index
        
    # If logged yesterday or earlier, show next day (or 0 if last was last)
    return (last_day_index + 1) % len(schedule)


# ---------------------------------------------------------------------------
# What closes a session: bodyweight work and a cardio block.
# ---------------------------------------------------------------------------
#
# The lifting plan is built above. Every session then gets two more things:
# bodyweight accessories picked by what that day already trains, and a cardio
# block whose length and intensity come from the trainee's own goal. Both are
# added here rather than in each branch, so a new split gets them for free.

PUSH_TOKENS = ("chest", "shoulder", "delt", "triceps")
PULL_TOKENS = ("back", "lat", "biceps", "brachialis")
LOWER_TOKENS = ("quad", "glute", "hamstring", "calf", "leg")


def day_focus(exercises):
    """What a day trains, as the key the bodyweight groups are filed under.

    Read from the muscles the day already hits rather than from its name: the
    names are display strings, and a renamed day must not lose its accessories.
    """
    push = pull = lower = False
    for exercise in exercises:
        muscle = str(exercise.get("target_muscle") or "").lower()
        if "rear" in muscle:
            # Rear delts and rear-delt work belong to a pull, not a press.
            pull = True
            continue
        if any(token in muscle for token in PUSH_TOKENS):
            push = True
        if any(token in muscle for token in PULL_TOKENS):
            pull = True
        if any(token in muscle for token in LOWER_TOKENS):
            lower = True

    if push and pull and lower:
        return "full_body"
    if push and pull:
        return "upper"
    if push:
        return "push"
    if pull:
        return "pull"
    if lower:
        return "legs"
    return "full_body"


def bodyweight_block(focus: str, add_set: bool = False):
    """Copies of the bodyweight exercises that close a day of this focus."""
    group = BODYWEIGHT_FOR_FOCUS.get(focus, "bodyweight_full_body")
    block = copy.deepcopy(EXERCISES[group])
    if add_set:
        # The advanced plans already add a set to every lift; the bodyweight
        # work follows the same rule instead of silently staying at three.
        for exercise in block:
            exercise["sets_reps"] = exercise_format.with_one_more_set(exercise["sets_reps"])
    return block


def decorate_plan(rec, goal):
    """Give every day its bodyweight accessories and its cardio block."""
    level = rec.get("level")
    more_volume = level in (LEVEL_ADVANCED, LEVEL_EXPERIENCED)
    for day in rec["schedule"]:
        day["exercises"].extend(
            bodyweight_block(day_focus(day["exercises"]), add_set=more_volume)
        )
        day["cardio"] = cardio.prescription(goal, level)
    rec["cardio_goal"] = cardio.normalize_goal(goal)
    return rec


def get_workout_recommendation(
    experience_months: int,
    days_per_week: int,
    gender: str = "male",
    goal: str = None,
):
    """The week's plan for this trainee, closed by bodyweight work and cardio."""
    rec = _base_recommendation(experience_months, days_per_week, gender)
    return decorate_plan(rec, goal)
