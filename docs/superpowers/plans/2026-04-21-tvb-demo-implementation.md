# TVB Demo: Mock Data & BigQuery SQL Analysis — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate ~37,800 rows of realistic HK-context mock data across four BigQuery tables, then write four SQL queries demonstrating GA4+CRM and GA4+broadcast-log analysis for TVB.

**Architecture:** Three pure-Python generator modules produce plain dicts (no BQ dependency), a schema module defines BigQuery field types, and a CLI script orchestrates generation and batch-uploads via `load_table_from_json`. SQL files reference the uploaded tables with BigQuery-specific syntax (UNNEST, TIMESTAMP_DIFF, window functions).

**Tech Stack:** Python 3.9+, `faker`, `google-cloud-bigquery`, `pytest`, BigQuery standard SQL

---

## File Map

| File | Responsibility |
|------|---------------|
| `requirements.txt` | Python dependencies |
| `generators/__init__.py` | Empty package marker |
| `generators/crm.py` | `generate_members(n)`, `generate_transactions(members, n)` |
| `generators/broadcast.py` | `generate_broadcast_logs(days)` |
| `generators/ga4.py` | `generate_ga4_events(members, broadcast_logs, n_baseline, n_correlated)` |
| `generators/schema.py` | BigQuery `SchemaField` lists for all 4 tables |
| `generate_data.py` | CLI entry point — calls generators, uploads to BigQuery |
| `tests/__init__.py` | Empty package marker |
| `tests/test_crm.py` | Tests for crm.py generators |
| `tests/test_broadcast.py` | Tests for broadcast.py generator |
| `tests/test_ga4.py` | Tests for ga4.py generator |
| `use_case_1_superfan.sql` | Super fan ranking query |
| `use_case_1_churn.sql` | Churn risk cohort query |
| `use_case_2_lift.sql` | Per-ad traffic lift query |
| `use_case_2_slots.sql` | Best-performing ad slots query |
| `README.md` | Setup and run instructions |

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `generators/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Write requirements.txt**

```
faker==24.3.0
google-cloud-bigquery==3.20.1
pytest==8.1.1
```

- [ ] **Step 2: Write empty package markers**

`generators/__init__.py` — empty file.
`tests/__init__.py` — empty file.

- [ ] **Step 3: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: installs faker, google-cloud-bigquery, pytest with no errors.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt generators/__init__.py tests/__init__.py
git commit -m "chore: project setup with dependencies"
```

---

## Task 2: BigQuery Schema Definitions

**Files:**
- Create: `generators/schema.py`

- [ ] **Step 1: Write schema.py**

```python
from google.cloud import bigquery

CRM_MEMBERS_SCHEMA = [
    bigquery.SchemaField("user_id", "STRING"),
    bigquery.SchemaField("tier", "STRING"),
    bigquery.SchemaField("subscription_status", "STRING"),
    bigquery.SchemaField("subscription_expiry", "DATE"),
    bigquery.SchemaField("registration_date", "DATE"),
    bigquery.SchemaField("preferred_content_type", "STRING"),
]

CRM_TRANSACTIONS_SCHEMA = [
    bigquery.SchemaField("transaction_id", "STRING"),
    bigquery.SchemaField("user_id", "STRING"),
    bigquery.SchemaField("product_category", "STRING"),
    bigquery.SchemaField("amount_hkd", "FLOAT64"),
    bigquery.SchemaField("transaction_timestamp", "TIMESTAMP"),
]

BROADCAST_LOGS_SCHEMA = [
    bigquery.SchemaField("log_id", "STRING"),
    bigquery.SchemaField("channel", "STRING"),
    bigquery.SchemaField("program_name", "STRING"),
    bigquery.SchemaField("segment_type", "STRING"),
    bigquery.SchemaField("ad_name", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("landing_page_slug", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("air_start_timestamp", "TIMESTAMP"),
    bigquery.SchemaField("duration_seconds", "INT64"),
]

GA4_EVENTS_SCHEMA = [
    bigquery.SchemaField("event_date", "STRING"),
    bigquery.SchemaField("event_timestamp", "INT64"),
    bigquery.SchemaField("event_name", "STRING"),
    bigquery.SchemaField("user_id", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("user_pseudo_id", "STRING"),
    bigquery.SchemaField(
        "event_params", "RECORD", mode="REPEATED",
        fields=[
            bigquery.SchemaField("key", "STRING"),
            bigquery.SchemaField(
                "value", "RECORD",
                fields=[
                    bigquery.SchemaField("string_value", "STRING", mode="NULLABLE"),
                    bigquery.SchemaField("int_value", "INT64", mode="NULLABLE"),
                    bigquery.SchemaField("float_value", "FLOAT64", mode="NULLABLE"),
                    bigquery.SchemaField("double_value", "FLOAT64", mode="NULLABLE"),
                ],
            ),
        ],
    ),
    bigquery.SchemaField(
        "device", "RECORD",
        fields=[
            bigquery.SchemaField("category", "STRING"),
            bigquery.SchemaField("operating_system", "STRING"),
            bigquery.SchemaField("mobile_brand_name", "STRING"),
        ],
    ),
    bigquery.SchemaField(
        "geo", "RECORD",
        fields=[
            bigquery.SchemaField("country", "STRING"),
            bigquery.SchemaField("city", "STRING"),
        ],
    ),
]
```

