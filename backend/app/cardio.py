"""Cardio: the conditioning block that closes every session.

The plan used to be lifting only. A trainee whose goal is fat loss needs the
session to spend more energy than a trainee who is building muscle, and the
same fifteen minutes of jogging serves neither well. So the length and the
intensity of the closing block are decided by the goal the trainee already
picked (lose_fat / gain_muscle / maintain), and the training level decides how
far into that range they start.

Calories are estimated with the MET values the Compendium of Physical
Activities publishes for each activity:

    kcal = MET x 3.5 x body weight (kg) / 200 x minutes

which is the standard ACSM equation. A MET is the energy cost of the activity
relative to sitting still, so the same twenty minutes cost more for a heavier
person, and the stored body weight is the one the user entered. This is an
estimate and the screens say so; nothing here claims to be a measurement.
"""

# ---------------------------------------------------------------------------
# The activities a trainee can log, with the MET each one costs.
# ---------------------------------------------------------------------------

# speed_kmh is only used to suggest a distance for a duration. Rowing and the
# jump rope have no distance on the logging screen because the number would be
# invented: the rope has no distance and the rower measures its own.
CARDIO_KINDS = {
    "walk": {
        "name_ar": "مشي سريع",
        "met": 4.3,
        "speed_kmh": 5.6,
        "has_distance": True,
    },
    "jog": {
        "name_ar": "جري خفيف",
        "met": 7.0,
        "speed_kmh": 8.0,
        "has_distance": True,
    },
    "run": {
        "name_ar": "جري",
        "met": 9.8,
        "speed_kmh": 10.0,
        "has_distance": True,
    },
    "cycle": {
        "name_ar": "عجلة",
        "met": 7.5,
        "speed_kmh": 20.0,
        "has_distance": True,
    },
    "row": {
        "name_ar": "تجديف",
        "met": 7.0,
        "speed_kmh": None,
        "has_distance": False,
    },
    "jump_rope": {
        "name_ar": "نطة حبل",
        "met": 11.0,
        "speed_kmh": None,
        "has_distance": False,
    },
}

# A trainee can log the block lighter or harder than the plan asked for, so the
# MET is scaled by what they actually did rather than by what was prescribed.
INTENSITIES = {
    "light": {"name_ar": "خفيف", "factor": 0.85},
    "moderate": {"name_ar": "متوسط", "factor": 1.0},
    "high": {"name_ar": "عالي", "factor": 1.15},
}

# The app's own goals, and nothing else: a new goal would need its own targets
# on the nutrition side too. maintain sits between the two ends.
GOAL_CARDIO = {
    "lose_fat": {
        "kind": "run",
        "intensity": "high",
        # The level moves the block up and down this range: a beginner should
        # not be handed thirty minutes of running on day one.
        "minutes": {"beginner": 20, "intermediate": 25, "advanced": 30, "experienced": 30},
        "detail": (
            "هدفك خسارة دهون، فالكارديو جزء من الحرق مش زيادة عليه: امشي أو اجري "
            "بشدة عالية نسبياً بعد آخر تمرينة، وخليك قادر تتكلم بجمل قصيرة بس."
        ),
    },
    "gain_muscle": {
        "kind": "walk",
        "intensity": "light",
        "minutes": {"beginner": 8, "intermediate": 10, "advanced": 10, "experienced": 12},
        "detail": (
            "هدفك بناء عضل، فالكارديو هنا لصحة القلب والدورة الدموية مش للحرق: "
            "امشي خفيف بعد التمرينة عشان ما تسحبش من طاقة العضلة."
        ),
    },
    "maintain": {
        "kind": "jog",
        "intensity": "moderate",
        "minutes": {"beginner": 12, "intermediate": 15, "advanced": 18, "experienced": 20},
        "detail": (
            "هدفك الثبات، فالكارديو في النص: جري خفيف بشدة متوسطة بعد التمرينة، "
            "يكفي لصحة القلب من غير ما ياخد من تمرينك."
        ),
    },
}

DEFAULT_GOAL = "maintain"

# Bounds the API accepts for one logged block.
MIN_DURATION_MIN = 1
MAX_DURATION_MIN = 240
MAX_DISTANCE_KM = 100.0


def normalize_goal(goal):
    """The app's goal label, or the middle one when it is missing or unknown."""
    clean = str(goal or "").strip().lower()
    return clean if clean in GOAL_CARDIO else DEFAULT_GOAL


def normalize_kind(kind):
    clean = str(kind or "").strip().lower()
    return clean if clean in CARDIO_KINDS else None


def normalize_intensity(intensity):
    clean = str(intensity or "").strip().lower()
    return clean if clean in INTENSITIES else "moderate"


def kind_name_ar(kind) -> str:
    entry = CARDIO_KINDS.get(normalize_kind(kind) or "")
    return entry["name_ar"] if entry else "كارديو"


def has_distance(kind) -> bool:
    entry = CARDIO_KINDS.get(normalize_kind(kind) or "")
    return bool(entry and entry["has_distance"])


def suggested_distance_km(kind, minutes) -> float | None:
    """A distance that matches the duration, for the activities that have one."""
    entry = CARDIO_KINDS.get(normalize_kind(kind) or "")
    if not entry or not entry["has_distance"] or not entry["speed_kmh"]:
        return None
    km = float(minutes) / 60.0 * float(entry["speed_kmh"])
    return round(km, 1)


def kcal_burned(kind, minutes, weight_kg, intensity="moderate"):
    """Estimated energy cost of one cardio block, or None without a weight.

    A trainee with no stored weight gets no number instead of a guess: the
    screen then shows the block without a calorie figure.
    """
    entry = CARDIO_KINDS.get(normalize_kind(kind) or "")
    if not entry or not weight_kg or weight_kg <= 0:
        return None
    minutes = float(minutes or 0)
    if minutes <= 0:
        return 0
    factor = INTENSITIES[normalize_intensity(intensity)]["factor"]
    met = entry["met"] * factor
    return int(round(met * 3.5 * float(weight_kg) / 200.0 * minutes))


def prescription(goal, level="intermediate", minutes=None):
    """The cardio block a session ends with, for this goal and level.

    minutes overrides the level's default, which is what the API uses when the
    caller passes the trainee's own session length.
    """
    clean_goal = normalize_goal(goal)
    config = GOAL_CARDIO[clean_goal]
    level_key = str(level or "").strip().lower()
    planned = config["minutes"].get(level_key, config["minutes"]["intermediate"])
    if minutes:
        planned = int(minutes)

    kind = config["kind"]
    intensity = config["intensity"]
    return {
        "goal": clean_goal,
        "kind": kind,
        "kind_name_ar": CARDIO_KINDS[kind]["name_ar"],
        "intensity": intensity,
        "intensity_ar": INTENSITIES[intensity]["name_ar"],
        "duration_min": planned,
        "distance_km": suggested_distance_km(kind, planned),
        "has_distance": CARDIO_KINDS[kind]["has_distance"],
        "detail": config["detail"],
    }
