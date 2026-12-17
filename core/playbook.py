"""Trial air-temperature triggers in Celsius, not plant damage temperatures.
Review with local agronomists before field use.
"""

THRESHOLDS = {
    "tomato": {"seedling": 4, "vegetative": 3, "flowering": 4},
    "potato": {"seedling": 3, "vegetative": 3, "tuber": 2},
    "carrot": {"seedling": 2, "vegetative": 1, "root": 0},
    "cabbage": {"seedling": 2, "vegetative": 1, "heading": 0},
    "tea": {"seedling": 3, "vegetative": 2, "flush": 3},
    "wheat": {"seedling": 1, "vegetative": 0, "flowering": 3},
}

PROTECT = {
    "seedling": "Cover seedlings with breathable frost cloth before dusk.",
    "vegetative": "Drape frost cloth over supports above young leaves.",
    "flowering": "Shield flowering plants with supported frost cloth where feasible.",
    "flush": "Protect tender tea shoots with supported frost cloth where feasible.",
    "root": "Cover exposed carrot shoulders with loose soil.",
    "tuber": "Cover exposed potato tubers with loose soil.",
    "heading": "Shield developing cabbage heads with frost cloth.",
}


def actions(crop, stage):
    if stage not in THRESHOLDS[crop]:
        raise ValueError("Invalid crop stage")
    return [
        f"Check low spots in the {crop} plot first.",
        PROTECT[stage].replace(" before dusk", ""),
        "Check exposed plants for damage after thawing."
        if stage in ("root", "tuber")
        else "Secure cover edges against wind without crushing plants.",
    ]
