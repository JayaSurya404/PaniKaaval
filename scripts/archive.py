"""Recreate the selected Ooty replay from Open-Meteo."""

import json
from datetime import datetime
from pathlib import Path

from core.weather import IST, fetch, series, url

SOURCE = url(11.41, 76.70, ("2023-01-19", "2023-01-21"))
START = datetime(2023, 1, 19, 18, tzinfo=IST)
PATH = Path(__file__).resolve().parents[1] / "fixtures" / "ooty.json"


def save(hourly):
    data = dict(
        source=SOURCE,
        credit="Open-Meteo (CC BY 4.0)",
        night="2023-01-19",
        simulated=False,
        note="Historical weather, field frost unconfirmed",
        as_of=START.isoformat(),
        hours=series(hourly, START),
    )
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    save(fetch(SOURCE))
