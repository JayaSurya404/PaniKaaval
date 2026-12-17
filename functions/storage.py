import json
import os
from decimal import Decimal
from functools import lru_cache

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError


def native(data):
    return json.loads(
        json.dumps(data, default=lambda x: int(x) if x % 1 == 0 else float(x))
    )


def db(data):
    return json.loads(json.dumps(data), parse_float=Decimal)


@lru_cache
def table(name):
    return boto3.resource("dynamodb").Table(os.environ[name])


def farms():
    page = {}
    while True:
        result = table("FARMS").scan(**page)
        yield from native(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        page = {"ExclusiveStartKey": result["LastEvaluatedKey"]}


def history(fid):
    return native(
        table("ALERTS").query(
            KeyConditionExpression=Key("farm_id").eq(fid),
            ScanIndexForward=False,
            Limit=12,
            ConsistentRead=True,
        )["Items"]
    )


def reserve(row):
    """Atomic condition on the other level plus put on the requested level."""
    from boto3.dynamodb.types import TypeSerializer

    def encode(d):
        return {k: TypeSerializer().serialize(v) for k, v in db(d).items()}

    key = row["night_key"]
    other = {
        "farm_id": row["farm_id"],
        "night_key": key.split("#")[0]
        + ("#HIGH" if row["level"] == "SEVERE" else "#SEVERE"),
    }
    check = "attribute_not_exists(farm_id) OR delivery_status = :failed"
    values = {":failed": {"S": "failed"}}
    name = os.environ["ALERTS"]
    ops = [
        {
            "Put": dict(
                TableName=name,
                Item=encode(row),
                ConditionExpression=check,
                ExpressionAttributeValues=values,
            )
        },
        {
            "ConditionCheck": dict(
                TableName=name,
                Key=encode(other),
                ConditionExpression=check
                + (" OR delivery_status = :sent" if row["level"] == "SEVERE" else ""),
                ExpressionAttributeValues={
                    **values,
                    **({":sent": {"S": "sent"}} if row["level"] == "SEVERE" else {}),
                },
            )
        },
    ]
    try:
        boto3.client("dynamodb").transact_write_items(TransactItems=ops)
        return True
    except ClientError as e:
        if any(
            r["Code"] == "ConditionalCheckFailed"
            for r in e.response.get("CancellationReasons", [])
        ):
            return False
        raise
