"""Water supply observations, manual review and jurisdiction decisions."""

import re

from app.civicconnect_destinations import find_destination
from app.llm import hf_llm
from app.models import WaterDetails, WaterDraft, ComplaintHandoff, WaterSuggestion

# Each match contributes a bounded observation. Free-form text never enters provider payloads.
PIPE = r"(?:water[ -]main|supply[ -](?:pipe|line)|water[ -]pipe|pipeline)"
LEAK = r"(?:leak\w*|burst|broken)"
OBSERVATIONS = (
    ("supply_leak",
     rf"\b{PIPE}\b.{{0,45}}\b{LEAK}|\b{LEAK}\b.{{0,45}}\b{PIPE}",
     "There appears to be a leak in a water supply pipe."),
    ("quality",
     r"\b(?:brown|muddy|cloudy|discolou?red|dirty|smelly|foul|odor|odour|contaminat\w*|"
     r"water[ -]quality|water tastes|water smells)\b",
     "I noticed a possible change in the quality of the tap water."),
    ("low_pressure",
     r"\b(?:low|weak|poor) (?:water )?(?:pressure|flow)|\btrickl\w*|"
     r"\bpressure (?:is |seems )?(?:low|weak)|barely (?:any water|flows?)",
     "The water flow at the tap seems weak."),
    ("irregular_supply",
     r"\birregular|\bintermittent|\berratic|comes and goes|every other day|alternate days|"
     r"unpredictable|only (?:comes|flows) (?:once|twice)",
     "The water supply is intermittent."),
    ("no_supply",
     r"\bno (?:piped |tap |running )?(?:water|supply)|(?:haven't|have not|haven’t|not) "
     r"(?:had|received|getting) (?:any )?water|(?:taps? (?:are |is )?dry|dry taps?)|"
     r"water (?:has stopped|is not coming)|without water|nothing comes (?:out of|through) (?:our |the )?taps?",
     "No water is coming through the taps."),
)
TIMING = re.compile(
    r"\bsince (?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|yesterday|this morning|last night)\b|"
    r"\bfor (?:\d{1,2}|one|two|three|four|five|six|seven) (?:hours?|days?|weeks?)\b",
    re.I,
)
ISSUE_LABELS = {
    "no_supply": "No piped supply", "irregular_supply": "Irregular supply",
    "low_pressure": "Low water pressure", "quality": "Suspected water-quality issue",
    "supply_leak": "Suspected water supply pipe leak",
}
CLARIFY = "What did you notice at the tap or supply pipe? Choose the issue and describe the symptoms."
DRAINAGE = "Choose Drainage and Sewerage for drain or sewer faults. Use Water for a separate piped-water issue."


def drainage_only(text):
    drain = re.search(r"\b(sewer\w*|sewage|storm[ -]?water|drain(?:age)?s?)\b", text, re.I)
    supply = re.search(r"\b(taps?|piped supply|water main|supply pipe|drinking water)\b", text, re.I)
    return bool(drain and not supply)


def suggest_water(description):
    if drainage_only(description):
        return WaterSuggestion(details=WaterDetails(), guidance=DRAINAGE)
    for issue, pattern, observation in OBSERVATIONS:
        if re.search(pattern, description, re.I):
            when = TIMING.search(description)
            timing = when.group().lower() if when else ""
            if issue == "quality":
                appearance = re.search(r"\b(brown|muddy|cloudy|dirty|smelly|discolou?red)\b", description, re.I)
                if appearance:
                    observation = f"The tap water seems {appearance.group().lower()}."
            fallback = WaterDetails(issue_type=issue, summary=ISSUE_LABELS[issue], symptoms=observation, timing=timing)
            suggestion = hf_llm.suggest_complaint_details(fallback)
            return WaterSuggestion(details=suggestion or fallback, guidance="Review the wording and add any missing observations.")
    return WaterSuggestion(details=WaterDetails(), guidance=CLARIFY)


def water_handoff(record):
    water = WaterDraft.model_validate(record["water"])
    location = ", ".join(record[k] for k in ("locality", "city", "state") if record[k])
    lines = [ISSUE_LABELS[water.issue_type], water.summary, f"Citizen observations: {water.symptoms}"]
    if water.timing:
        lines.append(f"Timing: {water.timing}")
    lines.append(f"Reported location: {location}")
    result = ComplaintHandoff(complaint="\n".join(lines), guidance="Confirm who supplies this location to identify an official channel.")
    city = (record["city"] or "").casefold()
    state = (record["state"] or "").casefold()
    outside_scope = state not in ("", "telangana") or city not in ("", "hyderabad", "secunderabad")
    if water.provider == "other" or outside_scope:
        result.guidance = "The reported provider or location is outside the supported Hyderabad area. Check the location and provider."
    elif water.provider == "hmwssb":
        destination = find_destination("water", "hmwssb-service-area")
        if destination:
            result.customer_care = destination.customer_care
            result.guidance = "HMWSSB service area and provider are citizen-confirmed. Call HMWSSB customer care for this complaint. Your Hybo record stays a draft."
    return result
