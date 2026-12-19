import hashlib
import hmac
import json
import os
import time

from functions import pipeline, storage
from scripts.archive import PATH
from scripts.replay import replay


def respond(data, status=200):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(data, ensure_ascii=False),
    }


def public(farm, detail):
    out = {
        k: farm.get(k)
        for k in ("crop", "stage", "demo", "last_checked_at", "last_risk")
    }
    out.update(
        id=farm["public_id"],
        name=farm["name"] if farm.get("demo") else "Farm " + farm["public_id"][:6],
        lat=round(farm["lat"], 2),
        lon=round(farm["lon"], 2),
    )
    if detail:
        out.update(
            forecast=farm.get("forecast", []),
            reports=farm.get("reports", []),
            alerts=[
                {k: v for k, v in a.items() if k != "farm_id"}
                for a in storage.history(farm["farm_id"])
            ],
        )
    return out


def authorized(event):
    headers = event.get("headers", {})
    stamp = headers.get("x-replay-time", "")
    if not stamp.isdecimal() or len(stamp) > 11 or abs(time.time() - int(stamp)) > 60:
        return False
    signature = hmac.new(
        pipeline.parameter("replay-key").encode(),
        (stamp + "." + event["body"]).encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(headers.get("x-replay-signature", ""), signature)


def handler(event, context):
    route = event["routeKey"]
    if route == "GET /replay":
        return respond(json.loads(PATH.read_text(encoding="utf8")))
    if route == "POST /replay/run":
        try:
            body = json.loads(event.get("body") or "{}")
        except ValueError:
            return respond({"error": "Invalid JSON"}, 400)
        if (
            not isinstance(body, dict)
            or body.get("language", "ta") not in ("en", "ta", "hi")
            or type(body.get("send_to_telegram", False)) is not bool
        ):
            return respond({"error": "Invalid options"}, 400)
        send = body.get("send_to_telegram", False)
        if send and not authorized(event):
            return respond({"error": "Operator signature required"}, 403)
        farm = dict(
            farm_id="demo#ooty",
            crop="tomato",
            stage="seedling",
            language=body.get("language", "ta"),
        )
        report, allowed = replay()
        result = dict(
            report=report, eligible=allowed, delivery="preview", demo_id="ooty"
        )
        if allowed:
            msg = pipeline.advise(farm, report)
            result.update(msg)
            if send:
                result["delivery"] = pipeline.deliver(
                    farm, report, msg, replay=event["headers"]["x-replay-time"]
                )
        return respond(result)
    if os.getenv("DEMO_ONLY") == "true":
        # The publicly hosted dashboard must never expose Telegram registrations.
        farms = []
        for name in ("ooty", "coonoor", "kotagiri", "avalanche"):
            item = storage.table("FARMS").get_item(Key={"farm_id": "demo#" + name}).get("Item")
            if item and item.get("active") and item.get("demo") and item.get("public_id") == name:
                farms.append(storage.native(item))
    else:
        farms = [f for f in storage.farms() if f.get("active") and f.get("public_id")]
    if route == "GET /farms":
        return respond([public(f, False) for f in farms])
    for f in farms:
        if f["public_id"] == event["pathParameters"]["id"]:
            return respond(public(f, True))
    return respond({"error": "Farm not found"}, 404)
