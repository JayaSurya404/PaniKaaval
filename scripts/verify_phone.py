"""Operator-only local check. No messages are sent without --send-twice."""

import argparse
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

from functions import storage
from scripts.local import ORIGIN
from scripts.local_db import configure


def readiness():
    path = Path(".local/test-chat-id")
    if not path.is_file():
        return "Waiting for private Telegram pairing"
    chat = path.read_text().strip()
    if not chat.isdecimal():
        return "Invalid private chat"
    farm = storage.table("FARMS").get_item(
        Key={"farm_id": "tg#" + chat}, ConsistentRead=True
    ).get("Item", {})
    if str(farm.get("chat_id")) != chat or not farm.get("active"):
        return "Waiting for paired farm confirmation"
    if not farm.get("last_risk"):
        return "Waiting for a successful /status"
    return "Ready"


def check(send=False):
    state = readiness()
    print(state, flush=True)
    if not send or state != "Ready":
        return
    for run in (1, 2):
        if run == 2:
            time.sleep(11)
        if readiness() != "Ready":
            raise RuntimeError("Pairing changed or alerts disabled")
        before = {a["night_key"] for a in storage.history("demo#ooty")}
        req = Request(
            ORIGIN + "/replay/run",
            data=json.dumps({"language": "ta", "send_to_telegram": True}).encode(),
            headers={"Content-Type": "application/json", "Origin": ORIGIN},
        )
        with urlopen(req, timeout=35) as response:
            data = json.load(response)
        if data.get("delivery") != "sent":
            raise RuntimeError("Telegram acceptance unconfirmed. Inspect history before retrying.")
        matches = [
            a for a in storage.history("demo#ooty")
            if a["night_key"] not in before and a["delivery_status"] == "sent"
            and a["message_local"] == "[REPLAY · Ooty 2023]\n" + data["message_local"]
            and a["score"] == 77 and "தக்காளி" in a["message_local"]
        ]
        if len(matches) != 1:
            raise RuntimeError("Expected exactly one new Tamil replay in alert history")
        print(f"Run {run} accepted by Telegram and recorded in DynamoDB Local", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--send-twice", action="store_true")
    configure()
    check(parser.parse_args().send_twice)
