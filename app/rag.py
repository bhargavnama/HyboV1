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
import math
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List, Tuple

from app.config import settings
from app.models import (
    UserRole, UserStatus, RAGQueryRequest, RAGQueryResponse,
    SourceCitation, StructuredServiceCard
)
from app.database import db
from app.embeddings import embedding_engine
from app.llm import hf_llm
from app.transport import transport_tools, TRANSPORT_OFFICIAL_SOURCES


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

        # MCP-style transportation tool routing.  Tool output is added as
        # explicitly source-labelled context and never presented as live data.
        q = query.lower()
        transport_signals = (
            "transport", "bus", "tgsrtc", "metro", "hmrl", "rto", "rta",
            "driving licence", "driving license", "vehicle", "fuel",
            "petrol", "diesel", "cng", "ev charging", "traffic",
            "toll", "railway", "airport", "route", "distance",
        )
        if any(signal in q for signal in transport_signals):
            tool_context = None
            tool_name = None

            if any(k in q for k in (
                "nearest pump", "closest pump", "nearest petrol", "nearest fuel",
                "nearby petrol", "nearby fuel",
                "fuel station near", "petrol pump near", "closest petrol",
                "closest fuel station",
            )):
                tool_name = "get_nearby_fuel_stations"
                if request.latitude is None or request.longitude is None:
                    return RAGQueryResponse(
                        answer=(
                            "To find the nearest petrol pump, choose a point on the "
                            'Transportation map or use its "Use my location" button, then '
                            "ask again. HYBO only uses location after you select or share it."
                        ),
                        language=language,
                        is_telangana_scope=True,
                        response_type="informational",
                        sources=[SourceCitation(
                            document_title="OpenStreetMap fuel station lookup",
                            department="Transportation Intelligence",
                            district="Selected map area",
                            category="Map data",
                            source_url="https://www.openstreetmap.org/copyright",
                            access_level="PUBLIC",
                        )],
                        service_cards=[],
                        suggested_questions=[
                            "How do I share my location on the transport map?",
                            "What is today's petrol price in Hyderabad?",
                        ],
                        query_timestamp=now_str,
                    )
                tool_context = transport_tools.get_nearby_fuel_stations(
                    request.latitude, request.longitude
                )
            elif any(k in q for k in (
                "petrol price", "diesel price", "cng price", "fuel price",
                "price of petrol", "price of diesel", "price of cng",
                "petrol rate", "diesel rate", "current petrol", "current diesel",
                "today petrol", "today's petrol", "today diesel", "today's diesel",
            )):
                tool_name = "get_fuel_prices"
                tool_context = transport_tools.get_fuel_prices(
                    "Telangana" if "telangana" in q else "Hyderabad"
                )
            elif "ev charging" in q:
                tool_name = "get_ev_charging_stations"
                tool_context = {
                    "status": "unavailable",
                    "reason": "Location coordinates or an authorized EV station provider are required.",
                    "source_url": "https://www.tssspdcl.in",
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "freshness": "live unavailable",
                }
            elif "metro" in q or "hmrl" in q:
                tool_name = "get_metro_information"
                tool_context = transport_tools.get_metro_information()
            elif "bus" in q or "tgsrtc" in q:
                tool_name = "get_bus_information"
                tool_context = transport_tools.get_bus_information()
            elif any(k in q for k in ("driving licence", "driving license", "rto", "rta", "vehicle")):
                tool_name = "get_transport_department_services"
                tool_context = transport_tools.get_transport_department_services()

            if tool_context is not None:
                tool_source = tool_context.get("source")
                tool_source_url = tool_context.get("source_url")
                if not tool_source_url and isinstance(tool_source, dict):
                    tool_source_url = tool_source.get("url")
                retrieved_chunks.append({
                    "chunk_id": f"transport-tool-{tool_name}",
                    "document_id": "transport-tools",
                    "chunk_content": (
                        f"TRANSPORT TOOL: {tool_name}\n"
                        f"STATUS/FRESHNESS: {tool_context.get('freshness', 'provider result')}\n"
                        f"RESULT: {tool_context}"
                    ),
                    "similarity": 1.0,
                    "metadata": {
                        "filename": f"{tool_name}.json",
                        "department": "Telangana Transportation",
                        "district": "Telangana",
                        "category": "Transportation Intelligence",
                        "source": "MCP-style transportation tool",
                        "source_url": tool_source_url,
                        "access_level": "PUBLIC",
                    },
                })

            if tool_name == "get_fuel_prices":
                location = tool_context.get("location", "Hyderabad")
                price_items = tool_context.get("prices", [])
                effective_at = tool_context.get("effective_at")
                provider_source = tool_context.get("source", {})
                source_url = (
                    provider_source.get("url")
                    if isinstance(provider_source, dict)
                    else None
                ) or TRANSPORT_OFFICIAL_SOURCES["fuel"]
                valid_prices = [
                    item for item in price_items
                    if isinstance(item, dict)
                    and isinstance(item.get("fuel_type"), str)
                    and isinstance(item.get("price"), (int, float))
                    and not isinstance(item.get("price"), bool)
                    and math.isfinite(item.get("price"))
                    and item.get("price") >= 0
                    and isinstance(item.get("currency"), str)
                ]
                effective_datetime = None
                if isinstance(effective_at, str):
                    try:
                        effective_datetime = datetime.fromisoformat(
                            effective_at.replace("Z", "+00:00")
                        )
                        if effective_datetime.tzinfo is None:
                            effective_datetime = None
                    except ValueError:
                        effective_datetime = None
                now_utc = datetime.now(timezone.utc)
                fresh_timestamp = (
                    effective_datetime is not None
                    and now_utc - effective_datetime.astimezone(timezone.utc)
                    <= timedelta(hours=36)
                    and effective_datetime.astimezone(timezone.utc)
                    <= now_utc + timedelta(minutes=10)
                )
                if tool_context.get("status") == "ok" and valid_prices and fresh_timestamp:
                    prices_text = "\n".join(
                        f"- {item['fuel_type'].title()}: {item['currency']} {item['price']}"
                        for item in valid_prices
                    )
                    answer = (
                        f"The configured provider reports these fuel prices for "
                        f"{tool_context.get('location', location)}:\n{prices_text}\n\n"
                        f"Effective at: {effective_at}. Retrieved by HYBO at "
                        f"{tool_context.get('retrieved_at')}. Source: {source_url}. "
                        "Confirm the price with the retailer before purchase."
                    )
                elif tool_context.get("status") == "provider_error":
                    answer = (
                        "HYBO could not retrieve a valid current price from the configured "
                        f"fuel-price provider. {tool_context.get('reason', '')} "
                        f"Verify directly with an authorized source: {source_url}."
                    )
                else:
                    answer = (
                        f"Live petrol, diesel and CNG prices for {location} are unavailable "
                        "because HYBO has no valid authorized feed with a dated price. "
                        "Do not rely on estimated prices. Check the official Petroleum "
                        f"Planning and Analysis Cell source at {source_url} or an authorized "
                        "oil-marketing company page, and verify the retrieval date shown there."
                    )
                return RAGQueryResponse(
                    answer=answer,
                    language=language,
                    is_telangana_scope=True,
                    response_type="informational",
                    sources=[SourceCitation(
                        document_title="Authorized fuel-price availability",
                        department="Transportation Intelligence",
                        district=location,
                        category="Live Information",
                        source_url=source_url,
                        access_level="PUBLIC",
                    )],
                    service_cards=[],
                    suggested_questions=[
                        "How can I find the nearest fuel station?",
                        "Where can I find EV charging stations in Hyderabad?",
                        "What is the official source for transport statistics?",
                    ],
                    query_timestamp=now_str,
                )

            if tool_name == "get_nearby_fuel_stations":
                stations = tool_context.get("stations", [])
                if stations:
                    station_lines = [
                        f"{index}. **{station['name']}** — approximately "
                        f"{station['distance_meters']} m away"
                        + (f"; {station['address']}" if station.get("address") else "")
                        + f"\n   Map: {station['osm_url']}"
                        for index, station in enumerate(stations[:5], start=1)
                    ]
                    answer = (
                        "Nearest mapped fuel stations by straight-line distance "
                        "(not road distance):\n\n"
                        + "\n".join(station_lines)
                        + "\n\nOpenStreetMap listings may be incomplete or outdated. "
                        "Confirm the station is open and sells the fuel you need before travelling."
                    )
                elif tool_context.get("status") == "provider_error":
                    answer = "The OpenStreetMap station lookup is temporarily unavailable. Please try again shortly."
                else:
                    answer = (
                        "I couldn't find mapped fuel stations near that selected point. "
                        "Try a larger radius or a nearby map location. OSM coverage may be incomplete."
                    )
                stations_source = tool_context.get("source", {})
                return RAGQueryResponse(
                    answer=answer,
                    language=language,
                    is_telangana_scope=True,
                    response_type="informational",
                    sources=[SourceCitation(
                        document_title="Nearby fuel stations (OpenStreetMap)",
                        department="Transportation Intelligence",
                        district="Selected map area",
                        category="Map data",
                        source_url=stations_source.get("url"),
                        access_level="PUBLIC",
                    )],
                    service_cards=[
                        StructuredServiceCard(
                            title=station["name"],
                            department=station.get("brand") or station.get("operator") or "Fuel station",
                            description=(
                                f"Approximately {station['distance_meters']} m straight-line distance. "
                                "Verify open status and fuel availability with the station."
                            ),
                            action_url=station["osm_url"],
                            location_address=station.get("address"),
                        )
                        for station in stations[:5]
                    ],
                    suggested_questions=[
                        "What is today's petrol price in Hyderabad?",
                        "Find EV charging stations near this location",
                    ],
                    query_timestamp=now_str,
                    transport_data=tool_context,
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
        if any(k in q for k in ("transport", "rto", "rta", "driving", "licence", "license", "vehicle", "tgsrtc", "bus", "metro", "hmrl", "tg-")):
            return [
                "How to apply for a Driving Licence or Learner's Licence in Telangana?",
                "What are the TG vehicle registration RTO codes for Telangana districts?",
                "What are the Hyderabad Metro Rail corridors and helpline?",
                "How does Mahalakshmi free bus travel work in TGSRTC?"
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
