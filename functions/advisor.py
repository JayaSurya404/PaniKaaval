import json
import logging
import os

import boto3

from core.messages import advice, format_message, validate

log = logging.getLogger(__name__)


def generate(report, crop, stage, base):
    from botocore.config import Config
    from strands import Agent, tool
    from strands.models import BedrockModel

    @tool
    def get_risk_report() -> dict:
        """Read the current night risk report."""
        return report

    @tool
    def get_crop_playbook() -> dict:
        """Read approved actions and required JSON shape for this farm."""
        return {"crop": crop, "stage": stage, "template": base}

    model = BedrockModel(
        model_id=os.environ["MODEL"],
        streaming=False,
        temperature=0,
        max_tokens=400,
        boto_client_config=Config(
            connect_timeout=2, read_timeout=5, retries={"total_max_attempts": 1}
        ),
    )
    agent = Agent(
        model=model, tools=[get_risk_report, get_crop_playbook], callback_handler=None
    )
    result = agent(
        "Call both tools once. Return only the template JSON. Keep risk_level, window, numbers and all three actions verbatim. Write a short crop frost headline and one calm reason with the minimum in °C based on the report. No other advice."
    )
    return validate(json.loads(str(result)), base)


def translate(item, lang):
    client = boto3.client("translate")

    def local(s):
        return client.translate_text(
            Text=s, SourceLanguageCode="en", TargetLanguageCode=lang
        )["TranslatedText"]

    return validate(
        dict(
            item,
            headline=local(item["headline"]),
            why=local(item["why"]),
            actions=[local(a) for a in item["actions"]],
        ),
        item,
        True,
    )


def handler(event, context):
    if os.getenv("DIRECT_TOOLS") == "true" and os.getenv("ENABLE_AI") != "true":
        try:
            from functions.local_advice import messages

            return messages(event)
        except Exception as e:
            log.warning("Direct tool fallback: %s", type(e).__name__)
    args = event["report"], event["crop"], event["stage"]
    lang = event["language"]
    english = advice(*args)
    sources = {"agent": "template", "translation": "none"}
    if os.environ.get("ENABLE_AI") == "true":
        try:
            english = generate(*args, english)
            sources["agent"] = "Strands / Bedrock"
        except Exception as e:
            log.warning("Agent fallback: %s", type(e).__name__)
    local = english
    if lang != "en":
        local = advice(*args, lang)
        sources["translation"] = "template"
        if os.environ.get("ENABLE_AI") == "true":
            try:
                local = translate(english, lang)
                sources["translation"] = "Amazon Translate"
            except Exception as e:
                log.warning("Translation fallback: %s", type(e).__name__)
    return dict(
        sources=sources,
        message_en=format_message(english),
        message_local=format_message(local, lang),
    )
