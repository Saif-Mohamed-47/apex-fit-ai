import copy
from .data.exercises import (
    BODYWEIGHT_FOR_FOCUS,
    CORE_BY_FOCUS,
    EXERCISE_BY_NAME,
    EXERCISES,
    FALLBACK_BY_MUSCLE,
)
from .data import equipment as equipment_catalog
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


def core_block(focus: str, available=None, add_set: bool = False, taken=()):
    """Two abs and trunk movements the trainee can do and the day is not doing.

    Every session now ends with real core work, not only the movements a legs
    day happened to include. The picks are ordered by what a coach would choose
    for that focus, then filtered by the kit the trainee has.
    """
    picks = []
    for name in CORE_BY_FOCUS.get(focus, CORE_BY_FOCUS["full_body"]):
        if name in taken:
            continue
        entry = EXERCISE_BY_NAME.get(name)
        if entry is None:
            continue
        if not equipment_catalog.is_available(entry.get("equipment"), available):
            continue
        item = copy.deepcopy(entry)
        if add_set:
            item["sets_reps"] = exercise_format.with_one_more_set(item["sets_reps"])
        picks.append(item)
        if len(picks) == 2:
            break
    return picks


def _available_alternatives(exercise, available):
    """The swaps from this movement's list that the trainee can actually do."""
    names = []
    for name in exercise.get("alternatives", []):
        alternative = EXERCISE_BY_NAME.get(name)
        if alternative is None:
            continue
        if equipment_catalog.is_available(alternative.get("equipment"), available):
            names.append(name)
    return names


def _describe_alternatives(exercise, available):
    """Rewrite the display line to the swaps this trainee can do."""
    names = _available_alternatives(exercise, available)
    exercise["alternative"] = "، ".join(
        EXERCISE_BY_NAME[name]["name_ar"] for name in names[:4]
    )
    exercise["alternatives"] = names
    return exercise


def _swapped(original, replacement_name, add_set):
    """A copy of the replacement, carrying what it stands in for."""
    replacement = EXERCISE_BY_NAME.get(replacement_name)
    if replacement is None:
        return None
    item = copy.deepcopy(replacement)
    if add_set:
        item["sets_reps"] = exercise_format.with_one_more_set(item["sets_reps"])
    item["substituted_for"] = original["exercise_name"]
    item["substituted_for_ar"] = original.get("name_ar") or original["exercise_name"]
    return item


def fit_exercise(exercise, available, add_set: bool = False, taken=()):
    """The movement itself, or the closest one this trainee's kit allows.

    The order is the coach's: the movement as written, then its listed
    alternatives in order, then a bodyweight stand-in for the same muscle. A
    movement the trainee cannot do is replaced, never left in the session.
    ``taken`` holds the movements already in this day, so a swap never repeats
    one: a bodyweight trainee gets push-ups, incline push-ups and wide push-ups
    instead of the same press three times. None means there was nothing left to
    swap to, and the caller drops that slot rather than duplicating.
    """
    taken = set(taken or ())
    item = copy.deepcopy(exercise)
    if equipment_catalog.is_available(item.get("equipment"), available):
        return _describe_alternatives(item, available)

    for name in exercise.get("alternatives", []):
        if name in taken:
            continue
        alternative = EXERCISE_BY_NAME.get(name)
        if alternative is None:
            continue
        if equipment_catalog.is_available(alternative.get("equipment"), available):
            return _describe_alternatives(_swapped(exercise, name, add_set), available)

    muscle = str(exercise.get("target_muscle") or "").strip().lower()
    for name in FALLBACK_BY_MUSCLE.get(muscle, ()):
        if name in taken or name == exercise.get("exercise_name"):
            continue
        fallback = EXERCISE_BY_NAME.get(name)
        if fallback is not None and equipment_catalog.is_available(fallback.get("equipment"), available):
            return _describe_alternatives(_swapped(exercise, name, add_set), available)

    # Nothing left that this trainee can do: the day already has every
    # bodyweight stand-in for this muscle, so the slot goes rather than
    # repeating a movement.
    return None


def decorate_plan(rec, goal, available=None):
    """Give every day its bodyweight work, its core block and its cardio.

    available is the set of equipment keys the trainee has, or None when they
    have not said. None keeps the old full-gym plan untouched.
    """
    level = rec.get("level")
    more_volume = level in (LEVEL_ADVANCED, LEVEL_EXPERIENCED)
    swaps = 0
    for day in rec["schedule"]:
        focus = day_focus(day["exercises"])
        day["exercises"].extend(bodyweight_block(focus, add_set=more_volume))
        taken = {exercise["exercise_name"] for exercise in day["exercises"]}
        day["exercises"].extend(
            core_block(focus, available=available, add_set=more_volume, taken=taken)
        )
        fitted = []
        seen = set()
        for exercise in day["exercises"]:
            item = fit_exercise(exercise, available, add_set=more_volume, taken=seen)
            if item is None or item["exercise_name"] in seen:
                continue
            seen.add(item["exercise_name"])
            fitted.append(item)
        day["exercises"] = fitted
        swaps += sum(1 for exercise in fitted if exercise.get("substituted_for"))
        day["cardio"] = cardio.prescription(goal, level, equipment=available)
    rec["cardio_goal"] = cardio.normalize_goal(goal)
    rec["equipment_swaps"] = swaps
    return rec


def get_workout_recommendation(
    experience_months: int,
    days_per_week: int,
    gender: str = "male",
    goal: str = None,
    available_equipment=None,
):
    """The week's plan for this trainee, closed by bodyweight work and cardio."""
    rec = _base_recommendation(experience_months, days_per_week, gender)
    return decorate_plan(rec, goal, available=available_equipment)
