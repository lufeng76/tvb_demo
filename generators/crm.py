import uuid
import random
from datetime import date, datetime, timedelta, timezone

TIERS = ["Silver", "Gold", "Diamond"]
TIER_WEIGHTS = [0.60, 0.30, 0.10]
CONTENT_TYPES = ["drama", "variety", "news", "sports"]
PRODUCT_CATEGORIES = ["beauty", "electronics", "food", "fashion"]
AMOUNT_RANGES = {
    "beauty":      (50.0,  800.0),
    "electronics": (200.0, 5000.0),
    "food":        (30.0,  300.0),
    "fashion":     (100.0, 1500.0),
}


def generate_members(n=2000, reference_date=None):
    if reference_date is None:
        reference_date = date.today()
    members = []
    for _ in range(n):
        tier = random.choices(TIERS, weights=TIER_WEIGHTS)[0]
        roll = random.random()
        if roll < 0.15:
            status = "expiring_soon"
            expiry = reference_date + timedelta(days=random.randint(1, 30))
        elif roll < 0.25:
            status = "expired"
            expiry = reference_date - timedelta(days=random.randint(1, 90))
        else:
            status = "active"
            expiry = reference_date + timedelta(days=random.randint(31, 365))
        members.append({
            "user_id": f"u_{uuid.uuid4().hex[:12]}",
            "tier": tier,
            "subscription_status": status,
            "subscription_expiry": expiry.isoformat(),
            "registration_date": (
                reference_date - timedelta(days=random.randint(30, 1000))
            ).isoformat(),
            "preferred_content_type": random.choice(CONTENT_TYPES),
        })
    return members


def generate_transactions(members, n=5000, reference_date=None):
    if reference_date is None:
        reference_date = date.today()
    shoppers = [m for m in members if m["subscription_status"] in ("active", "expiring_soon")]
    transactions = []
    for _ in range(n):
        member = random.choice(shoppers)
        days_ago = random.randint(0, 29)
        secs_ago = random.randint(0, 86399)
        ts = (
            datetime(reference_date.year, reference_date.month, reference_date.day,
                     tzinfo=timezone.utc)
            - timedelta(days=days_ago, seconds=secs_ago)
        )
        category = random.choice(PRODUCT_CATEGORIES)
        lo, hi = AMOUNT_RANGES[category]
        transactions.append({
            "transaction_id": f"t_{uuid.uuid4().hex[:12]}",
            "user_id": member["user_id"],
            "product_category": category,
            "amount_hkd": round(random.uniform(lo, hi), 2),
            "transaction_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S UTC"),
        })
    return transactions