- [ ] **Step 2: Verify import works**

```bash
python -c "from generators.schema import GA4_EVENTS_SCHEMA; print(len(GA4_EVENTS_SCHEMA), 'fields')"
```

Expected: `8 fields`

- [ ] **Step 3: Commit**

```bash
git add generators/schema.py
git commit -m "feat: BigQuery schema definitions for all 4 tables"
```

---

## Task 3: CRM Member Generator + Tests

**Files:**
- Create: `generators/crm.py`
- Create: `tests/test_crm.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_crm.py`:

```python
import pytest
from datetime import date
from generators.crm import generate_members, generate_transactions


def test_generate_members_count():
    assert len(generate_members(100)) == 100


def test_generate_members_fields():
    required = {"user_id", "tier", "subscription_status",
                "subscription_expiry", "registration_date", "preferred_content_type"}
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
    required = {"transaction_id", "user_id", "product_category",
                "amount_hkd", "transaction_timestamp"}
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_crm.py -v
```

Expected: `ImportError` — `generators.crm` does not exist yet.

- [ ] **Step 3: Write generators/crm.py**

```python
import uuid
import random
from datetime import date, datetime, timedelta, timezone

TIERS = ["Silver", "Gold", "Diamond"]
TIER_WEIGHTS = [0.60, 0.30, 0.10]
CONTENT_TYPES = ["drama", "variety", "news", "sports"]
PRODUCT_CATEGORIES = ["beauty", "electronics", "food", "fashion"]
AMOUNT_RANGES = {
    "beauty": (50.0, 800.0),
    "electronics": (200.0, 5000.0),
    "food": (30.0, 300.0),
    "fashion": (100.0, 1500.0),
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
            "registration_date": (reference_date - timedelta(days=random.randint(30, 1000))).isoformat(),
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
        ts = datetime(reference_date.year, reference_date.month, reference_date.day,
                      tzinfo=timezone.utc) - timedelta(days=days_ago, seconds=secs_ago)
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_crm.py -v
```

Expected: all 11 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add generators/crm.py tests/test_crm.py
git commit -m "feat: CRM member and transaction generators with tests"
```

---

## Task 4: Broadcast Log Generator + Tests

**Files:**
- Create: `generators/broadcast.py`
- Create: `tests/test_broadcast.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_broadcast.py`:

```python
import pytest
from generators.broadcast import generate_broadcast_logs


def test_broadcast_logs_minimum_count():
    logs = generate_broadcast_logs(days=30)
    assert len(logs) > 100


def test_broadcast_logs_fields():
    required = {"log_id", "channel", "program_name", "segment_type",
                "ad_name", "landing_page_slug", "air_start_timestamp", "duration_seconds"}
    for log in generate_broadcast_logs(days=1):
        assert set(log.keys()) == required


def test_broadcast_logs_ad_name_null_for_programs():
    for log in generate_broadcast_logs(days=7):
        if log["segment_type"] == "program":
            assert log["ad_name"] is None
            assert log["landing_page_slug"] is None


def test_broadcast_logs_ad_name_set_for_ad_breaks():
    logs = generate_broadcast_logs(days=7)
    ad_breaks = [l for l in logs if l["segment_type"] == "ad_break"]
    assert len(ad_breaks) > 0
    for l in ad_breaks:
        assert l["ad_name"] is not None
        assert l["landing_page_slug"] is not None


def test_broadcast_logs_channels():
    channels = {l["channel"] for l in generate_broadcast_logs(days=7)}
    assert channels <= {"Jade", "J2", "myTV SUPER"}


def test_broadcast_logs_duration_positive():
    for log in generate_broadcast_logs(days=3):
        assert log["duration_seconds"] > 0


def test_broadcast_logs_scales_with_days():
    logs_7 = generate_broadcast_logs(days=7)
    logs_14 = generate_broadcast_logs(days=14)
    assert len(logs_14) > len(logs_7)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_broadcast.py -v
```

Expected: `ImportError` — `generators.broadcast` does not exist yet.

- [ ] **Step 3: Write generators/broadcast.py**

```python
import uuid
import random
from datetime import date, datetime, timedelta, timezone

