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


def load_seed(path: str = SEED_PATH):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def seed(db=None, path: str = SEED_PATH):
    """Writes every seed food, returning (created, updated)."""
    owns_session = db is None
    session = db or SessionLocal()
    created = updated = 0
    try:
        for row in load_seed(path):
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
        if session.query(models.Food).count():
            return 0
        created, _ = seed(session)
        logger.info("foods seeded: %s rows", created)
        return created
    except Exception:
        logger.exception("the food table could not be seeded")
        return 0
    finally:
        if owns_session:
            session.close()
