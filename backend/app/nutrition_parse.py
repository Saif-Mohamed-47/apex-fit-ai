"""Turns free Egyptian Arabic into a list of foods, amounts and macros.

The user writes the way people talk: "أكلت طبق كشري ونص فرخة", "رغيفين بلدي
وفول", "كوباية لبن و3 بيضات". This module reads that, finds the foods and the
Egyptian portion words, and returns the macros of what was actually eaten.

It does not guess. When the amount is vague (شوية، كام) or a word matches no
food, the answer carries a question instead of a number, so the user corrects the
record rather than the app inventing one.
"""
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")

NUMBER_WORDS = {
    "واحد": 1.0, "واحده": 1.0, "اتنين": 2.0, "اثنين": 2.0, "تنين": 2.0,
    "تلاته": 3.0, "ثلاثه": 3.0, "تلات": 3.0, "ثلاث": 3.0,
    "اربعه": 4.0, "اربع": 4.0, "خمسه": 5.0, "خمس": 5.0,
    "سته": 6.0, "ست": 6.0, "سبعه": 7.0, "سبع": 7.0,
    "تمانيه": 8.0, "ثمانيه": 8.0, "تمان": 8.0, "تسعه": 9.0, "تسع": 9.0,
    "عشره": 10.0, "عشر": 10.0, "عشرين": 20.0, "تلاتين": 30.0,
}

FRACTION_WORDS = {
    "نص": 0.5, "نصف": 0.5, "نصين": 1.0, "ربع": 0.25, "تلت": 1 / 3, "ثلث": 1 / 3,
}

APPROX_WORDS = {"شويه", "كام", "حوالي", "تقريبا", "كامله", "زي"}

# Two of something is one Egyptian word, and the singular is not always a prefix.
DUAL_UNITS = {
    "طبقين": "طبق", "رغيفين": "رغيف", "كوبيتين": "كوبايه", "كوبين": "كوبايه",
    "بيضتين": "بيضه", "ساندوتشين": "ساندوتش", "سندوتشين": "ساندوتش",
    "حبتين": "حبه", "قطعتين": "قطعه", "معلقتين": "ملعقه كبيره", "سيخين": "سيخ",
    "كيسين": "كيس", "قرصين": "قرص", "علبتين": "علبه", "شريحتين": "شريحه",
    "فصين": "فص", "حفنتين": "حفنه", "صدرين": "صدر", "وراكين": "وراكه",
    "فنجانين": "فنجان", "لوحين": "لوح", "كرتين": "كره",
}

# How people name a portion without naming the food's own unit.
GENERIC_UNITS = {
    "طبق": "طبق", "طبق صغير": "طبق صغير", "كوب": "كوبايه", "كاس": "كوبايه",
    "كوبايه": "كوبايه", "كوبايه صغيره": "كوبايه صغيره",
    "معلقه": "ملعقه كبيره", "معلقه كبيره": "ملعقه كبيره",
    "معلقه صغيره": "ملعقه صغيره", "معلقه شاي": "ملعقه صغيره",
    "رغيف": "رغيف", "ساندوتش": "ساندوتش", "سندوتش": "ساندوتش",
    "حبه": "حبه", "قطعه": "قطعه", "شريحه": "شريحه", "علبه": "علبه",
    "كيس": "كيس", "سيخ": "سيخ", "فص": "فص", "قرص": "قرص", "حفنه": "حفنه",
    "صدر": "صدر", "وراكه": "وراكه", "بيضه": "بيضه", "سمكه": "سمكه",
    "فنجان": "فنجان", "لوح": "لوح", "كره": "كره", "جرام": "جرام", "كيلو": "كيلو",
}

# Words that carry no food and no amount: the sentence around the food.
STOPWORDS = {
    "اكلت", "أكلت", "شربت", "فطرت", "اتغديت", "تعشيت", "اكل", "شرب",
    "النهارده", "النهاردة", "امبارح", "الصبح", "الظهر", "بعد", "قبل", "مع",
    "و", "في", "من", "على", "علي", "انا", "انا", "كنت", "كان", "دلوقتي",
    "بس", "كمان", "برضو", "يا", "ريت", "ياريت", "سجل", "سجللي", "ضيف",
    "وجبه", "وجبة", "فطار", "غدا", "غداء", "عشا", "عشاء", "سناك", "اكلت",
    "لو", "سمحت", "من", "غير", "زياده", "زيادة", "تقريبا", "حوالي", "شويه",
    "كام", "ممكن", "عايز", "عاوز", "احسب", "احسبلي", "ال", "بتاع", "بتاعت",
    "طبق", "طبقين", "كوبايه", "رغيف", "رغيفين", "معلقه", "حبه", "حبتين",
    "قطعه", "قطعتين", "ساندوتش", "ساندوتشين", "بيضه", "بيضتين", "علبه",
    "كيس", "سيخ", "فص", "قرص", "حفنه", "صدر", "وراكه", "سمكه", "فنجان",
    "لوح", "كره", "جرام", "كيلو", "ونص", "نص", "نصف", "ربع", "تلت", "ثلث",
    "نصين", "جرامات", "كوب", "كاس", "معلقتين", "فصين", "كوبين", "كوبيتين",
    "سيخين", "كيسين", "قرصين", "علبتين", "شريحتين", "حفنتين", "صدرين",
    "وراكين", "فنجانين", "لوحين", "كرتين", "امبارحه", "بعدين", "قبلين",
}


