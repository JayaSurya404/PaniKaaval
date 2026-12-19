"""Telegram private chats. The same handler serves Lambda and the local HTTPS bridge."""

import hmac
import json
import logging
import os
import secrets
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from botocore.exceptions import ClientError

from core.messages import NAMES
from core.playbook import THRESHOLDS
from core.weather import forecast
from functions import pipeline, storage

LANG = {"en": "English", "ta": "தமிழ்", "hi": "हिन्दी"}
STAGES = {
    "seedling": ("Seedling", "நாற்று", "पौध"),
    "vegetative": ("Leaf growth", "இலை வளர்ச்சி", "पत्तियों की वृद्धि"),
    "flowering": ("Flowering", "பூக்கும் பருவம்", "फूल आना"),
    "root": ("Root growth", "வேர் வளர்ச்சி", "जड़ की वृद्धि"),
    "tuber": ("Tuber growth", "கிழங்கு வளர்ச்சி", "कंद विकास"),
    "flush": ("New shoots", "புதிய தளிர்கள்", "नई कोंपलें"),
    "heading": ("Heading", "தலை உருவாதல்", "गाँठ बनना"),
}
HELP = (
    "/start Register a farm\n/status Check frost risk\n/language Change language\n/stop Stop alerts\n/help Commands",
    "/start பண்ணை பதிவு\n/status உறைபனி ஆபத்து\n/language மொழி மாற்றம்\n/stop எச்சரிக்கைகளை நிறுத்து\n/help உதவி",
    "/start खेत जोड़ें\n/status पाले का खतरा\n/language भाषा बदलें\n/stop चेतावनी बंद करें\n/help मदद",
)
REMOVE = {"remove_keyboard": True}


def request(method, **fields):
    token = pipeline.parameter("token")
    try:
        req = Request(
            "https://api.telegram.org/bot" + token + "/" + method,
            data=json.dumps(fields).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=7) as response:
            body = json.load(response)
            if body.get("ok"):
                return body["result"]
    except HTTPError as e:
        logging.warning("Telegram %s HTTP %s", method, e.code)
        if method == "setWebhook":
            logging.warning(
                "%s", json.load(e).get("description", "").replace(token, "[redacted]")
            )
    except Exception as e:
        logging.warning("Telegram %s failed (%s)", method, type(e).__name__)
    raise RuntimeError("Telegram request failed")


def buttons(choices):
    items = [{"text": v, "callback_data": k} for k, v in choices.items()]
    return {"inline_keyboard": [items[i : i + 2] for i in range(0, len(items), 2)]}


def advance(f, text, location):
    lang = f.get("language", "en")
    i = list(LANG).index(lang)

    def tr(*choices):
        return choices[i]

    def prompt(step, msg, kb=REMOVE):
        f["step"] = step
        return msg, kb

    step = f.get("step", "new")
    draft = f.get("draft", {})

    def crop_name(c):
        return NAMES[lang][list(THRESHOLDS).index(c)]

    if text == "/help":
        return HELP[i], None
    if text == "/stop":
        f.update(active=False, draft={})
        return prompt(
            "new",
            tr(
                "Alerts stopped. /start to register again.",
                "எச்சரிக்கைகள் நிறுத்தப்பட்டன. /start",
                "चेतावनी बंद है। /start",
            ),
        )
    if text == "/language" or text == "/start":
        f["draft"] = {}
        return prompt(
            "change" if text == "/language" else "language",
            "English · தமிழ் · हिन्दी",
            buttons(LANG),
        )
    if text == "/status":
        return ("status", None) if f["active"] else (HELP[i], None)
    if step in ("language", "change"):
        if text not in LANG:
            return "Choose · தேர்வு · चुनें", buttons(LANG)
        f["language"] = lang = text
        i = list(LANG).index(lang)
        if step == "change":
            return prompt("done" if f["active"] else "new", HELP[i])
        step = "location"
    if step == "location":
        sample = tr("Demo farm · Ooty", "மாதிரி பண்ணை · ஊட்டி", "नमूना खेत · ऊटी")
        if text in (sample, "/ooty"):
            location = {"latitude": 11.41, "longitude": 76.70}
        if not location:
            share = tr("Share farm location", "பண்ணை இடத்தைப் பகிரவும்", "खेत का स्थान भेजें")
            return prompt(
                "location",
                share,
                {
                    "keyboard": [
                        [{"text": sample}],
                        [{"text": share, "request_location": True}],
                    ],
                    "resize_keyboard": True,
                    "one_time_keyboard": True,
                },
            )
        lat, lon = location["latitude"], location["longitude"]
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return advance(f, "", None)
        f["draft"] = draft = {"lat": lat, "lon": lon}
        step = "crop"
        text = ""
    if step == "crop":
        if text not in THRESHOLDS:
            return prompt(
                "crop",
                tr("Choose crop", "பயிரைத் தேர்வு செய்", "फसल चुनें"),
                buttons({c: crop_name(c) for c in THRESHOLDS}),
            )
        draft["crop"] = text
        step = "stage"
        text = ""
    if step == "stage":
        options = THRESHOLDS[draft["crop"]]
        if text not in options:
            return prompt(
                "stage",
                tr("Growth stage", "வளர்ச்சி நிலை", "विकास चरण"),
                buttons({s: STAGES[s][i] for s in options}),
            )
        draft["stage"] = text
        step = "confirm"
    if step == "confirm":
        if text == "yes":
            f.update(**draft, active=True, draft={})
            for k in ("forecast", "last_checked_at", "last_risk", "reports"):
                f.pop(k, None)
            return prompt("done", "status")
        summary = f"{crop_name(draft['crop'])} · {STAGES[draft['stage']][i]}\n{draft['lat']:.3f}, {draft['lon']:.3f}"
        return prompt(
            "confirm",
            summary,
            buttons(
                {
                    "yes": tr("Confirm", "உறுதி செய்", "पुष्टि करें"),
                    "/start": tr("Restart", "மீண்டும்", "फिर से"),
                }
            ),
        )
    return HELP[i], None


