import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

IST = timezone(timedelta(hours=5, minutes=30))
FIELDS = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "cloud_cover",
    "wind_speed_10m",
]


def url(lat, lon, dates=None):
    params = dict(
        latitude=lat,
        longitude=lon,
        hourly=",".join(FIELDS),
        wind_speed_unit="ms",
        timezone="Asia/Kolkata",
    )
    if dates:
        base = "https://archive-api.open-meteo.com/v1/archive"
        params.update(start_date=dates[0], end_date=dates[1])
    else:
        base = "https://api.open-meteo.com/v1/forecast"
        params.update(forecast_days=3)
    return base + "?" + urlencode(params)


def fetch(source):
    with urlopen(source, timeout=8) as response:
        return json.load(response)["hourly"]


def series(hourly, start):
    # Take exactly 48 local hours, retaining gaps so incomplete nights are visible.
    index = {t: i for i, t in enumerate(hourly["time"])}
    result = []
    for offset in range(48):
        stamp = (start.astimezone(IST) + timedelta(hours=offset)).strftime(
            "%Y-%m-%dT%H:00"
        )
        i = index.get(stamp)
        result.append(
            {
                "time": stamp,
                **{k: hourly[k][i] if i is not None else None for k in FIELDS},
            }
        )
    return result


def forecast(lat, lon):
    return series(fetch(url(lat, lon)), datetime.now(IST))
