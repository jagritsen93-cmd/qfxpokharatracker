"""Nepal clock + your ticket price sheet (same for every audi)."""
from datetime import datetime
from zoneinfo import ZoneInfo

import config

PRICES = {
    ("tuewed", "2D"): {"PLATINUM": 250, "SOFA": 300},
    ("tuewed", "3D"): {"PLATINUM": 330, "SOFA": 380},
    ("normal", "2D"): {"PLATINUM": 420, "SOFA": 550},
    ("normal", "3D"): {"PLATINUM": 460, "SOFA": 530},
}


def now():
    """Current Nepal time as a plain (naive) datetime."""
    return datetime.now(ZoneInfo(config.TZ)).replace(tzinfo=None)


def day_type(date_str):
    return "tuewed" if datetime.strptime(date_str, "%Y-%m-%d").weekday() in (1, 2) else "normal"


def infer_fmt(date_str, platinum_price):
    """2D or 3D, worked out from the Platinum price the seat map shows ('' if unknown)."""
    for dt in (day_type(date_str), "normal", "tuewed"):
        for fmt in ("2D", "3D"):
            if abs(PRICES[(dt, fmt)]["PLATINUM"] - platinum_price) < 0.5:
                return fmt
    return ""