def status(f):
    i = list(LANG).index(f["language"])
    try:
        r = pipeline.refresh(f, forecast)[0]
        msg = pipeline.advise(f, r)["message_local"]
        return f"{r['night_date']} · IST · {r['score']}/100\n{msg}\n/status · /stop"
    except Exception as e:
        logging.warning("Status unavailable (%s)", type(e).__name__)
        return (
            "Forecast unavailable. Retry /status",
            "வானிலை தரவு இல்லை. /status",
            "मौसम उपलब्ध नहीं। /status",
        )[i]


def process(update):
    cb = update.get("callback_query", {})
    msg = cb.get("message") or update.get("message", {})
    if msg.get("chat", {}).get("type") != "private":
        return
    chat = msg["chat"]["id"]
    uid = update["update_id"]
    text = cb.get("data", msg.get("text", "")).strip()
    key = "tg#" + str(chat)
    table = storage.table("FARMS")
    f = storage.native(
        table.get_item(Key={"farm_id": key}, ConsistentRead=True).get("Item")
    ) or dict(
        farm_id=key,
        chat_id=chat,
        public_id=secrets.token_hex(8),
        active=False,
        demo=False,
        name="Farm",
        created_at=pipeline.now().isoformat(),
    )
    if cb:
        try:
            request("answerCallbackQuery", callback_query_id=cb["id"])
        except RuntimeError:
            pass
    if f.get("update_id") == uid:
        return
    if text.startswith("/start "):
        if os.getenv("PANIKAAVAL_LOCAL") == "1":
            pair = Path(".local/pair")
            if pair.exists() and secrets.compare_digest(
                text[7:].encode(), pair.read_bytes()
            ):
                Path(".local/test-chat-id").write_text(str(chat))
                pair.unlink()
                pipeline.parameter.cache_clear()
        text = "/start"
    out, kb = advance(f, text, msg.get("location"))
    f["update_id"] = uid
    try:
        table.put_item(
            Item=storage.db(f),
            ConditionExpression="attribute_not_exists(update_id) OR update_id < :id",
            ExpressionAttributeValues={":id": uid},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return
        raise
    if out == "status":
        out = status(f)
    request(
        "sendMessage", chat_id=chat, text=out, **({"reply_markup": kb} if kb else {})
    )


def handler(event, context):
    given = event.get("headers", {}).get("x-telegram-bot-api-secret-token", "")
    if not given or not hmac.compare_digest(
        given.encode(), pipeline.parameter("webhook-secret").encode()
    ):
        return {"statusCode": 403, "body": "Forbidden"}
    try:
        process(json.loads(event["body"]))
    except (ValueError, KeyError, TypeError):
        return {"statusCode": 400, "body": "Bad update"}
    return {"statusCode": 200, "body": "OK"}
