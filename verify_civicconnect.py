"""Run CivicConnect acceptance checks in a temporary application and SQLite database."""

import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

API = "/api/civicconnect/complaints"
WORDING = "  The footpath near the library is uneven.\nPlease repair it.  "
UPDATED = "The loose stone is by the library entrance."


def login(client, name):
    response = client.post("/api/auth/login", json={
        "email": f"{name}@example.test", "password": "DraftTest123"
    })
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def check_drafts():
    from app.civicconnect_destinations import find_destination
    from app.database import db
    from app.main import app

    with TestClient(app) as client:
        for name in ("first", "second"):
            response = client.post("/api/auth/register-citizen", json={
                "email": f"{name}@example.test", "password": "DraftTest123", "full_name": name
            })
            assert response.status_code == 200
        first, second = login(client, "first"), login(client, "second")
        res = client.post(API, headers=first, json={"description": WORDING, "locality": "Test lane"})
        assert res.status_code == 201
        draft = res.json()
        assert UUID(draft["id"]).version == 4 and draft["status"] == "draft"
        assert draft["description"] == WORDING and draft["city"] is None and draft["state"] is None
        assert draft["created_at"] == draft["updated_at"]
        assert datetime.fromisoformat(draft["created_at"]).utcoffset() == timedelta(0)
        path = API + "/" + draft["id"]
        assert client.get(API, headers=first).json() == [draft]
        read = client.get(path, headers=first)
        assert read.json() == draft and "no-store" in read.headers["Cache-Control"]
        assert client.get(API, headers=second).json() == []
        other = client.post(API, headers=second, json={"description": "Another issue"})
        assert other.status_code == 201 and client.get(API, headers=second).json() == [other.json()]

        for url in (path, API + "/" + str(uuid4())):
            assert client.get(url, headers=second).status_code == 404
            assert client.patch(url, headers=second, json={"description": "edit"}).status_code == 404
        for method, url, body in (("GET", API, None), ("GET", path, None),
                                  ("POST", API, {"description": "x"}), ("PATCH", path, {})):
            assert client.request(method, url, json=body).status_code == 401

        for bad in ({"description": ""}, {"description": " \t\n"}, {"description": None},
                    {"description": "a" * 5001}, {"locality": "b" * 501},
                    {"city": "c" * 101}, {"state": "s" * 101},
                    {"id": draft["id"]}, {"owner_profile_id": "other"}, {"status": "submitted"},
                    {"created_at": "today"}, {"updated_at": "today"}):
            assert client.post(API, headers=first, json={"description": WORDING, **bad}).status_code == 422
            assert client.patch(path, headers=first, json=bad).status_code == 422
        assert client.post(API, headers=first, json={}).status_code == 422
        assert client.patch(path, headers=first, json={}).json() == draft
        res = client.patch(path, headers=first, json={"description": UPDATED, "city": "Hyderabad"})
        assert res.status_code == 200
        edited = res.json()
        assert edited["description"] == UPDATED and edited["city"] == "Hyderabad"
        assert edited["created_at"] == draft["created_at"] and edited["updated_at"] > draft["updated_at"]
        assert edited["locality"] == "Test lane" and edited["status"] == "draft"
        cleared = client.patch(path, headers=first, json={"locality": None, "city": "  "}).json()
        assert cleared["locality"] is None and cleared["city"] is None and cleared["description"] == UPDATED
        assert client.get(API, headers=first).json() == [cleared]

        # Keep the same JWT while the underlying profile changes.
        profile = db.get_profile_by_email("second@example.test")
        db.update_profile_status(profile["id"], "suspended")
        assert client.get(API, headers=second).status_code == 403
        with db.get_connection() as conn:
            conn.execute("UPDATE profiles SET role='OFFICIAL', status='active' WHERE id=?", (profile["id"],))
        assert client.get(API, headers=second).status_code == 403
        assert find_destination("water", None) is None
        assert find_destination("water", "hyderabad") is None
        Path("saved-id").write_text(draft["id"])
    print("PASS draft CRUD, validation, ownership, current profile checks and unmatched jurisdictions")


def check_restart():
    from app.database import db
    from app.main import app

    db.init_local_db()
    with db.get_connection() as conn:
        assert conn.execute("SELECT value FROM preexisting_data").fetchone()[0] == "preserved"
    with TestClient(app) as client:
        owned = login(client, "first")
        record = client.get(API + "/" + Path("saved-id").read_text(), headers=owned).json()
        assert record["description"] == UPDATED and client.get(API, headers=owned).json() == [record]
    print("PASS additive schema initialization and persisted edit after process restart")


WATER_EXAMPLE = "We haven’t had any water through our taps since Monday."


