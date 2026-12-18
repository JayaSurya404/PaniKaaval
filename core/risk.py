"""Deterministic risk index. Local timestamps are ISO hours in India."""

from datetime import datetime, timedelta

from .playbook import THRESHOLDS

LEVELS = ("LOW", "WATCH", "HIGH", "SEVERE")


def level(score):
    return LEVELS[sum(score >= cut for cut in (30, 60, 80))]


def reports(hours, crop, stage, *, stale=False):
    threshold = THRESHOLDS[crop][stage]
    nights = {}
    for h in hours:
        t = datetime.fromisoformat(h["time"])
        if t.hour >= 18 or t.hour < 6:
            key = (t - timedelta(hours=6)).date().isoformat()
            nights.setdefault(key, []).append(h)
    return [
        _night(key, rows, threshold, hours[0]["time"], stale)
        for key, rows in nights.items()
        if any(h["temperature_2m"] is not None for h in rows)
    ]


def _night(key, rows, threshold, start, stale):
    temps = [h["temperature_2m"] for h in rows]
    minimum = min(t for t in temps if t is not None)
    i = temps.index(minimum)
    h = rows[i]
    cloud, wind, dew, rh = (
        h[k]
        for k in (
            "cloud_cover",
            "wind_speed_10m",
            "dew_point_2m",
            "relative_humidity_2m",
        )
    )
    count = sum(t is not None and t <= threshold for t in temps)
    factors = dict(
        # With a zero floor here, a clear, dry and still 20°C night alone
        # can reach WATCH. Let warmth offset those 30 points before clamping.
        temperature=round(max(-30, min(75, 50 - 10 * (minimum - threshold)))),
        cloud=0 if cloud is None else 12 if cloud <= 25 else -8 if cloud >= 75 else 0,
        wind=0 if wind is None else 10 if wind <= 2 else -8 if wind >= 5 else 0,
        dew_point=5 if dew is not None and minimum - dew >= 4 else 0,
        humidity=3 if rh is not None and rh < 65 else 0,
        duration=10 if count >= 3 else 5 if count else 0,
    )
    score = max(0, min(100, sum(factors.values())))
    window = None

    def danger(j):
        return 0 <= j < len(rows) and temps[j] is not None and temps[j] <= threshold + 2

    if danger(i):
        a = b = i
        while danger(a - 1):
            a -= 1
        while danger(b + 1):
            b += 1
        end = datetime.fromisoformat(rows[b]["time"]) + timedelta(hours=1)
        window = [rows[a]["time"], end.isoformat(timespec="minutes")]
    lead = datetime.fromisoformat(h["time"]) - datetime.fromisoformat(start)
    gap = any(None in row.values() for row in rows)
    confidence = (
        "low"
        if gap or stale or len(rows) < 12
        else "high"
        if lead <= timedelta(hours=12)
        else "medium"
    )
    return dict(
        night_date=key,
        score=score,
        level=level(score),
        confidence=confidence,
        window=window,
        factors=factors,
        minimum=minimum,
        threshold=threshold,
        coldest_at=h["time"],
        hours_below=count,
        usable=not stale and None not in temps,
    )
