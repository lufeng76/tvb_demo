# TVB Demo: Mock Data & BigQuery SQL Analysis — Design Spec

**Date:** 2026-04-21  
**Scope:** Two BigQuery use cases (360° User Profile + O2O Attribution) with authentic GA4 schema, Python-generated mock data (~30k events, 30 days), and four analysis queries.

---

## Goals

Demonstrate to TVB how joining GA4 raw event data (BigQuery export format) with internal CRM and broadcast log data unlocks business insights that neither system can produce alone. The demo runs on actual BigQuery with realistic HK-context data.

---

## Table Schemas

### `ga4_events` (date-partitioned by `event_date`)

Mirrors the real GA4 BigQuery export schema (`analytics_XXXXXX.events_YYYYMMDD`).

| Column | Type | Notes |
|--------|------|-------|
| `event_date` | STRING | Partition column, format `YYYYMMDD` |
| `event_timestamp` | INT64 | Microseconds since epoch |
| `event_name` | STRING | `page_view`, `video_start`, `video_complete`, `search`, `purchase`, `session_start` |
| `user_id` | STRING | Hashed CRM member ID; NULL for anonymous users |
| `user_pseudo_id` | STRING | GA4 client ID, always present |
| `event_params` | ARRAY\<STRUCT\<key STRING, value STRUCT\<string_value STRING, int_value INT64, float_value FLOAT64, double_value FLOAT64\>\>\> | Carries: `page_location`, `content_id`, `video_title`, `engagement_time_msec` |
| `device` | STRUCT\<category STRING, operating_system STRING, mobile_brand_name STRING\> | |
| `geo` | STRUCT\<country STRING, city STRING\> | Cities: 香港島, 九龍, 新界 |

**Scale:** ~30,000 events over 30 days. ~500 unique logged-in users (30% match rate to CRM).

### `crm_members`

| Column | Type | Notes |
|--------|------|-------|
| `user_id` | STRING | PK, joins to `ga4_events.user_id` |
| `tier` | STRING | `Silver` / `Gold` / `Diamond` |
| `subscription_status` | STRING | `active` / `expiring_soon` / `expired` |
| `subscription_expiry` | DATE | 15% of active members expire within 30 days |
| `registration_date` | DATE | |
| `preferred_content_type` | STRING | `drama` / `variety` / `news` / `sports` |

**Scale:** 2,000 members.

### `crm_transactions`

| Column | Type | Notes |
|--------|------|-------|
| `transaction_id` | STRING | |
| `user_id` | STRING | FK to `crm_members` |
| `product_category` | STRING | `beauty` / `electronics` / `food` / `fashion` |
| `amount_hkd` | FLOAT64 | Big Big Shop purchases |
| `transaction_timestamp` | TIMESTAMP | |

**Scale:** 5,000 transactions.

### `broadcast_logs`

| Column | Type | Notes |
|--------|------|-------|
| `log_id` | STRING | |
| `channel` | STRING | `Jade` / `J2` / `myTV SUPER` |
| `program_name` | STRING | Real TVB drama/variety titles |
| `segment_type` | STRING | `program` / `ad_break` / `sponsor_mention` |
| `ad_name` | STRING | Nullable; populated for `ad_break` rows. HK advertisers: Mannings, MTR, Cathay Pacific |
| `landing_page_slug` | STRING | e.g. `/mytvsuper`, `/bigbigshop/beauty` |
| `air_start_timestamp` | TIMESTAMP | |
| `duration_seconds` | INT64 | |

**Scale:** ~800 entries over 30 days (realistic Jade channel schedule: news 7pm, drama 8:30pm, ad breaks every ~20 min).

**Engineered correlation:** GA4 `page_view` events on matching `landing_page_slug` have an elevated occurrence rate within 0–5 minutes of each `ad_break` entry — this makes the O2O lift queries produce meaningful results.

---

## Data Generation

**Script:** `generate_data.py`  
**Dependencies:** `faker`, `google-cloud-bigquery`  
**Output:** Creates BigQuery dataset (if absent), uploads all four tables with explicit schemas. GA4 table uses date-partition configuration.

**Generation phases:**
1. Generate `crm_members` (2,000 rows) → upload
2. Generate `crm_transactions` (5,000 rows, FK-consistent with members) → upload
3. Generate `broadcast_logs` (800 rows, 30-day Jade schedule) → upload
4. Generate `ga4_events` (30,000 rows, 30 days) with engineered ad-lift correlation → upload

**HK-specific realism:**
- Drama titles from翡翠台 and myTV SUPER originals
- Advertisers: Mannings, MTR, Cathay Pacific, 百佳, PARKnSHOP
- `geo.city` values: 香港島, 九龍, 新界

---

## SQL Use Cases

### Use Case 1: 360° Super Fan & Churn Risk

**Query 1a — Super Fan Ranking**

Joins GA4 engagement depth (video completions, session count), CRM tier, and Big Big Shop spend to produce a composite score per user. Output: ranked leaderboard of top 20 "super fans."

Key BigQuery features: `UNNEST(event_params)`, CTEs, `ROW_NUMBER() OVER (ORDER BY score DESC)`.

**Query 1b — Churn Risk Cohort**

Identifies members whose subscription expires within 30 days AND whose GA4 session count in the last 14 days has dropped >50% vs the prior 14 days. Output: user list ready for a retention campaign trigger.

Key BigQuery features: `TIMESTAMP_DIFF`, `COUNTIF`, window-period CTEs, `DATE_DIFF`.

---

### Use Case 2: O2O Attribution — TV Ad to Online Traffic Lift

**Query 2a — Per-Ad Traffic Lift**

For each `ad_break` in `broadcast_logs`, counts GA4 `page_view` hits on the corresponding `landing_page_slug` in the 5-minute window before vs after the ad aired. Output: lift percentage per ad event.

Key BigQuery features: `TIMESTAMP_DIFF`, self-join on time window, `SAFE_DIVIDE`.

**Query 2b — Best-Performing Ad Slots**

Aggregates across all 30 days to rank program/time-slot combinations by average post-airing traffic lift. Output: ranked slot table for premium CPM pricing decisions.

Key BigQuery features: `EXTRACT(HOUR FROM ...)`, `AVG()`, `ORDER BY avg_lift DESC`.

---

## File Structure

```
tvb_demo/
├── generate_data.py        # Data generation + BigQuery upload
├── use_case_1_superfan.sql # Query 1a: super fan ranking
├── use_case_1_churn.sql    # Query 1b: churn risk cohort
├── use_case_2_lift.sql     # Query 2a: per-ad traffic lift
├── use_case_2_slots.sql    # Query 2b: best-performing ad slots
└── README.md               # Setup instructions (BQ project, dataset name, how to run)
```

---

## Setup Requirements

- Google Cloud project with BigQuery API enabled
- `GOOGLE_CLOUD_PROJECT` env var set, or passed as CLI arg to `generate_data.py`
- Dataset name: `tvb_demo` (configurable)
- Auth: `gcloud auth application-default login`
