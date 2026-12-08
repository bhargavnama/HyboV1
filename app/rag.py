"""
HYBO-CityInsideOut: RAG Orchestration & Scope Validation Engine
Enforces:
1. Authentication & Role Detection
2. Telangana Scope Check (Scope Redirection vs General Factual vs Telangana Gov)
3. Permission-Aware Retrieval BEFORE Vector Search
4. Supabase pgvector / Local Vector Search
5. Hugging Face LLM Response Generation & Validation
"""

import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple

from app.config import settings
from app.models import (
    UserRole, UserStatus, RAGQueryRequest, RAGQueryResponse,
    SourceCitation, StructuredServiceCard
)
from app.database import db
from app.embeddings import embedding_engine
from app.llm import hf_llm


def evaluate_query_scope(query: str) -> Tuple[bool, str, Optional[str]]:
    """
    Evaluate if query is:
    - Outside Telangana Scope (Other states' governance/politics) -> (False, "scope_redirection", explanation)
    - General Factual (Not requiring Telangana Gov data) -> (True, "general_factual", answer)
    - Telangana Specific -> (True, "telangana_gov", None)
    """
    q = query.lower().strip()

    # 1. Check for outside state government queries (Non-Telangana State Governance)
    other_states = [
        "andhra pradesh", "andhra", "ap cm", "ap chief minister", "ap govt", "ap government",
        "tamil nadu", "karnataka", "maharashtra", "delhi govt", "kerala govt", "uttar pradesh"
    ]
    
    # Exceptions that are standard factual queries
    factual_patterns = [
        r"what is the capital of\s+([a-zA-Z\s]+)",
        r"who was the first\s+([a-zA-Z\s]+)",
        r"how many\s+(districts|states|kilometers|meters|days)",
        r"what is the formula",
        r"who invented",
        r"define\s+"
    ]

    for pat in factual_patterns:
        m = re.search(pat, q)
        if m:
            # Check known quick facts
            if "capital of andhra pradesh" in q:
                return (
                    True, 
                    "general_factual", 
                    "The designated capital of Andhra Pradesh is Amaravati."
                )
            if "capital of india" in q:
                return (
                    True, 
                    "general_factual", 
                    "The capital of India is New Delhi."
                )
            if "capital of karnataka" in q:
                return (
                    True, 
                    "general_factual", 
                    "The capital of Karnataka is Bengaluru."
                )
            if "capital of maharashtra" in q:
                return (
                    True, 
                    "general_factual", 
                    "The capital of Maharashtra is Mumbai."
                )

    # Check if query asks about other state governments/administration
    for state in other_states:
        if state in q and not ("telangana" in q or "hyderabad" in q or "bifurcation" in q):
            # If asking about AP CM, AP governance, etc.
            if any(term in q for term in ["cm", "chief minister", "doing", "scheme", "police", "collector", "mla", "minister", "order"]):
                return (
                    False,
                    "scope_redirection",
                    "I appreciate your interest, but HYBO is focused on Telangana government services, districts, schemes, infrastructure, and related information. I can help you with Telangana-related information or general factual questions."
                )

    # Default: Proceed to Telangana knowledge retrieval
    return (True, "telangana_gov", None)


