"""Training level: two separate questions, deliberately kept apart.

`training_level(months)` is the programme tier that picks a workout split. Its
thresholds are the ones workout.py has always used and its behaviour must not
change; it is a programming detail, not something the user is told.

`user_level(...)` is the level the app shows a person. It has three bands, and
time alone is only the gate: the strength band cross-checks it, because months
in the app cannot tell a consistent lifter from someone who signed up three
years ago. Strength can only pull the level down, never push it up, and it is
only applied when there are real logged sets to estimate from. The result says
which of the two produced it.

Every number that decides a level is a named constant in the TARGETS block.
"""

# ---------------------------------------------------------------------------
# TARGETS - the numbers to change.
# ---------------------------------------------------------------------------

# Programme tier thresholds in months (inclusive upper bound), split selection
# only. Do not change these without meaning to change people's programmes.
SPLIT_TIER_THRESHOLDS = (
    (6, "beginner"),
    (18, "intermediate"),
    (36, "advanced"),
)
SPLIT_TIER_TOP = "experienced"

# Named handles for the split tiers, so workout.py never spells a label itself.
LEVEL_BEGINNER = SPLIT_TIER_THRESHOLDS[0][1]
LEVEL_INTERMEDIATE = SPLIT_TIER_THRESHOLDS[1][1]
LEVEL_ADVANCED = SPLIT_TIER_THRESHOLDS[2][1]
LEVEL_EXPERIENCED = SPLIT_TIER_TOP
SPLIT_LEVELS = (LEVEL_BEGINNER, LEVEL_INTERMEDIATE, LEVEL_ADVANCED, LEVEL_EXPERIENCED)

# The user-facing level: time bands in months (inclusive upper bound).
USER_LEVEL_TIME_BANDS = (
    (12, "beginner"),
    (36, "intermediate"),
)
USER_LEVEL_TOP = "advanced"
USER_LEVELS = ("beginner", "intermediate", "advanced")

# A week counts as consistent training at or above this many sessions.
MIN_SESSIONS_PER_WEEK = 2

# Sessions per week are measured over this many weeks.
CONSISTENCY_WINDOW_WEEKS = 4

# A gap longer than this drops the level one band.
DETRAINING_GAP_DAYS = 90

# Estimated one-rep max as a multiple of body weight, per sex and lift:
# (beginner -> intermediate line, intermediate -> advanced line).
#
# Source: published strength standards for men, in multiples of body weight.
# Women's figures are the same standards at 55% of the men's load at equal body
# weight, which is the relationship the research gives directly. Do not derive
# them any other way and do not treat them as invented.
#   men:    squat 1.47 / 2.03, bench 1.14 / 1.39, deadlift 2.08 / 2.77
#   women:  55% of the above (0.81 / 1.12, 0.63 / 0.76, 1.14 / 1.52)
STRENGTH_STANDARDS = {
    "male": {
        "squat": (1.47, 2.03),
        "bench": (1.14, 1.39),
        "deadlift": (2.08, 2.77),
    },
    "female": {
        "squat": (0.81, 1.12),
        "bench": (0.63, 0.76),
        "deadlift": (1.14, 1.52),
    },
}

# The women's share of the men's standard at equal body weight.
WOMENS_SHARE_OF_MENS_STANDARD = 0.55

# Which logged exercises count as which standard lift. A name is checked
# against the include words and then the exclude words.
STRENGTH_LIFT_MATCHERS = {
    "squat": {"include": ("squat",), "exclude": ("split", "bulgarian")},
    "bench": {"include": ("bench",), "exclude": ()},
    "deadlift": {"include": ("deadlift",), "exclude": ()},
}

# Epley's estimate is only used for sets in this rep range; heavier singles and
# very high reps are both poor estimates.
ONE_REP_MAX_MIN_REPS = 1
ONE_REP_MAX_MAX_REPS = 12


def training_level(experience_months) -> str:
    """The programme tier for a number of months. Split selection only."""
    months = _months(experience_months)
    for upper_bound, level in SPLIT_TIER_THRESHOLDS:
        if months <= upper_bound:
            return level
    return SPLIT_TIER_TOP


def _months(experience_months) -> int:
    if experience_months is None:
        return 0
    try:
        months = int(experience_months)
    except (TypeError, ValueError):
        raise ValueError(
            f"training experience must be a number of months, got {experience_months!r}"
        )
    return max(0, months)


