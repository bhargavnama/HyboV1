"""Public landing pages, app handoffs and published phone sources for reviewed complaints."""

from datetime import date
from typing import Optional, Tuple

from pydantic import BaseModel, ConfigDict, HttpUrl, Field


class VerifiedDestination(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    resource: str = Field(min_length=1)
    jurisdiction_id: str = Field(min_length=1)
    issue_types: Tuple[str, ...] = ()
    label: Optional[str] = None
    portal_url: Optional[HttpUrl] = None
    verification_source: HttpUrl
    verified_by: str = Field(min_length=1)
    verified_on: date
    customer_care: Optional[str] = None
    customer_care_source: Optional[HttpUrl] = None
    instructions: Optional[str] = None


HMWSSB_CITIZEN_APP = "https://play.google.com/store/apps/details?id=com.hyderabadwater.hmwssb"
HMWSSB_CUSTOMER_CARE_SOURCE = "https://www.hyderabadwater.gov.in/en/index.php/privacy-policies"
TGSPDCL_OUTAGE = "https://webportal.tgsouthernpower.org/NPC/"
TGSPDCL_CONSUMER = "https://webportal.tgsouthernpower.org/onlinecsc/CC"
TGSPDCL_HELPLINE_SOURCE = "https://www.tgsouthernpower.org/"
GHMC_WEBSITE = "https://www.ghmc.gov.in/"
CYBERABAD_WEBSITE = "https://cmc.telangana.gov.in/"
MALKAJGIRI_WEBSITE = "https://mmc.telangana.gov.in/MMC_Home.aspx"
GHMC_GRIEVANCE = "https://igs.ghmc.gov.in/operator/send_otp_mobile"
GHMC_HELPLINE_SOURCE = "https://www.ghmc.gov.in/CitizenCharter/CitizenCharter-19.06.pdf#page=12"
TRACSHA = "https://t-racsha.com/"
NHAI_HELPLINE_SOURCE = "https://nhai.gov.in/nhai/sites/default/files/mix_file/HO-FAQ.pdf#page=7"


def electricity_channel(issues, label, source, *, portal=None, phone=None):
    return VerifiedDestination(
        resource="electricity", jurisdiction_id="tgspdcl-service-area", issue_types=issues,
        label=label, verification_source=source, portal_url=portal, customer_care=phone,
        customer_care_source=source if phone else None,
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
    )


GHMC_ROADS = VerifiedDestination(
    resource="roads", jurisdiction_id="ghmc", label="Open GHMC Lodge Grievance",
    portal_url=GHMC_GRIEVANCE, verification_source=GHMC_WEBSITE, customer_care="040-21111111",
    customer_care_source=GHMC_HELPLINE_SOURCE,
    instructions="If the form is unavailable, visit ghmc.gov.in and choose e-Complaints → Lodge Grievance, or call GHMC.",
    verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
)


def garbage_destination(jurisdiction_id, name, website, *, phone=None):
    return VerifiedDestination(
        resource="garbage", jurisdiction_id=jurisdiction_id, label=f"Open {name} Lodge Grievance",
        portal_url=GHMC_GRIEVANCE, verification_source=website, customer_care=phone,
        customer_care_source=GHMC_HELPLINE_SOURCE if phone else None,
        instructions=f"If the form is unavailable, visit {website} and choose e-Complaints → Lodge Grievance.",
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
    )


GARBAGE_DESTINATIONS = (
    garbage_destination("ghmc", "GHMC", GHMC_WEBSITE, phone="040-21111111"),
    garbage_destination("cyberabad", "Cyberabad", CYBERABAD_WEBSITE),
    garbage_destination("malkajgiri", "Malkajgiri", MALKAJGIRI_WEBSITE),
)


VERIFIED_DESTINATIONS: Tuple[VerifiedDestination, ...] = (
    VerifiedDestination(
        resource="water", jurisdiction_id="hmwssb-service-area",
        verification_source=HMWSSB_CUSTOMER_CARE_SOURCE, customer_care_source=HMWSSB_CUSTOMER_CARE_SOURCE,
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
        customer_care="155313",
    ),
    electricity_channel(("outage",), "No Power Complaint", TGSPDCL_OUTAGE, portal=TGSPDCL_OUTAGE),
    electricity_channel(("meter", "billing"), "Consumer Service Requests", TGSPDCL_CONSUMER, portal=TGSPDCL_CONSUMER),
    electricity_channel(("voltage", "equipment"), "TGSPDCL helpline", TGSPDCL_HELPLINE_SOURCE, phone="1912"),
    *GARBAGE_DESTINATIONS,
    *(entry.model_copy(update={
        "resource": "drainage", "issue_types": ("blocked_storm_drain", "waterlogging", "cover_fault", "unclear"),
    }) for entry in GARBAGE_DESTINATIONS),
    VerifiedDestination(
        resource="drainage", jurisdiction_id="hmwssb", issue_types=("sewer_overflow", "cover_fault", "unclear"),
        label="Open HMWSSB Citizen Services mobile app listing", portal_url=HMWSSB_CITIZEN_APP,
        verification_source=HMWSSB_CITIZEN_APP, customer_care="155313",
        customer_care_source=HMWSSB_CUSTOMER_CARE_SOURCE,
        instructions="Use the HMWSSB Citizen Services mobile app to report the fault, or call HMWSSB.",
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
    ),
    GHMC_ROADS,
    GHMC_ROADS.model_copy(update={"resource": "streetlights"}),
    VerifiedDestination(
        resource="roads", jurisdiction_id="telangana_rb", label="Open T-RACSHA mobile app information",
        portal_url=TRACSHA, verification_source=TRACSHA,
        instructions="T-RACSHA is a mobile app handoff. Follow the app instructions on the information page.",
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
    ),
    VerifiedDestination(
        resource="roads", jurisdiction_id="nhai", label="NHAI highway helpline",
        verification_source=NHAI_HELPLINE_SOURCE, customer_care_source=NHAI_HELPLINE_SOURCE, customer_care="1033",
        instructions="Call 1033 to report the defect on the NHAI-maintained stretch.",
        verified_by="CivicConnect public channel check", verified_on=date(2026, 12, 9),
    ),
)


def find_destination(resource: str, jurisdiction_id: Optional[str], issue_type: Optional[str] = None) -> Optional[VerifiedDestination]:
    return next((entry for entry in VERIFIED_DESTINATIONS
                 if entry.resource == resource and entry.jurisdiction_id == jurisdiction_id
                 and (not entry.issue_types or issue_type in entry.issue_types)), None)
