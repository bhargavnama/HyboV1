"""
HYBO-CityInsideOut: Authentication & Role-Based Authorization Module
Features:
- PBKDF2 Password Hashing with Cryptographic Salts
- OTP Generation, Hashing & Verification (Registration/Login)
- JWT Session Creation & Signature Verification
- Role Detection & Access Level Enforcement
- Official Pending Verification Workflow
"""

import os
import time
import secrets
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Tuple
import jwt
from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import DEMO_EMAILS, settings
from app.models import UserRole, UserStatus

security_bearer = HTTPBearer(auto_error=False)


# --- PASSWORD HASHING (PBKDF2-HMAC-SHA256) ---

def hash_password(password: str) -> str:
    """Hash password securely using PBKDF2-HMAC-SHA256 with 100,000 iterations and random salt."""
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"{salt.hex()}:{key.hex()}"


def verify_password(password: str, hashed_str: str) -> bool:
    """Verify password against stored salt:hash string."""
    try:
        parts = hashed_str.split(':')
        if len(parts) != 2:
            return False
        salt = bytes.fromhex(parts[0])
        expected_key = bytes.fromhex(parts[1])
        key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return hmac.compare_digest(key, expected_key)
    except Exception:
        return False


# --- OTP VERIFICATION ---

def generate_otp() -> Tuple[str, str, datetime]:
    """
    Generate a 6-digit cryptographic OTP, its hash, and an expiration timestamp (10 mins).
    """
    otp = str(100000 + secrets.randbelow(900000))
    salt = os.urandom(8).hex()
    otp_hash = f"{salt}:{hashlib.sha256((salt + otp).encode('utf-8')).hexdigest()}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    return otp, otp_hash, expires_at


def verify_otp_hash(otp: str, stored_hash: str) -> bool:
    """Verify provided OTP against stored salted hash."""
    try:
        salt, expected_hash = stored_hash.split(':')
        candidate_hash = hashlib.sha256((salt + otp).encode('utf-8')).hexdigest()
        return hmac.compare_digest(candidate_hash, expected_hash)
    except Exception:
        return False


# --- JWT SESSION TOKENS ---

def create_access_token(
    user_id: str,
    email: str,
    role: UserRole,
    status: UserStatus,
    department: Optional[str] = None,
    district: Optional[str] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create signed JWT session token with user claims."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    
    payload = {
        "sub": user_id,
        "demo": settings.demo_enabled,
        "email": email,
        "role": role.value if hasattr(role, "value") else str(role),
        "status": status.value if hasattr(status, "value") else str(status),
        "department": department or "",
        "district": district or "Hyderabad",
        "exp": int(expire.timestamp()),
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "iss": "HYBO-CityInsideOut"
    }
    encoded_jwt = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            issuer="HYBO-CityInsideOut"
        )
        if not settings.demo_enabled:
            from app.database import db
            profile = db.get_profile_by_id(payload.get("sub"))
            if (payload.get("demo") or not profile or not profile["is_otp_verified"]
                    or profile["email"].casefold() in DEMO_EMAILS):
                raise jwt.InvalidTokenError("Sign-in is unavailable for this profile")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# --- FASTAPI DEPENDENCIES ---

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer)
) -> Optional[Dict[str, Any]]:
    """Extract authenticated user if bearer token is provided; returns None for anonymous citizen."""
    if not credentials:
        return None
    token = credentials.credentials
    return decode_access_token(token)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer)
) -> Dict[str, Any]:
    """Require valid authenticated user."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to access this resource.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_access_token(credentials.credentials)


async def require_role(user: Dict[str, Any], allowed_roles: list) -> Dict[str, Any]:
    """
    Enforce role-based access.
    CRITICAL: Official accounts must have status == 'active' to use official privileges.
    If an official account is 'pending_verification', privileged access is blocked.
    """
    user_role = user.get("role", "CITIZEN")
    user_status = user.get("status", "active")

    if user_role == UserRole.OFFICIAL.value and user_status == UserStatus.PENDING_VERIFICATION.value:
        if UserRole.OFFICIAL.value in allowed_roles and UserRole.CITIZEN.value not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Official account is pending administrative verification. Privileged access is disabled until approved by an administrator."
            )

    if user_role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required role in {allowed_roles}, but user has role '{user_role}'."
        )
    return user
