#!/usr/bin/env python3
"""
Comprehensive Live Authentication & RBAC Test Suite for HYBO-CityInsideOut
Tests running server at http://localhost:7860
"""

import time
import uuid
import requests
import sys

BASE_URL = "http://localhost:7860"

class TestReporter:
    def __init__(self):
        self.results = []

    def check(self, feature_name: str, passed: bool, details: str = ""):
        status_str = "WORKING" if passed else "FAILED"
        print(f"[{'PASS' if passed else 'FAIL'}] {feature_name}: {status_str} - {details}")
        self.results.append({
            "feature": feature_name,
            "passed": passed,
            "details": details
        })

def run_tests():
    reporter = TestReporter()
    session = requests.Session()
    unique_suffix = int(time.time())

    print("=" * 70)
    print("STARTING HYBO AUTHENTICATION & ROLE-BASED ACCESS CONTROL LIVE TESTS")
    print(f"Target: {BASE_URL}")
    print("=" * 70)

    # 1. Health check
    try:
        r = session.get(f"{BASE_URL}/api/health", timeout=5)
        reporter.check("Server Health & Availability", r.status_code == 200, f"HTTP {r.status_code}")
    except Exception as e:
        reporter.check("Server Health & Availability", False, str(e))
        return reporter.results

    # 2. Invalid Credentials Handling (Wrong Password)
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": "admin@hybo.telangana.gov.in",
        "password": "WrongPassword123!"
    })
    reporter.check(
        "Invalid Password Rejection",
        r.status_code == 401,
        f"Correctly returned HTTP 401 ({r.json().get('detail', '')})"
    )

    # 3. Non-existent User Login
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": f"ghost_{unique_suffix}@nowhere.gov",
        "password": "Password123!"
    })
    reporter.check(
        "Non-Existent User Rejection",
        r.status_code == 401,
        f"Correctly returned HTTP 401 ({r.json().get('detail', '')})"
    )

    # 4. Citizen Registration with Generated Email
    citizen_email = f"citizen_test_{unique_suffix}@citizen.telangana.gov"
    citizen_pass = "CitizenPass@123"
    reg_cit_payload = {
        "email": citizen_email,
        "password": citizen_pass,
        "full_name": f"Citizen Tester {unique_suffix}",
        "phone": "+91-9876543210",
        "district": "Warangal"
    }
    r = session.post(f"{BASE_URL}/api/auth/register-citizen", json=reg_cit_payload)
    cit_reg_ok = r.status_code == 200 and "demo_otp_code" in r.json()
    cit_otp = r.json().get("demo_otp_code") if cit_reg_ok else None
    citizen_id = r.json().get("user_id") if cit_reg_ok else None
    reporter.check(
        "Citizen Registration Flow",
        cit_reg_ok,
        f"Registered new citizen ({citizen_email}), generated OTP: {cit_otp}"
    )

    # 5. OTP Verification (Invalid OTP vs Valid OTP)
    r_bad_otp = session.post(f"{BASE_URL}/api/auth/verify-otp", json={
        "email": citizen_email,
        "otp": "000000",
        "purpose": "registration"
    })
    reporter.check(
        "Invalid OTP Rejection",
        r_bad_otp.status_code == 400,
        f"Correctly rejected bad OTP with HTTP 400"
    )

    r_good_otp = session.post(f"{BASE_URL}/api/auth/verify-otp", json={
        "email": citizen_email,
        "otp": cit_otp,
        "purpose": "registration"
    })
    reporter.check(
        "Valid OTP Account Verification",
        r_good_otp.status_code == 200,
        f"Verified successfully: {r_good_otp.json().get('message')}"
    )

    # 6. Citizen Login & JWT Token Issuance
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": citizen_email,
        "password": citizen_pass
    })
    cit_token_data = r.json() if r.status_code == 200 else {}
    citizen_token = cit_token_data.get("access_token")
    reporter.check(
        "Citizen Login & JWT Token Generation",
        r.status_code == 200 and citizen_token is not None and cit_token_data.get("role") == "CITIZEN",
        f"Issued Bearer token, role={cit_token_data.get('role')}, status={cit_token_data.get('status')}"
    )

    cit_headers = {"Authorization": f"Bearer {citizen_token}"}

    # 7. Citizen Profile (/api/auth/me)
    r = session.get(f"{BASE_URL}/api/auth/me", headers=cit_headers)
    reporter.check(
        "Citizen Profile Endpoint (/api/auth/me)",
        r.status_code == 200 and r.json().get("role") == "CITIZEN",
        f"Profile name='{r.json().get('full_name')}', district='{r.json().get('district')}'"
    )

    # 8. Citizen Access to Public Documents
    r = session.get(f"{BASE_URL}/api/documents/list", headers=cit_headers)
    cit_docs = r.json() if r.status_code == 200 else []
    all_public = all(d.get("access_level") == "PUBLIC" for d in cit_docs)
    reporter.check(
        "Citizen Document Isolation (PUBLIC Only)",
        r.status_code == 200 and all_public and len(cit_docs) > 0,
        f"Returned {len(cit_docs)} documents, 100% strictly PUBLIC"
    )

    # 9. Citizen Access Denied to Admin Endpoints (403 Forbidden)
    r_admin_queue = session.get(f"{BASE_URL}/api/admin/pending-officials", headers=cit_headers)
    r_audit = session.get(f"{BASE_URL}/api/admin/audit-logs", headers=cit_headers)
    reporter.check(
        "Citizen Blocked from Admin Endpoints",
        r_admin_queue.status_code == 403 and r_audit.status_code == 403,
        f"Queue: HTTP {r_admin_queue.status_code}, Audit Logs: HTTP {r_audit.status_code}"
    )

    # 10. Official Registration with MANDATORY 'pending_verification' State
    official_email = f"engineer_{unique_suffix}@ghmc.telangana.gov"
    official_pass = "OfficialPass@123"
    gov_id = f"GHMC-ENG-{unique_suffix % 10000}"
    reg_off_payload = {
        "email": official_email,
        "password": official_pass,
        "full_name": f"Assistant Engineer {unique_suffix}",
        "phone": "+91-9440011223",
        "department": "Greater Hyderabad Municipal Corporation",
        "district": "Hyderabad",
        "gov_employee_id": gov_id,
        "designation": "Assistant Executive Engineer"
    }
    r = session.post(f"{BASE_URL}/api/auth/register-official", json=reg_off_payload)
    off_reg_data = r.json() if r.status_code == 200 else {}
    off_user_id = off_reg_data.get("user_id")
    off_status = off_reg_data.get("status")
    reporter.check(
        "Official Registration Mandatory Pending State",
        r.status_code == 200 and off_status == "pending_verification",
        f"Registered: status='{off_status}', employee_id='{gov_id}'"
    )

    # 11. Pending Official Login
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": official_email,
        "password": official_pass
    })
    pending_token_data = r.json() if r.status_code == 200 else {}
    pending_token = pending_token_data.get("access_token")
    reporter.check(
        "Pending Official Login",
        r.status_code == 200 and pending_token_data.get("status") == "pending_verification",
        f"Token issued with status='pending_verification'"
    )

    pending_headers = {"Authorization": f"Bearer {pending_token}"}

    # 12. Pending Official Privileges Blocked (Enforced in require_role)
    # Attempting to upload document
    r_upload_pending = session.post(
        f"{BASE_URL}/api/documents/upload",
        headers=pending_headers,
        files={"file": ("test.txt", b"confidential notes", "text/plain")},
        data={"department": "Greater Hyderabad Municipal Corporation"}
    )
    reporter.check(
        "Pending Official Upload Blocked (Zero-Trust Gate)",
        r_upload_pending.status_code == 403,
        f"Blocked with HTTP 403: {r_upload_pending.json().get('detail', '')[:70]}..."
    )

    # 13. System Admin Login
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": "admin@hybo.telangana.gov.in",
        "password": "Admin@1234"
    })
    admin_token_data = r.json() if r.status_code == 200 else {}
    admin_token = admin_token_data.get("access_token")
    reporter.check(
        "System Admin Login",
        r.status_code == 200 and admin_token_data.get("role") == "ADMIN",
        f"Admin authenticated successfully (Name: {admin_token_data.get('full_name')})"
    )

    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 14. Admin Pending Verification Queue View
    r = session.get(f"{BASE_URL}/api/admin/pending-officials", headers=admin_headers)
    pending_list = r.json() if r.status_code == 200 else []
    found_in_queue = any(u.get("id") == off_user_id or u.get("email") == official_email for u in pending_list)
    reporter.check(
        "Admin Official Verification Queue",
        r.status_code == 200 and found_in_queue,
        f"Found newly registered official ({official_email}) in queue of {len(pending_list)} pending records"
    )

    # 15. Admin Approves Pending Official
    r = session.post(f"{BASE_URL}/api/admin/verify-official", headers=admin_headers, json={
        "user_id": off_user_id,
        "decision": "approve"
    })
    approve_data = r.json() if r.status_code == 200 else {}
    reporter.check(
        "Admin Official Account Approval Flow",
        r.status_code == 200 and approve_data.get("new_status") == "active",
        f"Admin approved account: {approve_data.get('message')}"
    )

    # 16. Approved Official Privileges Unlocked
    # Re-login to get updated JWT claims with status='active'
    r = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": official_email,
        "password": official_pass
    })
    active_off_token_data = r.json() if r.status_code == 200 else {}
    active_off_token = active_off_token_data.get("access_token")
    reporter.check(
        "Approved Official Re-Authentication as Active",
        r.status_code == 200 and active_off_token_data.get("status") == "active",
        f"Account status updated to 'active' on login"
    )

    active_off_headers = {"Authorization": f"Bearer {active_off_token}"}

    # 17. Approved Official Document Upload (Now Allowed)
    test_file_content = f"GHMC Circular Ref {unique_suffix}: Monsoon drain maintenance protocol."
    r_upload_active = session.post(
        f"{BASE_URL}/api/documents/upload",
        headers=active_off_headers,
        files={"file": (f"ghmc_notice_{unique_suffix}.txt", test_file_content.encode('utf-8'), "text/plain")},
        data={
            "department": "Greater Hyderabad Municipal Corporation",
            "district": "Hyderabad",
            "category": "Operational Circular",
            "access_level": "OFFICIAL_INTERNAL",
            "required_role": "OFFICIAL"
        }
    )
    upload_ok = r_upload_active.status_code == 200 and "document_id" in r_upload_active.json()
    new_doc_id = r_upload_active.json().get("document_id") if upload_ok else None
    reporter.check(
        "Approved Official Document Upload Privilege",
        upload_ok,
        f"Uploaded OFFICIAL_INTERNAL document (doc_id={new_doc_id})"
    )

    # 18. Department Isolation Check:
    # Citizen MUST NOT see this newly uploaded OFFICIAL_INTERNAL document
    r_cit_check = session.get(f"{BASE_URL}/api/documents/list", headers=cit_headers)
    cit_sees_internal = any(d.get("document_id") == new_doc_id for d in r_cit_check.json())
    reporter.check(
        "Departmental Isolation vs Citizen",
        not cit_sees_internal,
        f"Citizen documents list excludes the OFFICIAL_INTERNAL document"
    )

    # 19. Official Sees Their Department's Internal Documents
    r_off_check = session.get(f"{BASE_URL}/api/documents/list", headers=active_off_headers)
    off_sees_internal = any(d.get("document_id") == new_doc_id for d in r_off_check.json())
    reporter.check(
        "Official Sees Departmental Internal Documents",
        off_sees_internal,
        f"Official successfully retrieved their department's OFFICIAL_INTERNAL document"
    )

    # 20. Official Cannot Access Admin Audit Logs or Pending Queue
    r_off_admin = session.get(f"{BASE_URL}/api/admin/pending-officials", headers=active_off_headers)
    reporter.check(
        "Official Blocked from Admin Queue",
        r_off_admin.status_code == 403,
        f"Correctly returned HTTP 403 Forbidden"
    )

    # 21. System Admin Audit Trail Inspection
    r = session.get(f"{BASE_URL}/api/admin/audit-logs?limit=10", headers=admin_headers)
    audit_logs = r.json() if r.status_code == 200 else []
    actions = [log.get("action") for log in audit_logs]
    has_audit = any("OFFICIAL" in a or "LOGIN" in a or "REGISTER" in a for a in actions)
    reporter.check(
        "Admin Audit Trail Logging & Inspection",
        r.status_code == 200 and has_audit,
        f"Retrieved {len(audit_logs)} logs. Recent actions: {actions[:4]}"
    )

    # 22. Admin Deletes Uploaded Document
    if new_doc_id:
        r_del = session.delete(f"{BASE_URL}/api/documents/{new_doc_id}", headers=admin_headers)
        reporter.check(
            "Admin Document Deletion Privilege",
            r_del.status_code == 200,
            f"Admin deleted test document: {r_del.json().get('message')}"
        )

    # 23. Invalid Bearer Token Handling
    r_bad_token = session.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": "Bearer fake.jwt.token"})
    reporter.check(
        "Malformed JWT Rejection",
        r_bad_token.status_code == 401,
        f"Correctly returned HTTP 401 Unauthorized"
    )

    print("=" * 70)
    total = len(reporter.results)
    passed = sum(1 for r in reporter.results if r["passed"])
    print(f"TEST RUN COMPLETE: {passed}/{total} FEATURES WORKING ({passed/total*100:.1f}%)")
    print("=" * 70)
    return reporter.results

if __name__ == "__main__":
    run_tests()
