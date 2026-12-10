# CivicConnect implementation tracker

Starting point — **0 complete, 8 remaining**.

**Current progress — 8 complete, 0 remaining.**

1. [x] CivicConnect foundation
2. [x] Water supply
3. [x] Electricity
4. [x] Roads
5. [x] Streetlights
6. [x] Garbage
7. [x] Drainage and sewerage
8. [x] Final integration and testing, including Hybo’s map

## Task 1 acceptance — 8 December 2026

| Check | Result |
| --- | --- |
| Draft API | Passed create, list, reopen, patch, explicit location clearing, server-owned field rejection and validation of blank and oversized text. |
| Privacy | Passed unauthenticated, cross-account and inactive/non-citizen access checks. A second citizen received 404 for another owner's draft. Delayed list responses were discarded after account switching and sign-out. |
| Persistence | A fresh process reopened the edited draft. Applying the schema twice over the previous Hybo schema preserved the existing profiles. |
| Routing | The empty server registry yielded no destination for either an unknown jurisdiction or Hyderabad. |
| Existing Hybo suite | All 12 checks in `verify_hybo.py` passed in a disposable copy. |
| Browser | The sign-in, preview, save, reload, reopen, edit, citizen navigation and sign-out checks passed in Chrome. |

Run `python3 verify_civicconnect.py` for the isolated TestClient checks. It creates a temporary app copy and database. Run the existing `verify_hybo.py` only in a disposable copy because it writes profiles, uploads and audit records.

### Manual browser check

1. Launch the disposable copy with `python3 run_hybo.py` and open CivicConnect AI while signed out.
2. Choose **Sign in as a citizen**. Sign in through the citizen pane and confirm the app returns to CivicConnect.
3. Describe a synthetic issue and optionally enter its locality. Choose **Preview draft**, review the text and location, then **Save draft**.
4. Choose **New complaint** to clear the editor. Reload **My Complaints**, choose **Edit draft**, change the wording, preview and save. Confirm the list contains the edited wording once.
5. Open **Citizen & City Portal**, check the district directory, and return to CivicConnect. Sign out and confirm the editor, preview and private list disappear.

At Task 1 acceptance — **1 complete, 7 remaining**.

## Task 2 acceptance — 8 December 2026

| Check | Result |
| --- | --- |
| Backward compatibility | Reopened and edited an owned draft from the Task 1 table after the additive migration. Corrected water details and approval survived restart. |
| Structuring | All five water issue types passed. Vague reports prompted clarification. Sewer overflow and stormwater stayed outside the water module. |
| Privacy and fallback | Mocked Ollama and Hugging Face replies exercised valid JSON, malformed responses and unavailable inference. Outbound payload checks excluded the synthetic account number, OTP, address and raw wording. Manual correction worked offline. |
| Review and ownership | Missing location or explicit review blocked approval. Other citizens received 404. Changes to original wording, structured details, provider or location invalidated review. Stale versions received 409. Delayed suggestions after an edit or account switch were discarded. |
| Routing | A city name alone, another provider and conflicting city/state produced no HMWSSB channel. Citizen-confirmed HMWSSB eligibility produced the official landing URL and 155313. |
| Regression | Both scripts passed in disposable app copies with synthetic data, including all 12 existing Hybo checks. |

### Manual water check in Chrome

1. Open CivicConnect AI, sign in through the citizen pane and enter “We haven’t had any water through our taps since Monday.”
2. Choose **Prepare water complaint**. Verify the original wording stays visible, the suggested issue is **No piped supply**, timing is present and the provider starts unknown.
3. Add a synthetic locality, correct the summary and select the confirmation that HMWSSB supplies that location. Check the review box and choose **Approve complaint**.
4. Check the approved wording, reported location, citizen-confirmed provider label and 155313 fallback. Choose **Copy complaint** and verify the clipboard success message.
5. Choose **Open HMWSSB grievance page**. Chrome reached the public Register Grievances page at its clean URL. Verification ended at the landing page, before account entry, OTP or submission. The draft stays in Hybo.

At Task 2 acceptance — **2 complete, 6 remaining**.

## Task 3 acceptance — 8 December 2026

