import json

import boto3
import pytest
from moto import mock_aws

from functions import advisor, api, pipeline, storage
from scripts.archive import PATH, START
from scripts.replay import replay


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("ENABLE_AI", "false")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    storage.table.cache_clear()
    with mock_aws():
        for name in ("FARMS", "ALERTS"):
            monkeypatch.setenv(name, name)
            keys = ["farm_id"] + (["night_key"] if name == "ALERTS" else [])
            boto3.client("dynamodb").create_table(
                TableName=name,
                BillingMode="PAY_PER_REQUEST",
                KeySchema=[
                    dict(AttributeName=k, KeyType="HASH" if i == 0 else "RANGE")
                    for i, k in enumerate(keys)
                ],
                AttributeDefinitions=[
                    dict(AttributeName=k, AttributeType="S") for k in keys
                ],
            )
        farm = dict(
            farm_id="tg#123456",
            chat_id=123456,
            name="Private",
            public_id="aaa",
            lat=11.414,
            lon=76.699,
            crop="tomato",
            stage="seedling",
            language="ta",
            active=True,
        )
        storage.table("FARMS").put_item(Item=storage.db(farm))
        monkeypatch.setattr(pipeline, "parameter", lambda name: "test")
        monkeypatch.setattr(pipeline, "now", lambda: START)
        monkeypatch.setattr(
            pipeline,
            "advise",
            lambda farm, r: advisor.handler(dict(farm, report=r), None),
        )
        monkeypatch.setattr(
            pipeline.weather,
            "forecast",
            lambda *args: json.loads(PATH.read_text())["hours"],
        )
        yield farm
    storage.table.cache_clear()


def request(route, **kwargs):
    return api.handler(dict(routeKey=route, **kwargs), None)


@pytest.mark.parametrize("language", ["ta", "en", "hi"])
def test_sample_location_onboarding(language):
    from functions.bot import advance

    f = {"active": False}
    advance(f, "/start", None)
    _, keyboard = advance(f, language, None)
    choice = keyboard["keyboard"][0][0]
    assert "request_location" not in choice
    for value in (choice["text"], "tomato", "seedling", "yes"):
        response, _ = advance(f, value, None)
    assert response == "status" and f["active"]
    assert (f["lat"], f["lon"]) == (11.41, 76.70)
    advance(f, "/stop", None)
    assert not f["active"]


def test_cloud_dashboard_never_lists_private_farms(aws, monkeypatch):
    from scripts.seed import seed

    monkeypatch.setenv("DEMO_ONLY", "true")
    seed(refresh=False)
    rows = json.loads(request("GET /farms")["body"])
    assert {row["id"] for row in rows} == {"ooty", "coonoor", "avalanche", "kotagiri"}
    assert request("GET /farms/{id}", pathParameters={"id": "aaa"})["statusCode"] == 404
    assert request("GET /farms/{id}", pathParameters={"id": "ooty"})["statusCode"] == 200


def test_lambda_direct_tools_without_inference(monkeypatch):
    monkeypatch.setenv("DIRECT_TOOLS", "true")
    monkeypatch.setenv("ENABLE_AI", "false")
    report, _ = replay()
    event = dict(report=report, crop="tomato", stage="seedling", language="ta")
    result = advisor.handler(event, None)
    assert "Strands" in result["sources"]["agent"]
    assert "தக்காளி" in result["message_local"]


def test_phone_check_requires_matched_active_chat_and_status(aws, tmp_path, monkeypatch):
    from scripts import verify_phone

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(verify_phone, "urlopen", lambda *a, **kw: pytest.fail("Unexpected send"))
    verify_phone.check(True)
    pair = tmp_path / ".local" / "test-chat-id"
    pair.parent.mkdir()
    pair.write_text("999")
    verify_phone.check(True)
    pair.write_text(str(aws["chat_id"]))
    verify_phone.check(True)
    table = storage.table("FARMS")
    aws["last_risk"] = {"score": 77}
    table.put_item(Item=storage.db(aws))
    assert verify_phone.readiness() == "Ready"
    verify_phone.check()
    aws["active"] = False
    table.put_item(Item=storage.db(aws))
    verify_phone.check(True)


