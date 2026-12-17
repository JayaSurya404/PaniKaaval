import json
from datetime import datetime

from core.messages import advice, format_message
from core.policy import eligible
from core.risk import reports
from scripts.archive import PATH


def replay():
    data = json.loads(PATH.read_text(encoding="utf8"))
    report = reports(data["hours"], "tomato", "seedling")[0]
    return report, eligible(report, datetime.fromisoformat(data["as_of"]))


if __name__ == "__main__":
    report, send = replay()
    print(json.dumps(report, indent=2))
    if send:
        print(format_message(advice(report, "tomato", "seedling")))