def normalize(text: Any) -> str:
    """Folds Arabic spelling variants so one food has one comparable form."""
    folded = str(text or "").translate(ARABIC_DIGITS).lower()
    folded = DIACRITICS.sub("", folded)
    for source, target in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        folded = folded.replace(source, target)
    folded = re.sub(r"[^\w\u0600-\u06FF]+", " ", folded)
    return re.sub(r"\s+", " ", folded).strip()


def _tokenize(normalized: str) -> List[str]:
    return normalized.split()


def _word_matches(token: str, word: str, first: bool) -> bool:
    """Arabic glues و onto the next word and plurals onto nouns.

    "وفول" is "and fava beans", "بيضات" is the plural of "بيضه". Both have to
    reach the same food as the plain name.
    """
    if token == word:
        return True
    if first and token.startswith("و") and token[1:] == word:
        return True
    if word.endswith("ه") and token == word[:-1] + "ات":
        return True
    if first and token.startswith("و") and word.endswith("ه") and token[1:] == word[:-1] + "ات":
        return True
    return False


def _numbers_in(tokens: Sequence[str], half_starts_item: bool = False) -> Tuple[Optional[float], bool]:
    """Reads the amount out of a run of words. Returns (amount, is_vague).

    "طبق كشري ونص" is one and a half plates, but "ونص فرخة" is half a chicken:
    the same word, told apart by whether a new food follows it.
    """
    amount: Optional[float] = None
    vague = False
    half_seen = False
    for raw in tokens:
        token = raw[1:] if raw.startswith("و") and len(raw) > 1 else raw
        if raw == "ونص" or token == "ونص":
            half_seen = True
            continue
        if token in APPROX_WORDS or raw in APPROX_WORDS:
            vague = True
            continue
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            amount = float(token)
            continue
        if token in FRACTION_WORDS or raw in FRACTION_WORDS:
            amount = FRACTION_WORDS.get(token, FRACTION_WORDS.get(raw))
            continue
        # "واحد" starts with a و that is part of the word, not a joining و.
        if raw in NUMBER_WORDS:
            amount = NUMBER_WORDS[raw]
            continue
        if token in NUMBER_WORDS:
            amount = NUMBER_WORDS[token]
    if half_seen:
        if half_starts_item:
            amount = 0.5 if amount is None else amount
        else:
            amount = (amount if amount is not None else 1.0) + 0.5
    return amount, vague


def _has_amount_word(tokens: Sequence[str]) -> bool:
    """True when the words themselves carry the amount ("نص فرخة", "2 بيضة")."""
    for raw in tokens:
        token = raw[1:] if raw.startswith("و") and len(raw) > 1 else raw
        if token in NUMBER_WORDS or token in FRACTION_WORDS or raw in NUMBER_WORDS or raw in FRACTION_WORDS:
            return True
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            return True
    return False


def _is_joiner(token: str) -> bool:
    """True for the "and" that starts a new food: "ونص", "و100", or a bare "و"."""
    return token == "و" or (token.startswith("و") and len(token) > 1)


