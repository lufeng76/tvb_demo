from generators.broadcast import generate_broadcast_logs


def test_broadcast_logs_minimum_count():
    logs = generate_broadcast_logs(days=30)
    assert len(logs) > 100


def test_broadcast_logs_fields():
    required = {
        "log_id", "channel", "program_name", "segment_type",
        "ad_name", "landing_page_slug", "air_start_timestamp", "duration_seconds",
    }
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
