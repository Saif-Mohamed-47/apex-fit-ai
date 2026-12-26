"""The Egyptian food table: the seed rows and the loader that writes them.

Every row carries the source of its numbers and the portions people actually
use, so a meal can be logged as "طبق كشري" instead of guessed grams.
"""
import json
import logging
import os
from typing import Any, Dict, List, Tuple

from . import models
from .database import SessionLocal

logger = logging.getLogger(__name__)

SEED_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "foods_seed.json")

# Foods added after the seed file was written. They live here rather than in the
# big JSON so a correction is a short, reviewable diff: pizza used to be mapped
# onto فطير مشلتت, which put 640 kcal on a slice of pizza.
EXTRA_FOODS = [
    {
        "name_ar": "بيتزا مارجريتا",
        "name_en": "Pizza with cheese (margherita), one slice",
        "aliases": ["بيتزا", "بيتزا جبنة", "بيتزا جبنه", "pizza"],
        "category": "أطباق سريعة",
        "kcal": 266.0, "protein_g": 11.0, "carbs_g": 33.0, "fat_g": 10.0, "fiber_g": 2.3,
        "units": [
            {"name_ar": "شريحة", "name_en": "slice", "grams": 105, "aliases": ["قطعة", "شريحة بيتزا"]},
            {"name_ar": "بيتزا وسط", "name_en": "medium pizza", "grams": 750, "aliases": ["بيتزا كاملة"]},
        ],
        "source_type": "usda",
        "source_url": "https://fdc.nal.usda.gov/food-details/170719/nutrients",
        "components": [],
        "source_note": "USDA cheese pizza; one slice ~105 g.",
    },
    {
        "name_ar": "بيتزا بيبروني",
        "name_en": "Pizza with pepperoni, one slice",
        "aliases": ["بيتزا بيبرونى", "بيتزا سجق", "pepperoni pizza"],
        "category": "أطباق سريعة",
        "kcal": 298.0, "protein_g": 13.0, "carbs_g": 34.0, "fat_g": 13.0, "fiber_g": 2.3,
        "units": [
            {"name_ar": "شريحة", "name_en": "slice", "grams": 110, "aliases": ["قطعة"]},
        ],
        "source_type": "usda",
        "source_url": "https://fdc.nal.usda.gov/food-details/173343/nutrients",
        "components": [],
        "source_note": "USDA pepperoni pizza; one slice ~110 g.",
    },
]


def load_seed(path: str = SEED_PATH):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def seed(db=None, path: str = SEED_PATH):
    """Writes every seed food, returning (created, updated)."""
    owns_session = db is None
    session = db or SessionLocal()
    created = updated = 0
    try:
        rows = load_seed(path) + EXTRA_FOODS
        for row in rows:
            payload = {
                "name_en": row["name_en"],
                "aliases": json.dumps(row.get("aliases", []), ensure_ascii=False),
                "category": row.get("category"),
                "kcal": row["kcal"],
                "protein_g": row["protein_g"],
                "carbs_g": row["carbs_g"],
                "fat_g": row["fat_g"],
                "fiber_g": row["fiber_g"],
                "units": json.dumps(row.get("units", []), ensure_ascii=False),
                "source_type": row["source_type"],
                "source_url": row["source_url"],
                "source_note": row.get("source_note"),
                "components": json.dumps(row.get("components", []), ensure_ascii=False),
            }
            food = session.query(models.Food).filter(models.Food.name_ar == row["name_ar"]).first()
            if food is None:
                session.add(models.Food(name_ar=row["name_ar"], **payload))
                created += 1
            else:
                for key, value in payload.items():
                    setattr(food, key, value)
                updated += 1
        session.commit()
    finally:
        if owns_session:
            session.close()
    return created, updated


def ensure_seeded(db=None) -> int:
    """Fills an empty food table and returns how many rows it wrote.

    A fresh deploy would otherwise answer every meal with an empty menu, so the
    app calls this once at startup. A failure is logged and left to the routes,
    which answer with a message the user can act on.
    """
    owns_session = db is None
    session = db or SessionLocal()
    try:
        # seed() upserts by Arabic name, so running it on every start keeps the
        # table in step with the seed file: a food added or corrected in
        # data/foods_seed.json reaches an existing database on the next deploy
        # instead of only on a brand-new one.
        created, updated = seed(session)
        logger.info("foods synced: %s new, %s updated", created, updated)
        return created
    except Exception:
        logger.exception("the food table could not be seeded")
        return 0
    finally:
        if owns_session:
            session.close()