def test_two_phone_checks_with_mock_telegram(aws, tmp_path, monkeypatch):
    import io
    from datetime import timedelta
    from types import SimpleNamespace
    from scripts import local, verify_phone

    monkeypatch.chdir(tmp_path)
    pair = tmp_path / ".local" / "test-chat-id"
    pair.parent.mkdir()
    pair.write_text(str(aws["chat_id"]))
    aws["last_risk"] = {"score": 77}
    storage.table("FARMS").put_item(Item=storage.db(aws))
    clock = [START]
    monkeypatch.setattr(pipeline, "now", lambda: clock[0])

    def advance_clock(seconds):
        clock[0] += timedelta(seconds=seconds)

    monkeypatch.setattr(verify_phone, "time", SimpleNamespace(sleep=advance_clock))
    monkeypatch.setattr(pipeline, "telegram", lambda chat, text: "sent")
    monkeypatch.setattr(verify_phone, "urlopen",
                        lambda req, timeout: io.StringIO(local.run_replay(req.data)["body"]))
    verify_phone.check(True)
    assert len(storage.history("demo#ooty")) == 2


def test_replay(aws):
    res = request("POST /replay/run")
    data = json.loads(res["body"])
    assert (
        data["eligible"]
        and data["delivery"] == "preview"
        and "தக்காளி" in data["message_local"]
    )
    assert request("GET /replay")["statusCode"] == 200
    assert request("POST /replay/run", body="{")["statusCode"] == 400
    assert (
        request("POST /replay/run", body='{"send_to_telegram":true}')["statusCode"]
        == 403
    )
    assert (
        request("GET /farms/{id}", pathParameters={"id": "missing"})["statusCode"]
        == 404
    )


def test_schedule_and_privacy(aws, monkeypatch):
    calls = []

    def fake(chat, text):
        calls.append(chat)
        return "sent"

    monkeypatch.setattr(pipeline, "telegram", fake)
    pipeline.scheduled({}, None)
    pipeline.scheduled({}, None)
    assert calls == [123456]
    for res in (
        request("GET /farms"),
        request("GET /farms/{id}", pathParameters={"id": "aaa"}),
    ):
        assert (
            "Private" not in res["body"]
            and "123456" not in res["body"]
            and "11.414" not in res["body"]
        )
    detail = json.loads(res["body"])
    assert len(detail["forecast"]) == 48 and len(detail["alerts"]) == 1


def test_reserve(aws):
    high = dict(
        farm_id="a",
        night_key="2023-01-19#HIGH",
        level="HIGH",
        delivery_status="pending",
    )
    severe = dict(high, night_key="2023-01-19#SEVERE", level="SEVERE")
    assert storage.reserve(high)
    assert not storage.reserve(high)
    assert not storage.reserve(severe)
    storage.table("ALERTS").put_item(Item=dict(high, delivery_status="failed"))
    assert storage.reserve(high)
    storage.table("ALERTS").put_item(Item=dict(high, delivery_status="sent"))
    assert storage.reserve(severe)
    assert not storage.reserve(high)
    assert not storage.reserve(severe)


def test_fallback(aws, monkeypatch):
    def outage(*args):
        raise TimeoutError()

    monkeypatch.setenv("ENABLE_AI", "true")
    monkeypatch.setattr(advisor, "generate", outage)
    monkeypatch.setattr(advisor, "translate", outage)
    result = advisor.handler(dict(aws, report=replay()[0]), None)
    assert result["sources"] == dict(agent="template", translation="template")
    assert "4.3" in result["message_local"]


def test_signed_replay(aws, monkeypatch):
    import hashlib
    import hmac
    import time

    sent = []

    def send(chat, text):
        sent.append((chat, text))
        return "sent"

    monkeypatch.setattr(pipeline, "telegram", send)
    body = '{"send_to_telegram":true}'
    ts = str(int(time.time()))
    signature = hmac.new(
        b"test", (ts + "." + body).encode(), hashlib.sha256
    ).hexdigest()
    headers = {"x-replay-time": ts, "x-replay-signature": signature}
    for expected in ["sent", "duplicate"]:
        data = json.loads(
            request("POST /replay/run", headers=headers, body=body)["body"]
        )
        assert data["delivery"] == expected
    assert len(sent) == 1 and sent[0][0] == "test" and "REPLAY" in sent[0][1]
    assert storage.history("tg#123456") == []