class RAGOrchestrator:
    def process_query(
        self,
        request: RAGQueryRequest,
        user: Optional[Dict[str, Any]] = None
    ) -> RAGQueryResponse:
        """Execute complete permission-aware RAG pipeline."""
        now_str = datetime.now(timezone.utc).isoformat()
        query = request.query.strip()
        language = request.language or "en"

        # 1. Role & Status Detection
        user_role = UserRole.CITIZEN.value
        user_status = UserStatus.ACTIVE.value
        user_dept = None
        user_id = None

        if user:
            user_id = user.get("sub") or user.get("id")
            raw_role = user.get("role", UserRole.CITIZEN.value)
            user_status = user.get("status", UserStatus.ACTIVE.value)
            user_dept = user.get("department")

            # CRITICAL ENFORCEMENT:
            # An official who is 'pending_verification' CANNOT retrieve internal documents.
            # Down-scope to CITIZEN role!
            if raw_role == UserRole.OFFICIAL.value and user_status == UserStatus.PENDING_VERIFICATION.value:
                user_role = UserRole.CITIZEN.value
            else:
                user_role = raw_role

        # 2. Scope Validation
        is_telangana, scope_type, quick_answer = evaluate_query_scope(query)

        if not is_telangana and scope_type == "scope_redirection":
            return RAGQueryResponse(
                answer=quick_answer,
                language=language,
                is_telangana_scope=False,
                response_type="scope_redirection",
                sources=[],
                service_cards=[],
                suggested_questions=[
                    "What are the 6 Guarantees of Praja Palana in Telangana?",
                    "How to apply for Mahalakshmi free bus scheme in Telangana?",
                    "How to pay GHMC property tax online?",
                    "What is the helpline for TSSPDCL electricity complaints?"
                ],
                query_timestamp=now_str
            )

        if scope_type == "general_factual" and quick_answer:
            return RAGQueryResponse(
                answer=quick_answer,
                language=language,
                is_telangana_scope=True,
                response_type="informational",
                sources=[],
                service_cards=[],
                suggested_questions=[
                    "What are the major schemes of Telangana government?",
                    "Tell me about MeeSeva citizen services"
                ],
                query_timestamp=now_str
            )

        # 3. Permission-Aware Retrieval:
        # Generate embedding vector
        query_vector = embedding_engine.get_embedding(query)

        # Retrieve chunks with DB-level permission pre-filtering
        retrieved_chunks = db.search_similar_chunks(
            query_vector=query_vector,
            user_role=user_role,
            user_department=user_dept,
            top_k=settings.TOP_K_CHUNKS,
            threshold=settings.SIMILARITY_THRESHOLD
        )

        # 4. Hugging Face LLM Response Generation
        llm_result = hf_llm.generate_rag_response(
            query=query,
            retrieved_chunks=retrieved_chunks,
            user_role=user_role,
            user_department=user_dept,
            language=language
        )

        response_type = "structured_service" if llm_result.get("service_cards") else "informational"

        # Generate intelligent follow-up suggestions
        suggestions = self._generate_suggestions(query, retrieved_chunks)

        return RAGQueryResponse(
            answer=llm_result["answer"],
            language=language,
            is_telangana_scope=True,
            response_type=response_type,
            sources=llm_result["sources"],
            service_cards=llm_result["service_cards"],
            suggested_questions=suggestions,
            query_timestamp=now_str
        )

    def _generate_suggestions(self, query: str, chunks: List[Dict[str, Any]]) -> List[str]:
        q = query.lower()
        if "water" in q or "hmwssb" in q:
            return [
                "How to book a water tanker in Hyderabad?",
                "What is the HMWSSB customer care number?",
                "How to check Hyderabad water bill status online?"
            ]
        if "power" in q or "electricity" in q or "tsspdcl" in q:
            return [
                "How to report a power outage in Hyderabad?",
                "What is the Gruha Jyothi 200 units free power scheme?",
                "How to register a complaint via 1912?"
            ]
        if "property tax" in q or "ghmc" in q:
            return [
                "How to calculate GHMC property tax online?",
                "What are the due dates for GHMC property tax rebate?",
                "How to apply for building permission through TS-bPASS?"
            ]
        if "scheme" in q or "praja palana" in q:
            return [
                "What documents are needed for Praja Palana applications?",
                "Who is eligible for the Mahalakshmi scheme?",
                "What is the Cheyutha pension amount in Telangana?"
            ]
        return [
            "What services are available on Telangana MeeSeva portal?",
            "List emergency helplines for Hyderabad and Telangana",
            "What are the 33 districts of Telangana?"
        ]


rag_orchestrator = RAGOrchestrator()