PROGRAMS = [
    {"name": "翡翠台六點半新聞報道", "channel": "Jade",       "hour": 18, "minute": 30, "duration": 3600},
    {"name": "東張西望",             "channel": "Jade",       "hour": 19, "minute": 30, "duration": 1800},
    {"name": "新聞女王",             "channel": "Jade",       "hour": 20, "minute": 30, "duration": 5400},
    {"name": "家族榮耀",             "channel": "Jade",       "hour": 22, "minute": 0,  "duration": 3600},
    {"name": "愛回家之開心速遞",     "channel": "J2",         "hour": 19, "minute": 0,  "duration": 1800},
    {"name": "娛樂大班",             "channel": "myTV SUPER", "hour": 20, "minute": 0,  "duration": 3600},
]

ADS = [
    {"name": "萬寧健康生活",     "slug": "/bigbigshop/beauty"},
    {"name": "港鐵MTR出行",      "slug": "/mytvsuper"},
    {"name": "國泰航空優惠",     "slug": "/mytvsuper"},
    {"name": "百佳超市週末特賣", "slug": "/bigbigshop/food"},
    {"name": "恒生銀行信用卡",   "slug": "/mytvsuper"},
    {"name": "豐澤電器特賣",     "slug": "/bigbigshop/electronics"},
    {"name": "莎莎護膚品",       "slug": "/bigbigshop/beauty"},
    {"name": "PARKnSHOP新品",    "slug": "/bigbigshop/food"},
]


def generate_broadcast_logs(days=30, reference_date=None):
    if reference_date is None:
        reference_date = date.today()
    start_date = reference_date - timedelta(days=days - 1)
    logs = []
    for day_offset in range(days):
        current = start_date + timedelta(days=day_offset)
        for program in PROGRAMS:
            prog_start = datetime(
                current.year, current.month, current.day,
                program["hour"], program["minute"], 0,
                tzinfo=timezone.utc,
            )
            logs.append({
                "log_id": f"bl_{uuid.uuid4().hex[:12]}",
                "channel": program["channel"],
                "program_name": program["name"],
                "segment_type": "program",
                "ad_name": None,
                "landing_page_slug": None,
                "air_start_timestamp": prog_start.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "duration_seconds": program["duration"],
            })
            for offset in range(1200, program["duration"], 1200):
                ad = random.choice(ADS)
                ad_start = prog_start + timedelta(seconds=offset)
                logs.append({
                    "log_id": f"bl_{uuid.uuid4().hex[:12]}",
                    "channel": program["channel"],
                    "program_name": program["name"],
                    "segment_type": "ad_break",
                    "ad_name": ad["name"],
                    "landing_page_slug": ad["slug"],
                    "air_start_timestamp": ad_start.strftime("%Y-%m-%d %H:%M:%S UTC"),
                    "duration_seconds": random.randint(30, 90),
                })
    return logs
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_broadcast.py -v
```

Expected: all 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add generators/broadcast.py tests/test_broadcast.py
git commit -m "feat: broadcast log generator with TVB schedule and tests"
```

---

## Task 5: GA4 Event Generator + Tests

**Files:**
- Create: `generators/ga4.py`
- Create: `tests/test_ga4.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_ga4.py`:

```python
import pytest
from datetime import datetime, timezone, timedelta
from generators.crm import generate_members
from generators.broadcast import generate_broadcast_logs
from generators.ga4 import generate_ga4_events


@pytest.fixture(scope="module")
def base_data():
    members = generate_members(200)
    logs = generate_broadcast_logs(days=7)
    return members, logs


def test_ga4_events_total_count(base_data):
    members, logs = base_data
    events = generate_ga4_events(members, logs, n_baseline=500, n_correlated=50)
    assert len(events) == 550


def test_ga4_events_required_fields(base_data):
    members, logs = base_data
    required = {"event_date", "event_timestamp", "event_name", "user_id",
                "user_pseudo_id", "event_params", "device", "geo"}
    for e in generate_ga4_events(members, logs, n_baseline=10, n_correlated=2):
        assert set(e.keys()) == required


def test_ga4_event_params_structure(base_data):
    members, logs = base_data
    for e in generate_ga4_events(members, logs, n_baseline=20, n_correlated=5):
        for param in e["event_params"]:
            assert "key" in param
            assert "value" in param
            assert set(param["value"].keys()) == {"string_value", "int_value", "float_value", "double_value"}


def test_ga4_event_names_valid(base_data):
    members, logs = base_data
    valid = {"page_view", "video_start", "video_complete", "search", "purchase", "session_start"}
    for e in generate_ga4_events(members, logs, n_baseline=100, n_correlated=10):
        assert e["event_name"] in valid


def test_ga4_geo_is_hong_kong(base_data):
    members, logs = base_data
    for e in generate_ga4_events(members, logs, n_baseline=50, n_correlated=5):
        assert e["geo"]["country"] == "Hong Kong"
        assert e["geo"]["city"] in ("香港島", "九龍", "新界")


def test_ga4_event_date_matches_timestamp(base_data):
    members, logs = base_data
    for e in generate_ga4_events(members, logs, n_baseline=20, n_correlated=5):
        ts = datetime.fromtimestamp(e["event_timestamp"] / 1_000_000, tz=timezone.utc)
        assert e["event_date"] == ts.strftime("%Y%m%d")


def test_ga4_correlated_events_are_page_views_near_ad_breaks(base_data):
    """Events generated with n_baseline=0 must all be page_views within 5 min of an ad break."""
    members, logs = base_data
    ad_breaks = [l for l in logs if l["segment_type"] == "ad_break"]

    def parse_ts(s):
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)

    ad_windows = [(parse_ts(a["air_start_timestamp"]),
                   parse_ts(a["air_start_timestamp"]) + timedelta(seconds=300))
                  for a in ad_breaks]

    for e in generate_ga4_events(members, logs, n_baseline=0, n_correlated=30):
        assert e["event_name"] == "page_view"
        event_ts = datetime.fromtimestamp(e["event_timestamp"] / 1_000_000, tz=timezone.utc)
        near = any(start <= event_ts <= end for start, end in ad_windows)
        assert near, f"Correlated event at {event_ts} not within any ad break window"


def test_ga4_some_events_have_user_id(base_data):
    members, logs = base_data
    events = generate_ga4_events(members, logs, n_baseline=300, n_correlated=30)
    logged_in = [e for e in events if e["user_id"] is not None]
    assert len(logged_in) > 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_ga4.py -v
```

