"""What each account is allowed to use, decided on the server.

Three levels, and the price of each:

* free  — 0 EGP. The app itself: account, onboarding, the workout plan on the
          kit you have, logging workouts and weights, the rest timer, the weekly
          report, and three AI messages a day.
* smart — "كوتش ذكي" 299/month. The coach with no daily wall (200 messages is
          the safety cap), reading a meal out of Egyptian Arabic, the renewable
          weekly plan with exercise alternatives, and full analytics.
* pro   — "كوتش خاص" 1,299/month. Everything in smart, plus a human coach:
          linking a trainee to a coach, the coach's notes, and talking to them.

The matrix below is the single place that decides this. A screen may hide a
button, but a hidden button is not a permission: every gated endpoint asks here
and answers 403 with a code the interface turns into a lock and a subscribe
button.

Nothing is granted by a date in the past. An expired plan is free the moment it
expires, without a job having to run, and a lapsed pro plan falls back to the
smart window it came from if that window is still open.
"""
from typing import Optional

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from . import auth, clock, models
from .database import get_db

# How many messages a day each level gets. Paid levels are not unlimited on
# paper: a safety cap keeps one account from burning the model budget, and 200 a
# day is far past what a person types.
FREE_DAILY_AI_LIMIT = 3
PAID_DAILY_AI_LIMIT = 200

# Stored subscription_tier -> level. The plan ids in payments/plans.py are the
# product names; these are the levels the matrix speaks. A tier that is not
# listed here is free: an unknown value must never open a paid feature.
TIER_LEVELS = {
    "pro": "smart",       # 299 — كوتش ذكي
    "smart": "smart",
    "vip_coach": "pro",   # 1,299 — كوتش خاص
}

LEVEL_ORDER = ("free", "smart", "pro")

LEVEL_LABELS = {
    "free": "المجاني",
    "smart": "كوتش ذكي",
    "pro": "كوتش خاص",
}

LEVEL_PRICES_EGP = {"free": 0, "smart": 299, "pro": 1299}

# Which plan to sell when someone hits a lock at this level.
LEVEL_PLANS = {"smart": "pro", "pro": "vip_coach"}

# feature -> who has it
FEATURES = {
    "ai_chat": {
        "label": "كوتش ذكي في الشات",
        "free": True,
        "smart": True,
        "pro": True,
    },
    "food_analysis": {
        "label": "تحليل الأكل بالمصري",
        "free": False,
        "smart": True,
        "pro": True,
    },
    "adaptive_plan": {
        "label": "الخطة المتجددة وبدائل التمارين",
        "free": False,
        "smart": True,
        "pro": True,
    },
    "analytics": {
        "label": "التحليلات الكاملة والتصدير",
        "free": False,
        "smart": True,
        "pro": True,
    },
    "coach_followup": {
        "label": "متابعة مدرب بشري",
        "free": False,
        "smart": False,
        "pro": True,
    },
}


def _plan_expiry(user: models.User) -> Optional[object]:
    """When the paid level stops, from either column the app has used for it.

    A trainee plan writes plan_expires_at. A coach's license lives in
    subscription_expires_at, so that column is only read for a trainee: one
    column for both would let a 299-pound plan extend a coach's license.
    """
    plan_expires = getattr(user, "plan_expires_at", None)
    if plan_expires is not None:
        return plan_expires
    if getattr(user, "role", "") != "coach":
        return getattr(user, "subscription_expires_at", None)
    return None


def _smart_fallback(db: Optional[Session], user: models.User) -> Optional[object]:
    """The smart window a lapsed pro plan drops back to, when one is still open.

    A trainee who paid for smart and then upgraded to pro keeps the rest of the
    smart month: when the pro month ends they land on smart, not on free, for as
    long as that earlier window runs.
    """
    if db is None:
        return None
    try:
        row = (
            db.query(models.PlanSubscriptionLog)
            .filter(
                models.PlanSubscriptionLog.user_id == user.id,
                models.PlanSubscriptionLog.plan_id == "pro",
                models.PlanSubscriptionLog.expires_at.isnot(None),
                models.PlanSubscriptionLog.expires_at >= clock.app_today(),
            )
            .order_by(models.PlanSubscriptionLog.expires_at.desc())
            .first()
        )
    except Exception:  # a database without the log table yet is not a lock
        return None
    return row.expires_at if row else None


