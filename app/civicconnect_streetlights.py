"""Public lighting suggestions and reviewed GHMC handoffs."""

import re

from app.civicconnect_destinations import find_destination
from app.civicconnect_electricity import STREETLIGHT
from app.civicconnect_water import TIMING
from app.llm import hf_llm
from app.models import MunicipalHandoff, StreetlightDetails, StreetlightDraft, StreetlightSuggestion

GUIDANCE = "Add the locality and a named landmark, junction, road stretch or pole number."
DANGER_GUIDANCE = "Keep away and call 112 if anyone is in immediate danger."
HOUSEHOLD = re.compile(
    r"\b(?:power|electricity|supply|voltage|outage|meter)\b|\b(?:house|home|flat|indoor) lights?\b", re.I,
)
DANGER = re.compile(
    r"\b(?:sparks?|sparking|arcing|electric shock|electrocution|immediate (?:electrical )?danger|"
    r"exposed wires?|live wires?|bare wires?|wires? (?:are |is )?(?:exposed|live|hanging|down))\b", re.I,
)
OUT = re.compile(
    r"\b(?:out|off|unlit|stopped working|not (?:working|lighting up|coming on|turning on)|"
    r"(?:doesn['’]t|don['’]t|won['’]t) (?:work|light up|turn on|come on))\b", re.I,
)
MANY = re.compile(
    r"\b(?:several|multiple|all (?:the )?|both|many|two|three|four|five|six|seven|eight|nine|[2-9]|\d{2,})\s+"
    r"(?:public )?(?:street[ -]?)?(?:lights?|lamps?|fixtures?|poles?)\b|\b(?:whole|entire) (?:street|lane|stretch)\b", re.I,
)
FAULTS = {
    "damaged_fixture": ("Damaged lighting fixture or pole", "I observed damage to public lighting equipment.",
                        r"\b(?:damaged|broken|bent|leaning|fallen|loose|cracked|knocked down)\b"),
    "daylight": ("Lamp on during daylight", "The public light stays on during daylight.",
                 r"\b(?:daylight|daytime|during the day|in broad daylight|all day)\b"),
    "intermittent": ("Flickering or intermittent light", "The public light flickers or works intermittently.",
                     r"\b(?:flicker\w*|blink\w*|intermittent\w*|on and off|keeps switching off)\b"),
    "multiple_out": ("Several lamps out", "Several public lights are out on this stretch.", None),
    "single_out": ("Single lamp out", "A public light is out.", None),
}
GENERIC_LOCATOR = re.compile(
    r"(?:unknown|not sure|n/?a|(?:our|my|the) (?:main )?(?:lane|road|street)|"
    r"(?:near |by |at )?(?:the |a |our )?(?:bus stop|junction|lamp|light|pole|landmark)(?: on (?:our|the|my) lane)?)", re.I,
)
NIGHTS = re.compile(r"\bfor (?:[1-9]|one|two|three|four|five|six|seven) nights?\b", re.I)


def household_only(description):
    return bool(HOUSEHOLD.search(description) and not STREETLIGHT.search(description)
                and not re.search(r"\b(?:public lights?|lamps?|lighting poles?)\b", description, re.I))


def streetlight_review_error(description, details):
    if household_only(description):
        return "Choose Electricity for household supply faults or describe the separate public light fault."
    locator = details["locator"].strip(" .,!?:;-")
    usable_locator = bool(locator and not GENERIC_LOCATOR.fullmatch(locator))
    if details["issue_type"] == "multiple_out" and not usable_locator:
        return "Identify the affected stretch for the group of lights. " + GUIDANCE
    pole = details["pole_number"].strip(" .,!?:;-")
    if not usable_locator and (not pole or GENERIC_LOCATOR.fullmatch(pole)):
        return GUIDANCE
    return None


def suggest_streetlights(description):
    if household_only(description):
        return StreetlightSuggestion(details=StreetlightDetails(), guidance="Choose Electricity for household supply faults.")
    danger = bool(DANGER.search(description))
    issue = next((key for key, (_, _, pattern) in FAULTS.items() if pattern and re.search(pattern, description, re.I)), None)
    if danger:
        issue = "damaged_fixture"
    elif issue in (None, "daylight") and OUT.search(description) and not re.search(
        r"\b(?:stays? on|is on|still on|keeps? (?:running|shining))\b", description, re.I,
    ):
        issue = "multiple_out" if MANY.search(description) else "single_out"
    if not issue:
        return StreetlightSuggestion(details=StreetlightDetails(), guidance="Choose the public lighting fault you observed. " + GUIDANCE)
    summary, symptoms, _ = FAULTS[issue]
    if danger:
        symptoms = "I observed a possible immediate electrical danger at the public light."
    when = TIMING.search(description) or NIGHTS.search(description)
    details = StreetlightDetails(issue_type=issue, summary=summary, symptoms=symptoms,
                                 timing=when.group().lower() if when else "")
    if danger:
        return StreetlightSuggestion(details=details, guidance=DANGER_GUIDANCE + " " + GUIDANCE, immediate_danger=True)
    return StreetlightSuggestion(details=hf_llm.suggest_complaint_details(details) or details, guidance=GUIDANCE)


def streetlights_handoff(record):
    details = StreetlightDraft.model_validate(record["streetlights"])
    location = ", ".join(record[key] for key in ("locality", "city", "state") if record[key])
    lines = [FAULTS[details.issue_type][0], details.summary, f"Observed fault: {details.symptoms}", f"Locality: {location}"]
    if details.locator:
        lines.append(f"Affected light or stretch: {details.locator}")
    if details.pole_number:
        lines.append(f"Pole number: {details.pole_number}")
    if details.timing:
        lines.append(f"Timing: {details.timing}")
    result = MunicipalHandoff(complaint="\n".join(lines), guidance="Confirm who maintains this public light or stretch to see an official channel.")
    if details.maintainer == "other" or (record["state"] or "").casefold() not in ("", "telangana"):
        result.guidance = "The selected maintainer or location is outside the supported GHMC channel. You can copy the complaint."
    elif details.maintainer == "ghmc":
        channel = find_destination("streetlights", "ghmc", details.issue_type)
        if channel:
            result.portal_url = str(channel.portal_url)
            result.customer_care = channel.customer_care
            result.channel_label = channel.label
            result.guidance = f"GHMC maintenance is citizen-confirmed. {channel.instructions}"
    return result
