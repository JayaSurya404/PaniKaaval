"""Free, deterministic Strands tool calls. Never invoke a model in local mode."""

import json

from strands import Agent, tool

from core.messages import advice, format_message, validate


@tool
def crop_message(report: dict, crop: str, stage: str, language: str) -> dict:
    """Build a plain-language frost advisory using the crop and stage playbook."""
    return advice(report, crop, stage, language)


@tool
def review_message(message: dict, english: dict, language: str) -> str:
    """Check protected fields and format the validated Telegram message."""
    return format_message(validate(message, english, language != "en"), language)


def messages(event):
    # One invocation scope, so no chat or previous farm is retained.
    agent = Agent(tools=[crop_message, review_message], callback_handler=None)

    def call(method, **params):
        result = method(**params)
        if result["status"] != "success":
            raise ValueError("Tool failed")
        return result["content"][0]["text"]

    lang = event["language"]
    base = json.loads(call(agent.tool.crop_message, **dict(event, language="en")))
    en = call(agent.tool.review_message, message=base, english=base, language="en")
    local = en
    if lang != "en":
        msg = json.loads(call(agent.tool.crop_message, **event))
        local = call(
            agent.tool.review_message, message=msg, english=base, language=lang
        )
    return {
        "message_en": en,
        "message_local": local,
        "sources": {
            "agent": "Strands · direct tools",
            "translation": "Local templates",
        },
    }