def _unit_index(food: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Normalized names and aliases of a food's own units, plus the generic ones."""
    index: Dict[str, Dict[str, Any]] = {}
    units = food.get("units") or []
    for unit in units:
        names = [unit.get("name_ar", ""), unit.get("name_en", "")] + list(unit.get("aliases") or [])
        for name in names:
            key = normalize(name)
            if key:
                index[key] = unit
        first_word = normalize(unit.get("name_ar", "")).split()
        if first_word:
            index.setdefault(first_word[0], unit)
    return index


WEIGHT_UNITS = {"جرام": 1.0, "جم": 1.0, "كيلو": 1000.0, "كجم": 1000.0, "كيلوجرام": 1000.0}

# Above this many portions, a number with no portion word is a weight, not a
# count: "200 رز" is 200 grams of rice, never two hundred plates of it.
MAX_BARE_PORTIONS = 20


def _match_unit(tokens: Sequence[str], food: Mapping[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Finds a portion word in the tokens and maps it to one of the food's units.

    "100 جرام فراخ" names the weight itself, so it wins over the food's own
    portion words: 100 is grams here, not a hundred chicken breasts.
    """
    for token in tokens:
        key = token[1:] if token.startswith("و") and len(token) > 1 else token
        if key in WEIGHT_UNITS:
            return {"name_ar": key, "name_en": "gram", "grams": WEIGHT_UNITS[key], "aliases": []}, key

    index = _unit_index(food)
    joined = " ".join(tokens)
    # Two-word units first ("ملعقة كبيرة", "طبق صغير"), then single words.
    for size in (2, 1):
        for start in range(len(tokens) - size + 1):
            phrase = " ".join(tokens[start:start + size])
            key = phrase
            if key in DUAL_UNITS:
                key = DUAL_UNITS[phrase]
            canonical = GENERIC_UNITS.get(key, key)
            if canonical in index:
                return index[canonical], phrase
            for unit_key, unit in index.items():
                if unit_key.startswith(canonical + " ") or unit_key == canonical:
                    return unit, phrase
    return None, None


def _grams_for(unit: Optional[Dict[str, Any]], quantity: float, food: Mapping[str, Any]) -> float:
    if unit is not None and unit.get("grams"):
        return float(unit["grams"]) * quantity
    units = food.get("units") or []
    if units and units[0].get("grams"):
        return float(units[0]["grams"]) * quantity
    return 100.0 * quantity


def _round(value: float) -> float:
    return round(float(value), 1)


def parse_text(text: str, foods: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Reads a free-text meal and returns items, totals and any question needed."""
    normalized = normalize(text)
    tokens = _tokenize(normalized)

    # Every way of naming a food, longest first, so "وراك فرخة" wins over "فرخة".
    candidates: List[Tuple[Tuple[str, ...], Mapping[str, Any]]] = []
    for food in foods:
        names = [food.get("name_ar", ""), food.get("name_en", "")] + list(food.get("aliases") or [])
        for name in names:
            words = tuple(_tokenize(normalize(name)))
            if words:
                candidates.append((words, food))
    candidates.sort(key=lambda item: (-len(item[0]), -sum(len(w) for w in item[0])))

    consumed = [False] * len(tokens)
    matches: List[Tuple[int, int, Mapping[str, Any], bool]] = []
    for words, food in candidates:
        size = len(words)
        for start_index in range(len(tokens) - size + 1):
            if any(consumed[start_index:start_index + size]):
                continue
            if not all(
                _word_matches(tokens[start_index + offset], words[offset], offset == 0)
                for offset in range(size)
            ):
                continue
            for offset in range(size):
                consumed[start_index + offset] = True
            exact = normalize(food.get("name_ar", "")) == " ".join(words)
            matches.append((start_index, start_index + size, food, exact))

    matches.sort(key=lambda item: item[0])

    # A gap between two foods is split at the first "و": what follows the و is a
    # new item ("كشري ونص فرخة" is one plate of koshari plus half a chicken). The
    # و arrives glued to the next word ("ونص") or on its own ("و 100 جرام"), and
    # both spellings are the same sentence.
    own_tokens: List[List[str]] = [[] for _ in matches]
    new_item_tokens: List[List[str]] = [[] for _ in matches]
    for position, (start_index, end_index, _food, _exact) in enumerate(matches):
        left_bound = matches[position - 1][1] if position > 0 else 0
        gap_before = tokens[left_bound:start_index]
        if position == 0:
            own_tokens[position].extend(gap_before)
        else:
            split_at = next(
                (index for index, token in enumerate(gap_before) if _is_joiner(token)),
                len(gap_before),
            )
            own_tokens[position - 1].extend(gap_before[:split_at])
            new_item_tokens[position].extend(gap_before[split_at:])

        right_bound = matches[position + 1][0] if position + 1 < len(matches) else len(tokens)
        gap_after = tokens[end_index:right_bound]
        if position == len(matches) - 1:
            own_tokens[position].extend(gap_after)
        else:
            split_at = next(
                (index for index, token in enumerate(gap_after) if _is_joiner(token)),
                len(gap_after),
            )
            own_tokens[position].extend(gap_after[:split_at])

    items: List[Dict[str, Any]] = []
    vague_foods: List[str] = []
    for position, (start_index, end_index, food, exact) in enumerate(matches):
        tokens_for_food = new_item_tokens[position] + own_tokens[position]

        unit, unit_phrase = _match_unit(tokens_for_food, food)
        dual = any(
            token in DUAL_UNITS and DUAL_UNITS[token] == normalize((unit or {}).get("name_ar", "")).split()[:1][0]
            for token in tokens_for_food
        ) if unit else False

        amount_new, vague_new = _numbers_in(new_item_tokens[position], half_starts_item=True)
        amount_own, vague_own = _numbers_in(own_tokens[position], half_starts_item=False)
        quantity = amount_new if amount_new is not None else amount_own
        if quantity is None and dual:
            quantity = 2.0
        if quantity is None:
            quantity = 1.0
        # "نص فرخة" is a portion whose own name already says half: counting the
        # half again would log 112 grams of a 225-gram portion.
        if unit is not None and unit_phrase and _has_amount_word(unit_phrase.split()):
            quantity = 1.0
        vague = vague_new or vague_own

        if unit is None and quantity > MAX_BARE_PORTIONS:
            unit = {"name_ar": "جرام", "name_en": "gram", "grams": 1.0, "aliases": []}
        grams = _grams_for(unit, quantity, food)
        unit_name = (unit or {}).get("name_ar") or ((food.get("units") or [{}])[0].get("name_ar", "جرام"))

        confidence = 0.7
        if exact:
            confidence = 0.75
        if unit is not None:
            confidence = 0.85
        if unit is not None and quantity != 1.0:
            confidence = 0.95
        if exact and unit is not None and quantity != 1.0:
            confidence = 1.0
        if vague:
            confidence = min(confidence, 0.45)
            vague_foods.append(food.get("name_ar", ""))

        kcal = _round(float(food.get("kcal") or 0) * grams / 100.0)
        protein = _round(float(food.get("protein_g") or 0) * grams / 100.0)
        carbs = _round(float(food.get("carbs_g") or 0) * grams / 100.0)
        fat = _round(float(food.get("fat_g") or 0) * grams / 100.0)

        items.append({
            "food_id": food.get("id"),
            "food": food.get("name_ar"),
            # The screen calls these name_ar/protein/carbs/fat and the rest of the
            # API calls them food/protein_g. Both travel, so neither caller has to
            # guess which spelling it gets.
            "name_ar": food.get("name_ar"),
            "name_en": food.get("name_en"),
            "quantity": round(quantity, 2),
            "unit": unit_name,
            "grams": _round(grams),
            "kcal": kcal,
            "protein_g": protein,
            "carbs_g": carbs,
            "fat_g": fat,
            "fiber_g": _round(float(food.get("fiber_g") or 0) * grams / 100.0),
            "protein": protein,
            "carbs": carbs,
            "fat": fat,
            "confidence": confidence,
            "source_url": food.get("source_url"),
        })

    def is_filler(token: str) -> bool:
        # Both the word as written and its form without a joining و: "واحد" is
        # a number that happens to start with the same letter.
        keys = [token]
        if token.startswith("و") and len(token) > 1:
            keys.append(token[1:])
        for key in keys:
            if key in STOPWORDS or key in GENERIC_UNITS or key in DUAL_UNITS or key in WEIGHT_UNITS:
                return True
            if key in NUMBER_WORDS or key in FRACTION_WORDS or key in APPROX_WORDS:
                return True
            if re.fullmatch(r"\d+(?:\.\d+)?", key):
                return True
        return False

    unmatched = [
        token for index, token in enumerate(tokens)
        if not consumed[index] and not is_filler(token) and len(token) >= 3
    ]

    totals = {
        "kcal": _round(sum(item["kcal"] for item in items)),
        "protein_g": _round(sum(item["protein_g"] for item in items)),
        "carbs_g": _round(sum(item["carbs_g"] for item in items)),
        "fat_g": _round(sum(item["fat_g"] for item in items)),
        "fiber_g": _round(sum(item["fiber_g"] for item in items)),
    }

    question: Optional[str] = None
    if vague_foods:
        question = f"«{vague_foods[0]}» بكام؟ قولي الكمية بالظبط: طبق، رغيف، كوباية، أو بالجرام."
    elif unmatched:
        question = f"مش متأكد من «{unmatched[0]}». تقصد إيه بالظبط؟ اكتبه بطريقة تانية وأنا أحسبه."
    elif not items:
        vague_seen = next(
            (token for token in tokens if token in APPROX_WORDS or token[1:] in APPROX_WORDS),
            None,
        )
        if vague_seen:
            question = f"«{vague_seen}» دي كمية مش واضحة. اكتب الأكل والكمية مع بعض (مثلاً: طبق كشري)."
        else:
            question = "مش لاقي الأكل ده في القايمة. اكتب اسم الأكل لوحده (مثلاً: كشري، فول، فراخ) وأنا أحسبه."

    needs_clarification = bool(question) or not items
    return {
        "items": items,
        "unmatched": unmatched,
        "totals": totals,
        "needs_clarification": needs_clarification,
        "question": question,
    }