def check_water():
    from app.main import app
    from app.database import db

    db.init_local_db()  # Second initialization after opening the Task 1 schema.
    with TestClient(app) as client:
        owner = login(client, "first")
        assert client.post("/api/auth/register-citizen", json={
            "full_name": "Water Tester", "email": "third@example.test", "password": "DraftTest123"
        }).is_success
        other = login(client, "third")
        path = API + "/" + Path("saved-id").read_text()

        def patch_draft(**fields):
            res = client.patch(path, json=fields, headers=owner)
            assert res.is_success, res.text
            return res.json()

        def review(draft, headers=owner, **overrides):
            return client.post(path + "/water/review", headers=headers, json={
                "expected_updated_at": draft["updated_at"], "confirm_review": True,
                "confirm_location": True, **overrides
            })

        def handoff(draft, headers=owner):
            return client.get(path + "/water/handoff", headers=headers, params={"expected_updated_at": draft["updated_at"]})

        old = client.get(path, headers=owner).json()
        assert old["description"] == UPDATED and old["water"] is None and old["water_reviewed_at"] is None
        for text, issue in [
            (WATER_EXAMPLE, "no_supply"), ("Our water supply is intermittent.", "irregular_supply"),
            ("The tap has low pressure.", "low_pressure"), ("Tap water looks brown.", "quality"),
            ("I suspect a leaking water main.", "supply_leak"),
            ("Water problem", None), ("The stormwater drain is overflowing", None),
            ("Sewer overflow on the road", None)
        ]:
            res = client.post(API + "/water/suggest", headers=owner, json={"description": text})
            assert res.is_success
            suggestion = res.json()
            assert suggestion["details"]["issue_type"] == issue, text
            if issue is None:
                assert suggestion["guidance"] and not suggestion["details"]["symptoms"]
            if issue == "no_supply":
                details = suggestion["details"]
                assert details["timing"] == "since monday"
            if issue == "quality":
                assert "seems brown" in suggestion["details"]["symptoms"]

        water = {**details, "summary": "Kitchen taps have stopped running.", "provider": "unknown"}
        record = patch_draft(description=WATER_EXAMPLE, city="Hyderabad", water=water)
        assert review(record).status_code == 422  # No locality.
        record = patch_draft(locality="Synthetic lane")
        assert handoff(record).status_code == 409
        assert review(record, confirm_review=False).status_code == 422
        assert review(record, confirm_location=False).status_code == 422
        assert review(record, other).status_code == 404 and handoff(record, other).status_code == 404
        assert handoff(record, {}).status_code == 401
        assert not client.get(API, headers=other).json()
        reviewed = review(record).json()
        assert handoff(reviewed).json()["portal_url"] is None  # City alone.
        assert reviewed["description"] == WATER_EXAMPLE

        for provider, city, state, eligible in [
            ("other", "Hyderabad", "Telangana", False),
            ("hmwssb", "Mumbai", "Maharashtra", False),
            ("hmwssb", "Hyderabad", "Karnataka", False),
            ("hmwssb", "Hyderabad", "Telangana", True),
            ("unknown", "Hyderabad", "Telangana", False),
            ("hmwssb", "Hyderabad", "Telangana", True),
        ]:
            record = patch_draft(water={**water, "provider": provider}, city=city, state=state,
                                 confirm_water_provider_for_location=True)
            assert record["water_reviewed_at"] is None and handoff(record).status_code == 409
            reviewed = review(record).json()
            result = handoff(reviewed).json()
            assert result["portal_url"] is None
            if eligible:
                assert result["customer_care"] == "155313" and "citizen-confirmed" in result["guidance"]
            else:
                assert result["portal_url"] is None and result["customer_care"] is None
            assert "Kitchen taps" in result["complaint"] and "Synthetic lane" in result["complaint"]

        for change in [{"description": WATER_EXAMPLE + " All taps are dry."},
                       {"water": {**water, "summary": "Corrected summary", "provider": "hmwssb"}},
                       {"locality": "Different test lane"}]:
            changed = patch_draft(**change)
            assert not changed["water_reviewed_at"] and handoff(changed).status_code == 409
            assert review(reviewed).status_code == 409 and handoff(reviewed).status_code == 409
            assert client.patch(path, headers=owner, json={
                "expected_updated_at": reviewed["updated_at"], "description": "old edit"
            }).status_code == 409
            reviewed = review(changed).json()
        assert reviewed["water"]["provider"] == "unknown" and reviewed["status"] == "draft"
        record = patch_draft(description="Stormwater drainage overflow")
        assert review(record).status_code == 422
        final = review(patch_draft(description=WATER_EXAMPLE)).json()
        assert final["description"] == WATER_EXAMPLE and final["water_reviewed_at"]
    print("PASS old Task 1 draft, water types, clarification, review, routing, isolation and invalidation")


def check_water_model():
    import httpx
    from unittest.mock import patch
    from app.civicconnect_water import suggest_water
    from app.config import settings
    from app.llm import hf_llm

    private = WATER_EXAMPLE + " CAN 123456789; OTP 4821; Flat 38, Synthetic Street."
    valid = {"issue_type": "no_supply", "summary": "Tap supply stopped", "symptoms": "The taps are dry.", "timing": ""}
    for ollama in (True, False):
        with patch.object(settings, "USE_OLLAMA", ollama), patch.object(hf_llm, "api_token", "synthetic"):
            for output in (json.dumps(valid), "{", '{"issue_type":"invented"}', '[]'):
                payload = {"message": {"content": output}} if ollama else [{"generated_text": output}]
                response = httpx.Response(200, json=payload, request=httpx.Request("POST", "https://example.test"))
                with patch.object(httpx.Client, "post", return_value=response) as post:
                    details = suggest_water(private).details
                    assert details.issue_type == "no_supply" and details.timing == "since monday"
                    assert (details.summary == valid["summary"]) == (output == json.dumps(valid))
                    sent = str(post.call_args.kwargs["json"])
                    assert all(secret not in sent for secret in [WATER_EXAMPLE, "123456789", "4821", "Synthetic Street"])
            with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")) as post:
                assert suggest_water(private).details.issue_type == "no_supply"
                assert post.call_count == 1
    print("PASS validated provider suggestions, private payload exclusion, malformed and unavailable inference")


def check_water_restart():
    from app.main import app

    with TestClient(app) as client:
        path = API + "/" + Path("saved-id").read_text()
        draft = client.get(path, headers=login(client, "first")).json()
        assert draft["water"]["summary"] == "Corrected summary" and draft["water_reviewed_at"]
        assert draft["description"] == WATER_EXAMPLE and draft["status"] == "draft"
    print("PASS citizen corrections and approval survive restart")


OUTAGE = "Our power has been out since last night, and the neighbours are affected too."


