from generators.crm import generate_members, generate_transactions


def test_generate_members_count():
    assert len(generate_members(100)) == 100


def test_generate_members_fields():
    required = {
        "user_id", "tier", "subscription_status",
        "subscription_expiry", "registration_date", "preferred_content_type",
    }
    for m in generate_members(10):
        assert set(m.keys()) == required


def test_generate_members_tier_values():
    tiers = {m["tier"] for m in generate_members(200)}
    assert tiers <= {"Silver", "Gold", "Diamond"}


def test_generate_members_status_values():
    statuses = {m["subscription_status"] for m in generate_members(200)}
    assert statuses <= {"active", "expiring_soon", "expired"}


def test_generate_members_expiring_soon_cohort_exists():
    members = generate_members(200)
    expiring = [m for m in members if m["subscription_status"] == "expiring_soon"]
    assert len(expiring) > 0


def test_generate_members_user_ids_unique():
    members = generate_members(500)
    assert len({m["user_id"] for m in members}) == 500


def test_generate_transactions_count():
    members = generate_members(100)
    assert len(generate_transactions(members, 500)) == 500


def test_generate_transactions_fields():
    members = generate_members(50)
    required = {
        "transaction_id", "user_id", "product_category",
        "amount_hkd", "transaction_timestamp",
    }
    for t in generate_transactions(members, 20):
        assert set(t.keys()) == required


def test_generate_transactions_fk_integrity():
    members = generate_members(100)
    transactions = generate_transactions(members, 200)
    member_ids = {m["user_id"] for m in members}
    for t in transactions:
        assert t["user_id"] in member_ids


def test_generate_transactions_product_categories():
    members = generate_members(100)
    categories = {t["product_category"] for t in generate_transactions(members, 200)}
    assert categories <= {"beauty", "electronics", "food", "fashion"}


def test_generate_transactions_amounts_positive():
    members = generate_members(50)
    for t in generate_transactions(members, 100):
        assert t["amount_hkd"] > 0
