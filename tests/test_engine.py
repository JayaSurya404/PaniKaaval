import json
from datetime import timedelta

import pytest

from core import weather
from core.messages import advice, format_message, validate
from core.playbook import THRESHOLDS
from core.policy import eligible
from core.risk import level, reports
from scripts.archive import PATH, START
from scripts.replay import replay

HOURS = json.loads(PATH.read_text())["hours"]


@pytest.mark.parametrize(
    "n,want",
    [
        (0, "LOW"),
        (29, "LOW"),
        (30, "WATCH"),
        (59, "WATCH"),
        (60, "HIGH"),
        (79, "HIGH"),
        (80, "SEVERE"),
        (100, "SEVERE"),
    ],
)
def test_level(n, want):
    assert level(n) == want


def test_archive():
    r, send = replay()
    assert send and r["score"] == 77 and r["minimum"] == 4.3
    assert r["factors"] == dict(
        temperature=47, cloud=12, wind=10, dew_point=5, humidity=3, duration=0
    )
    assert r["night_date"] == "2023-01-19" and r["confidence"] == "high"
    assert len(reports(HOURS, "potato", "seedling")) == 2
    assert reports(HOURS, "carrot", "root")[0]["level"] == "WATCH"


def test_warm_clear_night_cannot_reach_watch_from_weather_modifiers_alone():
    warm = [
        dict(
            h,
            temperature_2m=10.3,
            dew_point_2m=3,
            relative_humidity_2m=60,
            wind_speed_10m=0,
            cloud_cover=0,
        )
        for h in HOURS
    ]
    for crop, stages in THRESHOLDS.items():
        for stage in stages:
            for r in reports(warm, crop, stage):
                assert r["level"] == "LOW" and not r["window"]
                assert not eligible(r, START)


def test_inputs():
    cold = [
        dict(
            h,
            temperature_2m=-3,
            dew_point_2m=-9,
            cloud_cover=0,
            wind_speed_10m=0,
            relative_humidity_2m=60,
        )
        for h in HOURS
    ]
    r = reports(cold, "tea", "flush")[0]
    assert r["score"] == 100 and r["hours_below"] == 12
    assert r["window"] == ["2023-01-19T18:00", "2023-01-20T06:00"]
    warm = [dict(h, temperature_2m=12, cloud_cover=90, wind_speed_10m=7) for h in cold]
    r = reports(warm, "tea", "flush")[0]
    assert r["score"] == 0 and not r["window"]
    assert not eligible(reports(cold, "tea", "flush", stale=True)[0], START)
    cold[0]["temperature_2m"] = None
    r = reports(cold, "tea", "flush")[0]
    assert r["confidence"] == "low" and not eligible(r, START)
    assert reports([cold[0]], "tea", "flush") == []


@pytest.mark.parametrize(
    "prior,new,send",
    [
        (None, "HIGH", True),
        (None, "SEVERE", True),
        (None, "WATCH", False),
        (None, "LOW", False),
        ("HIGH", "HIGH", False),
        ("HIGH", "SEVERE", True),
        ("SEVERE", "HIGH", False),
        ("SEVERE", "SEVERE", False),
    ],
)
def test_policy(prior, new, send):
    assert eligible(dict(replay()[0], level=new), START, prior) == send


@pytest.mark.parametrize(
    "offset,send", [(-25, False), (-24, True), (0, True), (9, True), (12, False)]
)
def test_horizon(offset, send):
    assert eligible(replay()[0], START + timedelta(hours=offset)) == send


@pytest.mark.parametrize("lang", ["en", "ta", "hi"])
def test_messages(lang):
    r = replay()[0]
    for crop, stages in THRESHOLDS.items():
        for stage in stages:
            base = advice(r, crop, stage)
            item = validate(advice(r, crop, stage, lang), base, True)
            msg = format_message(item, lang)
            assert len(msg) < 600 and "4.3°C" in msg and "IST" in msg and "3. " in msg
            with pytest.raises(ValueError):
                validate(dict(item, why="5°C"), base, True)
            with pytest.raises(ValueError):
                validate(dict(item, window=None), base)
            with pytest.raises(ValueError):
                validate(dict(item, actions=["bad"] * 3), base)


def test_hour_alignment():
    raw = {key: [h[key] for h in HOURS] for key in HOURS[0]}
    assert weather.series(raw, START) == HOURS
    assert weather.series(raw, START + timedelta(hours=1))[-1]["temperature_2m"] is None
    assert "wind_speed_unit=ms" in weather.url(11, 77)