def check_electricity():
    from app.main import app
    from app.database import db

    db.init_local_db()
    with TestClient(app) as client:
        owner, other = login(client, "first"), login(client, "third")
        # The previous process left a reviewed water draft in the pre-electricity schema.
        water_path = API + "/" + Path("saved-id").read_text()
        old = client.get(water_path, headers=owner).json()
        assert old["electricity"] is None and old["water"]["summary"] == "Corrected summary"
        assert client.get(water_path + "/water/handoff", headers=owner,
                          params={"expected_updated_at": old["updated_at"]}).is_success
        assert client.patch(water_path, headers=owner, json={"city": "Secunderabad"}).json()["water_reviewed_at"] is None

        def suggest(description):
            response = client.post(API + "/electricity/suggest", headers=owner, json={"description": description})
            assert response.is_success, response.text
            return response.json()

        assert client.post(API + "/electricity/suggest", json={"description": OUTAGE}).status_code == 401
        for sample in ("Electricity problem", "My meter is faulty and we also have power cuts.",
                       "The streetlight outside my house keeps flickering."):
            assert suggest(sample)["details"]["issue_type"] is None
        for sample in ("A fallen wire is on the road.", "The pole is actively sparking."):
            urgent = suggest(sample)
            assert urgent["immediate_hazard"] and "Keep away and call 1912" in urgent["guidance"]

        for wording, issue, url, phone in [
            (OUTAGE, "outage", "https://webportal.tgsouthernpower.org/NPC/", None),
            ("Recurring power cuts", "outage", "https://webportal.tgsouthernpower.org/NPC/", None),
            ("The voltage keeps fluctuating", "voltage", None, "1912"),
            ("The transformer is buzzing", "equipment", None, "1912"),
            ("Our meter display is blank", "meter", "https://webportal.tgsouthernpower.org/onlinecsc/CC", None),
            ("My bill has a duplicate charge", "billing", "https://webportal.tgsouthernpower.org/onlinecsc/CC", None),
        ]:
            details = suggest(wording)["details"]
            assert details["issue_type"] == issue
            if wording == OUTAGE:
                assert details["timing"] == "since last night" and "Neighbours" in details["symptoms"]
            details.update(summary="Citizen correction", provider="tgspdcl")
            created = client.post(API, headers=owner, json={"description": wording, "locality": "Test lane",
                                  "city": "Hyderabad", "electricity": details})
            assert created.status_code == 201
            record = created.json()
            path = API + "/" + record["id"]

            def review(version, headers=owner):
                return client.post(path + "/electricity/review", headers=headers, json={
                    "expected_updated_at": version, "confirm_review": True, "confirm_location": True})

            def handoff(version, headers=owner):
                return client.get(path + "/electricity/handoff", headers=headers, params={"expected_updated_at": version})

            def change(**fields):
                result = client.patch(path, headers=owner, json=fields)
                assert result.is_success, result.text
                return result.json()

            assert handoff(record["updated_at"]).status_code == 409
            assert review(record["updated_at"], other).status_code == 404
            assert handoff(record["updated_at"], other).status_code == 404
            reviewed = review(record["updated_at"]).json()
            result = handoff(reviewed["updated_at"]).json()
            assert result["portal_url"] == url and result["customer_care"] == phone
            assert "citizen-confirmed" in result["guidance"] and "Citizen correction" in result["complaint"]
            assert reviewed["description"] == wording and reviewed["status"] == "draft"

            for fields in ({"description": wording + " Second observation."},
                           {"electricity": {**details, "symptoms": "Changed symptom."}},
                           {"locality": "New lane", "electricity": details}):
                changed = change(**fields)
                assert changed["electricity_reviewed_at"] is None
                assert review(reviewed["updated_at"]).status_code == 409
                assert handoff(reviewed["updated_at"]).status_code == 409
                assert handoff(changed["updated_at"]).status_code == 409
                reviewed = review(changed["updated_at"]).json()
            assert reviewed["electricity"]["provider"] == "unknown"
            unknown = handoff(reviewed["updated_at"]).json()
            assert "New lane" in unknown["complaint"] and unknown["portal_url"] is None and unknown["customer_care"] is None
            changed = change(electricity={**details, "provider": "other"})
            reviewed = review(changed["updated_at"]).json()
            different = handoff(reviewed["updated_at"]).json()
            assert different["portal_url"] is None and "different provider" in different["guidance"]
            converted = change(water={"issue_type": "no_supply"})
            assert converted["electricity"] is None and converted["electricity_reviewed_at"] is None
            assert handoff(converted["updated_at"]).status_code == 409
        general = change(water=None)
        assert general["water"] is None and general["electricity"] is None
        blocked = change(description="The streetlight outside my house is out.", electricity=details)
        assert review(blocked["updated_at"]).status_code == 422
        manual = change(description="Damaged equipment at our connection.", electricity={
            "issue_type": "equipment", "provider": "unknown", "immediate_hazard": True,
            "summary": "Equipment needs attention", "symptoms": "Citizen flagged a hazard."
        })
        assert review(manual["updated_at"]).is_success
        Path("electricity-id").write_text(manual["id"])
    print("PASS electricity migration, five issue categories, review, channel selection, ownership and invalidation")


def check_electricity_model():
    import httpx
    from unittest.mock import patch
    from app.civicconnect_electricity import suggest_electricity
    from app.config import settings
    from app.llm import hf_llm

    # A fresh process can reopen the citizen's approved manual report.
    from app.main import app
    with TestClient(app) as client:
        owned = login(client, "first")
        path = API + "/" + Path("electricity-id").read_text()
        manual = client.get(path, headers=owned).json()
        assert manual["electricity"]["immediate_hazard"] and manual["electricity_reviewed_at"]
        copied = client.get(path + "/electricity/handoff", headers=owned,
                            params={"expected_updated_at": manual["updated_at"]}).json()
        assert "flagged an immediate electrical hazard" in copied["complaint"] and not copied["portal_url"]

    private = OUTAGE + " USN 8391024701, registered mobile 6789001234, OTP 4321, 17 Synthetic Lane."
    valid = {"issue_type": "outage", "summary": "Power interrupted", "symptoms": "No supply.", "timing": ""}
    with patch.object(settings, "USE_OLLAMA", False), patch.object(hf_llm, "api_token", "synthetic"):
        for output in (json.dumps(valid), "{", '{"issue_type":"water"}'):
            response = httpx.Response(200, json=[{"generated_text": output}], request=httpx.Request("POST", "https://example.test"))
            with patch.object(httpx.Client, "post", return_value=response) as post:
                details = suggest_electricity(private).details
                assert details.issue_type == "outage" and details.timing == "since last night"
                assert (details.summary == valid["summary"]) == (output == json.dumps(valid))
                sent = str(post.call_args.kwargs["json"])
                assert all(secret not in sent for secret in (OUTAGE, "8391024701", "6789001234", "4321", "Synthetic Lane"))
        with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")) as post:
            assert suggest_electricity("Sparks are coming from a fallen wire").immediate_hazard
            post.assert_not_called()
            assert suggest_electricity(private).details.issue_type == "outage"
    print("PASS electricity model validation, bounded hosted payload, offline fallback and immediate hazard bypass")


ROAD_REPORT = "There’s a deep pothole near the bus stop on our main road."


