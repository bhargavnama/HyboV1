"""Local electricity observations and citizen-confirmed TGSPDCL routing."""

import re

from app.civicconnect_destinations import find_destination
from app.civicconnect_water import TIMING
from app.llm import hf_llm
from app.models import ElectricityDetails, ElectricityDraft, ElectricityHandoff, ElectricitySuggestion

HAZARD = re.compile(
    r"\bspark(?:s|ing)\b|\b(?:fallen|downed|snapped|dangling|broken)\b.{0,32}\b(?:wires?|lines?|cables?)\b|"
    r"\b(?:wires?|lines?|cables?)\b.{0,32}\b(?:fallen|down|snapped|dangling|on the (?:ground|road))\b", re.I,
)
STREETLIGHT = re.compile(r"\bstreet[ -]?(?:lights?|lamps?|lighting)\b", re.I)
STREET_GUIDANCE = "Choose Streetlights for a public light fault. Use Electricity for a separate supply issue."
CLARIFY = "Which issue should this complaint cover: a power cut, voltage change, equipment fault, meter or bill?"

# Only the labels, predefined observations and bounded timing can reach inference.
ISSUES = {
    "outage": ("Power loss or recurring cuts", "The electricity supply has been interrupted.",
               r"\b(?:outages?|blackouts?|power (?:has been out|is out|went (?:out|off)|loss|cuts?|failure|keeps going|goes off)|"
               r"no (?:power|electricity|current)|without (?:electricity|power)|electricity (?:cuts?|is out|went off)|recurring cuts?|supply interruptions?)\b"),
    "voltage": ("Voltage fluctuations", "The electricity supply voltage appears unstable.",
                r"\b(?:voltage|brownouts?|flicker\w*|lights? (?:dim|surge)\w*)\b"),
    "equipment": ("Distribution equipment fault", "I noticed a fault with electricity distribution equipment.",
                  r"\b(?:transformer|distribution (?:box|equipment)|electric(?:ity)? pole|power pole|junction box|broken insulator)\b"),
    "meter": ("Meter issue", "I noticed a problem with the electricity meter.",
              r"\bmeters?\b"),
    "billing": ("Billing issue", "I noticed a problem with my electricity bill.",
                r"\b(?:bills?|billing|overcharged|double charge)\b"),
}


def streetlight_only(text):
    if not STREETLIGHT.search(text):
        return False
    # A lamp outside a house is still a streetlight. Look for a separate supply symptom.
    separate = re.search(
        r"\b(?:homes?|houses?|flats?|apartments?|neighbou?rs?)\b.{0,28}"
        r"\b(?:without power|no power|lost power|power is out|also affected)\b|"
        r"\b(?:no power|power cut|outage)\b.{0,24}\b(?:at home|in (?:our|my) (?:flat|house))\b|"
        r"\b(?:electricity bill|electricity meter|transformer fault)\b", text, re.I,
    )
    return not separate


def suggest_electricity(description):
    hazard = bool(HAZARD.search(description))
    matches = [key for key, (_, _, pattern) in ISSUES.items() if re.search(pattern, description, re.I)]
    if hazard and not matches:
        matches = ["equipment"]
    street_only = streetlight_only(description)
    if street_only or len(matches) != 1:
        guidance = STREET_GUIDANCE if street_only else CLARIFY
        if hazard:
            emergency = "call 112 if anyone is in immediate danger" if street_only else "call 1912"
            guidance = f"Keep away and {emergency}. " + guidance
        return ElectricitySuggestion(details=ElectricityDetails(), guidance=guidance, immediate_hazard=hazard)

    issue = matches[0]
    summary, symptoms, _ = ISSUES[issue]
    if issue == "meter" and re.search(r"\b(?:screen|display)\b.{0,18}\bblank\b|\bblank (?:screen|display)\b", description, re.I):
        symptoms = "The meter display is blank."
    elif issue == "billing" and re.search(r"duplicate charge|charged twice|double charge", description, re.I):
        symptoms = "I see a possible duplicate charge on my bill."
    if issue == "outage" and re.search(r"neighbou?rs? (?:are )?(?:affected|without power|also have no power)", description, re.I):
        symptoms += " Neighbours are affected too."
    if hazard:
        symptoms += " I noticed " + ("electrical sparking." if re.search(r"\bspark(?:s|ing)\b", description, re.I)
                                      else "a fallen or damaged electrical line.")
    when = TIMING.search(description)
    details = ElectricityDetails(issue_type=issue, summary=summary, symptoms=symptoms,
                                 timing=when.group().lower() if when else "")
    if hazard:
        return ElectricitySuggestion(details=details, guidance="Keep away and call 1912.", immediate_hazard=True)
    suggestion = hf_llm.suggest_complaint_details(details)
    return ElectricitySuggestion(details=suggestion or details, guidance="Review and correct the suggested observations.", immediate_hazard=False)


def electricity_handoff(record):
    details = ElectricityDraft.model_validate(record["electricity"])
    location = ", ".join(record[k] for k in ("locality", "city", "state") if record[k])
    lines = [ISSUES[details.issue_type][0], details.summary, f"Citizen observations: {details.symptoms}"]
    if details.timing:
        lines.append(f"Timing: {details.timing}")
    lines.append(f"Reported location: {location}")
    if details.immediate_hazard:
        lines.append("Citizen flagged an immediate electrical hazard.")
    result = ElectricityHandoff(complaint="\n".join(lines), guidance="Provider unknown. Confirm TGSPDCL serves this connection to see its channel.")
    if details.provider == "other":
        result.guidance = "You selected a different provider. Copy the complaint for that provider."
        return result
    city = (record["city"] or "").casefold()
    state = (record["state"] or "").casefold()
    if city not in ("", "hyderabad", "secunderabad") or state not in ("", "telangana"):
        result.guidance = "The reported location is outside the supported Hyderabad area. Check the location and provider."
        return result
    if details.provider == "tgspdcl":
        channel = find_destination("electricity", "tgspdcl-service-area", details.issue_type)
        if channel:
            result.portal_url = str(channel.portal_url) if channel.portal_url else None
            result.customer_care = channel.customer_care
            result.channel_label = channel.label
            result.guidance = "TGSPDCL service is citizen-confirmed. This stays a Hybo draft."
    return result
