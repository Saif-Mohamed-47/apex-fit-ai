"""Settings the owner changes from the admin page.

Prices and transfer numbers are read from the app_settings table first and from
the environment second, so changing a number does not need a deploy and a fresh
install still works from .env. A row that exists wins even when it is empty:
that is how an admin clears a number instead of hiding it behind a fallback.
"""
import os
from typing import Dict

from sqlalchemy.orm import Session

from . import models

# The whole price sheet, in one place, with the value a fresh install starts on.
DEFAULTS: Dict[str, str] = {
    "PLAN_PRICE_EGP": "449",
    "PLAN_ANNUAL_PRICE_EGP": "4490",
    "LAUNCH_PRICE_EGP": "249",
    "LAUNCH_SLOTS": "10",
    "LAUNCH_LOCK_MONTHS": "12",
    "INSTAPAY_NUMBER": "",
    # The number a trainee transfers a plan to. Kept apart from the coach
    # license number so opening one does not open the other.
    "PLAN_INSTAPAY_NUMBER": "01211934365",
    "VODAFONE_CASH_NUMBER": "",
    "TRAINEE_CAP": "15",
}

# Which ones are numbers, and what to call them on screen.
LABELS: Dict[str, str] = {
    "PLAN_PRICE_EGP": "سعر الرخصة الشهري (ج.م)",
    "PLAN_ANNUAL_PRICE_EGP": "سعر الرخصة السنوي (ج.م)",
    "LAUNCH_PRICE_EGP": "سعر الإطلاق (ج.م)",
    "LAUNCH_SLOTS": "عدد أماكن الإطلاق",
    "LAUNCH_LOCK_MONTHS": "شهور تثبيت سعر الإطلاق",
    "INSTAPAY_NUMBER": "رقم انستاباي (رخصة المدرب)",
    "PLAN_INSTAPAY_NUMBER": "رقم انستاباي (باقات المتدربين)",
    "VODAFONE_CASH_NUMBER": "رقم فودافون كاش",
    "TRAINEE_CAP": "أقصى عدد متدربين للمدرب",
}

INT_KEYS = {
    "PLAN_PRICE_EGP",
    "PLAN_ANNUAL_PRICE_EGP",
    "LAUNCH_PRICE_EGP",
    "LAUNCH_SLOTS",
    "LAUNCH_LOCK_MONTHS",
    "TRAINEE_CAP",
}


def stored(db: Session) -> Dict[str, str]:
    return {row.key: row.value for row in db.query(models.AppSetting).all()}


def raw(db: Session, key: str) -> str:
    rows = stored(db)
    if key in rows:
        return rows[key]
    return os.getenv(key, DEFAULTS.get(key, ""))


def as_int(db: Session, key: str) -> int:
    try:
        return int(str(raw(db, key)).strip())
    except (TypeError, ValueError):
        return int(DEFAULTS.get(key, "0"))


def sheet(db: Session) -> dict:
    """Every setting, its current value, and where that value came from."""
    rows = stored(db)
    out = {}
    for key, label in LABELS.items():
        current = raw(db, key)
        out[key] = {
            "label": label,
            "value": current,
            "is_number": key in INT_KEYS,
            "source": "admin" if key in rows else "environment",
        }
    return out


def update(db: Session, changes: Dict[str, str], admin_id: int) -> dict:
    """Saves the settings an admin changed. Unknown keys are refused."""
    unknown = set(changes) - set(LABELS)
    if unknown:
        raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")

    for key, value in changes.items():
        text = "" if value is None else str(value).strip()
        if key in INT_KEYS:
            if text == "":
                raise ValueError(f"{LABELS[key]} لازم يكون رقم.")
            try:
                number = int(text)
            except ValueError:
                raise ValueError(f"{LABELS[key]} لازم يكون رقم.")
            if number < 0:
                raise ValueError(f"{LABELS[key]} مش ممكن يكون بالسالب.")
            text = str(number)

        row = db.query(models.AppSetting).filter(models.AppSetting.key == key).first()
        if row is None:
            db.add(models.AppSetting(key=key, value=text, updated_by=admin_id))
        else:
            row.value = text
            row.updated_by = admin_id
    db.commit()
    return sheet(db)