def check_roads():
    from app.civicconnect_destinations import GHMC_GRIEVANCE, TRACSHA
    from app.database import db
    from app.main import app

    db.init_local_db()
    with TestClient(app) as client:
        owner, other = login(client, "first"), login(client, "third")
        prior = client.get(API, headers=owner).json()
        assert all(row["roads"] is None for row in prior)
        assert any(row["electricity_reviewed_at"] for row in prior)

        def suggest(text):
            response = client.post(API + "/roads/suggest", headers=owner, json={"description": text})
            assert response.is_success
            return response.json()

        for text, issue in (
            (ROAD_REPORT, "pothole"), ("Cracked asphalt near the junction", "surface"),
            ("The road cut is still open after repairs", "trench"),
            ("The lane markings have worn away", "sign_marking"),
            ("Cracks in the flyover deck", "bridge_flyover"),
            ("The road has a problem", None), ("The streetlight has failed", None),
            ("The drain is overflowing onto the road", None),
        ):
            assert suggest(text)["details"]["issue_type"] == issue, text
        proposal = suggest(ROAD_REPORT)
        assert "Identify the affected stretch" in proposal["guidance"]
        assert "stretch" not in proposal["details"]
        assert client.post(API + "/roads/suggest", json={"description": ROAD_REPORT}).status_code == 401

        details = {**proposal["details"], "summary": "Deep pothole in the left lane", "road_name": "Synthetic Main Road",
                   "stretch": "Near the bus stop at Synthetic Library Junction", "direction_lane": "Left lane"}
        base = {"description": ROAD_REPORT, "roads": details, "city": "Hyderabad", "state": "Telangana"}
        assert client.post(API, headers=owner, json={**base, "water": {}}).status_code == 422
        node = client.post(API, headers=owner, json=base).json()
        path = API + "/" + node["id"]

        def edit(**fields):
            res = client.patch(path, headers=owner, json=fields)
            assert res.is_success, res.text
            return res.json()

        def review(record, headers=owner):
            return client.post(path + "/roads/review", headers=headers, json={
                "expected_updated_at": record["updated_at"], "confirm_review": True, "confirm_location": True})

        def handoff(record, headers=owner):
            return client.get(path + "/roads/handoff", headers=headers,
                              params={"expected_updated_at": record["updated_at"]})

        for stretch in ("", "near the bus stop on our main road", "NH-44"):
            ambiguous = edit(roads={**details, "stretch": stretch, "authority": "ghmc"},
                             confirm_road_authority_for_stretch=True)
            assert review(ambiguous).status_code == 422
        ready = edit(roads=details)
        assert review(ready, other).status_code == 404
        assert handoff(ready, other).status_code == 404
        assert client.patch(path, headers=other, json={"roads": details}).status_code == 404

        for authority, portal, phone in (
            ("unknown", None, None), ("conflicting", None, None), ("other", None, None),
            ("ghmc", GHMC_GRIEVANCE, "040-21111111"), ("telangana_rb", TRACSHA, None), ("nhai", None, "1033"),
        ):
            ready = edit(roads={**details, "authority": authority})
            assert handoff(ready).status_code == 409
            approved_response = review(ready)
            assert approved_response.is_success, approved_response.text
            approved = approved_response.json()
            assert approved["description"] == ROAD_REPORT and approved["status"] == "draft"
            result = handoff(approved).json()
            assert result["portal_url"] == portal and result["customer_care"] == phone
            assert details["summary"] in result["complaint"] and details["stretch"] in result["complaint"]
            assert details["direction_lane"] in result["complaint"]
            if portal or phone:
                assert "citizen-confirmed" in result["guidance"]
            if authority == "telangana_rb":
                assert "mobile app" in result["channel_label"]

        changed = edit(roads={**details, "authority": "nhai", "direction_lane": "Right lane"})
        assert changed["roads"]["authority"] == "unknown"
        assert review(approved).status_code == 409 and handoff(approved).status_code == 409
        for edit_fields in (
            {"description": ROAD_REPORT + " It has grown."},
            {"roads": {**details, "summary": "Corrected road summary", "direction_lane": "Right lane"}},
            {"locality": "Another area"},
        ):
            approved = review(changed).json()
            changed = edit(**edit_fields)
            assert changed["roads_reviewed_at"] is None
            assert handoff(approved).status_code == 409
        moved = edit(roads={**details, "stretch": "Synthetic Junction 2", "authority": "ghmc"},
                     confirm_road_authority_for_stretch=True)
        assert moved["roads"]["authority"] == "ghmc"
        outside = edit(state="Karnataka", roads={**moved["roads"], "authority": "ghmc"},
                       confirm_road_authority_for_stretch=True)
        assert handoff(review(outside).json()).json()["portal_url"] is None
        water = edit(water={"issue_type": "quality"})
        assert water["roads"] is None and water["roads_reviewed_at"] is None
        electric = edit(electricity={"issue_type": "meter"})
        assert electric["water"] is None
        converted = edit(roads=details, state="Telangana")
        assert converted["electricity"] is None
        assert review(converted).is_success
        Path("road-id").write_text(node["id"])
    print("PASS Roads migration, five defect types, stretch clarification, channels, category switching and version isolation")


def check_roads_model():
    from unittest.mock import patch

    import httpx
    from app.civicconnect_roads import suggest_roads
    from app.config import settings
    from app.llm import hf_llm
    from app.main import app

    with TestClient(app) as client:
        path = API + "/" + Path("road-id").read_text()
        record = client.get(path, headers=login(client, "first")).json()
        assert record["roads_reviewed_at"] and record["roads"]["stretch"]

    private = ROAD_REPORT + " Priya, 12 Private Lane. Call 5550003210."
    valid = {"issue_type": "pothole", "summary": "Pothole in carriageway", "symptoms": "A deep hole."}
    with patch.object(settings, "USE_OLLAMA", False), patch.object(hf_llm, "api_token", "synthetic"):
        for output in (json.dumps(valid), "{", json.dumps({**valid, "authority": "ghmc"})):
            response = httpx.Response(200, json=[{"generated_text": output}],
                                      request=httpx.Request("POST", "https://example.test"))
            with patch.object(httpx.Client, "post", return_value=response) as post:
                details = suggest_roads(private).details
                assert details.issue_type == "pothole"
                assert (details.summary == valid["summary"]) == (output == json.dumps(valid))
                payload = str(post.call_args.kwargs["json"])
                assert all(value not in payload for value in (ROAD_REPORT, "Priya", "Private Lane", "5550003210"))
        with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")):
            assert suggest_roads(private).details.issue_type == "pothole"
    print("PASS Roads persistence, hosted payload privacy, model validation and manual fallback")


STREETLIGHT_REPORT = "Three streetlights near the bus stop on our lane have been out for two nights."


