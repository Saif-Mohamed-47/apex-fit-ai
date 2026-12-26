"""The kit a trainee actually has, and whether a movement needs it.

A plan built for a full gym hands a home trainee a barbell they do not own. So
every exercise in the library names the equipment it cannot be done without,
the trainee names the equipment they have, and the plan only uses what is
there. This module owns the catalogue, the parsing of what a trainee typed, and
the one question the planner asks: can this movement be done with this kit?

Two rules keep old accounts safe:

* Nothing saved means "not told", not "nothing". A trainee who never filled the
  field keeps the full-gym plan they had before.
* The field has been free text since the coach portal shipped ("جيم كامل",
  "دمبل بس"), so a saved value is read as words as well as a JSON list. Text we
  cannot read is treated as "not told" rather than as an empty gym.
"""

import json
import re

# ---------------------------------------------------------------------------
# The catalogue. The key is what the library and the API store; the Arabic
# label is what the trainee sees. "group" only decides how the picker is laid
# out: weights, machines, cardio kit, and the body itself.
# ---------------------------------------------------------------------------

EQUIPMENT = {
    "bodyweight": {
        "name_ar": "وزن الجسم",
        "group": "body",
        "synonyms": ("وزن الجسم", "بدون أجهزة", "من غير أجهزة", "bodyweight", "بيت"),
    },
    "barbell": {
        "name_ar": "بار",
        "group": "free",
        "synonyms": ("بار حديد", "بار", "barbell"),
    },
    "dumbbell": {
        "name_ar": "دمبل",
        "group": "free",
        "synonyms": ("دمبلز", "دمبل", "dumbbell", "dumbbells"),
    },
    "kettlebell": {
        "name_ar": "كيتل بل",
        "group": "free",
        "synonyms": ("كيتل بل", "كيتل", "kettlebell"),
    },
    "bench": {
        "name_ar": "دكة",
        "group": "free",
        "synonyms": ("دكة", "بنش", "bench"),
    },
    "pullup_bar": {
        "name_ar": "بار عقلة",
        "group": "free",
        "synonyms": ("بار عقلة", "عقلة", "pull-up bar", "pullup bar"),
    },
    "bands": {
        "name_ar": "أستك مقاومة",
        "group": "free",
        "synonyms": ("أستك مقاومة", "أستك", "استك", "مقاومة", "resistance band", "bands"),
    },
    "ab_wheel": {
        "name_ar": "عجلة بطن",
        "group": "free",
        "synonyms": ("عجلة بطن", "عجلة", "ab wheel"),
    },
    "cable": {
        "name_ar": "كابل",
        "group": "machines",
        "synonyms": ("كابل", "cable"),
    },
    "machine": {
        "name_ar": "أجهزة (ماشين)",
        "group": "machines",
        "synonyms": ("أجهزة", "اجهزة", "ماشين", "machine", "machines"),
    },
    "smith": {
        "name_ar": "سميث",
        "group": "machines",
        "synonyms": ("سميث", "smith"),
    },
    "treadmill": {
        "name_ar": "تريد ميل / مشاية",
        "group": "cardio",
        "synonyms": ("تريد ميل", "مشاية", "treadmill"),
    },
    "stepper": {
        "name_ar": "ستيبر / درج",
        "group": "cardio",
        "synonyms": ("ستيبر", "طلوع درج", "درج", "stepper", "stair"),
    },
    "bike": {
        "name_ar": "دراجة ثابتة",
        "group": "cardio",
        "synonyms": ("دراجة ثابتة", "عجلة ثابتة", "stationary bike", "spin bike"),
    },
    "bicycle": {
        "name_ar": "دراجة هوائية",
        "group": "cardio",
        "synonyms": ("دراجة هوائية", "عجلة هوائية", "bicycle", "road bike"),
    },
    "rower": {
        "name_ar": "جهاز تجديف",
        "group": "cardio",
        "synonyms": ("جهاز تجديف", "تجديف", "rower", "rowing machine"),
    },
    "elliptical": {
        "name_ar": "إليبتكال",
        "group": "cardio",
        "synonyms": ("إليبتكال", "اليبتكال", "elliptical"),
    },
    "jump_rope": {
        "name_ar": "حبل نطة",
        "group": "cardio",
        "synonyms": ("حبل نطة", "نطة حبل", "حبل", "jump rope"),
    },
    "battle_ropes": {
        "name_ar": "حبل معركة",
        "group": "cardio",
        "synonyms": ("حبل معركة", "حبال معركة", "battle rope"),
    },
    "pool": {
        "name_ar": "حمام سباحة",
        "group": "cardio",
        "synonyms": ("حمام سباحة", "مسبح", "pool"),
    },
}

