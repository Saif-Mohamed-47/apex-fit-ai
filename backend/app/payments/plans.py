"""Subscription plans and their prices, in piastres (1 EGP = 100 piastres)."""

CURRENCY = "EGP"

# Keep in sync with the prices shown in frontend/components/PricingModal.tsx
PLANS = {
    "pro": {"label": "Apex Smart Coach", "amount_cents": 29900},
    "vip_coach": {"label": "Apex Private Coach", "amount_cents": 129900},
}


def get_plan(plan_id: str):
    return PLANS.get(plan_id)


def amount_for(plan_id: str):
    plan = get_plan(plan_id)
    return plan["amount_cents"] if plan else None