def check_streetlights():
    from unittest.mock import patch

    from app.civicconnect_destinations import GHMC_GRIEVANCE
    from app.database import db
    from app.llm import hf_llm
    from app.main import app

    db.init_local_db()
    with TestClient(app) as client:
        owner, other = login(client, "first"), login(client, "third")
        previous = client.get(API + "/" + Path("road-id").read_text(), headers=owner).json()
        assert previous["roads_reviewed_at"] and previous["streetlights"] is None

        def suggest(text, category="streetlights"):
            response = client.post(API + "/" + category + "/suggest", headers=owner, json={"description": text})
            assert response.is_success
            return response.json()

        for text, fault in (
            ("The streetlight outside the park is out.", "single_out"),
            (STREETLIGHT_REPORT, "multiple_out"),
            ("The street light keeps flickering.", "intermittent"),
            ("The public lamp stays on during daylight.", "daylight"),
            ("The streetlight pole is bent.", "damaged_fixture"),
            ("Our household power went off.", None),
        ):
            assert suggest(text)["details"]["issue_type"] == fault, text
        for category in ("roads", "electricity"):
            assert "Choose Streetlights" in suggest(STREETLIGHT_REPORT, category)["guidance"]
        with patch.object(hf_llm, "suggest_complaint_details", side_effect=AssertionError("danger must bypass inference")):
            for text in ("Exposed wires hang from the streetlight.", "The streetlight is actively sparking.",
                         "Someone got an electric shock from the public light."):
                result = suggest(text)
                assert result["immediate_danger"] and "call 112" in result["guidance"]

        proposal = suggest(STREETLIGHT_REPORT)
        assert proposal["details"]["timing"] == "for two nights"
        assert "named landmark" in proposal["guidance"]
        details = {**proposal["details"], "summary": "Three lamps are out", "locator": "Test Library Junction"}
        base = {"description": STREETLIGHT_REPORT, "locality": "Test locality", "city": "Hyderabad"}
        assert client.post(API, headers=owner, json={**base, "streetlights": details, "roads": {}}).status_code == 422
        record = client.post(API, headers=owner, json={**base, "streetlights": details}).json()
        path = API + "/" + record["id"]

        def review(draft, headers=owner):
            return client.post(path + "/streetlights/review", headers=headers, json={
                "expected_updated_at": draft["updated_at"], "confirm_review": True, "confirm_location": True})

        def handoff(draft, headers=owner):
            return client.get(path + "/streetlights/handoff", headers=headers,
                              params={"expected_updated_at": draft["updated_at"]})

        def edit(**fields):
            response = client.patch(path, headers=owner, json=fields)
            assert response.is_success, response.text
            return response.json()

        assert review(record, other).status_code == 404 and handoff(record, other).status_code == 404
        assert client.patch(path, headers=other, json={"streetlights": details}).status_code == 404
        for locator in ("", "near the bus stop on our lane"):
            ambiguous = edit(streetlights={**details, "locator": locator, "pole_number": "TEST-12"})
            assert review(ambiguous).status_code == 422
        for maintainer in ("unknown", "other", "ghmc"):
            ready = edit(streetlights={**details, "maintainer": maintainer})
            assert handoff(ready).status_code == 409
            reviewed = review(ready).json()
            result = handoff(reviewed).json()
            assert details["locator"] in result["complaint"] and "Pole number:" not in result["complaint"]
            assert reviewed["status"] == "draft" and reviewed["description"] == STREETLIGHT_REPORT
            assert result["portal_url"] == (GHMC_GRIEVANCE if maintainer == "ghmc" else None)
            if maintainer == "ghmc":
                assert result["customer_care"] == "040-21111111" and "citizen-confirmed" in result["guidance"]
        moved = edit(streetlights={**reviewed["streetlights"], "locator": "Other synthetic junction"})
        assert moved["streetlights"]["maintainer"] == "unknown" and moved["streetlights_reviewed_at"] is None
        assert review(reviewed).status_code == 409 and handoff(reviewed).status_code == 409
        pole_only = edit(streetlights={**details, "locator": "", "pole_number": "TEST-12", "issue_type": "single_out"})
        assert review(pole_only).is_success
        assert edit(roads={"issue_type": "pothole"})["streetlights"] is None
    print("PASS Streetlights migration, five faults, locality, landmark and pole paths, danger, ownership and handoff")


def check_streetlight_model():
    from unittest.mock import patch

    import httpx
    from app.civicconnect_streetlights import suggest_streetlights
    from app.config import settings
    from app.llm import hf_llm

    description = STREETLIGHT_REPORT + " Pole PRIVATE-66, 88 Test Avenue, contact Arun."
    with patch.object(settings, "USE_OLLAMA", False), patch.object(hf_llm, "api_token", "synthetic"):
        for output in ('{"issue_type":"multiple_out","summary":"Lighting outage","symptoms":"Three lights are dark."}', "{"):
            response = httpx.Response(200, json=[{"generated_text": output}],
                                      request=httpx.Request("POST", "https://example.test"))
            with patch.object(httpx.Client, "post", return_value=response) as post:
                details = suggest_streetlights(description).details
                assert details.issue_type == "multiple_out" and details.timing == "for two nights"
                assert (details.summary == "Lighting outage") == (output != "{")
                payload = str(post.call_args.kwargs["json"])
                assert all(private not in payload for private in (STREETLIGHT_REPORT, "PRIVATE-66", "Test Avenue", "Arun"))
        with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")):
            assert suggest_streetlights(description).details.issue_type == "multiple_out"
    print("PASS Streetlights bounded provider payload, model validation and offline fallback")


GARBAGE_REPORT = "The garbage truck hasn’t collected from our lane for three days."


