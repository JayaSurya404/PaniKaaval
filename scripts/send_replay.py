"""Operator-only replay send. No secret is placed in the public frontend."""

import hashlib
import hmac
import json
import time
from urllib.request import Request, urlopen

import boto3

from functions.pipeline import parameter

if __name__ == "__main__":
    outputs = boto3.client("cloudformation").describe_stacks(StackName="panikaaval")[
        "Stacks"
    ][0]["Outputs"]
    url = next(o["OutputValue"] for o in outputs if o["OutputKey"] == "ApiUrl")
    body = json.dumps({"send_to_telegram": True, "language": "ta"})
    stamp = str(int(time.time()))
    sig = hmac.new(
        parameter("replay-key").encode(), (stamp + "." + body).encode(), hashlib.sha256
    ).hexdigest()
    req = Request(
        url + "/replay/run",
        data=body.encode(),
        headers={
            "Content-Type": "application/json",
            "X-Replay-Time": stamp,
            "X-Replay-Signature": sig,
        },
    )
    print(json.load(urlopen(req, timeout=32))["delivery"])