Expected: `ImportError` — `generators.ga4` does not exist yet.

- [ ] **Step 3: Write generators/ga4.py**

```python
import uuid
import random
from datetime import date, datetime, timedelta, timezone

EVENT_NAMES = ["page_view", "video_start", "video_complete", "search", "purchase", "session_start"]
EVENT_WEIGHTS = [0.35, 0.20, 0.15, 0.10, 0.05, 0.15]

CONTENT_IDS = [
    "drama_news_queen", "drama_family_honor", "variety_come_home_love",
    "drama_forensic_heroes_v", "variety_east_week", "news_630",
    "mytvsuper_super_agent", "mytvsuper_volleyball", "sports_hk_league",
]

PAGE_LOCATIONS = [
    "/mytvsuper", "/bigbigshop", "/bigbigshop/beauty", "/bigbigshop/electronics",
    "/bigbigshop/food", "/bigbigshop/fashion", "/home", "/search", "/live",
]

DEVICES = [
    {"category": "mobile",  "operating_system": "Android",   "mobile_brand_name": "Samsung"},
    {"category": "mobile",  "operating_system": "iOS",       "mobile_brand_name": "Apple"},
    {"category": "mobile",  "operating_system": "Android",   "mobile_brand_name": "Huawei"},
    {"category": "tablet",  "operating_system": "iOS",       "mobile_brand_name": "Apple"},
    {"category": "desktop", "operating_system": "Windows",   "mobile_brand_name": ""},
    {"category": "desktop", "operating_system": "Macintosh", "mobile_brand_name": ""},
]

CITIES = ["香港島", "九龍", "新界"]


def _param(key, string_value=None, int_value=None):
    return {
        "key": key,
        "value": {
            "string_value": string_value,
            "int_value": int_value,
            "float_value": None,
            "double_value": None,
        },
    }


def _make_event_params(event_name, page_location, content_id=None):
    params = [_param("page_location", string_value=page_location)]
    if event_name in ("video_start", "video_complete") and content_id:
        params.append(_param("content_id", string_value=content_id))
        params.append(_param("video_title", string_value=content_id.replace("_", " ").title()))
    if event_name == "page_view":
        params.append(_param("engagement_time_msec", int_value=random.randint(1000, 120000)))
    return params


def _build_event(event_name, ts, user_id, page_location, content_id=None):
    return {
        "event_date": ts.strftime("%Y%m%d"),
        "event_timestamp": int(ts.timestamp() * 1_000_000),
        "event_name": event_name,
        "user_id": user_id,
        "user_pseudo_id": (
            f"GA1.1.{random.randint(100_000_000, 999_999_999)}"
            f".{random.randint(1_000_000_000, 9_999_999_999)}"
        ),
        "event_params": _make_event_params(event_name, page_location, content_id),
        "device": random.choice(DEVICES),
        "geo": {"country": "Hong Kong", "city": random.choice(CITIES)},
    }


def generate_ga4_events(members, broadcast_logs, n_baseline=28000, n_correlated=2000,
                        reference_date=None):
    if reference_date is None:
        reference_date = date.today()

    eligible = [m for m in members if m["subscription_status"] in ("active", "expiring_soon")]
    ga4_members = random.sample(eligible, min(500, len(eligible)))

    start_dt = datetime(
        reference_date.year, reference_date.month, reference_date.day,
        tzinfo=timezone.utc,
    ) - timedelta(days=29)
    end_dt = start_dt + timedelta(days=30) - timedelta(seconds=1)
    span = int((end_dt - start_dt).total_seconds())

    events = []

    for _ in range(n_baseline):
        ts = start_dt + timedelta(seconds=random.randint(0, span))
        event_name = random.choices(EVENT_NAMES, weights=EVENT_WEIGHTS)[0]
        page_location = random.choice(PAGE_LOCATIONS)
        content_id = random.choice(CONTENT_IDS) if event_name in ("video_start", "video_complete") else None
        user_id = random.choice(ga4_members)["user_id"] if ga4_members and random.random() < 0.3 else None
        events.append(_build_event(event_name, ts, user_id, page_location, content_id))

    ad_breaks = [l for l in broadcast_logs if l["segment_type"] == "ad_break"]
    for _ in range(n_correlated):
        ad = random.choice(ad_breaks)
        air_time = datetime.strptime(ad["air_start_timestamp"], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
        ts = air_time + timedelta(seconds=random.uniform(0, 300))
        page_location = ad["landing_page_slug"]
        user_id = random.choice(ga4_members)["user_id"] if ga4_members and random.random() < 0.3 else None
        events.append(_build_event("page_view", ts, user_id, page_location))

    return events
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_ga4.py -v
```