def user_level_from_months(experience_months) -> str:
    """The time band of the user-facing level."""
    months = _months(experience_months)
    for upper_bound, level in USER_LEVEL_TIME_BANDS:
        if months <= upper_bound:
            return level
    return USER_LEVEL_TOP


def estimate_one_rep_max(weight_kg, reps):
    """Epley: weight x (1 + reps/30). None when the set cannot be used."""
    if weight_kg is None or reps is None:
        return None
    if reps < ONE_REP_MAX_MIN_REPS or reps > ONE_REP_MAX_MAX_REPS:
        return None
    if weight_kg <= 0:
        return None
    if reps == 1:
        # A single is already a one-rep max; the formula would inflate it.
        return round(float(weight_kg), 1)
    return round(weight_kg * (1 + (reps / 30.0)), 1)


def lift_for_exercise(exercise_name):
    """Which standard lift an exercise name counts as, or None."""
    name = str(exercise_name or "").lower()
    for lift, matcher in STRENGTH_LIFT_MATCHERS.items():
        if any(word in name for word in matcher["include"]) and not any(
            word in name for word in matcher["exclude"]
        ):
            return lift
    return None


def _sessions_word(count):
    """How many sessions, said the way a person says it."""
    if count == 1:
        return "مرة واحدة"
    if count == 2:
        return "مرتين"
    if 3 <= count <= 10:
        return f"{count} مرات"
    return f"{count} مرة"


def _band_index(level):
    return USER_LEVELS.index(level)


def drop_bands(level, steps):
    """Move a level down by a number of bands, never below the lowest."""
    index = max(0, _band_index(level) - max(0, steps))
    return USER_LEVELS[index]


def strength_level(gender, bodyweight_kg, one_rep_max_kg):
    """The band the logged lifts support, or None when there is nothing to go on.

    The weakest lift decides: someone who benches 1.5x bodyweight but squats
    0.6x is not an advanced lifter.
    """
    if not one_rep_max_kg or not bodyweight_kg or bodyweight_kg <= 0:
        return None

    standards = STRENGTH_STANDARDS.get(str(gender or "").lower().strip())
    if standards is None:
        return None

    bands = []
    for lift, e1rm in one_rep_max_kg.items():
        if lift not in standards or not e1rm:
            continue
        beginner_line, intermediate_line = standards[lift]
        relative = e1rm / bodyweight_kg
        if relative >= intermediate_line:
            bands.append("advanced")
        elif relative >= beginner_line:
            bands.append("intermediate")
        else:
            bands.append("beginner")

    if not bands:
        return None
    return min(bands, key=_band_index)


def user_level(
    experience_months,
    gender,
    bodyweight_kg,
    one_rep_max_kg=None,
    sessions_per_week=None,
    days_since_last_session=None,
):
    """The user-facing level, with the basis that produced it.

    `basis` is "time" when only the month band decided it and "time+strength"
    when logged sets were also used. A caller must be able to tell the two
    apart: a guess dressed as a measurement is worse than a plain time band.
    """
    notes = []
    time_level = user_level_from_months(experience_months)

    penalties = 0
    if sessions_per_week is not None and sessions_per_week < MIN_SESSIONS_PER_WEEK:
        penalties += 1
        notes.append(
            f"تمرّنك أقل من {_sessions_word(MIN_SESSIONS_PER_WEEK)} في الأسبوع "
            f"في آخر {CONSISTENCY_WINDOW_WEEKS} أسابيع، فنزّلنا مستواك درجة."
        )
    if days_since_last_session is not None and days_since_last_session > DETRAINING_GAP_DAYS:
        penalties += 1
        notes.append(
            f"بقالك {days_since_last_session} يوم من غير تمرين، فنزّلنا مستواك درجة. "
            "ارجع تمرّن عشان يرجع."
        )
    if penalties:
        time_level = drop_bands(time_level, penalties)

    strength = strength_level(gender, bodyweight_kg, one_rep_max_kg)
    level = time_level if strength is None else min([time_level, strength], key=_band_index)

    if strength is None:
        notes.append(
            "لسه مفيش تمارين مسجّلة نحسب منها قوتك، فالمستوى جاي من مدة تمرينك بس."
        )

    return {
        "level": level,
        "basis": "time" if strength is None else "time+strength",
        "time_level": time_level,
        "strength_level": strength,
        "one_rep_max_kg": one_rep_max_kg or {},
        "sessions_per_week": sessions_per_week,
        "days_since_last_session": days_since_last_session,
        "notes": notes,
    }