| Check | Result |
| --- | --- |
| Draft compatibility | General and water checks passed across schema initialization and restart. The pre-electricity water draft reopened, supported handoff and remained editable. A reviewed electricity draft and its manual hazard flag survived restart. |
| Structuring and privacy | All five categories and recurring cuts passed. Mixed or vague concerns prompt clarification. Streetlight-only reports stay outside the electricity handoff. Mocked hosted inference received bounded observations and timing. Tests covered invalid output and a provider outage. |
| Review and isolation | Other citizens received 404. Previous versions and unapproved edits returned 409. Moving a complaint cleared the previous provider, including when a client echoed it. Unknown and other providers retained copy access. |
| Routing | Confirmed outages selected No Power Complaint, meter and billing selected Consumer Service Requests, and voltage and equipment issues selected 1912. |
| Browser and async behavior | Chrome exercised both web channels and copied the corrected outage text. Typed and manually flagged hazards showed the call action before review. Delayed suggestions were discarded after edits, category changes, account switches and sign-out. |
| Regression | The complete CivicConnect verification script and all 12 existing Hybo checks passed in disposable copies using synthetic data. |

### Manual electricity check in Chrome

1. Sign in to CivicConnect. Type “A fallen wire is on the road” or select **Immediate electrical hazard**. Verify that **Keep away and call 1912** appears before preparing a complaint.
2. Clear the manual flag and enter “Our power has been out since last night, and the neighbours are affected too.” Choose **Prepare electricity complaint**. Check that the original is visible beside the editable outage suggestion and timing.
3. Add a synthetic locality, correct the summary and confirm TGSPDCL supplies the connection. Check the review box, approve and choose **Copy complaint**. Open **TGSPDCL No Power Complaint** and check the landing page.
4. Return to CivicConnect. Prepare a complaint about a blank electricity meter display. Confirm its location and provider, approve it and open **TGSPDCL Consumer Service Requests**.
5. End the check at each public landing page. Both pages loaded. No real account details, OTPs, calls or test submissions were used.

At Task 3 acceptance — **3 complete, 5 remaining**.

## Task 4 acceptance — 8 December 2026

| Check | Result |
| --- | --- |
| Migration and editor | General, water and electricity drafts reopened in disposable copies. Road details and review survived restart. Switching categories retained only the selected structured complaint. |
| Defects, stretch and privacy | All five defect types passed. Vague locations, a bare highway number, streetlight-only and drainage-only reports were checked. Mocked inference handled valid and invalid responses and an outage. Hosted requests excluded raw wording, exact locations and personal details. |
| Ownership and review | GHMC, Telangana Roads & Buildings and NHAI selected their configured channels. Unknown, conflicting and unsupported ownership kept copy available. Cross-account requests returned 404. Edits invalidated review, and moving the stretch cleared its former authority. Late suggestions were discarded after edits, category changes and session changes. |
| Browser | Chrome showed the stretch prompt and the reviewed copy-only state. Safari reopened the same draft, confirmed synthetic GHMC ownership, copied the text and reached the public IGS landing page. T-RACSHA’s public mobile app information and NHAI’s 1033 guidance were verified separately. |
| Regression | `verify_civicconnect.py` and all 12 `verify_hybo.py` checks passed in disposable copies. |

### Manual roads check

1. Sign in to CivicConnect and enter “There’s a deep pothole near the bus stop on our main road.” Choose **Prepare roads complaint**.
2. Verify the editor asks for the affected stretch. Enter a synthetic junction or landmark and approve with **Authority unknown**. Verify that **Copy complaint** is available and there is no agency link.
3. Reopen the same draft, select the GHMC confirmation for that stretch, review again, then approve. Verify the citizen-confirmed label and the municipal fallback number.
4. Copy the complaint and choose **Open GHMC Lodge Grievance**. Confirm the public IGS page opens without draft parameters. End at the public landing page before mobile entry, OTP, or complaint submission.

At Task 4 acceptance — **4 complete, 4 remaining**.

## Task 5 acceptance — 9 December 2026

