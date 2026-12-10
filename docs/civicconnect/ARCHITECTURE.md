# CivicConnect architecture

## Task 1 — private drafts

Hyderabad, Telangana is the initial service area. A citizen can describe an issue before knowing its location or the responsible authority. The form preserves their wording, previews it locally as plain text, and saves only on request. My Complaints reloads the owner's drafts, most recently edited first. Opening a draft fetches its current contents. Signing out or switching accounts clears the form, preview and list, aborts pending requests and invalidates their results.

The FastAPI router in `app/civicconnect.py` takes the owner from the validated JWT subject and checks the SQLite profile for an active citizen on each request. `DatabaseAdapter.init_local_db()` adds `civicconnect_complaints` and an owner/update-time index on startup. The same local database holds profiles and drafts in both deployment modes. Private responses use `Cache-Control: private, no-store`. Keep complaint text, addresses and request bodies out of general logs.

| Method and route | Result |
| --- | --- |
| POST /api/civicconnect/complaints | Create a draft and return it with HTTP 201. |
| GET /api/civicconnect/complaints | List the signed-in citizen's drafts. |
| GET /api/civicconnect/complaints/{complaint_id} | Reopen one owned draft. |
| PATCH /api/civicconnect/complaints/{complaint_id} | Update the supplied editable fields and return the draft. |

The API accepts `description` (1–5,000 characters, including at least one non-whitespace character), `locality` (locality or address, up to 500), `city` and `state` (up to 100 each). Omitted PATCH fields retain their values. Explicit null or blank location fields clear that part of the location. Unknown locations stay null. The server generates the UUID, owner, draft status and UTC timestamps. A missing or other citizen's draft returns the same 404.

## Resource modules and citizen review

1. Preserve the citizen's source text. Extend the provider integration in `app/llm.py`, where `HuggingFaceLLM.generate_rag_response` already selects configured local Ollama and falls back to configured Hugging Face inference. Reuse provider configuration and transport with a complaint-specific structured schema. Treat generated resource, issue summary and location details as suggestions. Keep the draft editable when inference is unavailable.
2. Resolve the reported locality, city and state against verified service-area boundaries for the selected resource. Ask the citizen to clarify missing or ambiguous details before assigning a jurisdiction ID. A Hyderabad product scope or profile district alone cannot identify the responsible authority.
3. Show the original description alongside the proposed resource, summary, location, jurisdiction and authority. Let the citizen correct and approve the structured complaint before any handoff.
4. Select the destination on the server using `find_destination` in `app/civicconnect_destinations.py`. Each registry entry records its resource, jurisdiction ID, channel, verification source, reviewer and verification date. Task 1 began with an empty registry. Task 2 adds the HMWSSB water channel described below. An unresolved jurisdiction, unmatched resource or absent verified entry yields no destination. The existing `/api/portals/directory` provides general browsing links and supplies no verified complaint routes.
5. Record a citizen opening a verified portal as a distinct future event. Confirm submission only after explicit evidence such as an authority acknowledgement or receipt. Draft creation, citizen review and portal opening alone cannot establish submission.

The district map in `static/js/map.js` opens the same editor. See Task 8 below for the district context and sign-in lifecycle.

## Task 2 — water supply

The original description stays in the Task 1 column. The idempotent migration adds two nullable columns to the same owned row. `water_json` holds the selected issue, corrected summary, observations, optional timing and provider selection. `water_reviewed_at` records explicit approval of that version and its reported location. Both columns start empty on older rows. Incomplete water drafts can be saved and reopened.

| Method and route (relative to /api/civicconnect/complaints) | Contract |
| --- | --- |
| POST /water/suggest | Suggest water details from a description for the signed-in citizen. No write occurs. |
| POST /{id}/water/review | Approve a saved version with its exact `expected_updated_at` and explicit review and location confirmations. Requires locality, issue, summary and observations. |
| GET /{id}/water/handoff | Supply the approved copy text, routing explanation and any eligible destination for the requested `expected_updated_at`. |

The existing create and patch routes also accept a `water` object. PATCH replaces that object when supplied, retains it when omitted and clears it on explicit null. Writes compare the optional expected version under a SQLite write lock. Changes to source text, location, structured details or provider clear approval in the same transaction. A location-only PATCH also clears the former provider. Unreviewed or stale handoffs return 409. Missing and other-owner records return 404.