Expected: all 8 tests PASS.

- [ ] **Step 5: Run the full test suite**

```bash
pytest -v
```

Expected: all tests PASS (crm + broadcast + ga4).

- [ ] **Step 6: Commit**

```bash
git add generators/ga4.py tests/test_ga4.py
git commit -m "feat: GA4 event generator with engineered ad-break correlation and tests"
```

---

## Task 6: Main CLI + BigQuery Upload

**Files:**
- Create: `generate_data.py`

- [ ] **Step 1: Write generate_data.py**

```python
#!/usr/bin/env python3
"""Generate TVB demo mock data and batch-upload to BigQuery."""

import argparse
import sys

from google.cloud import bigquery

from generators.crm import generate_members, generate_transactions
from generators.broadcast import generate_broadcast_logs
from generators.ga4 import generate_ga4_events
from generators.schema import (
    CRM_MEMBERS_SCHEMA,
    CRM_TRANSACTIONS_SCHEMA,
    BROADCAST_LOGS_SCHEMA,
    GA4_EVENTS_SCHEMA,
)


def upload(client, project, dataset, table_id, rows, schema):
    table_ref = f"{project}.{dataset}.{table_id}"
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition="WRITE_TRUNCATE",
    )
    job = client.load_table_from_json(rows, table_ref, job_config=job_config)
    job.result()
    print(f"  {table_id}: {len(rows):,} rows loaded.")


def main():
    parser = argparse.ArgumentParser(description="Load TVB demo data into BigQuery")
    parser.add_argument("--project", required=True, help="GCP project ID")
    parser.add_argument("--dataset", default="tvb_demo", help="BigQuery dataset name")
    args = parser.parse_args()

    client = bigquery.Client(project=args.project)
    dataset_obj = bigquery.Dataset(f"{args.project}.{args.dataset}")
    dataset_obj.location = "US"
    client.create_dataset(dataset_obj, exists_ok=True)
    print(f"Dataset {args.project}.{args.dataset} ready.")

    print("Generating and uploading crm_members (2,000 rows)...")
    members = generate_members(2000)
    upload(client, args.project, args.dataset, "crm_members", members, CRM_MEMBERS_SCHEMA)

    print("Generating and uploading crm_transactions (5,000 rows)...")
    transactions = generate_transactions(members, 5000)
    upload(client, args.project, args.dataset, "crm_transactions", transactions, CRM_TRANSACTIONS_SCHEMA)

    print("Generating and uploading broadcast_logs (~800 rows)...")
    broadcast_logs = generate_broadcast_logs(30)
    upload(client, args.project, args.dataset, "broadcast_logs", broadcast_logs, BROADCAST_LOGS_SCHEMA)

    print("Generating and uploading ga4_events (30,000 rows)...")
    events = generate_ga4_events(members, broadcast_logs, n_baseline=28000, n_correlated=2000)
    upload(client, args.project, args.dataset, "ga4_events", events, GA4_EVENTS_SCHEMA)

    print("Done. Run the SQL files in BigQuery console to explore the use cases.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify the script parses correctly (no BQ connection needed)**

```bash
python generate_data.py --help
```

Expected:
```
usage: generate_data.py [-h] --project PROJECT [--dataset DATASET]
```

- [ ] **Step 3: Commit**

```bash
git add generate_data.py
git commit -m "feat: CLI script to generate and upload all TVB demo data to BigQuery"
```

---

## Task 7: Use Case 1 SQL — Super Fan Ranking

**Files:**
- Create: `use_case_1_superfan.sql`

- [ ] **Step 1: Write use_case_1_superfan.sql**

Replace `YOUR_PROJECT` with your GCP project ID before running.

```sql
-- Use Case 1a: 360° Super Fan Ranking
-- Joins GA4 engagement + CRM tier + Big Big Shop spend into a composite score.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
engagement AS (
  SELECT
    user_id,
    COUNTIF(event_name = 'session_start')    AS session_count,
    COUNTIF(event_name = 'video_complete')   AS video_completions,
    COUNTIF(event_name = 'video_start')      AS video_starts,
    SAFE_DIVIDE(
      COUNTIF(event_name = 'video_complete'),
      NULLIF(COUNTIF(event_name = 'video_start'), 0)
    )                                        AS completion_rate
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE user_id IS NOT NULL
  GROUP BY user_id
),