def test_strands_tools_and_validation(aws, monkeypatch):
    """Exercise Strands with scripted Bedrock responses and no AWS network calls."""
    from botocore.client import BaseClient

    from core.messages import advice

    monkeypatch.setenv("MODEL", "amazon.nova-lite-v1:0")
    report = replay()[0]
    base = advice(report, "tomato", "seedling")
    seen = []

    def converse(client, operation, params):
        assert operation == "Converse"
        if len(params["messages"]) == 1:
            blocks = [
                {"toolUse": {"toolUseId": name, "name": name, "input": {}}}
                for name in ("get_risk_report", "get_crop_playbook")
            ]
            reason = "tool_use"
        else:
            for block in params["messages"][-1]["content"]:
                result = block["toolResult"]
                assert result["status"] == "success"
                seen.append(result["toolUseId"])
            blocks = [{"text": json.dumps(base)}]
            reason = "end_turn"
        return {
            "output": {"message": {"role": "assistant", "content": blocks}},
            "stopReason": reason,
            "usage": {"inputTokens": 20, "outputTokens": 10, "totalTokens": 30},
            "metrics": {"latencyMs": 10},
        }

    monkeypatch.setattr(BaseClient, "_make_api_call", converse)
    assert advisor.generate(report, "tomato", "seedling", base) == base
    assert sorted(seen) == ["get_crop_playbook", "get_risk_report"]


@pytest.mark.parametrize("language", ["ta", "en", "hi"])
def test_onboarding(aws, monkeypatch, language):
    from functions import bot

    out = []
    monkeypatch.setattr(
        bot, "request", lambda method, **data: out.append((method, data))
    )
    monkeypatch.setattr(bot, "forecast", pipeline.weather.forecast)
    assert bot.handler({"headers": {}}, None)["statusCode"] == 403

    def send(uid, text="", **extra):
        msg = {
            "message": {"chat": {"type": "private", "id": 4444}, "text": text, **extra},
            "update_id": uid,
        }
        event = {
            "headers": {"x-telegram-bot-api-secret-token": "test"},
            "body": json.dumps(msg),
        }
        assert bot.handler(event, None)["statusCode"] == 200
        return out[-1][1]["text"]

    send(1, "/start")
    send(2, language)
    send(3, "bad location")
    send(4, location=dict(latitude=11.4, longitude=76.7))
    send(5, "unknown crop")
    send(6, "tomato")
    send(7, "seedling")
    assert "77/100" in send(8, "yes")
    assert "4.3" in send(9, "/status")
    before = len(out)
    send(9, "/status")
    assert len(out) == before
    send(10, "/language")
    send(11, "ta")
    assert "தக்காளி" in send(12, "/status")
    send(13, "/stop")
    assert "/start" in send(14, "/status")
    assert not next(f["active"] for f in storage.farms() if f["chat_id"] == 4444)


def test_private_buttons_and_language(aws, monkeypatch):
    from functions import bot

    calls = []
    monkeypatch.setattr(
        bot, "request", lambda method, **params: calls.append((method, params))
    )
    msg = {"chat": {"type": "private", "id": 8123}, "text": "/start"}
    bot.process({"update_id": 1, "message": msg})
    kb = calls[-1][1]["reply_markup"]["inline_keyboard"]
    assert kb[0][1]["callback_data"] == "ta"
    cb = {"message": msg, "data": "ta", "id": "inline"}
    bot.process({"update_id": 2, "callback_query": cb})
    assert calls[-2][0] == "answerCallbackQuery"
    keyboard = calls[-1][1]["reply_markup"]["keyboard"]
    assert sum(bool(key.get("request_location")) for row in keyboard for key in row) == 1
    before = len(calls)
    bot.process(
        {
            "update_id": 3,
            "message": {"chat": {"type": "group", "id": -5}, "text": "/start"},
        }
    )
    assert len(calls) == before


def test_local_replay_and_history(aws, monkeypatch):
    from scripts.local import run_replay

    for lang in ("ta", "hi"):
        response = run_replay(json.dumps({"language": lang, "simulate": True}))
        assert response["statusCode"] == 200
        result = json.loads(response["body"])
        assert result["delivery"] == "simulated"
        assert result["report"]["score"] == 77
    assert len(storage.history("demo#ooty")) == 2
    assert storage.history(aws["farm_id"]) == []
    with pytest.raises(ValueError):
        run_replay('{"send_to_telegram":"false"}')


def test_local_strands_no_cloud(monkeypatch):
    from botocore.client import BaseClient

    # Mock the AWS transport so a regression cannot silently make paid requests.
    monkeypatch.setenv("PANIKAAVAL_LOCAL", "1")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected AWS API call")

    monkeypatch.setattr(BaseClient, "_make_api_call", forbidden)
    for lang in ("ta", "hi", "en"):
        result = pipeline.advise(
            dict(language=lang, stage="seedling", crop="tomato"), replay()[0]
        )
        assert "Strands" in result["sources"]["agent"]
        assert "4.3" in result["message_local"] and "04:00" in result["message_local"]
