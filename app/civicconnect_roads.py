"""Road defect suggestions and reviewed, stretch-specific agency handoffs."""

import re

from app.civicconnect_destinations import find_destination
from app.llm import hf_llm
from app.models import RoadDetails, RoadDraft, MunicipalHandoff, RoadSuggestion

ISSUES = {
    "pothole": ("Pothole", "I observed a pothole in the road.", r"\bpot[ -]?holes?\b"),
    "surface": (
        "Broken road surface", "I observed damage to the road surface.",
        r"\b(?:broken|uneven|cracked|damaged|eroded|crumbling) (?:road(?: surface)?|pavement|asphalt|tarmac)\b|"
        r"\b(?:road surface|road|asphalt|tarmac)\b.{0,24}\b(?:broken|cracked|damaged|crumbling|peeling)\b",
    ),
    "trench": (
        "Unrepaired trench", "I observed a trench or road cut that still needs restoration.",
        r"\btrench(?:es)?\b|\b(?:road cut|excavation|road was dug|dug up (?:the )?road)\b",
    ),
    "sign_marking": (
        "Road sign or marking damage", "I observed a problem with a road sign or marking.",
        r"\b(?:road signs?|traffic signs?|lane markings?|road markings?|(?:faded|missing) markings?|zebra crossings?)\b",
    ),
    "bridge_flyover": (
        "Bridge or flyover damage", "I observed damage to a bridge or flyover.",
        r"\b(?:bridge|flyover|overpass)\b.{0,48}\b(?:cracks?|cracked|damaged|damage|broken|crumbling|potholes?)\b|"
        r"\b(?:cracks?|cracked|damaged|damage|broken|crumbling)\b.{0,48}\b(?:bridge|flyover|overpass)\b",
    ),
}
STRETCH_GUIDANCE = "Identify the affected stretch. Add the road or route name if known and a junction, landmark or kilometre marker."
OUTSIDE_ROADS = "Choose Streetlights for a public light fault. Choose Drainage and Sewerage for drain or sewer faults, or describe the separate road defect."
OTHER_SERVICE = re.compile(r"\b(?:street[ -]?(?:lights?|lamps?|lighting)|drains?|drainage|sewer\w*|storm[ -]?water|waterlogging|manholes?)\b", re.I)
UNSPECIFIC_STRETCH = re.compile(
    r"(?:unknown|not sure|n/?a|(?:our|the|my) main road|main road|same road|"
    r"(?:near |by |at )?(?:the |a |our )?(?:bus stop|junction|landmark|bridge|flyover)(?: on (?:our|the|my) main road)?)", re.I,
)


def road_issues(description):
    return [kind for kind, (_, _, pattern) in ISSUES.items() if re.search(pattern, description, re.I)]


def other_service_only(description, issues):
    return not issues and bool(OTHER_SERVICE.search(description))


def road_review_error(description, details):
    if other_service_only(description, road_issues(description)):
        return OUTSIDE_ROADS
    stretch = details["stretch"].strip(" .,!?:;-")
    if not stretch or UNSPECIFIC_STRETCH.fullmatch(stretch):
        return STRETCH_GUIDANCE
    # A route number by itself cannot locate the defect.
    if re.fullmatch(r"(?:NH|SH|MDR)\s*[- ]?\d+[A-Z]?", stretch, re.I):
        return STRETCH_GUIDANCE
    return None


def suggest_roads(description):
    issues = road_issues(description)
    if other_service_only(description, issues):
        return RoadSuggestion(details=RoadDetails(), guidance=OUTSIDE_ROADS)
    if len(issues) != 1:
        return RoadSuggestion(
            details=RoadDetails(),
            guidance="Which defect did you see? Choose the issue and describe what you observed. " + STRETCH_GUIDANCE,
        )
    issue = issues[0]
    summary, symptoms, _ = ISSUES[issue]
    details = RoadDetails(issue_type=issue, summary=summary, symptoms=symptoms)
    suggestion = hf_llm.suggest_complaint_details(details)
    return RoadSuggestion(details=suggestion or details, guidance=STRETCH_GUIDANCE)


def roads_handoff(record):
    details = RoadDraft.model_validate(record["roads"])
    lines = [ISSUES[details.issue_type][0], details.summary, f"Observed defect: {details.symptoms}"]
    if details.road_name:
        lines.append(f"Road or route: {details.road_name}")
    lines.append(f"Affected stretch: {details.stretch}")
    if details.direction_lane:
        lines.append(f"Direction or lane: {details.direction_lane}")
    location = ", ".join(record[key] for key in ("locality", "city", "state") if record[key])
    if location:
        lines.append(f"Location: {location}")
    result = MunicipalHandoff(complaint="\n".join(lines), guidance="Confirm who maintains this specific stretch to see an official channel.")
    if details.authority == "conflicting":
        result.guidance = "Responsibility is disputed. You can copy the complaint while you confirm who maintains this stretch."
    elif details.authority == "other" or (record["state"] or "").casefold() not in ("", "telangana"):
        result.guidance = "This location or authority is outside the supported channels. You can copy the reviewed complaint."
    else:
        channel = find_destination("roads", details.authority, details.issue_type)
        if channel:
            result.portal_url = str(channel.portal_url) if channel.portal_url else None
            result.customer_care = channel.customer_care
            result.channel_label = channel.label
            result.guidance = f"Road authority is citizen-confirmed. {channel.instructions}"
    return result
