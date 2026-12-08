"""
HYBO-CityInsideOut: Pydantic Data Models & Schemas
"""

from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class UserRole(str, Enum):
    CITIZEN = "CITIZEN"
    OFFICIAL = "OFFICIAL"
    ADMIN = "ADMIN"


class UserStatus(str, Enum):
    ACTIVE = "active"
    PENDING_VERIFICATION = "pending_verification"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class DocAccessLevel(str, Enum):
    PUBLIC = "PUBLIC"
    OFFICIAL_INTERNAL = "OFFICIAL_INTERNAL"
    CONFIDENTIAL_ADMIN = "CONFIDENTIAL_ADMIN"


class IngestionStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXED = "indexed"
    FAILED = "failed"


# --- AUTH SCHEMAS ---

class RegisterCitizenRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str
    phone: Optional[str] = None
    district: str = "Hyderabad"


class RegisterOfficialRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str
    phone: Optional[str] = None
    department: str
    district: str = "Hyderabad"
    gov_employee_id: str
    designation: str


class LoginRequest(BaseModel):
    email: str
    password: str


class OTPVerifyRequest(BaseModel):
    email: str
    otp: str
    purpose: str = "registration"


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str
    role: UserRole
    status: UserStatus
    department: Optional[str] = None
    district: Optional[str] = None


class UserProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    phone: Optional[str] = None
    role: UserRole
    department: Optional[str] = None
    district: Optional[str] = None
    gov_employee_id: Optional[str] = None
    designation: Optional[str] = None
    status: UserStatus
    is_otp_verified: bool


class OfficialVerificationRequest(BaseModel):
    user_id: str
    decision: str = Field(..., description="'approve' or 'reject'")
    rejection_reason: Optional[str] = None


# --- DOCUMENT SCHEMAS ---

class DocumentMetadata(BaseModel):
    document_id: str
    filename: str
    file_type: str
    department: str = "General Administration"
    district: str = "All Telangana"
    category: str = "Citizen Service"
    source: str = "Government of Telangana"
    source_url: Optional[str] = None
    access_level: DocAccessLevel = DocAccessLevel.PUBLIC
    required_role: UserRole = UserRole.CITIZEN
    uploaded_by: Optional[str] = None
    uploaded_at: str
    version: str = "1.0"
    processing_status: IngestionStatus = IngestionStatus.PENDING
    file_size_bytes: int = 0
    error_message: Optional[str] = None


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    chunk_index: int
    chunk_content: str
    token_count: int
    metadata: Dict[str, Any]
    similarity: Optional[float] = None


# --- RAG & CHAT SCHEMAS ---

class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    language: str = "en"  # "en", "te", "hi", "ur"
    session_id: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class SourceCitation(BaseModel):
    document_title: str
    department: str
    district: str
    category: str
    source_url: Optional[str] = None
    helpline: Optional[str] = None
    address: Optional[str] = None
    access_level: str


class StructuredServiceCard(BaseModel):
    title: str
    department: str
    description: str
    action_url: Optional[str] = None
    helpline: Optional[str] = None
    location_address: Optional[str] = None
    required_documents: Optional[List[str]] = None


class RAGQueryResponse(BaseModel):
    answer: str
    language: str
    is_telangana_scope: bool
    response_type: str  # "informational", "structured_service", "scope_redirection"
    sources: List[SourceCitation] = []
    service_cards: List[StructuredServiceCard] = []
    suggested_questions: List[str] = []
    query_timestamp: str
    session_id: Optional[str] = None
    transport_data: Optional[Dict[str, Any]] = None


# --- AUDIT SCHEMAS ---

class AuditLogEntry(BaseModel):
    log_id: str
    user_id: Optional[str] = None
    user_role: str
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    ip_address: Optional[str] = None
    status: str = "SUCCESS"
    details: Dict[str, Any] = {}
    created_at: str


# --- MULTILINGUAL TRANSLATION SCHEMAS ---

class TranslateMessageRequest(BaseModel):
    message_id: Optional[str] = None
    text: str
    target_language: str = "en"
    source_language: Optional[str] = "en"


class ConversationMessageItem(BaseModel):
    id: str
    role: str
    content: str
    original_content: Optional[str] = None
    original_language: Optional[str] = "en"


class TranslateConversationRequest(BaseModel):
    session_id: Optional[str] = None
    messages: List[ConversationMessageItem]
    target_language: str

