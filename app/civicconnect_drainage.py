"""Drainage suggestions and handoff for explicitly confirmed public assets."""

import re

from app.civicconnect_destinations import find_destination
from app.civicconnect_garbage import WASTE
from app.civicconnect_water import TIMING
from app.llm import hf_llm
from app.models import DrainageDetails, DrainageDraft, DrainageSuggestion, MunicipalHandoff

SITE_GUIDANCE = "Add the locality and a named junction, landmark, or affected stretch."
ASSET_QUESTION = "Does this involve rainwater, sewage, or an unknown asset?"
WASTE_QUESTION = "Use Garbage for waste removal, or continue here to report a blocked drain that needs clearing."
EMERGENCY = "If anyone is in immediate danger, call 112."

# These patterns classify observations for editing. They never confirm the asset or authority.
STORM = re.compile(r"\b(?:storm[ -]?water|storm drains?|rain[ -]?water|rainfall|rain|flood\w*|water[ -]?log\w*|drain inlets?)\b", re.I)
SEWER = re.compile(r"\b(?:public sewers?|sewers?|sewerage|sewage|wastewater)\b", re.I)
DRAIN = re.compile(r"\b(?:drains?|drainage|manholes?|inlets?|culverts?)\b", re.I)
COVER = re.compile(
    r"\b(?:open|uncovered|broken|missing|damaged|dislodged)\s+(?:drain |sewer )?(?:manholes?|covers?|grates?)\b|"
    r"\b(?:covers?|grates?|manholes?)\b.{0,35}\b(?:open|uncovered|broken|missing|damaged|dislodged)\b", re.I,
)
BLOCKED = re.compile(r"\b(?:block\w*|clog\w*|chok\w*|obstruct\w*)\b", re.I)
OVERFLOW = re.compile(r"\b(?:overflow\w*|back(?:ed|ing)?[ -]?up|backed up|spill\w*|gush\w*)\b", re.I)
WATERLOG = re.compile(
    r"\b(?:water[ -]?log\w*|standing water|flood\w*|pooled water|(?:rain[ -]?)?water (?:is )?(?:pooling|collecting|stagnating))\b", re.I,
)
PRIVATE = re.compile(
    r"\b(?:private|internal|on[ -]site)\s+(?:(?:storm[ -]?water|storm|sewer)\s+)?"
    r"(?:drain\w*|sewer\w*|pipe\w*|manhole\w*|plumbing|line\w*)\b|\b(?:septic (?:tank|system)|"
    r"(?:my|our) (?:toilet|bathroom|kitchen|sink|shower))\b", re.I,
)
DANGER = re.compile(
    r"\b(?:immediate danger|life[ -]threatening|trapped|drown\w*|swept away|"
    r"fell (?:into|in) (?:an? |the )?(?:open )?(?:manhole|drain)|"
    r"(?:water|flood\w*)\b.{0,40}\b(?:live wires?|sparks?|sparking|electrocution))\b", re.I,
)
GENERIC_SITE = re.compile(
    r"(?:unknown|not sure|n/?a|(?:near |by |at )?(?:the |a |our |my )?"
    r"(?:junction|landmark|drain|manhole|bus stop|(?:main )?road|street|lane|stretch))", re.I,
)
ISSUES = {
    "blocked_storm_drain": ("Blocked storm drain or inlet", "I observed a blocked drain or inlet."),
    "waterlogging": ("Rainwater waterlogging", "I observed standing water at the site."),
    "sewer_overflow": ("Sewer overflow or backup", "I observed what appears to be a sewer overflow or backup."),
    "cover_fault": ("Missing or damaged cover", "I observed an opening or a damaged cover."),
    "unclear": ("Drainage fault, type unclear", "I observed a drainage problem but could not identify the asset."),
}
ASSETS = {
    "unknown": "Unknown", "storm_drain": "Municipal storm drain or inlet",
    "public_sewer": "Public sewer or sewer manhole", "private": "Private asset", "other": "Other asset",
}
AUTHORITIES = {"storm_drain": {"ghmc", "cyberabad", "malkajgiri"}, "public_sewer": {"hmwssb"}}


def drainage_review_error(details):
    site = details["site"].strip(" .,!?:;-")
    if not site or GENERIC_SITE.fullmatch(site):
        return SITE_GUIDANCE
    return None


def suggest_drainage(description):
    danger = bool(DANGER.search(description))
    rain, sewage = bool(STORM.search(description)), bool(SEWER.search(description))
    drain = bool(DRAIN.search(description))
    blocked, overflow = bool(BLOCKED.search(description)), bool(OVERFLOW.search(description))
    mixed = rain and sewage
    issue = None
    if COVER.search(description):
        issue = "cover_fault"
    elif not mixed and sewage and (overflow or blocked):
        issue = "sewer_overflow"
    elif not mixed and rain and drain and blocked:
        issue = "blocked_storm_drain"
    elif not mixed and rain and WATERLOG.search(description):
        issue = "waterlogging"
    elif drain or rain or sewage:
        issue = "unclear"

    guidance = [ASSET_QUESTION, SITE_GUIDANCE]
    if drain and WASTE.search(description):
        guidance.insert(0, WASTE_QUESTION)
    elif mixed:
        guidance.insert(0, "Rainwater and sewage are both reported. Confirm the affected asset or leave it unknown.")
    if danger:
        guidance.insert(0, EMERGENCY)

    details = DrainageDetails()
    if issue:
        summary, symptoms = ISSUES[issue]
        if issue == "unclear" and overflow:
            symptoms = "I observed an overflow at the site."
        when = TIMING.search(description)
        details = DrainageDetails(issue_type=issue, summary=summary, symptoms=symptoms,
                                  timing=when.group().lower() if when else "")
        if not danger and issue != "unclear":
            details = hf_llm.suggest_complaint_details(details) or details
    return DrainageSuggestion(details=details, guidance=" ".join(guidance), immediate_danger=danger)


def drainage_handoff(record):
    details = DrainageDraft.model_validate(record["drainage"])
    locality = ", ".join(record[key] for key in ("locality", "city", "state") if record[key])
    lines = [ISSUES[details.issue_type][0], details.summary, f"Observed condition: {details.symptoms}",
             f"Locality: {locality}", f"Affected site: {details.site}", f"Asset type: {ASSETS[details.asset_type]}"]
    if details.asset_id:
        lines.append(f"Asset ID: {details.asset_id}")
    if details.timing:
        lines.append(f"Timing: {details.timing}")
    result = MunicipalHandoff(
        complaint="\n".join(lines),
        guidance="Confirm the public asset and the authority responsible for it to see an official channel.",
    )
    if details.asset_type in ("private", "other") or PRIVATE.search(record["description"]):
        result.guidance = "Private or unsupported assets have a copy-only handoff."
    elif details.authority == "conflicting":
        result.guidance = "Reports with conflicting authority information can be copied."
    elif details.authority == "other" or (record["state"] or "").casefold() not in ("", "telangana"):
        result.guidance = "This authority or location is outside the supported channels. You can copy the complaint."
    elif details.authority in AUTHORITIES.get(details.asset_type, ()):
        channel = find_destination("drainage", details.authority, details.issue_type)
        if channel:
            result.portal_url = str(channel.portal_url)
            result.customer_care = channel.customer_care
            result.channel_label = channel.label
            result.guidance = f"Asset and responsible authority are citizen-confirmed. {channel.instructions}"
        else:
            result.guidance = "Check that the issue describes this asset. You can copy the complaint."
    elif details.asset_type in AUTHORITIES and details.authority != "unknown":
        result.guidance = "The selected authority and asset type do not match. You can copy the complaint."
    return result