def check_garbage():
    from app.civicconnect_destinations import GHMC_GRIEVANCE, find_destination
    from app.database import db
    from app.main import app

    db.init_local_db()
    with TestClient(app) as client:
        owner, other = login(client, "first"), login(client, "third")
        previous = client.get(API + "/" + Path("road-id").read_text(), headers=owner).json()
        assert previous["roads_reviewed_at"] and previous["garbage"] is None

        def suggest(description):
            response = client.post(API + "/garbage/suggest", headers=owner, json={"description": description})
            assert response.is_success, response.text
            return response.json()

        examples = (
            (GARBAGE_REPORT, "missed_collection"),
            ("The public bin is overflowing.", "overflowing_bin"),
            ("Waste was dumped beside the public park.", "suspected_dumping"),
            ("Garbage is piling up", None),
            ("Garbage is blocking the drain", None),
            ("The blocked drain needs clearing", None),
            ("Book paid pickup for construction debris", None),
        )
        for description, issue in examples:
            assert suggest(description)["details"]["issue_type"] == issue, description
        assert "public bin" in suggest(examples[3][0])["guidance"]
        assert "removed from the site" in suggest(examples[4][0])["guidance"]
        assert "Drainage and Sewerage" in suggest(examples[5][0])["guidance"]
        assert "Paid construction-debris" in suggest(examples[6][0])["guidance"]
        assert client.post(API + "/garbage/suggest", json={"description": GARBAGE_REPORT}).status_code == 401

        details = {**suggest(GARBAGE_REPORT)["details"], "site": "Shared collection point opposite Test Library"}
        assert details["timing"] == "for three days"
        base = {"description": GARBAGE_REPORT, "locality": "Synthetic Colony", "city": "Hyderabad", "garbage": details}
        assert client.post(API, headers=owner, json={**base, "roads": {}}).status_code == 422
        created = client.post(API, headers=owner, json=base)
        assert created.status_code == 201
        path = API + "/" + created.json()["id"]

        def review(draft, headers=owner):
            return client.post(path + "/garbage/review", headers=headers, json={
                "expected_updated_at": draft["updated_at"], "confirm_review": True, "confirm_location": True})

        def handoff(draft, headers=owner):
            return client.get(path + "/garbage/handoff", headers=headers,
                              params={"expected_updated_at": draft["updated_at"]})

        def edit(**fields):
            response = client.patch(path, headers=owner, json=fields)
            assert response.is_success, response.text
            return response.json()

        assert review(created.json(), other).status_code == 404
        assert handoff(created.json(), other).status_code == 404
        assert client.patch(path, headers=other, json={"garbage": details}).status_code == 404
        for site in ("", "our lane", "the collection point"):
            incomplete = edit(garbage={**details, "site": site, "bin_id": "TEST-42"})
            assert review(incomplete).status_code == 422
        assert review(edit(locality=None, garbage=details)).status_code == 422
        edit(locality="Synthetic Colony")
        for municipality, site_domain in (
            ("unknown", None), ("other", None), ("ghmc", "www.ghmc.gov.in"),
            ("cyberabad", "cmc.telangana.gov.in"), ("malkajgiri", "mmc.telangana.gov.in"),
        ):
            draft = edit(garbage={**details, "municipality": municipality})
            assert handoff(draft).status_code == 409
            approved = review(draft)
            assert approved.is_success, approved.text
            reviewed = approved.json()
            result = handoff(reviewed).json()
            assert details["site"] in result["complaint"]
            assert reviewed["description"] == GARBAGE_REPORT and reviewed["status"] == "draft"
            assert result["portal_url"] == (GHMC_GRIEVANCE if site_domain else None)
            assert result["customer_care"] == ("040-21111111" if municipality == "ghmc" else None)
            if site_domain:
                assert "citizen-confirmed" in result["guidance"] and site_domain in result["guidance"]
                assert find_destination("garbage", municipality).verification_source.host == site_domain

        stale = edit(garbage={**reviewed["garbage"], "site": "Test Junction drop-off point"})
        assert stale["garbage_reviewed_at"] is None and stale["garbage"]["municipality"] == "unknown"
        assert review(reviewed).status_code == 409 and handoff(reviewed).status_code == 409
        reviewed = review(edit(garbage={**stale["garbage"], "municipality": "cyberabad"})).json()
        assert edit(locality="Another synthetic area")["garbage"]["municipality"] == "unknown"
        assert handoff(reviewed).status_code == 409
        mixed = edit(description=examples[4][0], garbage={**details, "issue_type": "suspected_dumping"})
        assert review(mixed).status_code == 422
        clearance = edit(garbage={**mixed["garbage"], "drain_intent": "drain_clearance"})
        assert review(clearance).status_code == 422
        removal = edit(garbage={**mixed["garbage"], "drain_intent": "waste_removal"})
        assert "Remove waste from the site" in handoff(review(removal).json()).json()["complaint"]
        for text in (examples[5][0], examples[6][0]):
            out_of_scope = edit(description=text)
            assert review(out_of_scope).status_code == 422
        assert edit(streetlights={"issue_type": "single_out"})["garbage"] is None
    print("PASS Garbage migration, three issues, scope clarification, site validation, three municipalities and stale review")


def check_garbage_model():
    from unittest.mock import patch

    import httpx
    from app.civicconnect_garbage import suggest_garbage
    from app.config import settings
    from app.llm import hf_llm

    description = GARBAGE_REPORT + " Contact Nita at 88 Private Avenue."
    valid = '{"issue_type":"missed_collection","summary":"Missed pickup","symptoms":"Collection did not take place."}'
    with patch.object(settings, "USE_OLLAMA", False), patch.object(hf_llm, "api_token", "synthetic"):
        for output in (valid, "{", valid[:-1] + ',"municipality":"ghmc"}'):
            response = httpx.Response(200, json=[{"generated_text": output}],
                                      request=httpx.Request("POST", "https://example.test"))
            with patch.object(httpx.Client, "post", return_value=response) as post:
                result = suggest_garbage(description)
                assert result.details.issue_type == "missed_collection" and result.details.timing == "for three days"
                assert (result.details.summary == "Missed pickup") == (output == valid)
                prompt = str(post.call_args.kwargs["json"])
                assert all(private not in prompt for private in (GARBAGE_REPORT, "Nita", "Private Avenue"))
        with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")):
            assert suggest_garbage(description).details.issue_type == "missed_collection"
    print("PASS Garbage hosted privacy, validated model output and offline fallback")


DRAINAGE_REPORT = "The drain near the junction is overflowing."
SEWER_REPORT = "Sewage has been overflowing from the public sewer manhole since this morning."