ALL_EQUIPMENT = frozenset(EQUIPMENT)

# The picker's layout, in the order a gym tour would go.
GROUP_ORDER = (
    ("free", "أوزان حرة"),
    ("machines", "أجهزة"),
    ("cardio", "كارديو"),
    ("body", "من غير أجهزة"),
)

# A full gym is what an account with nothing saved already gets. The preset is
# also a one-tap answer for the common case.
FULL_GYM = tuple(key for key in EQUIPMENT if key != "bodyweight")

# Text that means "everything", and text that means "at home with nothing".
_FULL_GYM_PHRASES = ("جيم كامل", "كل الأجهزة", "كل الاجهزة", "full gym")
_HOME_PHRASES = ("بيت", "البيت", "من غير أجهزة", "بدون أجهزة", "home")

_WORD_SPLIT = re.compile(r"[,،/+\n;]+")


def _keys_from_json(raw: str):
    """The keys of a JSON list, or None when the value is not a JSON list."""
    text = raw.strip()
    if not (text.startswith("[") and text.endswith("]")):
        return None
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(parsed, list):
        return None
    keys = set()
    for item in parsed:
        key = str(item or "").strip().lower()
        if key in EQUIPMENT:
            keys.add(key)
    return keys


def _keys_from_words(raw: str):
    """Every equipment word found in the text, longest phrase first.

    Longest first matters: "بار عقلة" contains "بار", and a trainee who wrote
    only a pull-up bar does not necessarily own a barbell. A matched phrase is
    blanked out before the shorter ones are looked for.
    """
    text = str(raw or "").lower()
    keys = set()
    phrases = sorted(
        ((synonym.lower(), key) for key, entry in EQUIPMENT.items() for synonym in entry["synonyms"]),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
    for phrase, key in phrases:
        if phrase and phrase in text:
            keys.add(key)
            text = text.replace(phrase, " " * len(phrase))
    return keys


def normalize_equipment(value):
    """The set of equipment keys a saved value names, or None when not told.

    None is the important answer: it means the field is empty or unreadable, and
    the caller must keep the full-gym behaviour rather than strip the plan down
    to bodyweight.
    """
    if value is None:
        return None
    if isinstance(value, (list, tuple, set)):
        keys = {str(item or "").strip().lower() for item in value}
        keys &= ALL_EQUIPMENT
        return keys | {"bodyweight"} if keys else None

    raw = str(value).strip()
    if not raw:
        return None

    keys = _keys_from_json(raw)
    if keys is None:
        keys = _keys_from_words(raw)

    lowered = raw.lower()
    if any(phrase in lowered for phrase in _FULL_GYM_PHRASES):
        keys |= set(FULL_GYM)
    if not keys and any(phrase in lowered for phrase in _HOME_PHRASES):
        keys = {"bodyweight"}
    if not keys:
        return None

    # The body is always there: a bodyweight movement is never unavailable.
    keys.add("bodyweight")
    return keys


def is_available(required, available) -> bool:
    """Whether every piece of kit a movement needs is on the trainee's list."""
    if available is None:
        return True
    return set(required or ()) <= set(available)


def name_ar(key) -> str:
    entry = EQUIPMENT.get(str(key or "").strip().lower())
    return entry["name_ar"] if entry else str(key or "")


def catalog_payload():
    """The picker's catalogue: groups in display order, each with its items."""
    groups = []
    for group_key, group_name in GROUP_ORDER:
        items = [
            {"key": key, "name_ar": entry["name_ar"]}
            for key, entry in EQUIPMENT.items()
            if entry["group"] == group_key
        ]
        if items:
            groups.append({"key": group_key, "name_ar": group_name, "items": items})
    return {
        "groups": groups,
        "presets": [
            {"key": "full_gym", "name_ar": "جيم كامل", "keys": list(FULL_GYM) + ["bodyweight"]},
            {"key": "home", "name_ar": "بيت (وزن الجسم)", "keys": ["bodyweight"]},
            {"key": "dumbbells", "name_ar": "دمبل بس", "keys": ["dumbbell", "bench", "bodyweight"]},
        ],
    }