spend AS (
  SELECT
    user_id,
    COUNT(*)         AS transaction_count,
    SUM(amount_hkd)  AS total_spend_hkd
  FROM `YOUR_PROJECT.tvb_demo.crm_transactions`
  GROUP BY user_id
),

members AS (
  SELECT
    user_id,
    tier,
    CASE tier
      WHEN 'Diamond' THEN 3
      WHEN 'Gold'    THEN 2
      WHEN 'Silver'  THEN 1
      ELSE 0
    END AS tier_score
  FROM `YOUR_PROJECT.tvb_demo.crm_members`
  WHERE subscription_status IN ('active', 'expiring_soon')
),

scored AS (
  SELECT
    m.user_id,
    m.tier,
    COALESCE(e.session_count, 0)      AS session_count,
    COALESCE(e.video_completions, 0)  AS video_completions,
    COALESCE(e.completion_rate, 0)    AS completion_rate,
    COALESCE(s.transaction_count, 0)  AS transaction_count,
    COALESCE(s.total_spend_hkd, 0)   AS total_spend_hkd,
    (m.tier_score * 10)
      + (COALESCE(e.session_count, 0) * 0.5)
      + (COALESCE(e.video_completions, 0) * 2)
      + (COALESCE(s.total_spend_hkd, 0) * 0.01) AS composite_score
  FROM members m
  LEFT JOIN engagement e USING (user_id)
  LEFT JOIN spend      s USING (user_id)
)

SELECT
  ROW_NUMBER() OVER (ORDER BY composite_score DESC) AS rank,
  user_id,
  tier,
  session_count,
  video_completions,
  ROUND(completion_rate * 100, 1)  AS completion_rate_pct,
  transaction_count,
  ROUND(total_spend_hkd, 2)        AS total_spend_hkd,
  ROUND(composite_score, 2)        AS composite_score
FROM scored
ORDER BY composite_score DESC
LIMIT 20;
```

- [ ] **Step 2: Commit**

```bash
git add use_case_1_superfan.sql
git commit -m "feat: Use Case 1a - super fan ranking SQL"
```

---

## Task 8: Use Case 1 SQL — Churn Risk Cohort

**Files:**
- Create: `use_case_1_churn.sql`

- [ ] **Step 1: Write use_case_1_churn.sql**

```sql
-- Use Case 1b: Churn Risk Cohort
-- Members whose subscription expires within 30 days AND GA4 sessions dropped >50%
-- in the last 14 days vs the prior 14 days. Ready for retention campaign trigger.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
session_counts AS (
  SELECT
    user_id,
    COUNTIF(
      event_name = 'session_start'
      AND PARSE_DATE('%Y%m%d', event_date)
            >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
    ) AS sessions_last_14d,
    COUNTIF(
      event_name = 'session_start'
      AND PARSE_DATE('%Y%m%d', event_date)
            >= DATE_SUB(CURRENT_DATE(), INTERVAL 28 DAY)
      AND PARSE_DATE('%Y%m%d', event_date)
            <  DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
    ) AS sessions_prior_14d
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE user_id IS NOT NULL
  GROUP BY user_id
),

expiring_members AS (
  SELECT
    m.user_id,
    m.tier,
    m.subscription_expiry,
    DATE_DIFF(m.subscription_expiry, CURRENT_DATE(), DAY)  AS days_to_expiry,
    COALESCE(s.sessions_last_14d, 0)                       AS sessions_last_14d,
    COALESCE(s.sessions_prior_14d, 0)                      AS sessions_prior_14d,
    SAFE_DIVIDE(
      COALESCE(s.sessions_last_14d, 0),
      NULLIF(COALESCE(s.sessions_prior_14d, 0), 0)
    )                                                       AS session_retention_ratio
  FROM `YOUR_PROJECT.tvb_demo.crm_members` m
  LEFT JOIN session_counts s USING (user_id)
  WHERE
    m.subscription_status IN ('active', 'expiring_soon')
    AND DATE_DIFF(m.subscription_expiry, CURRENT_DATE(), DAY) BETWEEN 0 AND 30
)