### Suggestions and privacy

`app/civicconnect_water.py` recognizes a bounded vocabulary for no piped supply, irregular supply, low pressure, observed quality concerns and suspected supply leaks. Unknown timing stays empty. “Water problem” prompts a question about symptoms. Drainage and sewer-only descriptions stay editable as general drafts.

`HuggingFaceLLM.suggest_complaint_details` in `app/llm.py` uses the configured Ollama model when enabled. With Ollama disabled and a Hugging Face token configured it can request structured wording from that endpoint. Both receive only predefined observation text and a bounded timing phrase. The raw description, account data, address and location fields stay in Hybo. A failed Ollama request falls back to local suggestions. Pydantic validates provider output. Quality language stays observational and provider output cannot choose a government destination. Citizens can manually correct every suggested field.

### HMWSSB handoff

Hybo has district geography but no verified connection-level HMWSSB coverage dataset. The citizen supplies the affected locality and explicitly identifies HMWSSB as its provider in the Hyderabad service area. The UI labels this **citizen-confirmed**. A known conflicting city or state, another provider or an unknown provider leaves the official channel unavailable and shows clarification guidance. Hyderabad and Secunderabad are accepted city labels when supplied. The original district map and the portal directory supply no routing evidence.

The server looks up HMWSSB for a confirmed Water complaint. On 9 December 2026 the Register Grievances link redirected to the board’s privacy page. The Water handoff now offers its published 24-hour customer-care number **155313**. Copy and Call both recheck ownership and approval. [HMWSSB customer care](https://www.hyderabadwater.gov.in/en/index.php/privacy-policies)

## Task 3 — electricity

An owned draft may contain one structured complaint. Choosing electricity in the editor preserves the citizen's original wording and location. Saving a category change replaces the previous structured details and clears approval. The idempotent SQLite migration adds nullable `electricity_json` and `electricity_reviewed_at` columns. Older general and water records need no backfill.

| Method and route, relative to /api/civicconnect/complaints | Contract |
| --- | --- |
| POST /electricity/suggest | Accept a description and return editable details, clarification guidance and a local hazard indication. |
| POST /{id}/electricity/review | Approve the owned version using `expected_updated_at`, `confirm_review` and `confirm_location`. Requires an issue, summary, observations and affected locality. |
| GET /{id}/electricity/handoff | Recheck the owned, approved version for every copy or open action. Return copy text, routing guidance and the eligible web or telephone channel. |

Create and PATCH accept the optional `electricity` object. Edits invalidate approval transactionally. A location change clears TGSPDCL confirmation, including when a PATCH echoes the old provider. The editor resets the provider selection on a location edit. A new explicit provider selection for the edited location can be saved in the same PATCH with `confirm_electricity_provider_for_location`. A stale review or handoff returns 409. A different owner receives 404.

`app/civicconnect_electricity.py` recognizes power loss or recurring cuts, voltage fluctuations, distribution equipment faults, meter issues and billing issues. Ambiguous descriptions prompt the citizen to select a concern. Streetlight-only descriptions remain available as general drafts for Task 5. The shared LLM method accepts locally normalized observations and a bounded timing phrase. It validates provider JSON with the category’s Pydantic schema. Raw wording, addresses, service numbers, registered mobile numbers and OTPs stay out of provider payloads. Citizens retain the manual editor when a suggestion is missing or invalid.

The browser checks the original and edited observations for fallen wires and active sparking. It exposes **Keep away and call 1912** immediately, alongside a manual hazard flag. The telephone action works before inference, provider confirmation, saving or review. The server also detects these hazards and skips inference for them.

### TGSPDCL routing

The repository has no authoritative connection-level electricity coverage dataset. The editor asks the citizen to confirm that TGSPDCL supplies the affected Hyderabad-area connection, and labels the result **citizen-confirmed**. An unknown provider, a different provider or a conflicting city/state leaves the reviewed text available to copy. The registry matches resource, provider service area and issue type.

| Approved issue | Verified channel |
| --- | --- |
| Power loss or recurring cuts | [TGSPDCL No Power Complaint](https://webportal.tgsouthernpower.org/NPC/) |
| Meter or billing | [TGSPDCL Consumer Service Requests](https://webportal.tgsouthernpower.org/onlinecsc/CC) |
| Voltage or distribution equipment fault | Call **1912**, the [TGSPDCL helpline](https://www.tgsouthernpower.org/). |

Sources checked on 8 December 2026. Both web handoffs open the public landing URL with no complaint parameters or referrer. The citizen completes any account verification or submission at the utility. Opening a channel leaves the Hybo record in draft status.

## Task 4 — roads

The shared editor keeps the citizen’s original wording alongside editable defect details. Road drafts capture a specific stretch, an optional road or route name, an optional direction or lane, and the reported maintenance authority. Review requires a stretch identifiable by a junction, landmark, kilometre marker or similarly specific description. A bare route number or generic location prompts clarification. The road module covers potholes, broken surfaces, unrepaired trenches, signs or markings, and bridge or flyover damage. Streetlight and drainage-only reports can use their respective editors or stay general drafts.

| Method and route, relative to /api/civicconnect/complaints | Contract |
| --- | --- |
| POST /roads/suggest | Return editable road details and guidance on specifying the affected stretch. |
| POST /{id}/roads/review | Approve the current owned version with explicit review and location confirmation. |
| GET /{id}/roads/handoff | Return the approved copy text and any eligible channel for the current owned version. |

The SQLite migration adds nullable `roads_json` and `roads_reviewed_at` to the complaint row. Create and PATCH accept `roads` as a structured category. Selecting it replaces any other structured category. Older rows can reopen without backfill. Edits clear approval. Changes to the road name, stretch, direction or lane, or shared location clear the previous authority unless the citizen explicitly reconfirms it for the edited stretch through `confirm_road_authority_for_stretch`. The same owner and timestamp checks protect review and handoff.

`app/civicconnect_roads.py` calls the shared `suggest_complaint_details` method with bounded, predefined defect observations. The provider response is validated with the road schema. Raw descriptions, exact locations, authority selections, and personal details stay in Hybo. The citizen can enter or correct details when inference is unavailable, invalid, or ambiguous.

### Road authority and channels

The registry stores verified reporting channels. Hybo has no verified inventory connecting user-entered stretches to current maintenance authorities. Citizens select the maintainer of the specific stretch and see it labeled **citizen-confirmed**. A locality, boundary, or route number alone cannot assign an authority. Unknown, conflicting, or unsupported responsibility keeps the approved text available to copy.

| Citizen-confirmed road maintainer | Channel verified on 8 December 2026 |
| --- | --- |
| GHMC | The [GHMC website](https://www.ghmc.gov.in/) links **e-Complaints → Lodge Grievance** to the [public IGS page](https://igs.ghmc.gov.in/operator/send_otp_mobile), which loaded in Chrome and Safari. The website navigation and **040-21111111** are fallbacks. [Telangana municipal helplines](https://dial112.telangana.gov.in/about) |
| Telangana Roads & Buildings | [T-RACSHA mobile app information](https://t-racsha.com/). |
| NHAI | Call **1033** for an NHAI-maintained stretch. [NHAI complaint guidance](https://nhai.gov.in/nhai/sites/default/files/mix_file/HO-FAQ.pdf#page=7) |

Web handoffs open clean URLs with the referrer omitted. The citizen submits through the authority’s channel. Copying or opening a channel leaves the record as a Hybo draft.

## Task 5 — streetlights

The shared editor supports a single lamp out, several lamps out, intermittent lighting, a lamp on during daylight, and a damaged fixture or pole. It preserves the original description alongside editable fault details and optional timing. Approval requires a locality and a usable locator. A pole number can locate a single light. Reports about several lights require a named landmark, junction, or road stretch. Roads and Electricity direct public-light-only reports to Streetlights. Household supply reports use Electricity.

| Method and route, relative to /api/civicconnect/complaints | Contract |
| --- | --- |
| POST /streetlights/suggest | Return editable fault details, location guidance, and an immediate-danger indicator. |
| POST /{id}/streetlights/review | Approve the current owned version with explicit location and review confirmations. |
| GET /{id}/streetlights/handoff | Return copy text and any eligible GHMC channel for the current owned, approved version. |

The idempotent SQLite migration adds nullable `streetlights_json` and `streetlights_reviewed_at`. Create and PATCH accept the optional `streetlights` category. Switching categories replaces the previous structured details. Edits clear approval, and a changed locality, locator, or pole resets the former maintainer unless explicitly reconfirmed for the new location. The editor discards delayed suggestions on edits, category changes, or session changes.

Hosted suggestions receive predefined observations and bounded timing phrases. Exact locations, pole identifiers, and personal details stay in Hybo. The editor detects reported electrical danger locally and displays **Keep away and call 112 if anyone is in immediate danger** before inference or review. The suggestion API also bypasses inference for detected danger. [Telangana Police emergency guidance](https://dial112.telangana.gov.in/when-to-call)

Hybo has no verified light-by-light maintenance inventory. The resident confirms GHMC maintenance for the particular asset or stretch. An address or adjacent road does not establish light ownership. Unknown or different maintainers can still copy the approved text. The registry reuses GHMC’s clean grievance URL and **040-21111111** fallback. Opening the official page leaves the report as a Hybo draft. The landing page was checked on 9 December 2026. [GHMC Lodge Grievance](https://igs.ghmc.gov.in/operator/send_otp_mobile) · [Municipal helplines](https://dial112.telangana.gov.in/about)

## Task 6 — garbage

Garbage covers missed collection, overflowing public bins, and suspected dumping in public places. The shared editor preserves the original description and lets the citizen edit the issue, summary, observed condition, timing, and site. Review requires a locality and an identifiable collection point, landmark, or street segment. The bin ID is optional. Vague reports prompt a choice among the three issues. When garbage is reported at a blocked drain, the editor asks whether the citizen wants waste removed or the drain cleared. Only the waste-removal choice can use Garbage review. Drain clearance, sewerage, and paid construction-debris pickup are outside this workflow.

| Method and route, relative to /api/civicconnect/complaints | Contract |
| --- | --- |
| POST /garbage/suggest | Return editable garbage details or ask for clarification. |
| POST /{id}/garbage/review | Approve the current owned version with explicit site and review confirmations. |
| GET /{id}/garbage/handoff | Return approved copy text and any eligible municipal channel for the current owned version. |

The idempotent SQLite migration adds nullable `garbage_json` and `garbage_reviewed_at`. Existing drafts keep their structured category or general draft status. Adding Garbage replaces any other structured category. Edits clear approval. A changed site, bin ID, or shared location clears the municipality unless the citizen explicitly reconfirms it for the new site. Version and ownership checks protect review and handoff. The editor discards delayed suggestions after an edit, category change, or session change.

The Garbage suggestion schema receives bounded observations and timing through the shared model adapter. Original wording, exact site details, and personal details stay in Hybo. The citizen can complete the draft manually if inference fails or the original report is too vague.

The registry records three separate Garbage entries. Each municipality’s official site published **e-Complaints → Lodge Grievance** on 9 December 2026 and pointed to the same public grievance URL. Each entry uses its own municipal website for fallback instructions. The GHMC entry also offers **040-21111111**. [GHMC](https://www.ghmc.gov.in/) · [Cyberabad Municipal Corporation](https://cmc.telangana.gov.in/) · [Malkajgiri Municipal Corporation](https://mmc.telangana.gov.in/MMC_Home.aspx) · [Telangana municipal helplines](https://dial112.telangana.gov.in/about)

Hybo has no verified site-level waste service data, so it labels an explicitly selected municipality **citizen-confirmed**. Unknown or unsupported municipalities can still use Copy after review. Opening the clean portal URL requires the citizen’s action and leaves the record as a Hybo draft. [Public grievance landing page](https://igs.ghmc.gov.in/operator/send_otp_mobile)

## Task 7 — drainage and sewerage

The shared editor supports blocked storm drains, rainwater waterlogging, sewer overflow or backup, and missing or damaged covers. The original wording stays with the draft while the citizen edits the issue, observations, and timing. Review requires a locality and an identifiable junction, landmark, or affected stretch. The asset ID is optional. Ambiguous and mixed reports prompt a choice about rainwater, sewage, or an unknown asset. The suggestion never sets an asset or authority. Reports with waste at a drain preserve the choice between waste removal in Garbage and drain clearance here. Water and Roads steer drain-only reports to this editor.

| Method and route, relative to /api/civicconnect/complaints | Contract |
| --- | --- |
| POST /drainage/suggest | Return editable issue details and clarification or emergency guidance. |
| POST /{id}/drainage/review | Approve the current owned version with explicit site, asset, and authority review. |
| GET /{id}/drainage/handoff | Return approved copy text and any eligible channel for the current owned version. |

The SQLite migration adds nullable `drainage_json` and `drainage_reviewed_at`. Create and PATCH accept `drainage` as the sole structured category. Changes clear approval, and a change to the asset type, site, asset ID, or shared location clears the previous authority unless the citizen explicitly reconfirms it for the new asset. Stale review or handoff versions return 409. The same active-citizen and owner checks protect the draft.

The shared suggestion method sends predefined observations and bounded timing to a configured inference provider. Original wording, exact locations, asset identifiers, and personal details remain local to Hybo. The editor displays **112** immediately for detected danger and makes it available throughout drainage review. Danger suggestions bypass hosted inference. [Telangana Police emergency guidance](https://dial112.telangana.gov.in/when-to-call)

Hybo has no verified asset-level registry that matches a citizen's locator to maintenance responsibility. A route requires a compatible, citizen-confirmed public asset and authority. The issue must also fit that asset. Unknown, conflicting, unsupported, private, and mismatched reports retain copy access after review.

| Confirmed asset and authority | Destination and fallback |
| --- | --- |
| Municipal storm drain or inlet maintained by GHMC, Cyberabad, or Malkajgiri | Shared public grievance URL and the selected municipality’s website fallback. GHMC offers **040-21111111**. [GHMC](https://www.ghmc.gov.in/) · [Cyberabad](https://cmc.telangana.gov.in/) · [Malkajgiri](https://mmc.telangana.gov.in/MMC_Home.aspx) |
| Public sewer or sewer manhole maintained by HMWSSB | HMWSSB Citizen Services mobile-app listing and **155313**. The listing describes sewer overflow and missing-cover reporting. [Official Google Play listing](https://play.google.com/store/apps/details?id=com.hyderabadwater.hmwssb) · [HMWSSB customer care](https://www.hyderabadwater.gov.in/en/index.php/privacy-policies) |

The registry records source and verification date for each channel. Handoff links use the server-configured URLs with the referrer omitted. Copying, opening the public destination, or displaying a phone number keeps the record as a Hybo draft.

## Task 8 — integrated editor and district map

**Suggest category** posts the original wording to Hybo at `POST /api/civicconnect/complaints/category/suggest`. The active-citizen route runs the six modules’ observation rules locally. Its response contains a nullable `category` and a citizen-facing question or suggestion in `guidance`. It performs no write or inference call. The citizen can select any category and confirm it to prepare details through the existing resource API. Mixed garbage and drain wording asks which service is wanted. A general draft can be previewed and saved at any time.

A saved category switch replaces the previous structured object. The original wording and shared location are preserved. After an edit, approval binds to the newly saved version. Every Copy, Call or Open action fetches the latest eligible handoff using the draft ID and expected version. External navigation uses the server-provided destination, a clean GET and a no-referrer policy. A phone or page handoff leaves the draft status intact. Immediate danger guidance is available as soon as the citizen types.

The map and `/district/{slug}` share **Report an issue in this district**. The map closes and the citizen tab’s existing sign-in flow can return the user to CivicConnect. Only the public district name is held in memory during sign-in. Closing the sign-in panel clears that pending selection. A signed-in citizen keeps their unsaved wording and details. When their district field already contains a different value, a button lets them apply the map selection explicitly.

The additive, nullable SQLite column `district_context` accepts up to 100 characters. Create, PATCH, list and read use the same owner checks as the rest of the draft. Clearing the field sets it to null. Neither the category matcher nor a destination resolver consumes district context. Actual locality or asset details and explicit authority confirmation still determine eligibility. A Water PATCH that moves the site clears the previous provider unless the client supplies the water details and `confirm_water_provider_for_location` after fresh confirmation.

### Public channel checks on 9 December 2026

| Resource and eligible authority | Kind of check | Result and source |
| --- | --- | --- |
| Water · HMWSSB | Published phone source | Register Grievances redirected to the privacy page. The board publishes **155313** for customer care. [HMWSSB](https://www.hyderabadwater.gov.in/en/index.php/privacy-policies) |
| Electricity · TGSPDCL | Public landing pages | The outage page displayed the mobile-number form. The meter and billing page displayed Consumer Service Requests. Chrome reported script errors on the outage page after it rendered. Submission was outside the check. [No Power Complaint](https://webportal.tgsouthernpower.org/NPC/) · [Consumer Service Requests](https://webportal.tgsouthernpower.org/onlinecsc/CC) |
| Electricity · TGSPDCL | Published phone source | The utility publishes **1912**. It is the handoff for voltage and equipment faults and is available for urgent electrical hazards. [TGSPDCL](https://www.tgsouthernpower.org/) |
| Municipal roads, public lighting, waste collection and storm drains | Public landing pages and published phone source | GHMC, Cyberabad and Malkajgiri each linked Lodge Grievance to the shared IGS mobile-entry page. All four pages returned HTTP 200 in Chrome. Eligibility remains specific to each resource and maintainer. GHMC’s Citizen’s Charter lists **040-21111111**. [GHMC](https://www.ghmc.gov.in/) · [Cyberabad](https://cmc.telangana.gov.in/) · [Malkajgiri](https://mmc.telangana.gov.in/MMC_Home.aspx) · [IGS](https://igs.ghmc.gov.in/operator/send_otp_mobile) · [Citizen’s Charter](https://www.ghmc.gov.in/CitizenCharter/CitizenCharter-19.06.pdf#page=12) |
| Roads · Telangana Roads & Buildings | Public mobile-app information page | T-RACSHA describes reporting road conditions through its mobile app. [T-RACSHA](https://t-racsha.com/) |
| Roads · NHAI | Published phone source | The Highway Operation FAQ lists **1033** for complaints about highways entrusted to NHAI. [NHAI FAQ, page 7](https://nhai.gov.in/nhai/sites/default/files/mix_file/HO-FAQ.pdf#page=7) |
| Sewerage · HMWSSB | App listing and published phone source | The official Android listing covers sewer overflows and missing manhole covers. The board also publishes **155313**. [Citizen Services](https://play.google.com/store/apps/details?id=com.hyderabadwater.hmwssb) · [HMWSSB](https://www.hyderabadwater.gov.in/en/index.php/privacy-policies) |
| Immediate danger | Published phone source | Telangana Police publishes **112** for emergencies. [When to call](https://dial112.telangana.gov.in/when-to-call) |

### Authentication and deployment

Production requires a private `JWT_SECRET` of at least 32 bytes. Generate one with `openssl rand -hex 32`. Startup rejects missing, short and previously shipped example keys. Configure the same secret across restarts. Production skips demo profile seeding, rejects all four legacy demo identities on existing databases, and rejects demo sessions. Previously verified accounts can sign in. **Public registration is blocked pending production OTP delivery and a citizen-facing verification flow.** Both registration routes return 503 before creating an account. Production sign-in requires a verified profile.

For an isolated local run, set `APP_ENV=local`, `ENABLE_DEMO=true` and bind to loopback. The demo switch also supports `development` and `test`. Production ignores the switch. Only an enabled demo seeds example profiles into an empty database, advertises credentials through the no-store `GET /api/auth/options` response, or returns a registration OTP. Without a configured signing key, a local demo generates an ephemeral key. Browser sign-in and the demo switch use the same session transition.

Compose mounts the existing host `./data` directory at `/var/lib/hybo`. Both citizen profiles and private drafts live in `hybo.db` there. `HYBO_DATA_PATH` and `HYBO_STORAGE_PATH` can select different host directories. Bundled public data stays under `/app/data` and uploaded documents use the separate `/app/storage` mount. The image allowlist includes application code, static assets, district geometry and the bundled public knowledge base. Credentials, databases and uploads are excluded at build time.
