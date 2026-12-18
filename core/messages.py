import re

from .playbook import THRESHOLDS, actions
from .risk import LEVELS

# Fixed alternatives to model text. Field validation is still needed.
NAMES = {
    "en": list(THRESHOLDS),
    "ta": ["தக்காளி", "உருளைக்கிழங்கு", "கேரட்", "முட்டைக்கோஸ்", "தேயிலை", "கோதுமை"],
    "hi": ["टमाटर", "आलू", "गाजर", "पत्तागोभी", "चाय", "गेहूँ"],
}
LABELS = {
    "en": LEVELS,
    "ta": ["குறைவு", "கவனம்", "அதிகம்", "மிக அதிகம்"],
    "hi": ["कम", "सतर्क", "अधिक", "गंभीर"],
}
LOCAL = {
    "ta": (
        "உறைபனி ஆபத்து",
        "இரவில் குறைந்த வெப்பநிலை",
        "முதலில் தாழ்வான பகுதிகளைச் சரிபார்க்கவும்.",
        "செடிகளை நசுக்காமல் துணியின் ஓரங்களைப் பொருத்தவும்.",
        "பனி உருகியதும் சேதம் உள்ளதா பார்க்கவும்.",
        "வெளியே தெரியும் பகுதிகளை மண்ணால் மூடவும்.",
        "நாற்றுகளை காற்றோட்டமான துணியால் மூடவும்.",
        "செடிகளுக்கு மேலே தாங்கிகளில் துணி விரிக்கவும்.",
    ),
    "hi": (
        "पाले का खतरा",
        "रात का न्यूनतम तापमान",
        "पहले खेत के निचले हिस्से जाँचें।",
        "पौधों को दबाए बिना कपड़े के किनारे बाँधें।",
        "पाला पिघलने पर नुकसान जाँचें।",
        "मिट्टी से बाहर दिख रहे हिस्सों को ढकें।",
        "पौध को हवा पार होने वाले कपड़े से ढकें।",
        "पौधों के ऊपर सहारों पर कपड़ा फैलाएँ।",
    ),
}


def advice(report, crop, stage, lang="en"):
    name = NAMES[lang][list(THRESHOLDS).index(crop)]
    steps = actions(crop, stage)
    headline = f"{name.title()} · Frost risk"
    why = f"Night minimum {report['minimum']}°C."
    if lang != "en":
        title, reason, check, secure, inspect, soil, cover, support = LOCAL[lang]
        headline = f"{name} · {title}"
        why = f"{reason} {report['minimum']}°C."
        root = stage in ("root", "tuber")
        steps = [
            check,
            soil if root else cover if stage == "seedling" else support,
            inspect if root else secure,
        ]
    return dict(
        headline=headline,
        risk_level=report["level"],
        window=report["window"],
        actions=steps,
        why=why,
    )


def validate(item, base, translated=False):
    if (
        not isinstance(item, dict)
        or item.keys() != base.keys()
        or any(item[k] != base[k] for k in ("risk_level", "window"))
    ):
        raise ValueError("Changed alert fields")
    if not isinstance(item["actions"], list) or len(item["actions"]) != 3:
        raise ValueError("Expected three actions")
    for key in ("headline", "why", "actions"):
        pairs = (
            zip(item[key], base[key]) if key == "actions" else [(item[key], base[key])]
        )
        for s, ref in pairs:
            if (
                not isinstance(s, str)
                or not 0 < len(s.strip()) <= 160
                or "\n" in s
                or re.findall(r"-?\d+(?:[.:]\d+)?", s)
                != re.findall(r"-?\d+(?:[.:]\d+)?", ref)
            ):
                raise ValueError("Invalid or changed numbers")
    if not translated and sorted(item["actions"]) != sorted(base["actions"]):
        raise ValueError("Unapproved action")
    return item


def format_message(item, lang="en"):
    lines = [item["headline"] + " · " + LABELS[lang][LEVELS.index(item["risk_level"])]]
    if item["window"]:
        lines.append(" – ".join(t.replace("T", " ") for t in item["window"]) + " IST")
    lines.append(item["why"])
    if item["risk_level"] in ("HIGH", "SEVERE"):
        lines.extend(f"{i}. {s}" for i, s in enumerate(item["actions"], 1))
    return "\n".join(lines)