SELECT
  user_id,
  tier,
  subscription_expiry,
  days_to_expiry,
  sessions_last_14d,
  sessions_prior_14d,
  ROUND(COALESCE(session_retention_ratio, 0) * 100, 1) AS session_retention_pct,
  CASE
    WHEN session_retention_ratio < 0.5 OR sessions_prior_14d = 0 THEN 'HIGH'
    WHEN session_retention_ratio < 0.75                           THEN 'MEDIUM'
    ELSE                                                               'LOW'
  END AS churn_risk_level
FROM expiring_members
WHERE session_retention_ratio < 0.5 OR sessions_prior_14d = 0
ORDER BY days_to_expiry ASC, sessions_last_14d ASC;
```

- [ ] **Step 2: Commit**

```bash
git add use_case_1_churn.sql
git commit -m "feat: Use Case 1b - churn risk cohort SQL"
```

---

## Task 9: Use Case 2 SQL — Per-Ad Traffic Lift

**Files:**
- Create: `use_case_2_lift.sql`

- [ ] **Step 1: Write use_case_2_lift.sql**

```sql
-- Use Case 2a: Per-Ad Traffic Lift
-- For each ad break, counts GA4 page_views on the landing_page_slug
-- in the 5 minutes before vs after the ad aired.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
ad_breaks AS (
  SELECT
    log_id,
    channel,
    program_name,
    ad_name,
    landing_page_slug,
    CAST(air_start_timestamp AS TIMESTAMP)                              AS air_ts,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL -5 MINUTE) AS window_before_start,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL  5 MINUTE) AS window_after_end
  FROM `YOUR_PROJECT.tvb_demo.broadcast_logs`
  WHERE segment_type = 'ad_break'
),

page_views AS (
  SELECT
    TIMESTAMP_MICROS(event_timestamp) AS event_ts,
    (
      SELECT ep.value.string_value
      FROM UNNEST(event_params) AS ep
      WHERE ep.key = 'page_location'
      LIMIT 1
    ) AS page_location
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE event_name = 'page_view'
),

lift AS (
  SELECT
    a.log_id,
    a.channel,
    a.program_name,
    a.ad_name,
    a.landing_page_slug,
    a.air_ts,
    COUNTIF(p.event_ts BETWEEN a.window_before_start AND a.air_ts)        AS views_before,
    COUNTIF(p.event_ts BETWEEN a.air_ts AND a.window_after_end)           AS views_after
  FROM ad_breaks a
  LEFT JOIN page_views p
    ON p.page_location LIKE CONCAT('%', a.landing_page_slug, '%')
  GROUP BY 1, 2, 3, 4, 5, 6
)

SELECT
  log_id,
  channel,
  program_name,
  ad_name,
  landing_page_slug,
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', air_ts, 'Asia/Hong_Kong') AS air_time_hkt,
  views_before,
  views_after,
  views_after - views_before                                    AS absolute_lift,
  ROUND(
    SAFE_DIVIDE(views_after - views_before, NULLIF(views_before, 0)) * 100,
    1
  )                                                             AS lift_pct
FROM lift
ORDER BY lift_pct DESC
LIMIT 50;
```

- [ ] **Step 2: Commit**

```bash
git add use_case_2_lift.sql
git commit -m "feat: Use Case 2a - per-ad traffic lift SQL"
```

---

## Task 10: Use Case 2 SQL — Best-Performing Ad Slots

**Files:**
- Create: `use_case_2_slots.sql`

- [ ] **Step 1: Write use_case_2_slots.sql**

```sql
-- Use Case 2b: Best-Performing Ad Slots
-- Ranks program/time-slot combinations by average post-airing traffic lift
-- across 30 days. Use to set premium CPM pricing for high-lift slots.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
ad_breaks AS (
  SELECT
    log_id,
    channel,
    program_name,
    landing_page_slug,
    CAST(air_start_timestamp AS TIMESTAMP)                              AS air_ts,
    EXTRACT(HOUR FROM CAST(air_start_timestamp AS TIMESTAMP) AT TIME ZONE 'Asia/Hong_Kong') AS air_hour_hkt,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL -5 MINUTE) AS before_start,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL  5 MINUTE) AS after_end
  FROM `YOUR_PROJECT.tvb_demo.broadcast_logs`
  WHERE segment_type = 'ad_break'
),

page_views AS (
  SELECT
    TIMESTAMP_MICROS(event_timestamp) AS event_ts,
    (
      SELECT ep.value.string_value
      FROM UNNEST(event_params) AS ep
      WHERE ep.key = 'page_location'
      LIMIT 1
    ) AS page_location
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE event_name = 'page_view'
),