def check_drainage():
    from unittest.mock import patch

    from app.civicconnect_destinations import GHMC_GRIEVANCE, HMWSSB_CITIZEN_APP
    from app.database import db
    from app.llm import hf_llm
    from app.main import app

    db.init_local_db()
    with TestClient(app) as client:
        owner, other = login(client, "first"), login(client, "third")
        previous = client.get(API + "/" + Path("road-id").read_text(), headers=owner).json()
        assert previous["roads_reviewed_at"] and previous["drainage"] is None

        def suggest(text, category="drainage"):
            response = client.post(API + "/" + category + "/suggest", headers=owner, json={"description": text})
            assert response.is_success, response.text
            return response.json()

        for text, issue in (
            ("The stormwater drain inlet is clogged.", "blocked_storm_drain"),
            ("Rainwater is pooling across the street.", "waterlogging"),
            (SEWER_REPORT, "sewer_overflow"),
            ("There’s an open manhole.", "cover_fault"),
            (DRAINAGE_REPORT, "unclear"),
            ("The drain smells after rainfall.", "unclear"),
            ("Rainwater and sewage are both overflowing.", "unclear"),
            ("Garbage is blocking a drain.", "unclear"),
        ):
            suggestion = suggest(text)
            assert suggestion["details"]["issue_type"] == issue, text
            assert "rainwater, sewage, or an unknown asset" in suggestion["guidance"]
            assert "asset_type" not in suggestion["details"] and "authority" not in suggestion["details"]
        assert "Use Garbage for waste removal" in suggest("Garbage is blocking a drain.")["guidance"]
        assert "removed from the site" in suggest("Garbage is blocking a drain.", "garbage")["guidance"]
        for category in ("water", "roads"):
            assert "Choose Drainage and Sewerage" in suggest(DRAINAGE_REPORT, category)["guidance"]
        assert client.post(API + "/drainage/suggest", json={"description": DRAINAGE_REPORT}).status_code == 401
        with patch.object(hf_llm, "suggest_complaint_details", side_effect=AssertionError("danger must bypass inference")):
            unsafe = suggest("Someone fell into an open manhole and is trapped.")
            assert unsafe["immediate_danger"] and "call 112" in unsafe["guidance"]

        details = {**suggest(DRAINAGE_REPORT)["details"], "site": "Test Library Junction, eastern corner"}
        base = {"description": DRAINAGE_REPORT, "locality": "Synthetic Colony", "city": "Hyderabad", "drainage": details}
        assert client.post(API, headers=owner, json={**base, "garbage": {}}).status_code == 422
        response = client.post(API, headers=owner, json=base)
        assert response.status_code == 201
        record = response.json()
        path = API + "/" + record["id"]

        def review(draft, headers=owner):
            return client.post(path + "/drainage/review", headers=headers, json={
                "expected_updated_at": draft["updated_at"], "confirm_review": True, "confirm_location": True})

        def handoff(draft, headers=owner):
            return client.get(path + "/drainage/handoff", headers=headers,
                              params={"expected_updated_at": draft["updated_at"]})

        def edit(**fields):
            result = client.patch(path, headers=owner, json=fields)
            assert result.is_success, result.text
            return result.json()

        assert review(record, other).status_code == 404 and handoff(record, other).status_code == 404
        assert client.patch(path, headers=other, json={"drainage": details}).status_code == 404
        for site in ("", "near the junction"):
            incomplete = edit(drainage={**details, "site": site, "asset_id": "TEST-42"})
            assert review(incomplete).status_code == 422
        assert review(edit(locality=None, drainage=details)).status_code == 422
        edit(locality="Synthetic Colony")
        for asset, authority, issue, url, phone in (
            ("unknown", "ghmc", "cover_fault", None, None),
            ("storm_drain", "unknown", "blocked_storm_drain", None, None),
            ("storm_drain", "hmwssb", "blocked_storm_drain", None, None),
            ("public_sewer", "ghmc", "sewer_overflow", None, None),
            ("storm_drain", "ghmc", "sewer_overflow", None, None),
            ("storm_drain", "conflicting", "blocked_storm_drain", None, None),
            ("storm_drain", "other", "blocked_storm_drain", None, None),
            ("other", "ghmc", "cover_fault", None, None),
            ("private", "hmwssb", "sewer_overflow", None, None),
            ("storm_drain", "ghmc", "unclear", GHMC_GRIEVANCE, "040-21111111"),
            ("storm_drain", "cyberabad", "waterlogging", GHMC_GRIEVANCE, None),
            ("storm_drain", "malkajgiri", "cover_fault", GHMC_GRIEVANCE, None),
            ("public_sewer", "hmwssb", "cover_fault", HMWSSB_CITIZEN_APP, "155313"),
            ("public_sewer", "hmwssb", "sewer_overflow", HMWSSB_CITIZEN_APP, "155313"),
        ):
            draft = edit(drainage={**details, "asset_type": asset, "authority": authority, "issue_type": issue},
                         confirm_drainage_authority_for_asset=True)
            assert handoff(draft).status_code == 409
            approval = review(draft)
            assert approval.is_success, approval.text
            reviewed = approval.json()
            result = handoff(reviewed).json()
            assert result["portal_url"] == url and result["customer_care"] == phone, (asset, authority, issue)
            assert details["site"] in result["complaint"] and "Asset ID:" not in result["complaint"]
            assert reviewed["description"] == DRAINAGE_REPORT and reviewed["status"] == "draft"
            if url:
                assert "citizen-confirmed" in result["guidance"]
            if url == HMWSSB_CITIZEN_APP:
                assert "mobile app" in result["channel_label"]

        moved = edit(drainage={**reviewed["drainage"], "site": "Test Market Junction"})
        assert moved["drainage"]["authority"] == "unknown" and moved["drainage_reviewed_at"] is None
        assert review(reviewed).status_code == 409 and handoff(reviewed).status_code == 409
        again = review(edit(drainage={**moved["drainage"], "authority": "hmwssb"})).json()
        changed = edit(drainage={**again["drainage"], "asset_type": "storm_drain"})
        assert changed["drainage"]["authority"] == "unknown" and handoff(again).status_code == 409
        private = edit(description="Our private sewer is overflowing.",
                       drainage={**again["drainage"], "authority": "hmwssb"},
                       confirm_drainage_authority_for_asset=True)
        assert handoff(review(private).json()).json()["portal_url"] is None
        assert edit(garbage={"issue_type": "missed_collection"})["drainage"] is None
    print("PASS Drainage migration, four issues, clarification, emergency bypass, routing matrix and stale review")


def check_drainage_model():
    from unittest.mock import patch

    import httpx
    from app.civicconnect_drainage import suggest_drainage
    from app.config import settings
    from app.llm import hf_llm

    description = SEWER_REPORT + " Asset TEST-991 at 179 Private Avenue. Ask Jia."
    valid = '{"issue_type":"sewer_overflow","summary":"Overflow observed","symptoms":"The sewer backed up."}'
    with patch.object(settings, "USE_OLLAMA", False), patch.object(hf_llm, "api_token", "synthetic"):
        for output in (valid, "{", valid[:-1] + ',"authority":"hmwssb"}'):
            response = httpx.Response(200, json=[{"generated_text": output}],
                                      request=httpx.Request("POST", "https://example.test"))
            with patch.object(httpx.Client, "post", return_value=response) as post:
                result = suggest_drainage(description)
                assert result.details.issue_type == "sewer_overflow" and result.details.timing == "since this morning"
                assert (result.details.summary == "Overflow observed") == (output == valid)
                prompt = str(post.call_args.kwargs["json"])
                assert all(private not in prompt for private in (SEWER_REPORT, "TEST-991", "Private Avenue", "Jia"))
        with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")):
            assert suggest_drainage(description).details.issue_type == "sewer_overflow"
    print("PASS Drainage hosted privacy, validated output and offline fallback")


