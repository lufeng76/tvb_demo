import pytest
from datetime import datetime, timezone, timedelta

from generators.crm import generate_members
from generators.broadcast import generate_broadcast_logs
from generators.ga4 import generate_ga4_events

_TS_FMT = "%Y-%m-%d %H:%M:%S UTC"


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
    required = {
        "event_date", "event_timestamp", "event_name", "user_id",
        "user_pseudo_id", "event_params", "device", "geo",
    }
    for e in generate_ga4_events(members, logs, n_baseline=10, n_correlated=2):
        assert set(e.keys()) == required


def test_ga4_event_params_structure(base_data):
    members, logs = base_data
    for e in generate_ga4_events(members, logs, n_baseline=20, n_correlated=5):
        for param in e["event_params"]:
            assert "key" in param
            assert "value" in param
            assert set(param["value"].keys()) == {
                "string_value", "int_value", "float_value", "double_value"
            }


def test_ga4_event_names_valid(base_data):
    members, logs = base_data
    valid = {
        "page_view", "video_start", "video_complete",
        "search", "purchase", "session_start",
    }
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

    ad_windows = [
        (
            datetime.strptime(a["air_start_timestamp"], _TS_FMT).replace(tzinfo=timezone.utc),
            datetime.strptime(a["air_start_timestamp"], _TS_FMT).replace(tzinfo=timezone.utc)
            + timedelta(seconds=300),
        )
        for a in ad_breaks
    ]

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
