import os

import boto3

from core.weather import forecast
from functions import pipeline, storage


def seed(refresh=True):
    for name, lat, lon, crop, stage in [
        ("Ooty", 11.41, 76.70, "tomato", "seedling"),
        ("Coonoor", 11.35, 76.80, "tea", "flush"),
        ("Kotagiri", 11.42, 76.86, "potato", "vegetative"),
        ("Avalanche", 11.32, 76.59, "carrot", "root"),
    ]:
        farm = dict(
            farm_id="demo#" + name.lower(),
            public_id=name.lower(),
            name=name,
            lat=lat,
            lon=lon,
            crop=crop,
            stage=stage,
            language="ta",
            active=True,
            demo=True,
            created_at=pipeline.now().isoformat(),
        )
        table = storage.table("FARMS")
        if not table.get_item(Key={"farm_id": farm["farm_id"]}).get("Item"):
            table.put_item(Item=storage.db(farm))
        if refresh:
            pipeline.refresh(farm, forecast)


if __name__ == "__main__":
    os.environ["FARMS"] = boto3.client("cloudformation").describe_stack_resource(
        StackName="panikaaval", LogicalResourceId="Farms"
    )["StackResourceDetail"]["PhysicalResourceId"]
    seed()
