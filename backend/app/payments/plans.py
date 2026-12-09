"""Subscription plans and their prices, in the currency Paymob expects (piastres)."""

CURRENCY = "EGP"

# Keep in sync with the prices shown in frontend/components/PricingModal.tsx
PLANS = {
    "pro": {"label": "Apex Pro", "amount_cents": 19900},
    "vip_coach": {"label": "Apex VIP Coach", "amount_cents": 49900},
}


def get_plan(plan_id: str):
    return PLANS.get(plan_id)


def amount_for(plan_id: str):
    plan = get_plan(plan_id)
    return plan["amount_cents"] if plan else None