lift_per_ad AS (
  SELECT
    a.log_id,
    a.channel,
    a.program_name,
    a.air_hour_hkt,
    COUNTIF(p.event_ts BETWEEN a.before_start AND a.air_ts)   AS views_before,
    COUNTIF(p.event_ts BETWEEN a.air_ts AND a.after_end)      AS views_after
  FROM ad_breaks a
  LEFT JOIN page_views p
    ON p.page_location LIKE CONCAT('%', a.landing_page_slug, '%')
  GROUP BY 1, 2, 3, 4
),

slot_performance AS (
  SELECT
    program_name,
    channel,
    air_hour_hkt,
    COUNT(*)                                                              AS ad_breaks_sampled,
    ROUND(AVG(SAFE_DIVIDE(views_after - views_before,
                          NULLIF(views_before, 0)) * 100), 1)            AS avg_lift_pct,
    ROUND(AVG(views_after), 1)                                           AS avg_post_air_views
  FROM lift_per_ad
  GROUP BY 1, 2, 3
  HAVING COUNT(*) >= 2
)

SELECT
  ROW_NUMBER() OVER (ORDER BY avg_lift_pct DESC) AS rank,
  program_name,
  channel,
  CONCAT(CAST(air_hour_hkt AS STRING), ':00')    AS time_slot_hkt,
  ad_breaks_sampled,
  avg_lift_pct,
  avg_post_air_views
FROM slot_performance
ORDER BY avg_lift_pct DESC
LIMIT 15;
```

- [ ] **Step 2: Commit**

```bash
git add use_case_2_slots.sql
git commit -m "feat: Use Case 2b - best-performing ad slots SQL"
```

---

## Task 11: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
# TVB Demo — GA4 + BigQuery Mock Data

Generates realistic mock data for four BigQuery tables and runs two SQL-based
analysis use cases demonstrating GA4 + internal data integration for TVB.

## Prerequisites

- Python 3.9+
- Google Cloud project with BigQuery API enabled
- `gcloud auth application-default login` completed

## Setup

```bash
pip install -r requirements.txt
```

## Generate & Upload Data

```bash
python generate_data.py --project YOUR_GCP_PROJECT_ID
# Optional: --dataset tvb_demo (default)
```

This creates the `tvb_demo` dataset and loads four tables:
- `crm_members` — 2,000 subscriber records
- `crm_transactions` — 5,000 Big Big Shop purchases
- `broadcast_logs` — ~800 Jade/J2/myTV SUPER schedule entries (30 days)
- `ga4_events` — 30,000 events in GA4 BigQuery export format (30 days)

## Run SQL Use Cases

Open each `.sql` file in BigQuery Console, replace `YOUR_PROJECT` with your
GCP project ID, and run:

| File | Use Case |
|------|----------|
| `use_case_1_superfan.sql` | Top 20 "super fans" by composite engagement + spend score |
| `use_case_1_churn.sql` | Members expiring within 30 days with declining engagement |
| `use_case_2_lift.sql` | Traffic lift per TV ad airing (before vs after) |
| `use_case_2_slots.sql` | Best-performing program/time slots by avg lift (CPM pricing) |

## Run Tests

```bash
pytest -v
```

Tests cover all generators (no BigQuery connection required).
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup and run instructions"
```

---

## Self-Review

**Spec coverage check:**
- ✅ `ga4_events` — authentic BigQuery export schema with ARRAY<STRUCT> event_params
- ✅ `crm_members` — 2,000 rows, tier/status/expiry fields
- ✅ `crm_transactions` — 5,000 rows, FK-consistent with members
- ✅ `broadcast_logs` — 30-day Jade schedule, ad breaks with landing_page_slug
- ✅ Engineered GA4 correlation with ad breaks (n_correlated parameter)
- ✅ HK-specific content (TVB drama titles, HK advertisers, HK cities)
- ✅ Use Case 1a (super fan ranking) — composite score, ROW_NUMBER
- ✅ Use Case 1b (churn risk) — 30-day expiry window, 50% session drop threshold
- ✅ Use Case 2a (per-ad lift) — 5-min window, UNNEST(event_params), SAFE_DIVIDE
- ✅ Use Case 2b (best ad slots) — EXTRACT(HOUR), AVG lift, ranked output
- ✅ Python CLI with `--project` and `--dataset` args
- ✅ `load_table_from_json` batch upload (no streaming insert charges)
- ✅ README with setup instructions

**Type consistency:** `generate_members` → member dicts used by `generate_transactions` and `generate_ga4_events` consistently. Timestamp format `"%Y-%m-%d %H:%M:%S UTC"` used uniformly across broadcast.py and parsed consistently in ga4.py.
