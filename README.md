# TVB Demo — GA4 + BigQuery Mock Data

Generates realistic HK-context mock data for four BigQuery tables, then runs two
SQL-based analysis use cases demonstrating GA4 + internal business data integration.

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
# Optional: --dataset tvb_demo  (this is the default)
```

This creates the `tvb_demo` dataset and loads four tables:

| Table | Rows | Description |
|-------|------|-------------|
| `crm_members` | 2,000 | myTV SUPER subscriber records (tier, expiry, preferences) |
| `crm_transactions` | 5,000 | Big Big Shop purchase history |
| `broadcast_logs` | ~800 | Jade / J2 / myTV SUPER schedule for 30 days, including ad breaks |
| `ga4_events` | 30,000 | Events in GA4 BigQuery export format; page_views are engineered to spike after ad breaks |

## Run SQL Use Cases

Open each `.sql` file in BigQuery Console, replace `YOUR_PROJECT` with your GCP
project ID, and run:

| File | Use Case | Key insight |
|------|----------|-------------|
| `use_case_1_superfan.sql` | Top 20 super fans | Composite score: content depth + spend + tier |
| `use_case_1_churn.sql` | Churn risk cohort | Expiring within 30 days + sessions dropped >50% |
| `use_case_2_lift.sql` | Per-ad traffic lift | Page views before vs after each TV ad airing |
| `use_case_2_slots.sql` | Best ad slots (CPM) | Average lift ranked by program/time slot |

## Run Tests

Tests cover all three generator modules. No BigQuery connection required.

```bash
pytest -v
```

## Architecture

```
generate_data.py          ← CLI entry point
generators/
  crm.py                  ← generate_members(), generate_transactions()
  broadcast.py            ← generate_broadcast_logs()
  ga4.py                  ← generate_ga4_events() with ad-break correlation
  schema.py               ← BigQuery SchemaField definitions
tests/
  test_crm.py
  test_broadcast.py
  test_ga4.py
```

The GA4 event generator injects ~2,000 `page_view` events that land within 5 minutes
of ad break timestamps, targeting the ad's `landing_page_slug`. This makes the O2O
lift queries produce meaningful non-zero results in the demo.
