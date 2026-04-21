import uuid
import random
from datetime import date, datetime, timedelta, timezone

EVENT_NAMES = ["page_view", "video_start", "video_complete", "search", "purchase", "session_start"]
EVENT_WEIGHTS = [0.35, 0.20, 0.15, 0.10, 0.05, 0.15]

CONTENT_IDS = [
    "drama_news_queen",
    "drama_family_honor",
    "variety_come_home_love",
    "drama_forensic_heroes_v",
    "variety_east_week",
    "news_630",
    "mytvsuper_super_agent",
    "mytvsuper_volleyball",
    "sports_hk_league",
]

PAGE_LOCATIONS = [
    "/mytvsuper",
    "/bigbigshop",
    "/bigbigshop/beauty",
    "/bigbigshop/electronics",
    "/bigbigshop/food",
    "/bigbigshop/fashion",
    "/home",
    "/search",
    "/live",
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

_TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S UTC"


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
        params.append(_param("video_title",
                             string_value=content_id.replace("_", " ").title()))
    if event_name == "page_view":
        params.append(_param("engagement_time_msec",
                             int_value=random.randint(1000, 120000)))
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

    eligible = [m for m in members
                if m["subscription_status"] in ("active", "expiring_soon")]
    ga4_members = random.sample(eligible, min(500, len(eligible)))

    start_dt = (
        datetime(reference_date.year, reference_date.month, reference_date.day,
                 tzinfo=timezone.utc)
        - timedelta(days=29)
    )
    span_seconds = 30 * 24 * 3600 - 1

    events = []

    for _ in range(n_baseline):
        ts = start_dt + timedelta(seconds=random.randint(0, span_seconds))
        event_name = random.choices(EVENT_NAMES, weights=EVENT_WEIGHTS)[0]
        page_location = random.choice(PAGE_LOCATIONS)
        content_id = (
            random.choice(CONTENT_IDS)
            if event_name in ("video_start", "video_complete") else None
        )
        user_id = (
            random.choice(ga4_members)["user_id"]
            if ga4_members and random.random() < 0.3 else None
        )
        events.append(_build_event(event_name, ts, user_id, page_location, content_id))

    ad_breaks = [l for l in broadcast_logs if l["segment_type"] == "ad_break"]
    for _ in range(n_correlated):
        ad = random.choice(ad_breaks)
        air_time = datetime.strptime(
            ad["air_start_timestamp"], _TIMESTAMP_FORMAT
        ).replace(tzinfo=timezone.utc)
        ts = air_time + timedelta(seconds=random.uniform(0, 300))
        page_location = ad["landing_page_slug"]
        user_id = (
            random.choice(ga4_members)["user_id"]
            if ga4_members and random.random() < 0.3 else None
        )
        events.append(_build_event("page_view", ts, user_id, page_location))

    return events
