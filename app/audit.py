"""
HYBO-CityInsideOut: Security Audit Trail Module
Logs administrative, ingestion, verification, and privileged query actions.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from app.database import db


def record_audit(
    action: str,
    resource_type: str,
    user_role: str,
    user_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    status: str = "SUCCESS",
    details: Optional[Dict[str, Any]] = None
):
    """Save an immutable audit record."""
    entry = {
        "log_id": str(uuid.uuid4()),
        "user_id": user_id,
        "user_role": user_role,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "ip_address": ip_address or "127.0.0.1",
        "status": status,
        "details_json": json.dumps(details or {}),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    db.log_audit(entry)
