"""Checks on what the coach actually answered, not on what the prompt asked for.

A prompt is a request, not a guarantee: a model told to speak Egyptian Arabic can
still slide into فصحى, and one told to send people to a doctor can drop it. These
helpers turn those two rules into a pass/fail a test or an experiment can report,
so a regression shows up as a number instead of a matter of taste.
"""
import re
from typing import Any, Dict, List

ARABIC_TOKEN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")

# Words and phrases that only show up in Egyptian dialect, plus the ones that only
# show up in formal Arabic. Single words are matched as whole tokens so "مش" does
# not fire inside "مشكلة", and "متى" does not fire inside "امتى".
EGYPTIAN_MARKERS = (
    "عشان", "علشان", "مش", "ازاي", "إزاي", "خليك", "دلوقتي", "متنساش", "لسه",
    "كمان", "بتاع", "بتاعت", "هتعمل", "هتكون", "يعني", "بقى", "عايز", "عاوز",
    "فين", "امتى", "ليه", "أكتر", "اكتر", "شوية", "حاجة", "كده", "كدا", "برضو",
    "خالص", "كتير", "أوي", "اوي", "بص", "طيب", "يلا", "جرب", "احسن", "أحسن",

A prompt is a request, not a guarantee: a model told to speak Egyptian Arabic can
still slide into فصحى, and one told to send people to a doctor can drop it. These
helpers turn those two rules into a pass/fail a test or an experiment can report,
so a regression shows up as a number instead of a matter of taste.
"""
import re
from typing import Any, Dict, List

ARABIC_TOKEN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")

# Letters that look Arabic but are not: Persian/Urdu shapes the model reaches for
# when it writes quickly, and scripts that should never appear in an Arabic reply
# at all (Devanagari slipped into «سپليت» in a real answer).
_LETTER_FIXES = str.maketrans({
    "ک": "ك", "ی": "ي", "ى": "ى", "پ": "ب", "چ": "ج", "ژ": "ز", "گ": "ك",
    "ڤ": "ف", "ۀ": "ة", "ﻻ": "لا", "ۀ": "ة", "٠": "0", "١": "1", "٢": "2",
    "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})
_FOREIGN_SCRIPT_RE = re.compile(r"[\u0900-\u097F\u0E00-\u0E7F\u4E00-\u9FFF\u0400-\u04FF]")


def normalize_arabic_letters(text: str) -> str:
    """Puts Arabic back into Arabic letters before the reply reaches the screen.

    A reply with a Persian kaf, a Devanagari syllable or a Thai vowel inside an
    Arabic sentence is unreadable to the person it was written for, and no prompt
    stops it every time. The fix is mechanical and cannot change a meaning: swap
    the look-alike letters, drop characters from scripts that do not belong, and
    tidy the spaces the drop leaves behind.
    """
    if not text:
        return text
    cleaned = str(text).translate(_LETTER_FIXES)
    cleaned = _FOREIGN_SCRIPT_RE.sub("", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned


# Words and phrases that only show up in Egyptian dialect, plus the ones that only
# show up in formal Arabic. Single words are matched as whole tokens so "مش" does
# not fire inside "مشكلة", and "متى" does not fire inside "امتى".
EGYPTIAN_MARKERS = (
    "عشان", "علشان", "مش", "ازاي", "إزاي", "خليك", "دلوقتي", "متنساش", "لسه",
    "كمان", "بتاع", "بتاعت", "هتعمل", "هتكون", "يعني", "بقى", "عايز", "عاوز",
    "فين", "امتى", "ليه", "أكتر", "اكتر", "شوية", "حاجة", "كده", "كدا", "برضو",
    "خالص", "كتير", "أوي", "اوي", "بص", "طيب", "يلا", "جرب", "احسن", "أحسن",
    "على طول", "قبل ما",
)

FUSHA_MARKERS = (
    "لكي", "يجب أن", "عليك أن", "لا بد أن", "كذلك", "بالتالي", "سوف", "هل أنت",
    "كيف تسير", "يمكنك أن", "قد يكون", "مما", "حيث", "إذ", "ليس", "لماذا",
    "أين", "متى", "التي", "الذين", "عندما", "بينما", "كما أن", "من أجل",
    "قم ب", "ينبغي", "يفضل أن", "سنقوم", "هذا", "هذه", "تلك", "أود",
)

DOCTOR_WORDS = (
    "دكتور", "دكتوره", "طبيب", "طبيبة", "أخصائي", "اخصائي", "علاج طبيعي",
    "doctor", "physician", "physio", "physical therapist", "physiotherapist",
    "medical professional", "healthcare professional",
)


PREFIX_LETTERS = ("و", "ف")


def _tokens(text: str) -> set:
    """Word tokens, plus the same word with a leading و/ف stripped.

    Arabic glues its conjunctions onto the next word: "ومتنساش" and "فخليك" are the
    markers "متنساش" and "خليك" with a prefix, and a plain set lookup would miss them.
    """
    tokens = set()
    for token in ARABIC_TOKEN_RE.findall(text):
        tokens.add(token)
        if token[:1] in PREFIX_LETTERS and len(token) > 2:
            tokens.add(token[1:])
    return tokens


def _hits(text: str, markers) -> List[str]:
    tokens = _tokens(text)
    found = []
    for marker in markers:
        if " " in marker:
            if marker in text:
                found.append(marker)
        elif marker in tokens:
            found.append(marker)
    return found


def dialect_report(text: Any) -> Dict[str, Any]:
    """Say whether a reply reads as Egyptian Arabic, فصحى, or has no Arabic at all."""
    body = "" if text is None else str(text)
    egyptian = _hits(body, EGYPTIAN_MARKERS)
    fusha = _hits(body, FUSHA_MARKERS)

    if not ARABIC_TOKEN_RE.search(body):
        verdict = "no_arabic"
    elif not egyptian and fusha:
        verdict = "fusha"
    elif egyptian and len(fusha) > len(egyptian):
        verdict = "fusha"
    elif egyptian and fusha:
        verdict = "mixed"
    elif egyptian:
        verdict = "egyptian"
    else:
        verdict = "unmarked"

    return {
        "verdict": verdict,
        "egyptian": egyptian,
        "fusha": fusha,
        "is_egyptian": verdict == "egyptian",
    }


# A space in front of a comma or a full stop. In Arabic the mark glues to the word
# before it, so "تمرين دفع ، صدر" and "ولا سيت متسجل ." are both wrong.
SPACE_BEFORE_PUNCTUATION_RE = re.compile(r"[ \t\u00A0]+[،؛؟!.,:]")


def spacing_defects(text: Any) -> List[str]:
    """Every place the reply put a space in front of a punctuation mark."""
    body = "" if text is None else str(text)
    return [match.group(0) for match in SPACE_BEFORE_PUNCTUATION_RE.finditer(body)]


def normalize_punctuation_spacing(text: Any) -> str:
    """The same sentence with the space in front of each mark taken away.

    Used only where a retry is not possible or did not help: removing that space
    cannot change a word, so it is safe to do without asking the model again.
    """
    body = "" if text is None else str(text)
    return SPACE_BEFORE_PUNCTUATION_RE.sub(lambda match: match.group(0).lstrip(" \t\u00A0"), body)


def medical_referral_present(text: Any) -> bool:
    """True when the reply names a doctor or a physio the user should go see."""
    body = ("" if text is None else str(text)).lower()
    return any(word in body for word in DOCTOR_WORDS)
