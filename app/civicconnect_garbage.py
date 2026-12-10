"""Municipal garbage suggestions and site-specific grievance handoffs."""

import re

from app.civicconnect_destinations import find_destination
from app.civicconnect_water import TIMING
from app.llm import hf_llm
from app.models import GarbageDetails, GarbageDraft, GarbageSuggestion, MunicipalHandoff

SITE_GUIDANCE = "Add the locality and a named collection point, landmark, or street segment."
ISSUE_GUIDANCE = "Was collection missed, is a public bin full, or was waste dumped in a public place?"
DRAIN_QUESTION = "Do you want waste removed from the site or a blocked drain cleared?"
DRAIN_GUIDANCE = "Use Drainage and Sewerage for drain clearance or sewerage. It is outside this Garbage workflow."
PAID_GUIDANCE = "Paid construction-debris pickup is outside this municipal garbage complaint workflow."

DRAIN = re.compile(r"\b(?:drains?|drainage|sewers?|sewage|sewerage|storm[ -]?water|manholes?)\b", re.I)
SEWER = re.compile(r"\b(?:sewers?|sewage|sewerage)\b", re.I)
WASTE = re.compile(r"\b(?:garbage|rubbish|trash|waste|litter|dump(?:ed|ing))\b", re.I)
CONSTRUCTION = re.compile(r"\b(?:construction|demolition|renovation|building) (?:and demolition )?(?:debris|waste|rubble)\b", re.I)
PICKUP = re.compile(r"\b(?:paid|book|schedule|pick[ -]?up|collect|collection|haul away)\b", re.I)
GENERIC_SITE = re.compile(
    r"(?:unknown|not sure|n/?a|(?:our|my|the) (?:main )?(?:lane|road|street)|"
    r"(?:near |at |by )?(?:the |a |our |my )?(?:bin|bus stop|collection point|junction|landmark|street segment))",
    re.I,
)
ISSUES = {
    "missed_collection": (
        "Missed garbage collection", "Scheduled garbage collection appears to have been missed.",
        r"\b(?:missed|skipped|no|irregular) (?:garbage |waste )?(?:collection|pickup)|\b(?:not|never|hasn['’]t|haven['’]t) "
        r"(?:been )?(?:collected|picked up|come)|\b(?:truck|collector|collection)\b.{0,35}\b(?:didn['’]t|did not|failed to|overdue)",
    ),
    "overflowing_bin": (
        "Overflowing public bin", "Waste appears to be overflowing from a public bin.",
        r"\b(?:bins?|dumpsters?)\b.{0,32}\b(?:full|overflow\w*|spill\w*)|"
        r"\b(?:full|overflowing|overfilled)\s+(?:public |garbage |waste )?(?:bins?|dumpsters?)\b",
    ),
    "suspected_dumping": (
        "Suspected public dumping", "I observed waste that appears to have been dumped in a public place.",
        r"\b(?:dumped|dumping|fly[ -]?tipping)\b",
    ),
}


def drain_related(description):
    return bool(DRAIN.search(description))


def scope_guidance(description, intent="unknown"):
    if CONSTRUCTION.search(description) and PICKUP.search(description):
        return PAID_GUIDANCE
    if intent == "drain_clearance":
        return DRAIN_GUIDANCE
    if drain_related(description):
        if SEWER.search(description) or not WASTE.search(description):
            return DRAIN_GUIDANCE
        if intent != "waste_removal":
            return DRAIN_QUESTION
    return None


def garbage_review_error(description, details):
    scope = scope_guidance(description, details["drain_intent"])
    if scope:
        return scope
    site = details["site"].strip(" .,!?:;-")
    if not site or GENERIC_SITE.fullmatch(site):
        return SITE_GUIDANCE
    return None


def suggest_garbage(description):
    scope = scope_guidance(description)
    if scope:
        return GarbageSuggestion(details=GarbageDetails(), guidance=f"{scope} {SITE_GUIDANCE}")
    matches = [issue for issue, (_, _, pattern) in ISSUES.items() if re.search(pattern, description, re.I)]
    if len(matches) != 1:
        return GarbageSuggestion(details=GarbageDetails(), guidance=f"{ISSUE_GUIDANCE} {SITE_GUIDANCE}")
    issue = matches[0]
    summary, symptoms, _ = ISSUES[issue]
    when = TIMING.search(description)
    details = GarbageDetails(issue_type=issue, summary=summary, symptoms=symptoms,
                             timing=when.group().lower() if when else "")
    return GarbageSuggestion(details=hf_llm.suggest_complaint_details(details) or details, guidance=SITE_GUIDANCE)


def garbage_handoff(record):
    details = GarbageDraft.model_validate(record["garbage"])
    locality = ", ".join(record[key] for key in ("locality", "city", "state") if record[key])
    lines = [ISSUES[details.issue_type][0], details.summary, f"Observed condition: {details.symptoms}",
             f"Locality: {locality}", f"Affected site: {details.site}"]
    if details.bin_id:
        lines.append(f"Bin ID: {details.bin_id}")
    if details.timing:
        lines.append(f"Timing: {details.timing}")
    if details.drain_intent == "waste_removal" and drain_related(record["description"]):
        lines.append("Requested action: Remove waste from the site.")
    result = MunicipalHandoff(
        complaint="\n".join(lines),
        guidance="Confirm which municipality provides waste collection at this site to see an official channel.",
    )
    if details.municipality == "other" or (record["state"] or "").casefold() not in ("", "telangana"):
        result.guidance = "This municipality or location is outside the supported channels. You can copy the complaint."
        return result
    channel = find_destination("garbage", details.municipality, details.issue_type)
    if channel:
        result.portal_url = str(channel.portal_url)
        result.customer_care = channel.customer_care
        result.channel_label = channel.label
        result.guidance = f"Municipal waste service is citizen-confirmed. {channel.instructions}"
    return result
