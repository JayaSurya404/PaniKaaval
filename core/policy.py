from datetime import datetime, timedelta

from .risk import LEVELS
from .weather import IST


def eligible(report, now, highest=None):
    """Caller supplies highest delivered level for this farm and evening date."""
    if now.tzinfo is None:
        raise ValueError("Use an aware timestamp")
    start = datetime.fromisoformat(report["night_date"]).replace(hour=18, tzinfo=IST)
    return (
        report["usable"]
        and report["level"] in ("HIGH", "SEVERE")
        and start - timedelta(hours=24) <= now < start + timedelta(hours=12)
        and (highest is None or LEVELS.index(report["level"]) > LEVELS.index(highest))
    )
