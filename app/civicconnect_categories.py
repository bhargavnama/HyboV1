"""Suggest a service within Hybo using the resource modules' observation vocabulary."""

import re

from app import civicconnect_drainage as drainage
from app import civicconnect_electricity as electricity
from app import civicconnect_garbage as garbage
from app import civicconnect_water as water
from app.civicconnect_roads import road_issues


LABELS = {
    "water": "Water", "electricity": "Electricity", "roads": "Roads",
    "streetlights": "Streetlights", "garbage": "Garbage", "drainage": "Drainage and Sewerage",
}


def suggest_category(text):
    lights = electricity.STREETLIGHT.search(text) or re.search(r"\bpublic (?:lights?|lamps?|lighting)\b", text, re.I)
    drain = drainage.DRAIN.search(text) or drainage.SEWER.search(text) or drainage.WATERLOG.search(text)
    supply = re.search(r"\b(?:taps?|piped|water mains?|supply pipes?|water supply|drinking water)\b", text, re.I)
    water_fault = any(re.search(pattern, text, re.I) for _, pattern, _ in water.OBSERVATIONS)
    power_issues = {key for key, (_, _, pattern) in electricity.ISSUES.items() if re.search(pattern, text, re.I)}
    unclear_utility = bool(power_issues) and power_issues <= {"meter", "billing"} and not re.search(
        r"\b(?:electric(?:ity|al)?|power|voltage|tgspdcl)\b", text, re.I)
    power = bool(power_issues and not unclear_utility)
    if lights:
        # Flickering alone describes the public lamp. A separate outage, meter or bill can be mixed.
        power = bool(power_issues & {"outage", "equipment"} or (power and power_issues & {"meter", "billing"}))
    matches = {
        "water": supply or (water_fault and re.search(r"\bwater\b", text, re.I) and not drain),
        "electricity": power or (electricity.HAZARD.search(text) and not lights),
        "roads": road_issues(text),
        "streetlights": lights,
        "garbage": garbage.WASTE.search(text) or any(re.search(pattern, text, re.I) for _, _, pattern in garbage.ISSUES.values()),
        "drainage": drain,
    }
    candidates = [key for key, matched in matches.items() if matched]
    if len(candidates) == 1:
        category = candidates[0]
        return {"category": category, "guidance": f"Hybo suggests {LABELS[category]}. Confirm or change it before preparing details."}
    if "garbage" in candidates and "drainage" in candidates:
        question = garbage.DRAIN_QUESTION
    elif candidates:
        question = "Which service should this draft cover? Choose one of " + ", ".join(LABELS[key] for key in candidates) + "."
    elif unclear_utility:
        question = "Which utility does the meter or bill belong to?"
    elif re.search(r"\b(?:lights?|lamps?)\b", text, re.I):
        question = "Is this a public streetlight or a problem with electricity in a building?"
    elif re.search(r"\bwater\b", text, re.I):
        question = "Is this about water at a tap, rainwater in the street, or sewage?"
    else:
        question = "Which service is affected? Choose tap water, electricity, a road, a public light, waste collection, or a drain."
    return {"category": None, "guidance": question}
