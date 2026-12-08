"""
HYBO-CityInsideOut: Document Ingestion Pipeline
Executes:
Upload -> Validate -> Store in Supabase Storage -> Extract -> Normalize -> Chunk -> Attach Metadata -> Generate HF Embeddings -> Store in pgvector -> Index
Supports: PDF, DOCX, XLSX, XLS, CSV, TXT, JSON, PY, IPYNB, MD
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, UploadFile, status

from app.config import settings
from app.models import DocAccessLevel, UserRole, IngestionStatus
from app.database import db
from app.parsers import extract_document_text, chunk_text
from app.embeddings import embedding_engine


class IngestionEngine:
    def validate_file(self, filename: str, content_length: int):
        """Validate file size and extension."""
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(settings.ALLOWED_EXTENSIONS))}"
            )
        
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if content_length > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
            )

    async def ingest_uploaded_file(
        self,
        file: UploadFile,
        department: str,
        district: str,
        category: str,
        source: str,
        source_url: Optional[str],
        access_level: DocAccessLevel,
        required_role: UserRole,
        uploaded_by_user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Full Ingestion Pipeline:
        1. Validate
        2. Store original file in Supabase Storage (never raw in DB rows)
        3. Extract & Normalize Content
        4. Split into Semantic Chunks
        5. Attach Metadata
        6. Generate Hugging Face Multilingual Embeddings
        7. Store vectors in pgvector
        8. Mark status as indexed
        """
        content = await file.read()
        filename = file.filename or "unknown_file.txt"
        self.validate_file(filename, len(content))

        document_id = str(uuid.uuid4())
        now_str = datetime.now(timezone.utc).isoformat()
        file_ext = Path(filename).suffix.lower().lstrip(".")

        # Step 2: Store in Storage
        storage_path = db.store_file(filename, content)

        # Step 3: Insert Initial Pending Record
        doc_record = {
            "document_id": document_id,
            "filename": filename,
            "file_type": file_ext,
            "department": department,
            "district": district,
            "category": category,
            "source": source,
            "source_url": source_url or "",
            "access_level": access_level.value if hasattr(access_level, "value") else str(access_level),
            "required_role": required_role.value if hasattr(required_role, "value") else str(required_role),
            "storage_path": storage_path,
            "file_size_bytes": len(content),
            "version": "1.0",
            "processing_status": IngestionStatus.EXTRACTING.value,
            "error_message": None,
            "uploaded_by": uploaded_by_user_id,
            "uploaded_at": now_str,
            "updated_at": now_str
        }
        db.create_document(doc_record)

        try:
            # Step 4: Extract and Normalize
            extracted_text = extract_document_text(filename, content)
            if not extracted_text.strip():
                raise ValueError("Extracted text content is empty or unreadable.")

            # Step 5: Split into Semantic Chunks
            db.update_document_status(document_id, IngestionStatus.CHUNKING.value)
            raw_chunks = chunk_text(
                extracted_text, 
                chunk_size=settings.CHUNK_SIZE, 
                chunk_overlap=settings.CHUNK_OVERLAP
            )

            # Step 6 & 7: Generate Hugging Face Embeddings and Attach Metadata
            db.update_document_status(document_id, IngestionStatus.EMBEDDING.value)
            chunk_records = []
            for idx, text in enumerate(raw_chunks):
                chunk_id = str(uuid.uuid4())
                vector = embedding_engine.get_embedding(text)
                
                chunk_meta = {
                    "document_id": document_id,
                    "filename": filename,
                    "department": department,
                    "district": district,
                    "category": category,
                    "source": source,
                    "source_url": source_url,
                    "access_level": access_level.value if hasattr(access_level, "value") else str(access_level),
                    "required_role": required_role.value if hasattr(required_role, "value") else str(required_role),
                    "chunk_index": idx
                }

                chunk_records.append({
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "chunk_index": idx,
                    "chunk_content": text,
                    "token_count": len(text.split()),
                    "embedding": vector,
                    "metadata": chunk_meta
                })

            # Store in Supabase pgvector / local vector table
            db.insert_chunks(chunk_records)

            # Step 8: Mark Indexed
            db.update_document_status(document_id, IngestionStatus.INDEXED.value)

            doc_record["processing_status"] = IngestionStatus.INDEXED.value
            doc_record["chunks_count"] = len(chunk_records)
            return doc_record

        except Exception as e:
            db.update_document_status(document_id, IngestionStatus.FAILED.value, error_msg=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Document ingestion failed: {str(e)}"
            )

    def seed_initial_knowledge_base(self):
        """Pre-populate HYBO with foundational verified Telangana government knowledge."""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM documents")
            if cursor.fetchone()[0] > 0:
                return  # Already populated

        # Seed Documents
        seed_docs = [
            {
                "filename": "Telangana_Praja_Palana_Guarantees_Manual.md",
                "dept": "Praja Palana Public Governance",
                "district": "All Telangana",
                "category": "Welfare Scheme",
                "source": "Government of Telangana - Secretariat",
                "url": "https://prajapalana.telangana.gov.in",
                "access": DocAccessLevel.PUBLIC,
                "role": UserRole.CITIZEN,
                "content": """
# Praja Palana: 6 Guarantees Implementation Guide

The Government of Telangana launched the Praja Palana initiative to ensure transparent delivery of the 6 Guarantees directly to citizens across all 33 districts.

1. Mahalakshmi Scheme:
- Free bus travel for all domicile women and transgender persons in TGSRTC Palle Velugu and Express buses across Telangana.
- Financial assistance of Rs 2,500 per month for eligible women heads of families.
- Subsidized LPG gas cylinder at Rs 500.

2. Gruha Jyothi Scheme:
- Up to 200 units of free domestic electricity per month for eligible white ration card holders.
- Beneficiaries must link electricity consumer number (USCNO) with Aadhaar and White Ration Card.
- Electricity helpline: Dial 1912 for TSSPDCL and TSNPDCL consumer support.

3. Rythu Bharosa:
- Financial assistance of Rs 15,000 per acre per year for farmers and tenant farmers.
- Financial support of Rs 12,000 per year for agricultural farm laborers.

4. Indiramma Indlu:
- Financial aid of Rs 5 Lakhs for construction of houses for families owning residential plots.
- 250 sq yards plot and construction assistance for families of Telangana movement activists.

5. Yuva Vikasam:
- Financial support of Rs 5 Lakhs via Vidya Bharosa cards for students pursuing higher education.
- Establishment of Telangana International Schools in each mandal.

6. Cheyutha:
- Monthly social security pension of Rs 4,000 for senior citizens, widows, and persons with disabilities.
- Rajiv Aarogyasri health coverage expanded up to Rs 10 Lakhs in empaneled hospitals.
Official Grievance Desk: Secretariat, BRKR Bhavan, Hyderabad. Phone: 040-23454071.
"""
            },
            {
                "filename": "GHMC_Citizen_Services_PropertyTax_SOP.md",
                "dept": "Greater Hyderabad Municipal Corporation",
                "district": "Hyderabad",
                "category": "Citizen Service",
                "source": "GHMC Town Planning & Revenue Wing",
                "url": "https://www.ghmc.gov.in",
                "access": DocAccessLevel.PUBLIC,
                "role": UserRole.CITIZEN,
                "content": """
# GHMC Citizen Services & Property Tax Guide

Greater Hyderabad Municipal Corporation (GHMC) provides comprehensive urban civic management across 30 circles and 6 zones (Charminar, Khairatabad, Secunderabad, Serilingampally, Kukatpally, LB Nagar).

Property Tax Payment:
- Citizen can pay property tax online using PTIN (Property Tax Identification Number).
- 5% Early Bird rebate available for payments made before April 30th of the financial year.
- Portal: https://onlinepayments.ghmc.gov.in
- Helpline: 040-21111111 or dial 100 for municipal emergencies.

Building Permission:
- Single-window instant approval for residential plots up to 500 sq. meters via TS-bPASS portal (https://tsbpass.telangana.gov.in).
- Plot area up to 75 sq. yards requires registration token only with nominal fee of Rs 1.

Trade License:
- Online issuance through MeeSeva portal or GHMC portal within 24 hours for non-polluting trades.
Head Office Address: CC Complex, Tank Bund Road, Lower Tank Bund, Hyderabad - 500063.
"""
            },
            {
                "filename": "HMWSSB_Water_Supply_TankerBooking_FAQ.txt",
                "dept": "Hyderabad Metropolitan Water Supply & Sewerage Board",
                "district": "Hyderabad",
                "category": "Citizen Service",
                "source": "HMWSSB Operational Cell",
                "url": "https://www.hyderabadwater.gov.in",
                "access": DocAccessLevel.PUBLIC,
                "role": UserRole.CITIZEN,
                "content": """
HMWSSB WATER SUPPLY & TANKER BOOKING GUIDELINES

Customer Care Contact:
- Water Board 24/7 Helpline: 155304
- Emergency Sewerage Cell: 040-23307777 / 040-23307778
- Head Office: Anand Bhavan, Khairatabad, Hyderabad - 500004.

Dial-a-Tanker Service:
Citizens can book 5,000 liter or 10,000 liter water tankers via:
1. HMWSSB Mobile App or official portal (https://www.hyderabadwater.gov.in)
2. WhatsApp Bot: 9989990823
3. Calling 155304 with CAN (Customer Account Number)
Standard delivery time is within 12 hours of booking confirmation.

Free Drinking Water Scheme (20,000 Liters):
Eligible households in GHMC jurisdiction with functional water meters and linked Aadhaar get up to 20,000 liters of free water per month.
Unmetered households or non-Aadhaar authenticated connections are billed at standard volumetric tariffs.
"""
            },
            {
                "filename": "TSSPDCL_Electricity_Outage_Resolution_Circular.md",
                "dept": "Southern Power Distribution Company of Telangana",
                "district": "Hyderabad",
                "category": "Citizen Service",
                "source": "TSSPDCL Consumer Grievance Redressal Forum",
                "url": "https://www.tssspdcl.com",
                "access": DocAccessLevel.PUBLIC,
                "role": UserRole.CITIZEN,
                "content": """
# TSSPDCL Electricity Outage & Billing Resolution

Coverage Districts: Hyderabad, Rangareddy, Medchal-Malkajgiri, Vikarabad, Mahabubnagar, Nalgonda, Nagarkurnool, Wanaparthy, Jogulamba Gadwal, Suryapet, Yadadri Bhuvanagiri.

Emergency Contact & Grievance:
- Toll-Free 24x7 Customer Care: 1912
- WhatsApp Complaints: 9440813750
- SMS Service: Send 'TG <USCNO>' to 1912 for bill status.

Standard Restoral Timeframes:
- Fuse-off calls: Resolved within 4 hours in urban areas, 8 hours in rural.
- Distribution transformer failure: Replaced within 24 hours in urban zones.
- Meter replacement for burnt or stuck meters: Completed within 7 working days.
Headquarters: Mint Compound, Adarsh Nagar, Hyderabad - 500063.
"""
            },
            {
                "filename": "INTERNAL_OFFICIAL_Telangana_Disaster_Management_Protocol.md",
                "dept": "Greater Hyderabad Municipal Corporation",
                "district": "Hyderabad",
                "category": "Internal Circular",
                "source": "Disaster Response and Emergency Management Cell (DREMC)",
                "url": "https://internal.telangana.gov.in/protocols/dremc-2026",
                "access": DocAccessLevel.OFFICIAL_INTERNAL,
                "role": UserRole.OFFICIAL,
                "content": """
CONFIDENTIAL / OFFICIAL INTERNAL ONLY: Telangana Monsoon & Inundation Response Protocol (DREMC-2026)

Target Audience: Zonal Commissioners, Executive Engineers, Sub-Divisional Officers.
Citizens MUST NOT be granted access to this internal operation contingency document.

Monsoon Flash Flood Vulnerability & High-Alert Nalas:
1. Hussain Sagar Sluice Gates Operation:
- Monitored at FTL 514.75m. Automatic alert triggered to Lower Tank Bund and Domalguda field officers at 513.90m.
2. Emergency Evacuation Centers (Zonal Pre-allocation):
- Serilingampally: Community Hall, Gachibowli (Capacity: 450 persons).
- Charminar Zone: Moghalpura Sports Complex (Capacity: 800 persons).
3. Dewatering High-Power Pump Deployments:
- 15 HP submersible pumps stationed at Balkampet Underpass, Malakpet ROB, and Shaikpet Dargah Junction.
4. Internal Official Helpline:
- Control Room Radio Band 442.15 MHz / Direct Line: 040-29562201 (Official Personnel Only).
"""
            }
        ]

        for item in seed_docs:
            raw_content = item["content"].strip().encode("utf-8")
            doc_id = str(uuid.uuid4())
            now_str = datetime.now(timezone.utc).isoformat()
            storage_path = db.store_file(item["filename"], raw_content)

            db.create_document({
                "document_id": doc_id,
                "filename": item["filename"],
                "file_type": Path(item["filename"]).suffix.lstrip("."),
                "department": item["dept"],
                "district": item["district"],
                "category": item["category"],
                "source": item["source"],
                "source_url": item["url"],
                "access_level": item["access"].value,
                "required_role": item["role"].value,
                "storage_path": storage_path,
                "file_size_bytes": len(raw_content),
                "version": "1.0",
                "processing_status": IngestionStatus.INDEXED.value,
                "error_message": None,
                "uploaded_by": None,
                "uploaded_at": now_str,
                "updated_at": now_str
            })

            chunks = chunk_text(item["content"], chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP)
            chunk_records = []
            for idx, text in enumerate(chunks):
                cid = str(uuid.uuid4())
                vec = embedding_engine.get_embedding(text)
                chunk_records.append({
                    "chunk_id": cid,
                    "document_id": doc_id,
                    "chunk_index": idx,
                    "chunk_content": text,
                    "token_count": len(text.split()),
                    "embedding": vec,
                    "metadata": {
                        "filename": item["filename"],
                        "department": item["dept"],
                        "district": item["district"],
                        "category": item["category"],
                        "source": item["source"],
                        "source_url": item["url"],
                        "access_level": item["access"].value,
                        "required_role": item["role"].value,
                        "chunk_index": idx
                    }
                })
            db.insert_chunks(chunk_records)


ingestion_engine = IngestionEngine()
# Auto seed knowledge base
ingestion_engine.seed_initial_knowledge_base()
