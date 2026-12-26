"""Subscription plans and their prices, in piastres (1 EGP = 100 piastres)."""

CURRENCY = "EGP"

# Keep in sync with the prices shown in frontend/components/PricingModal.tsx
PLANS = {
    "pro": {"label": "Apex Smart Coach", "amount_cents": 29900},
    "vip_coach": {"label": "Apex Private Coach", "amount_cents": 129900},
}


# The coach license: what a coach pays to run a roster of trainees. The prices
# themselves come from the admin settings (these are the defaults a fresh
# install starts on), and every duration is counted in days from approval, the
# same way the trainee plans are.
COACH_PLANS = {
    "coach_launch": {
        "label": "رخصة كوتش — عرض الإطلاق",
        "setting": "LAUNCH_PRICE_EGP",
        "amount_egp": 399,
        "months": 3,
        "days": 90,
        "launch_only": True,
        "note": "أول ٣ شهور بسعر أقل — لأول اشتراك بس",
    },
    "coach_monthly": {
        "label": "رخصة كوتش — شهري",
        "setting": "PLAN_PRICE_EGP",
        "amount_egp": 599,
        "months": 1,
        "days": 30,
        "note": "لحد 15 متدرب",
    },
    "coach_annual": {
        "label": "رخصة كوتش — سنوي",
        "setting": "PLAN_ANNUAL_PRICE_EGP",
        "amount_egp": 5999,
        "months": 12,
        "days": 365,
        "note": "شهرين مجانًا عن الشهري",
    },
}

COACH_PLAN_IDS = frozenset(COACH_PLANS)


def get_plan(plan_id: str):
    return PLANS.get(plan_id)


def get_coach_plan(plan_id: str):
    return COACH_PLANS.get(plan_id or "")


def is_coach_plan(plan_id: str) -> bool:
    """Whether this row is a coach license rather than a trainee plan."""
    return (plan_id or "") in COACH_PLAN_IDS


def amount_for(plan_id: str):
    plan = get_plan(plan_id)
    return plan["amount_cents"] if plan else None
