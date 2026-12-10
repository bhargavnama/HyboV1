---
title: HYBO CityInsideOut
emoji: 🏛️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# HYBO-CityInsideOut 🏛️🤖
> **Telangana Urban Governance & Citizen AI Assistance Engine**  
> *Primary AI/ML Platform: Hugging Face Spaces & Inference Endpoints | Primary Database: Supabase PostgreSQL & pgvector*

---

## 🚫 Important Platform Policy: Zero Vercel
**HYBO-CityInsideOut strictly does NOT use Vercel.**  
The entire stack is engineered with platform-neutral, open standards:
- **Backend**: Python 3.11 with FastAPI (ASGI) and Uvicorn.
- **Frontend**: Native Modern Web Interface (HTML5, Vanilla CSS3, Modern JavaScript) with zero Vercel SDKs, zero `vercel.json` files, and zero Vercel vendor locks.
- **AI / ML Platform**: Hugging Face Spaces, Hugging Face Inference Providers, and Hugging Face Multilingual Embeddings.
- **Persistence & Vectors**: Supabase PostgreSQL with `pgvector` and Supabase Storage for source files.
- **Deployment**: Fully reproducible Docker container conforming to Hugging Face Spaces specifications (`app_port: 7860`, non-root UID 1000 user).

---

## 🧠 AI & RAG Architecture

HYBO implements a deterministic, permission-aware **Retrieval-Augmented Generation (RAG)** pipeline. Instead of brittle and expensive continuous retraining, HYBO dynamically injects verified, access-controlled government context into an instruction-tuned Hugging Face LLM.

### RAG Pipeline Flow:
```
User Query
    ↓
Authentication & JWT Validation
    ↓
Role & Department Detection (CITIZEN, OFFICIAL, ADMIN)
    ↓
Query Validation / Telangana Scope Check
    ↓
Permission-Aware Pre-Filtering (access_level <= user_role)
    ↓
Supabase pgvector Cosine Similarity Match
    ↓
Verified Document Chunks (<context>)
    ↓
Hugging Face Instruction LLM (Qwen2.5-72B / Llama-3.1-8B)
    ↓
Anti-Hallucination & Response Validation
    ↓
Structured HYBO Response (Answer + Verified Sources + Service Action Cards + Helplines)
```

> **Security Invariant**: Permission checking occurs **before** vector retrieval. Confidential chunks are never retrieved into the LLM context and then hidden. Citizens can only retrieve `PUBLIC` documents.

## 🚌 Transportation Knowledge and Nearby Fuel Stations

The public transportation references in `data/transport/` are indexed into the
local RAG store when the application starts. They include a Mahalakshmi bus
travel reference, fuel-price/station sourcing guidance, and transport service
portals. These documents link to official publishers and intentionally do not
claim live prices, eligibility decisions, or timetables.

In the Transportation Intelligence tab, users can click a map location or
explicitly grant browser location permission, then choose **Find nearby
pumps**. HYBO queries OpenStreetMap's Overpass API for mapped fuel stations.
Chat questions about the nearest petrol pump use the currently selected map
location. Results are ordered by straight-line distance; OSM listings may be
incomplete or stale, so users should confirm the station is open and has the
fuel they need.

Current fuel prices are only answered when an authorized JSON provider is
configured through `FUEL_PRICE_PROVIDER_URL`. Without it, HYBO reports live
prices as unavailable rather than guessing. The configured provider response
shape and public data limitations are documented in
`data/transport/fuel_prices_and_station_finder.md`.

---

## 🌐 Scope Enforcement & Anti-Hallucination Policy

1. **Telangana Scope Focus**:
   HYBO is primarily dedicated to Telangana State government services, welfare schemes, 33 districts, municipal bodies (GHMC, HMDA, TSSPDCL, TSNPDCL, HMWSSB, TGSRTC), and citizen grievance mechanisms.
2. **Polite Scope Redirection**:
   If a user asks about political or administrative events in other state governments (e.g., *"What is the Andhra Pradesh Chief Minister doing today?"*), HYBO politely explains:
   > *"I appreciate your interest, but HYBO is focused on Telangana government services, districts, schemes, infrastructure, and related information. I can help you with Telangana-related information or general factual questions."*
3. **General Factual Queries**:
   Standard general factual inquiries (e.g., *"What is the capital of Andhra Pradesh?"*) receive concise, accurate answers (*"The designated capital of Andhra Pradesh is Amaravati."*) without inventing false Telangana government sources.
4. **Zero-Hallucination Guarantee**:
   HYBO strictly prohibits fabricating telephone numbers, URLs, addresses, statistics, officials, or schemes. If reliable information is absent from the knowledge base, HYBO explicitly states that the information could not be verified from available official sources.

---

## ⚙️ Hugging Face Model Configuration

Models are dynamically configurable through environment variables without altering application code:

```bash
# Hugging Face User Access Token (with Inference permissions)
HF_TOKEN=your_hugging_face_token_here

# Instruction-following LLM (Changeable at runtime)
# Default: Qwen/Qwen2.5-72B-Instruct
# Alternatives: meta-llama/Llama-3.1-8B-Instruct, mistralai/Mistral-7B-Instruct-v0.3
HF_LLM_MODEL=Qwen/Qwen2.5-72B-Instruct

# Multilingual embedding model for English, Telugu (తెలుగు), Hindi (हिन्दी), and Urdu (اردو)
# Default: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (384 dimensions)
# Alternatives: BAAI/bge-m3 (1024 dims), intfloat/multilingual-e5-base (768 dims)
HF_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# Optional custom dedicated Hugging Face Inference Endpoint URL
HF_INFERENCE_ENDPOINT=
```

---

## ⚡ Supabase Architecture & Storage

Supabase provides the primary relational database, vector index, and object storage:
1. **PostgreSQL Relational DB**: User profiles, roles, 33 Telangana districts, departments, and audit logs.
2. **Supabase pgvector**: HNSW-indexed vector embeddings table (`document_chunks`) and RPC function `match_document_chunks` with pre-filtering.
3. **Supabase Storage**: Original binary files (PDF, DOCX, XLSX, etc.) are stored in the `hybo-documents` bucket. Raw binary files are **never** stored inside PostgreSQL rows.
4. **Row Level Security (RLS)**: Policies enforced on `documents` and `document_chunks` so unauthorized roles cannot query confidential records.
5. **Local Adapter Fallback**: When running locally without live Supabase cloud credentials, an integrated SQLite & Vector adapter allows 100% offline development and testability.

---

## 📁 Origin / Data Management (File Ingestion)

The Origin / Data Management portal supports:
- **Formats**: `PDF`, `DOCX`, `XLSX`, `XLS`, `CSV`, `TXT`, `JSON`, `PY`, `IPYNB`, `MD`.
- **Pipeline**:
  1. **Upload & Validate**: File extension whitelist and size limit (default 25MB).
  2. **Storage**: Securely saves raw original file to Supabase Storage / storage repository.
  3. **Extraction & Normalization**: Strips non-printable control characters, normalizes whitespace and Unicode formatting.
  4. **Semantic Chunking**: Splits into overlapping sliding windows (650 chars with 100 char overlap) preserving paragraph and sentence boundaries.
  5. **Metadata Attachment**: Tags `document_id`, `filename`, `file_type`, `department`, `district`, `category`, `source`, `access_level`, `required_role`, `uploaded_by`, `uploaded_at`, `version`.
  6. **Vector Generation**: Generates multilingual embeddings via Hugging Face model.
  7. **pgvector Insertion**: Embeddings stored in Supabase pgvector table.
  8. **Index Status**: Updates status to `indexed`.

---

## 🛡️ Security & Official Verification Workflow

- **Mandatory Pending Verification**:
  When a government official registers, **official privileges are NOT granted automatically merely because an employee ID is supplied**.
  - Account status is set to `pending_verification`.
  - Privileged internal documents and admin endpoints remain locked.
  - An Administrator must verify credentials in the **Official Verification Queue** and approve the account.
- **OTP Verification**:
  6-digit salted hash OTP generation with 10-minute expiry and attempt limiting.
- **Password Security**:
  PBKDF2-HMAC-SHA256 with unique cryptographic salts and 100,000 rounds.
- **Audit Logging**:
  All administrative, ingestion, official approval, and privileged query actions are recorded in `audit_logs`.
- **Secret Isolation**:
  Secrets (`HF_TOKEN`, Supabase Service Role Key, JWT Secret) are strictly backend-only and never exposed to the frontend.

---

## 🚀 Quickstart & Verification

For disposable local verification, set `APP_ENV=local` and `ENABLE_DEMO=true` before starting Hybo. Production requires a private, randomly generated `JWT_SECRET` of at least 32 bytes. New production registrations require an OTP delivery integration. Existing verified accounts can sign in. Run the verification suites in a disposable copy.

### 1. Run Verification Test Suite
```bash
py -3.11 verify_hybo.py
```
Validates system health, districts seed data, authentication, pending verification workflow, ingestion pipeline, permission-aware retrieval, Telangana scope check, and factual answering.

### 2. Start Local Server
```bash
py -3.11 run_hybo.py
```
Open **[http://localhost:7860](http://localhost:7860)** in your browser.

### 3. Pre-Seeded Test Credentials
| Account Role | Email | Password | Access Scope |
| :--- | :--- | :--- | :--- |
| **System Admin** | `admin@hybo.telangana.gov.in` | `Admin@1234` | Full access, Data ingestion, Official approval, Audit logs |
| **Verified Official** | `official.ghmc@telangana.gov.in` | `Official@1234` | Public + GHMC internal operational circulars |
| **Pending Official** | `pending.engineer@telangana.gov.in` | `Pending@1234` | Restricted to Public until approved by Admin |
| **Citizen (Public)** | `citizen.kavitha@gmail.com` | `Citizen@1234` | Public citizen services, schemes, and district helplines |

---

## 🐳 Docker & Hugging Face Spaces Deployment

Build and run with Docker:
```bash
docker build -t hybo-cityinsideout .
docker run -p 7860:7860 --env-file .env hybo-cityinsideout
```
Or with Docker Compose:
```bash
docker-compose up --build
```
