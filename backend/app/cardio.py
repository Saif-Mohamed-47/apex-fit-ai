"""Cardio: the conditioning block that closes every session.

The plan used to be lifting only. A trainee whose goal is fat loss needs the
session to spend more energy than a trainee who is building muscle, and the
same fifteen minutes of jogging serves neither well. So the length and the
intensity of the closing block are decided by the goal the trainee already
picked (lose_fat / gain_muscle / maintain), and the training level decides how
far into that range they start.

Which activity fills the block depends on the kit the trainee has. A gym with a
treadmill gets the treadmill; a home trainee gets the run outside or the
bodyweight circuit. The goal decides the length and the intensity; the kit
decides the movement.

Calories are estimated with the MET values the Compendium of Physical
Activities publishes for each activity:

    kcal = MET x 3.5 x body weight (kg) / 200 x minutes

which is the standard ACSM equation. A MET is the energy cost of the activity
relative to sitting still, so the same twenty minutes cost more for a heavier
person, and the stored body weight is the one the user entered. This is an
estimate and the screens say so; nothing here claims to be a measurement.
"""

from .data import equipment as equipment_catalog

# ---------------------------------------------------------------------------
# The activities a trainee can log, with the MET each one costs.
# ---------------------------------------------------------------------------

# speed_kmh is only used to suggest a distance for a duration. The rower, the
# stepper and the jump rope have no distance on the logging screen because the
# number would be invented: the rope has no distance and those machines measure
# their own.
#
# equipment is what the activity cannot be done without. An empty list means it
# needs nothing but the street or the floor. The planner picks the first
# activity in a goal's preference list whose kit the trainee has.
CARDIO_KINDS = {
    "walk": {
        "name_ar": "مشي سريع",
        "met": 4.3,
        "speed_kmh": 5.6,
        "has_distance": True,
        "group": "outdoor",
        "equipment": [],
    },
    "jog": {
        "name_ar": "جري خفيف",
        "met": 7.0,
        "speed_kmh": 8.0,
        "has_distance": True,
        "group": "outdoor",
        "equipment": [],
    },
    "run": {
        "name_ar": "جري",
        "met": 9.8,
        "speed_kmh": 10.0,
        "has_distance": True,
        "group": "outdoor",
        "equipment": [],
    },
    "treadmill_walk": {
        "name_ar": "مشي على التريد ميل",
        "met": 5.3,
        "speed_kmh": 5.6,
        "has_distance": True,
        "group": "machine",
        "equipment": ["treadmill"],
    },
    "treadmill_run": {
        "name_ar": "جري على التريد ميل",
        "met": 9.8,
        "speed_kmh": 10.0,
        "has_distance": True,
        "group": "machine",
        "equipment": ["treadmill"],
    },
    "stair_climber": {
        "name_ar": "ستيبر / طلوع درج",
        "met": 8.8,
        "speed_kmh": None,
        "has_distance": False,
        "group": "machine",
        "equipment": ["stepper"],
    },
    "stationary_bike": {
        "name_ar": "دراجة ثابتة",
        "met": 7.0,
        "speed_kmh": 20.0,
        "has_distance": True,
        "group": "machine",
        "equipment": ["bike"],
    },
    "elliptical": {
        "name_ar": "إليبتكال",
        "met": 5.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "machine",
        "equipment": ["elliptical"],
    },
    "row": {
        "name_ar": "تجديف",
        "met": 7.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "machine",
        "equipment": ["rower"],
    },
    "cycle": {
        "name_ar": "دراجة هوائية",
        "met": 7.5,
        "speed_kmh": 20.0,
        "has_distance": True,
        "group": "outdoor",
        "equipment": ["bicycle"],
    },
    "jump_rope": {
        "name_ar": "نطة حبل",
        "met": 11.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "body",
        "equipment": ["jump_rope"],
    },
    "battle_ropes": {
        "name_ar": "حبل معركة",
        "met": 10.3,
        "speed_kmh": None,
        "has_distance": False,
        "group": "body",
        "equipment": ["battle_ropes"],
    },
    "burpees": {
        "name_ar": "بيربي",
        "met": 8.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "body",
        "equipment": [],
    },
    "bodyweight_circuit": {
        "name_ar": "دايرة وزن الجسم",
        "met": 8.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "body",
        "equipment": [],
    },
    "hiit": {
        "name_ar": "HIIT",
        "met": 8.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "body",
        "equipment": [],
    },
    "aerobics": {
        "name_ar": "إيروبيك / زومبا",
        "met": 6.5,
        "speed_kmh": None,
        "has_distance": False,
        "group": "class",
        "equipment": [],
    },
    "boxing": {
        "name_ar": "ملاكمة / كيس",
        "met": 7.8,
        "speed_kmh": None,
        "has_distance": False,
        "group": "class",
        "equipment": [],
    },
    "swim": {
        "name_ar": "سباحة",
        "met": 7.0,
        "speed_kmh": None,
        "has_distance": False,
        "group": "class",
        "equipment": ["pool"],
    },
}

