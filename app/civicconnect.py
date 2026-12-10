"""Citizen-owned CivicConnect drafts, stored in the local profile database."""

import json
from datetime import datetime, timezone
from typing import List
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user
from app.database import db
from app.civicconnect_categories import LABELS, suggest_category
from app.civicconnect_drainage import drainage_handoff, drainage_review_error, suggest_drainage
from app.civicconnect_electricity import STREET_GUIDANCE, electricity_handoff, streetlight_only, suggest_electricity
from app.civicconnect_garbage import garbage_review_error, garbage_handoff, suggest_garbage
from app.civicconnect_roads import road_review_error, roads_handoff, suggest_roads
from app.civicconnect_streetlights import streetlight_review_error, streetlights_handoff, suggest_streetlights
from app.civicconnect_water import DRAINAGE, drainage_only, suggest_water, water_handoff
from app.models import (
    ComplaintCreate, ComplaintDraft, ComplaintPatch, UserRole, UserStatus,
    ComplaintHandoff, ComplaintReview, WaterSuggestion, ElectricitySuggestion, ElectricityHandoff, RoadSuggestion,
    MunicipalHandoff, StreetlightSuggestion, GarbageSuggestion, DrainageSuggestion,
)

router = APIRouter(prefix="/api/civicconnect/complaints", tags=["CivicConnect"])
CATEGORIES = tuple(LABELS)
DRAFT_COLUMNS = (
    "id, description, locality, city, state, district_context, status, created_at, updated_at, "
    "water_json, water_reviewed_at, electricity_json, electricity_reviewed_at, roads_json, roads_reviewed_at, "
    "streetlights_json, streetlights_reviewed_at, garbage_json, garbage_reviewed_at, drainage_json, drainage_reviewed_at"
)


def active_citizen(user: dict = Depends(get_current_user)) -> str:
    owner = user.get("sub")
    profile = db.get_profile_by_id(owner)
    if not profile or profile["role"] != UserRole.CITIZEN or profile["status"] != UserStatus.ACTIVE:
        raise HTTPException(403, "An active citizen profile is required.")
    return owner


def unpack(row):
    record = dict(row)
    for category in CATEGORIES:
        raw = record.pop(category + "_json")
        record[category] = json.loads(raw) if raw else None
    return record


def check_version(record, expected):
    if expected is not None and record["updated_at"] != expected:
        raise HTTPException(409, "This draft changed. Reopen it from My Complaints and review the latest version.")


