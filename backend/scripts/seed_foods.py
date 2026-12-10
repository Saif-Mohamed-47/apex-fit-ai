"""Loads the Egyptian food table into the database.

Run after the migration: python scripts/seed_foods.py
It is idempotent: a food that already exists is updated in place by its Arabic
name, so re-running after a seed change never duplicates a row.
"""
import os
import sys

BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.nutrition_seed import SEED_PATH, load_seed, seed  # noqa: E402,F401


if __name__ == "__main__":
    created, updated = seed()
    print(f"foods seeded: {created} created, {updated} updated")