def check_integration():
    from unittest.mock import patch
    from app.main import app
    from app.llm import hf_llm
    from app.config import DEMO_ACCOUNTS

    with TestClient(app) as client:
        owner = login(client, "first")
        assert client.get("/api/auth/options").json()["demo_accounts"] == DEMO_ACCOUNTS
        with patch.object(hf_llm, "suggest_complaint_details", side_effect=AssertionError("inference called")):
            for wording, expected in [
                (WATER_EXAMPLE, "water"), (OUTAGE, "electricity"), ("There is a deep pothole", "roads"),
                ("Three streetlights are flickering", "streetlights"), ("A public bin is full", "garbage"),
                ("The sewer is overflowing", "drainage"), ("Garbage is blocking the drain", None),
                ("My bill is wrong", None), ("The light is out", None),
                ("A pothole and a broken streetlight", None), ("A problem here", None), ("Water problem", None),
            ]:
                response = client.post(API + "/category/suggest", headers=owner, json={"description": wording})
                assert response.is_success and response.json()["category"] == expected, wording
                if expected is None:
                    assert "?" in response.json()["guidance"]
        assert client.post(API + "/category/suggest", json={"description": OUTAGE}).status_code == 401
        record = client.post(API, headers=owner, json={
            "district_context": "Hyderabad", "description": WATER_EXAMPLE,
            "water": {"issue_type": "no_supply", "summary": "Dry taps", "symptoms": "The taps are dry."},
        }).json()
        path = API + "/" + record["id"]
        assert record["district_context"] == "Hyderabad" and record["locality"] is None and record["city"] is None
        def review(draft):
            return client.post(path + "/water/review", headers=owner, json={
                "expected_updated_at": draft["updated_at"], "confirm_review": True, "confirm_location": True})
        assert review(record).status_code == 422
        located = client.patch(path, headers=owner, json={"locality": "Synthetic court"}).json()
        approved = review(located).json()
        handoff = client.get(path + "/water/handoff", headers=owner, params={"expected_updated_at": approved["updated_at"]})
        assert handoff.is_success and not handoff.json()["customer_care"] and not handoff.json()["portal_url"]
        confirmed = client.patch(path, headers=owner, json={"water": {**record["water"], "provider": "hmwssb"}}).json()
        moved = client.patch(path, headers=owner, json={"locality": "Synthetic garden", "water": confirmed["water"]}).json()
        assert moved["water"]["provider"] == "unknown"
        assert client.patch(path, headers=owner, json={"district_context": None}).json()["district_context"] is None
        assert client.get(path, headers=login(client, "third")).status_code == 404
        # A verified synthetic account, plus old demo tokens, on the same persistent data volume.
        signup = client.post("/api/auth/register-citizen", json={
            "email": "verified@example.test", "password": "DraftTest123", "full_name": "Synthetic Citizen"}).json()
        assert client.post("/api/auth/verify-otp", json={
            "email": signup["email"], "otp": signup["demo_otp_code"]}).is_success
        Path("demo-token").write_text(client.post("/api/auth/login", json=DEMO_ACCOUNTS["admin"]).json()["access_token"])
    print("PASS six category suggestions, mixed reports, offline classification, district context and water reconfirmation")


def check_production():
    from app.config import DEMO_ACCOUNTS, settings
    from app.main import app

    with TestClient(app) as client:
        assert not settings.demo_enabled and client.get("/api/auth/options").json()["demo_accounts"] == {}
        for account in DEMO_ACCOUNTS.values():
            res = client.post("/api/auth/login", json={**account, "email": account["email"].upper()})
            assert res.status_code == 401
        assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + Path("demo-token").read_text()}).status_code == 401
        assert client.post("/api/auth/login", json={"email": "first@example.test", "password": "DraftTest123"}).status_code == 403
        assert client.get(API, headers=login(client, "verified")).json() == []
        for role in ("citizen", "official"):
            request = {"email": "new@example.test", "password": "DraftTest123", "full_name": "Synthetic"}
            if role == "official":
                request.update(department="Test", gov_employee_id="TEST", designation="Tester")
            response = client.post("/api/auth/register-" + role, json=request)
            assert response.status_code == 503 and "demo_otp_code" not in response.json()
        from app.database import db
        assert db.get_profile_by_email("new@example.test") is None
    print("PASS production startup, verified sign-in, legacy demo logins/tokens blocked and registration delivery gate")


def run():
    source = Path(__file__).resolve().parent
    env = dict(os.environ, APP_ENV="test", ENABLE_DEMO="true", JWT_SECRET=secrets.token_hex(32), USE_OLLAMA="false", HF_TOKEN="", SUPABASE_URL="", SUPABASE_SERVICE_ROLE_KEY="")
    with tempfile.TemporaryDirectory(prefix="hybo-civic-") as tmp:
        isolated = Path(tmp)
        shutil.copytree(source / "app", isolated / "app", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(__file__, isolated)
        (isolated / "data").mkdir()
        env["HYBO_DATA_DIR"] = str(isolated / "data")
        with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
            conn.execute("CREATE TABLE preexisting_data(value TEXT)")
            conn.execute("INSERT INTO preexisting_data VALUES ('preserved')")
        for check in ("check_drafts", "check_restart", "check_water", "check_water_model", "check_water_restart",
                      "check_electricity", "check_electricity_model", "check_roads", "check_roads_model",
                      "check_streetlights", "check_streetlight_model", "check_garbage", "check_garbage_model",
                      "check_drainage", "check_drainage_model", "check_integration", "check_production"):
            if check == "check_water":
                # Reproduce the Task 1 table on disk with its existing citizen and draft.
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN water_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN water_reviewed_at")
            if check in ("check_water", "check_electricity"):
                # Reopen a disposable pre-electricity table with its existing citizen records.
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN electricity_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN electricity_reviewed_at")
            if check in ("check_water", "check_electricity", "check_roads"):
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN roads_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN roads_reviewed_at")
            if check == "check_streetlights":
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN streetlights_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN streetlights_reviewed_at")
            if check == "check_garbage":
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN garbage_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN garbage_reviewed_at")
            if check == "check_drainage":
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN drainage_json")
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN drainage_reviewed_at")
            if check == "check_integration":
                with sqlite3.connect(isolated / "data" / "hybo.db") as conn:
                    conn.execute("ALTER TABLE civicconnect_complaints DROP COLUMN district_context")
            if check == "check_production":
                env["APP_ENV"] = "production"  # ENABLE_DEMO=true must still be ineffective.
                for secret in ("", "short", "hybo_telangana_dev_secret_key_9847192837",
                               "hybo_telangana_super_secret_jwt_key_2026_change_in_production"):
                    failed = subprocess.run([sys.executable, "-c", "import app.config"], cwd=isolated,
                                            env={**env, "JWT_SECRET": secret}, capture_output=True)
                    assert failed.returncode and b"Set JWT_SECRET" in failed.stderr
                subprocess.run([sys.executable, "-c",
                                "from app.database import db; "
                                "assert db.get_connection().execute('SELECT COUNT(*) FROM profiles').fetchone()[0] == 0"],
                               cwd=isolated, env={**env, "HYBO_DATA_DIR": str(isolated / "fresh")}, check=True)
            subprocess.run([sys.executable, "-c", f"from verify_civicconnect import {check}; {check}()"],
                           cwd=isolated, env=env, check=True)


if __name__ == "__main__":
    run()