def subscription_state(user: models.User, db: Optional[Session] = None) -> dict:
    """The level in force right now, and when it ends."""
    today = clock.app_today()

    # A coach whose license is on has the top level: the license is what they
    # pay for, and their own coaching tools are part of it.
    if getattr(user, "role", "") == "coach" and getattr(user, "is_coach_active", False):
        license_end = getattr(user, "subscription_expires_at", None)
        if license_end is None or license_end >= today:
            return {
                "level": "pro",
                "tier": (user.subscription_tier or "free").lower(),
                "label": LEVEL_LABELS["pro"],
                "price_egp": LEVEL_PRICES_EGP["pro"],
                "status": "active",
                "source": "coach_license",
                "expires_at": str(license_end) if license_end else None,
                "active": True,
            }

    tier = (user.subscription_tier or "free").strip().lower()
    level = TIER_LEVELS.get(tier, "free")
    expires = _plan_expiry(user)

    if level == "free":
        active = False
    elif expires is None:
        # A plan granted by hand with no end date: it stays on until someone
        # changes it, which is what "no date" has always meant here.
        active = True
    else:
        active = expires >= today

    if not active:
        if level == "pro":
            fallback = _smart_fallback(db, user)
            if fallback is not None:
                return {
                    "level": "smart",
                    "tier": tier,
                    "label": LEVEL_LABELS["smart"],
                    "price_egp": LEVEL_PRICES_EGP["smart"],
                    "status": "fallback",
                    "source": "previous_smart",
                    "expires_at": str(fallback),
                    "active": True,
                }
        return {
            "level": "free",
            "tier": tier,
            "label": LEVEL_LABELS["free"],
            "price_egp": 0,
            "status": "expired" if level != "free" else "free",
            "source": "expired" if level != "free" else "none",
            "expires_at": str(expires) if expires else None,
            "active": False,
        }

    return {
        "level": level,
        "tier": tier,
        "label": LEVEL_LABELS[level],
        "price_egp": LEVEL_PRICES_EGP[level],
        "status": "active",
        "source": "plan",
        "expires_at": str(expires) if expires else None,
        "active": True,
    }


def level_for(user: models.User, db: Optional[Session] = None) -> str:
    return subscription_state(user, db)["level"]


def ai_daily_limit(user: models.User, db: Optional[Session] = None) -> int:
    return FREE_DAILY_AI_LIMIT if level_for(user, db) == "free" else PAID_DAILY_AI_LIMIT


def has_feature(user: models.User, feature: str, db: Optional[Session] = None) -> bool:
    rule = FEATURES.get(feature)
    if rule is None:
        return False
    return bool(rule.get(level_for(user, db), False))


def required_level(feature: str) -> str:
    rule = FEATURES.get(feature) or {}
    for level in LEVEL_ORDER:
        if rule.get(level):
            return level
    return "pro"


def features_for(user: models.User, db: Optional[Session] = None) -> dict:
    level = level_for(user, db)
    return {
        name: {
            "label": rule["label"],
            "allowed": bool(rule.get(level, False)),
            "required_level": required_level(name),
            "required_label": LEVEL_LABELS[required_level(name)],
            "plan_id": LEVEL_PLANS.get(required_level(name)),
            "price_egp": LEVEL_PRICES_EGP[required_level(name)],
        }
        for name, rule in FEATURES.items()
    }


def refusal(feature: str) -> dict:
    """The body a locked endpoint answers with: a code, and a sentence."""
    level = required_level(feature)
    label = (FEATURES.get(feature) or {}).get("label", "الميزة دي")
    return {
        "code": "subscription_required",
        "feature": feature,
        "required_level": level,
        "required_label": LEVEL_LABELS[level],
        "price_egp": LEVEL_PRICES_EGP[level],
        "plan_id": LEVEL_PLANS.get(level),
        "message": (
            f"{label} متاح في باقة {LEVEL_LABELS[level]} بـ {LEVEL_PRICES_EGP[level]} جنيه في الشهر. "
            "افتح شاشة الباقات واضغط اشترك، وفعّلها بتحويل إنستاباي."
        ),
    }


def require_feature(feature: str):
    """A dependency for one endpoint: 403 with a readable reason, or continue."""

    def guard(
        current_user: models.User = Depends(auth.get_current_user),
        db: Session = Depends(get_db),
    ) -> models.User:
        if not has_feature(current_user, feature, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail=refusal(feature)
            )
        return current_user

    return guard
