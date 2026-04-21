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
            # Ad break every 20 minutes within the program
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