| Check | Result |
| --- | --- |
| Faults and location | All five fault types passed. A named landmark or stretch works without a pole number. A single light can use a pole number. Generic locators cannot approve a multiple-lamp draft. |
| Routing and review | Unknown and other maintainers retain copy access. Explicit GHMC confirmation enables the grievance page and municipal fallback. Edits revoke approval, and location changes clear the previous maintainer. Other accounts receive 404. |
| Emergency and inference | Local input-handler checks showed the 112 notice before any request and retained the Electricity warning. API tests bypassed inference for danger and exercised privacy, invalid output, and offline fallback. Delayed suggestions were ignored after edits, category switches, account changes, and sign-out. |
| Regression | Both scripts passed in disposable copies with synthetic data, including existing Roads and Electricity checks and all 12 Hybo checks. |
| Safari | The three-lamp example prompted for a locator. A synthetic locality and junction were enough to approve without a pole number. After GHMC confirmation the draft reopened, copied successfully, and reached the public IGS mobile-number screen at the clean URL. Verification ended before portal sign-in or submission. |

### Manual streetlight check

1. Enter “Three streetlights near the bus stop on our lane have been out for two nights” and choose **Prepare streetlight complaint**.
2. Enter a synthetic locality and named junction. Leave the pole number blank. Approve with **Maintainer unknown** and verify that only copy is offered.
3. Confirm GHMC maintenance of the reported stretch, approve the new version, copy the complaint, and open **GHMC Lodge Grievance**. Verify the clean landing URL and stop at the mobile-number screen.

At Task 5 acceptance — **5 complete, 3 remaining**.

## Task 6 acceptance — 9 December 2026

| Check | Result |
| --- | --- |
| Issue and site | Passed all three types, vague descriptions, drain versus waste clarification, paid construction pickup exclusion, and missing locality or locator. |
| Review and routing | GHMC, Cyberabad, and Malkajgiri each returned the shared landing URL with their own fallback instructions. Unknown and unsupported municipalities retained copy access. Cross-account calls returned 404. Site edits cleared confirmation, stale versions returned 409, and delayed suggestions were discarded. |
| Privacy and regression | Mock inference checks covered valid output, invalid output, provider failure, and exclusion of exact locations and personal information. The full CivicConnect suite and all 12 Hybo checks passed in disposable copies. |
| Safari | The supplied missed-collection example went from a named collection point to copy-only approval with an unknown municipality. After Cyberabad confirmation and fresh review, the draft copied successfully and opened the clean public grievance URL. Verification ended at the mobile-number screen. |

### Manual garbage check

1. Enter “The garbage truck hasn’t collected from our lane for three days” and choose **Prepare garbage complaint**.
2. Enter a synthetic locality and named collection point. Approve with **Municipality unknown** and verify copy access.
3. Select a supported municipality for the synthetic site, review again, copy, and open **Lodge Grievance**. End at the public landing page before phone entry, OTP, or submission.

At Task 6 acceptance — **6 complete, 2 remaining**.

## Task 7 acceptance — 9 December 2026

| Check | Result |
| --- | --- |
| Issue and site | Passed all four issue types, ambiguous overflow and covers, mixed stormwater and sewer wording, required locators, and the distinction between removing waste and clearing a drain. |
| Routing and review | All three municipal stormwater routes and the HMWSSB public sewer route passed. Unknown, mismatched, conflicting, private, and unsupported cases retained copy access. Site and asset changes cleared approval and authority. Cross-account calls returned 404 and stale calls returned 409. |
| Privacy and regression | Mocked inference covered valid and invalid responses, provider failure, and exclusion of raw report data. The local input-handler verified the pre-request 112 notice and delayed-result handling. The full CivicConnect suite and all 12 Hybo checks passed in disposable copies. |
| Safari | The supplied ambiguous overflow example prompted for clarification and showed copy-only while the asset was unknown. After synthetic GHMC confirmation it opened the public grievance page. A separate synthetic HMWSSB sewer draft copied and opened the official Google Play listing. Verification ended at the public pages. |

### Manual drainage check

1. Enter “The drain near the junction is overflowing” and choose **Prepare drainage and sewerage complaint**. Verify the rainwater, sewage, or unknown asset prompt.
2. Add a synthetic locality and named junction. Approve with the asset unknown and verify copy access with no agency link.
3. Choose **Municipal storm drain or inlet**, confirm the synthetic GHMC maintenance, approve the new version, and open **GHMC Lodge Grievance**.
4. Create a separate synthetic sewer overflow draft, choose **Public sewer or sewer manhole**, and confirm HMWSSB maintenance. Approve, copy, and open the **HMWSSB Citizen Services mobile app listing**. End the checks before sign-in, calls, app installation, or submission.

At Task 7 acceptance — **7 complete, 1 remaining**.

