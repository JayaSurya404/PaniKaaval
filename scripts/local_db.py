"""Install DynamoDB Local from AWS and keep all SDK calls on this computer."""

import hashlib
import os
import socket
import subprocess
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

import boto3

HOME = Path(".local")
URL = "https://d1ni2b6xgvw0s0.cloudfront.net/v2.x/dynamodb_local_latest.zip"
PORT = 8078


def install():
    HOME.mkdir(exist_ok=True)
    if (HOME / "dynamo/DynamoDBLocal.jar").exists():
        return
    archive = HOME / "db.zip"
    with urlopen(URL + ".sha256", timeout=30) as f:
        sha = f.read().decode().split()[0]
    if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
        with urlopen(URL, timeout=180) as f:
            archive.write_bytes(f.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
        raise ValueError("DynamoDB download checksum mismatch")
    with zipfile.ZipFile(archive) as z:
        z.extractall(HOME / "dynamo")


def configure():
    os.environ.pop("AWS_PROFILE", None)
    os.environ.update(
        AWS_ACCESS_KEY_ID="localdemo",
        AWS_SECRET_ACCESS_KEY="localdemo",
        AWS_DEFAULT_REGION="us-east-1",
        AWS_EC2_METADATA_DISABLED="true",
        AWS_ENDPOINT_URL_DYNAMODB=f"http://127.0.0.1:{PORT}",
        PANIKAAVAL_LOCAL="1",
        FARMS="PaniFarms",
        ALERTS="PaniAlerts",
        ENABLE_AI="false",
    )
    boto3.setup_default_session()


def launch():
    install()
    configure()
    with socket.socket() as s:
        s.bind(("127.0.0.1", PORT))
    proc = subprocess.Popen(
        [
            "java",
            "-Xmx256m",
            "-Djava.library.path=.local/dynamo/DynamoDBLocal_lib",
            "-cp",
            os.pathsep.join(
                [".local/dynamo/DynamoDBLocal.jar", ".local/dynamo/DynamoDBLocal_lib/*"]
            ),
            "scripts/LoopbackDB.java",
            "-port",
            str(PORT),
            "-dbPath",
            ".local",
            "-sharedDb",
            "-disableTelemetry",
            "-cors",
            "http://127.0.0.1:8371",
        ]
    )
    try:
        for _ in range(120):
            if proc.poll() != None:
                raise RuntimeError("Database failed to start")
            try:
                socket.create_connection(("127.0.0.1", PORT), timeout=0.25).close()
                break
            except OSError:
                time.sleep(0.25)
        client = boto3.client("dynamodb")
        if client.meta.endpoint_url != f"http://127.0.0.1:{PORT}":
            raise RuntimeError("Local endpoint missing")
        existing = client.list_tables()["TableNames"]
        for name in ("FARMS", "ALERTS"):
            if os.environ[name] in existing:
                continue
            keys = ["farm_id"] + (["night_key"] if name == "ALERTS" else [])
            client.create_table(
                TableName=os.environ[name],
                BillingMode="PAY_PER_REQUEST",
                KeySchema=[
                    dict(AttributeName=k, KeyType="HASH" if i == 0 else "RANGE")
                    for i, k in enumerate(keys)
                ],
                AttributeDefinitions=[
                    dict(AttributeName=k, AttributeType="S") for k in keys
                ],
            )
        return proc
    except BaseException:
        proc.terminate()
        raise