def read_draft(conn, owner, complaint_id):
    row = conn.execute(
        f"SELECT {DRAFT_COLUMNS} FROM civicconnect_complaints WHERE owner_profile_id = ? AND id = ?",
        (owner, complaint_id),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Draft not found.")
    return unpack(row)


@router.post("", response_model=ComplaintDraft, status_code=201)
def create_draft(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    if sum(getattr(body, category) is not None for category in CATEGORIES) > 1:
        raise HTTPException(422, "Choose one complaint category.")
    complaint_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    with db.get_connection() as conn:
        conn.execute("""
            INSERT INTO civicconnect_complaints
            (id, owner_profile_id, description, locality, city, state, district_context, created_at, updated_at, water_json, electricity_json, roads_json, streetlights_json, garbage_json, drainage_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (complaint_id, owner, body.description, body.locality, body.city, body.state, body.district_context, now, now,
              body.water.model_dump_json() if body.water else None,
              body.electricity.model_dump_json() if body.electricity else None,
              body.roads.model_dump_json() if body.roads else None,
              body.streetlights.model_dump_json() if body.streetlights else None,
              body.garbage.model_dump_json() if body.garbage else None,
              body.drainage.model_dump_json() if body.drainage else None))
        return read_draft(conn, owner, complaint_id)


@router.get("", response_model=List[ComplaintDraft])
def list_drafts(owner: str = Depends(active_citizen)):
    with db.get_connection() as conn:
        rows = conn.execute(
            f"SELECT {DRAFT_COLUMNS} FROM civicconnect_complaints "
            "WHERE owner_profile_id = ? ORDER BY updated_at DESC, id", (owner,)
        )
        return [unpack(row) for row in rows]


@router.get("/{complaint_id}", response_model=ComplaintDraft)
def get_draft(complaint_id: str, owner: str = Depends(active_citizen)):
    with db.get_connection() as conn:
        return read_draft(conn, owner, complaint_id)


@router.patch("/{complaint_id}", response_model=ComplaintDraft)
def update_draft(complaint_id: str, body: ComplaintPatch, owner: str = Depends(active_citizen)):
    values = body.model_dump(exclude_unset=True)
    expected = values.pop("expected_updated_at", None)
    water_confirmed = values.pop("confirm_water_provider_for_location", False)
    confirmed = values.pop("confirm_electricity_provider_for_location", False)
    light_confirmed = values.pop("confirm_streetlight_maintainer_for_location", False)
    garbage_confirmed = values.pop("confirm_garbage_municipality_for_site", False)
    drainage_confirmed = values.pop("confirm_drainage_authority_for_asset", False)
    road_confirmed = values.pop("confirm_road_authority_for_stretch", False)
    if sum(getattr(body, category) is not None for category in CATEGORIES) > 1:
        raise HTTPException(422, "Choose one complaint category.")
    with db.get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        record = read_draft(conn, owner, complaint_id)
        check_version(record, expected)
        changes = {k: v for k, v in values.items() if k not in CATEGORIES and record[k] != v}
        moved = bool(changes.keys() & {"locality", "city", "state"})
        selected = next((k for k in CATEGORIES if values.get(k) is not None), None)
        for category in CATEGORIES:
            details = record[category]
            supplied = getattr(body, category)
            if category in values or (selected and selected != category):
                details = supplied.model_dump() if supplied else None
            if category == "roads" and details:
                old = record[category] or {}
                stretch_changed = any(details[key] != old.get(key, "") for key in ("road_name", "stretch", "direction_lane"))
                if old and (moved or stretch_changed) and not (supplied and road_confirmed):
                    details = {**details, "authority": "unknown"}
            elif category == "streetlights" and details:
                old = record[category] or {}
                locator_changed = any(details[key] != old.get(key, "") for key in ("locator", "pole_number"))
                if old and (moved or locator_changed) and not (supplied and light_confirmed):
                    details = {**details, "maintainer": "unknown"}
            elif category == "garbage" and details:
                old = record[category] or {}
                site_changed = any(details[key] != old.get(key, "") for key in ("site", "bin_id"))
                if old and (moved or site_changed) and not (supplied and garbage_confirmed):
                    details = {**details, "municipality": "unknown"}
            elif category == "drainage" and details:
                old = record[category] or {}
                asset_changed = any(details[key] != old.get(key) for key in ("site", "asset_id", "asset_type"))
                if old and (moved or asset_changed) and not (supplied and drainage_confirmed):
                    details = {**details, "authority": "unknown"}
            elif category in ("water", "electricity") and moved and details and record[category] and not (
                supplied and (water_confirmed if category == "water" else confirmed)
            ):
                details = {**details, "provider": "unknown"}
            if details != record[category]:
                changes[category + "_json"] = json.dumps(details) if details else None
        if changes:
            for category in CATEGORIES:
                changes[category + "_reviewed_at"] = None
            changes["updated_at"] = datetime.now(timezone.utc).isoformat()
            assignments = ", ".join(f"{column} = ?" for column in changes)
            conn.execute(
                f"UPDATE civicconnect_complaints SET {assignments} WHERE owner_profile_id = ? AND id = ?",
                (*changes.values(), owner, complaint_id),
            )
        return read_draft(conn, owner, complaint_id)


@router.post("/category/suggest")
def category_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_category(body.description)


@router.post("/water/suggest", response_model=WaterSuggestion)
def water_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_water(body.description)


@router.post("/electricity/suggest", response_model=ElectricitySuggestion)
def electricity_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_electricity(body.description)


@router.post("/roads/suggest", response_model=RoadSuggestion)
def road_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_roads(body.description)


def approve(complaint_id, owner, body, category):
    with db.get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        record = read_draft(conn, owner, complaint_id)
        check_version(record, body.expected_updated_at)
        details = record[category] or {}
        if not all(details.get(key) for key in ("issue_type", "summary", "symptoms")):
            raise HTTPException(422, "Choose an issue and complete the summary and observations.")
        if category == "water" and drainage_only(record["description"]):
            raise HTTPException(422, DRAINAGE)
        if category == "electricity" and streetlight_only(record["description"]):
            raise HTTPException(422, STREET_GUIDANCE)
        if category == "roads":
            error = road_review_error(record["description"], details)
            if error:
                raise HTTPException(422, error)
        elif not record["locality"]:
            raise HTTPException(422, "Add and confirm the affected locality or address.")
        if category == "streetlights":
            error = streetlight_review_error(record["description"], details)
            if error:
                raise HTTPException(422, error)
        if category == "garbage":
            error = garbage_review_error(record["description"], details)
            if error:
                raise HTTPException(422, error)
        if category == "drainage":
            error = drainage_review_error(details)
            if error:
                raise HTTPException(422, error)
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(f"""UPDATE civicconnect_complaints SET {category}_reviewed_at = ?, updated_at = ?
                         WHERE owner_profile_id = ? AND id = ?""", (now, now, owner, complaint_id))
        return read_draft(conn, owner, complaint_id)


@router.post("/{complaint_id}/water/review", response_model=ComplaintDraft)
def approve_water(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "water")


@router.post("/{complaint_id}/electricity/review", response_model=ComplaintDraft)
def approve_electricity(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "electricity")


def reviewed_draft(complaint_id, owner, expected, category):
    with db.get_connection() as conn:
        record = read_draft(conn, owner, complaint_id)
        check_version(record, expected)
        if not record[category + "_reviewed_at"]:
            raise HTTPException(409, f"Review and approve this version of the {category} complaint first.")
        return record


@router.get("/{complaint_id}/water/handoff", response_model=ComplaintHandoff)
def get_water_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return water_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "water"))


@router.get("/{complaint_id}/electricity/handoff", response_model=ElectricityHandoff)
def get_electricity_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return electricity_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "electricity"))


@router.post("/{complaint_id}/roads/review", response_model=ComplaintDraft)
def approve_roads(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "roads")


@router.get("/{complaint_id}/roads/handoff", response_model=MunicipalHandoff)
def get_roads_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return roads_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "roads"))


@router.post("/streetlights/suggest", response_model=StreetlightSuggestion)
def streetlight_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_streetlights(body.description)


@router.post("/{complaint_id}/streetlights/review", response_model=ComplaintDraft)
def approve_streetlights(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "streetlights")


@router.get("/{complaint_id}/streetlights/handoff", response_model=MunicipalHandoff)
def get_streetlights_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return streetlights_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "streetlights"))


@router.post("/garbage/suggest", response_model=GarbageSuggestion)
def garbage_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_garbage(body.description)


@router.post("/{complaint_id}/garbage/review", response_model=ComplaintDraft)
def approve_garbage(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "garbage")


@router.get("/{complaint_id}/garbage/handoff", response_model=MunicipalHandoff)
def get_garbage_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return garbage_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "garbage"))


@router.post("/drainage/suggest", response_model=DrainageSuggestion)
def drainage_suggestion(body: ComplaintCreate, owner: str = Depends(active_citizen)):
    return suggest_drainage(body.description)


@router.post("/{complaint_id}/drainage/review", response_model=ComplaintDraft)
def approve_drainage(complaint_id: str, body: ComplaintReview, owner: str = Depends(active_citizen)):
    return approve(complaint_id, owner, body, "drainage")


@router.get("/{complaint_id}/drainage/handoff", response_model=MunicipalHandoff)
def get_drainage_handoff(complaint_id: str, expected_updated_at: str, owner: str = Depends(active_citizen)):
    return drainage_handoff(reviewed_draft(complaint_id, owner, expected_updated_at, "drainage"))