## Task 8 acceptance — 9 December 2026

Started at **7 complete, 1 remaining**. All eight tasks have now passed their acceptance checks.

| Check | Result |
| --- | --- |
| Six categories and old drafts | All 17 CivicConnect verification groups passed with synthetic citizens in disposable copies. Coverage includes migrations, inference failures, bounded provider payloads, original wording, category replacement, copy-only routes, cross-account isolation, stale review and versioned handoff. |
| Category selection and map | Clear descriptions suggested each of the six categories without inference. Mixed waste and drainage prompted a choice. A signed-out map selection survived citizen sign-in. It supplied only district context. A second district visit preserved unsaved text, corrections and the existing district until the citizen explicitly applied the change. |
| Browser | Chrome passed the signed-out map path, district deep link, general preview, citizen and official sign-in, category switching, clipboard readback and account switching. Late suggestions after reopening a draft or signing out had no effect. The 1366 × 900 desktop and 390 × 844 narrow checks passed. The district and editor fit the narrow viewport. The Citizen, Official, Admin and portal directory navigation checks passed. |
| Public handoffs | Chrome observed the exact TGSPDCL outage URL with a GET, empty body and no referrer. The utility page rendered its public form and logged two script errors. All three municipal websites linked to the same public IGS page. HMWSSB Water now offers **155313** after its web grievance address redirected to its privacy policy. See the [channel check table](ARCHITECTURE.md#public-channel-checks-on-9-december-2026) for app listings and published phone sources. Checks ended before agency sign-in, OTP, calls or submission. |
| Demo and production | A fresh production database contained zero demo profiles. On a previously seeded database, all four demo identities and a demo token were rejected in production, even with the demo switch set. A verified synthetic citizen signed in. Missing, short and legacy JWT secrets failed startup. Both production registration paths returned 503 without creating profiles. |
| Docker | The built image excluded a synthetic env file, local SQLite databases, uploads and Python caches, and included the public map and knowledge assets. Replacing the Compose container against its configured mount preserved the citizen profile ID and draft IDs, text, district and versions. |
| Existing Hybo | All 12 checks in `verify_hybo.py` passed in a disposable copy. |

### Repeating the checks

1. Use a disposable copy with synthetic accounts. Run `python verify_civicconnect.py`. For `python verify_hybo.py`, use `APP_ENV=test`, `ENABLE_DEMO=true`, `USE_OLLAMA=false`, and empty hosted inference and Supabase credentials.
2. Start that local demo on loopback. With Chrome and the Node Playwright package available, run `node verify_civicconnect_browser.cjs http://127.0.0.1:7860` using the actual local port. The repeatable test intercepts external navigation so it can check the request offline.
3. For a live spot check, select Hyderabad on the public map, choose **Report an issue in this district**, and sign in. Try “Garbage is blocking the drain”, then “Our power has been out since last night.” Confirm Electricity, add a synthetic locality and correct the summary. Approve with the provider unknown, copy, then confirm TGSPDCL and review again. Open the outage page and end at the public form.
4. Reopen the draft and switch it to Roads. Check that the old utility details and approval are gone. Sign out, open a district deep link at a narrow width, and sign in as a different citizen. Check the new account’s drafts and change or clear its district context.

### Task 8 change inventory

| Area | Files |
| --- | --- |
| Category selection, district context and channels | `app/civicconnect_categories.py`, `app/civicconnect.py`, `app/civicconnect_water.py`, `app/civicconnect_destinations.py`, `app/models.py`, `app/database.py` |
| Editor, map and sign-in UI | `static/index.html`, `static/js/civicconnect.js`, `static/js/map.js`, `static/js/app.js`, `static/css/style.css` |
| Authentication and deployment | `app/config.py`, `app/auth.py`, `app/main.py`, `run_hybo.py`, `.env.example`, `.dockerignore`, `Dockerfile`, `docker-compose.yml`, `README.md` |
| Verification and documentation | `verify_civicconnect.py`, `verify_civicconnect_browser.cjs`, `docs/civicconnect/ARCHITECTURE.md`, `docs/civicconnect/IMPLEMENTATION_TRACKER.md` |

**Release blocker** — production self-registration requires OTP delivery and a citizen-facing verification step. Existing verified accounts can use the application with a production signing secret.

At Task 8 acceptance — **8 complete, 0 remaining**.
