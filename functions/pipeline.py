import json
import logging
import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import boto3
from botocore.config import Config

from core import policy, risk, weather
from functions import advisor, storage

log = logging.getLogger(__name__)


def now():
    return datetime.now(weather.IST)


@lru_cache
def parameter(name):
    if os.environ.get("PANIKAAVAL_LOCAL") == "1":
        return Path(".local", name).read_text(encoding="utf8").strip()
    return boto3.client("ssm").get_parameter(
        Name="/panikaaval/telegram/" + name, WithDecryption=True
    )["Parameter"]["Value"]


def telegram(chat, text):
    token = parameter("token")
    req = Request(
        "https://api.telegram.org/bot" + token + "/sendMessage",
        data=json.dumps(dict(chat_id=chat, text=text)).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=5) as res:
            return "sent" if json.load(res)["ok"] else "failed"
    except HTTPError as e:
        return "failed" if e.code < 500 else "unknown"
    except Exception:
        return "unknown"


def advise(farm, r):
    event = dict(report=r, **{k: farm[k] for k in ("crop", "stage", "language")})
    if os.environ.get("PANIKAAVAL_LOCAL") == "1":
        try:
            from functions.local_advice import messages

            return messages(event)
        except Exception as e:
            log.warning("Local Strands fallback: %s", type(e).__name__)
            return advisor.handler(event, None)
    try:
        client = boto3.client(
            "lambda",
            config=Config(
                read_timeout=18, connect_timeout=2, retries={"total_max_attempts": 1}
            ),
        )
        result = client.invoke(
            FunctionName=os.environ["ADVISOR"], Payload=json.dumps(event).encode()
        )
        if "FunctionError" in result:
            raise ValueError()
        return json.load(result["Payload"])
    except Exception as e:
        log.warning("Advice unavailable: %s", type(e).__name__)
        return advisor.handler(event, None)


def deliver(farm, r, msg, replay=None):
    chat = parameter("test-chat-id") if replay else farm["chat_id"]
    row = dict(
        farm_id=farm["farm_id"],
        night_key=r["night_date"] + "#" + r["level"],
        level=r["level"],
        score=r["score"],
        delivery_status="pending",
        **msg,
    )
    if replay:
        row["night_key"] += "#" + replay
        row["message_local"] = "[REPLAY · Ooty 2023]\n" + row["message_local"]
    parameter("token")
    if not storage.reserve(row):
        return "duplicate"
    status = telegram(chat, row["message_local"])
    row["delivery_status"] = status
    if status == "sent":
        row["sent_at"] = now().isoformat()
    else:
        log.warning("Telegram delivery: %s", status)
    storage.table("ALERTS").put_item(Item=storage.db(row))
    return status


def refresh(farm, fetch):
    hours = fetch(farm["lat"], farm["lon"])
    reports = risk.reports(hours, farm["crop"], farm["stage"])
    if not reports:
        raise ValueError("No usable night")
    storage.table("FARMS").update_item(
        Key={"farm_id": farm["farm_id"]},
        UpdateExpression="SET last_checked_at=:t,last_risk=:r,forecast=:h,reports=:all",
        ConditionExpression="active = :yes",
        ExpressionAttributeValues=storage.db(
            {
                ":t": now().isoformat(),
                ":r": reports[0],
                ":h": hours,
                ":all": reports,
                ":yes": True,
            }
        ),
    )
    return reports


def scheduled(event, context):
    fetch = lru_cache(maxsize=64)(weather.forecast)
    failures = 0
    for farm in storage.farms():
        if not farm.get("active"):
            continue
        try:
            reports = refresh(farm, fetch)
            if farm.get("demo"):
                continue
            history = storage.history(farm["farm_id"])
            # At 18:00 tomorrow's night also falls within 24h. Finish tonight first.
            for r in reports[:1]:
                prior = [
                    a["level"]
                    for a in history
                    if a["night_key"].startswith(r["night_date"] + "#")
                    and a["delivery_status"] == "sent"
                ]
                if policy.eligible(r, now(), max(prior, default=None)):
                    deliver(farm, r, advise(farm, r))
        except Exception as e:
            log.warning("Farm check failed: %s", type(e).__name__)
            failures += 1
    if failures:
        raise RuntimeError(f"{failures} checks failed")