# How the logging screen groups the catalogue. Order is display order.
KIND_GROUPS = (
    ("machine", "أجهزة الجيم"),
    ("outdoor", "برة الجيم"),
    ("body", "من غير أجهزة"),
    ("class", "كلاسات"),
)

# A trainee can log the block lighter or harder than the plan asked for, so the
# MET is scaled by what they actually did rather than by what was prescribed.
INTENSITIES = {
    "light": {"name_ar": "خفيف", "factor": 0.85},
    "moderate": {"name_ar": "متوسط", "factor": 1.0},
    "high": {"name_ar": "عالي", "factor": 1.15},
}

# The app's own goals, and nothing else: a new goal would need its own targets
# on the nutrition side too. maintain sits between the two ends.
#
# "kinds" is the order the block is picked in: the first activity the trainee
# has the kit for wins. "kind" is the fallback the screens used before the kit
# was known, and stays the default for an account with nothing saved.
GOAL_CARDIO = {
    "lose_fat": {
        "kind": "run",
        "kinds": (
            "treadmill_run", "run", "stair_climber", "stationary_bike",
            "jump_rope", "row", "elliptical", "battle_ropes", "burpees",
            "bodyweight_circuit", "cycle", "walk",
        ),
        "intensity": "high",
        # The level moves the block up and down this range: a beginner should
        # not be handed thirty minutes of running on day one.
        "minutes": {"beginner": 20, "intermediate": 25, "advanced": 30, "experienced": 30},
        "detail": (
            "هدفك خسارة دهون، فالكارديو جزء من الحرق مش زيادة عليه: {kind} بشدة عالية "
            "بعد آخر تمرينة، وخليك قادر تتكلم بجمل قصيرة بس."
        ),
    },
    "gain_muscle": {
        "kind": "walk",
        "kinds": (
            "walk", "treadmill_walk", "stationary_bike", "elliptical", "row",
            "cycle", "jog",
        ),
        "intensity": "light",
        "minutes": {"beginner": 8, "intermediate": 10, "advanced": 10, "experienced": 12},
        "detail": (
            "هدفك بناء عضل، فالكارديو هنا لصحة القلب والدورة الدموية مش للحرق: {kind} "
            "خفيف بعد التمرينة عشان ما تسحبش من طاقة العضلة."
        ),
    },
    "maintain": {
        "kind": "jog",
        "kinds": (
            "jog", "treadmill_run", "stationary_bike", "elliptical", "row",
            "jump_rope", "cycle", "walk",
        ),
        "intensity": "moderate",
        "minutes": {"beginner": 12, "intermediate": 15, "advanced": 18, "experienced": 20},
        "detail": (
            "هدفك الثبات، فالكارديو في النص: {kind} بشدة متوسطة بعد التمرينة، "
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


def _can_do(kind, available) -> bool:
    entry = CARDIO_KINDS.get(kind)
    return bool(entry) and equipment_catalog.is_available(entry["equipment"], available)


def _pick_kind(goal_config, available):
    """The first activity the goal prefers that the trainee's kit allows.

    A trainee who has not told us their kit keeps the activity the goal had
    before equipment existed: assuming a treadmill for them would put a machine
    in a home plan.
    """
    if available is None:
        return goal_config["kind"]
    for kind in goal_config["kinds"]:
        if _can_do(kind, available):
            return kind
    # Every listed activity needs kit the trainee does not have: fall back to
    # the goal's plain default, then to walking, which needs nothing.
    for kind in (goal_config["kind"], "walk", "burpees"):
        if _can_do(kind, available):
            return kind
    return "walk"


def prescription(goal, level="intermediate", minutes=None, equipment=None):
    """The cardio block a session ends with, for this goal and level.

    minutes overrides the level's default, which is what the API uses when the
    caller passes the trainee's own session length. equipment is the set of
    equipment keys the trainee has; None means "not told", which keeps the old
    behaviour of allowing every activity.
    """
    clean_goal = normalize_goal(goal)
    config = GOAL_CARDIO[clean_goal]
    level_key = str(level or "").strip().lower()
    planned = config["minutes"].get(level_key, config["minutes"]["intermediate"])
    if minutes:
        planned = int(minutes)

    kind = _pick_kind(config, equipment)
    intensity = config["intensity"]
    entry = CARDIO_KINDS[kind]
    return {
        "goal": clean_goal,
        "kind": kind,
        "kind_name_ar": entry["name_ar"],
        "intensity": intensity,
        "intensity_ar": INTENSITIES[intensity]["name_ar"],
        "duration_min": planned,
        "distance_km": suggested_distance_km(kind, planned),
        "has_distance": entry["has_distance"],
        "detail": config["detail"].format(kind=entry["name_ar"]),
    }


def kinds_payload():
    """The logging screen's catalogue, grouped the way the picker shows it."""
    groups = []
    for group_key, group_name in KIND_GROUPS:
        items = [
            {
                "kind": kind,
                "name_ar": entry["name_ar"],
                "has_distance": entry["has_distance"],
                "met": entry["met"],
            }
            for kind, entry in CARDIO_KINDS.items()
            if entry["group"] == group_key
        ]
        if items:
            groups.append({"key": group_key, "name_ar": group_name, "items": items})
    return {"groups": groups}
