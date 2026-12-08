"""
HYBO-CityInsideOut: Application Runner & Diagnostic Launcher
Usage:
  py -3.11 run_hybo.py
  or
  python run_hybo.py
"""

import os
import sys
import subprocess
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

def main():
    print("==================================================================")
    print("🏛️  HYBO-CityInsideOut: Telangana Urban Governance & Citizen AI")
    print("    Primary AI Platform : Hugging Face Spaces & Inference Models")
    print("    Database Platform   : Supabase PostgreSQL & pgvector")
    print("    Zero Vercel         : Neutral FastAPI & Modern Web Architecture")
    print("==================================================================")

    # 1. Check & Auto-Install Dependencies
    required_packages = [
        "fastapi", "uvicorn", "pydantic", "jwt", "requests", "httpx", "dotenv",
        "pypdf", "docx", "openpyxl"
    ]
    missing = []
    for pkg in required_packages:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"📦 Installing missing packages ({', '.join(missing)})...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully.\n")

    # 2. Load Configuration
    from app.config import settings
    from app.database import db

    print(f"🔹 Hugging Face LLM Model   : {settings.HF_LLM_MODEL}")
    print(f"🔹 HF Embedding Model       : {settings.HF_EMBEDDING_MODEL} (Multilingual)")
    print(f"🔹 Supabase Status          : {'Connected to Supabase Cloud' if db.use_supabase else 'Local pgvector SQLite Adapter (Ready)'}")
    print(f"🔹 Storage Bucket           : {settings.SUPABASE_STORAGE_BUCKET}")
    print(f"🔹 Allowed Ingestion Formats: {', '.join(sorted(settings.ALLOWED_EXTENSIONS))}")
    print("------------------------------------------------------------------")
    print("🔑 Pre-Seeded Test Credentials:")
    print("   • System Admin     : admin@hybo.telangana.gov.in       / Admin@1234")
    print("   • Verified Official: official.ghmc@telangana.gov.in      / Official@1234")
    print("   • Transport Official: official.transport@telangana.gov.in / Transport@1234")
    print("   • Pending Official : pending.engineer@telangana.gov.in / Pending@1234 (Requires Admin Approval!)")
    print("   • Citizen          : citizen.kavitha@gmail.com        / Citizen@1234")
    print("==================================================================")
    print(f"🚀 Server launching at: http://localhost:{settings.APP_PORT}")
    print("   Floating ChatGPT Assistant ready at bottom right.")
    print("==================================================================")

    import uvicorn
    uvicorn.run("app.main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)

if __name__ == "__main__":
    main()
