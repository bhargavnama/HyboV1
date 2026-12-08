#!/usr/bin/env python3
"""
Standalone Local Vector Integration Script for Telangana Welfare Schemes
========================================================================
Extracts and chunks structured welfare scheme data, generates dense embeddings
locally using Ollama's `qwen3-embedding:8b` model, and exports vector payloads
compatible with local vector databases (SQLite, pgvector, Chroma, Qdrant).

Strict Constraint:
- Zero dependencies on existing application components or routing.
- Standalone execution: `python3 embed_telangana_schemes.py`
"""

import json
import os
import sys
import uuid
from pathlib import Path
from typing import List, Dict, Any

try:
    import ollama
except ImportError:
    print("\n[ERROR] The 'ollama' Python library is required.")
    print("Install via: pip install ollama\n")
    sys.exit(1)


# --- CONFIGURATION ---
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_FILE = BASE_DIR / "data" / "telangana_welfare_schemes.json"
DEFAULT_OUTPUT_FILE = BASE_DIR / "data" / "telangana_welfare_schemes_embedded.json"
OLLAMA_MODEL = "qwen3-embedding:8b"


def load_schemes(filepath: Path) -> List[Dict[str, Any]]:
    """Loads and validates the structured schemes JSON dataset."""
    if not filepath.exists():
        raise FileNotFoundError(f"Input file not found: {filepath}")
    
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    if not isinstance(data, list):
        raise ValueError("Invalid dataset format: Expected a JSON array of scheme objects.")
    
    print(f"Loaded {len(data)} schemes from: {filepath}")
    return data


def create_search_passage(scheme: Dict[str, Any]) -> str:
    """
    Transforms structured scheme attributes into a rich, dense semantic passage
    optimized for RAG retrieval and embedding representation.
    """
    eligibility_str = " ".join([f"- {item}" for item in scheme.get("eligibility_criteria", [])])
    benefits_str = " ".join([f"- {item}" for item in scheme.get("benefits", [])])
    process_str = " ".join([f"{idx+1}. {step}" for idx, step in enumerate(scheme.get("application_process", []))])
    docs_str = ", ".join(scheme.get("required_documents", []))

    passage = (
        f"Scheme Name: {scheme.get('scheme_name')}\n"
        f"Category: {scheme.get('category')}\n"
        f"Objective: {scheme.get('objective')}\n"
        f"Eligibility Criteria: {eligibility_str}\n"
        f"Benefits & Financial Assistance: {benefits_str}\n"
        f"Application Process: {process_str}\n"
        f"Required Documents: {docs_str}"
    )
    return passage.strip()


def generate_embedding(text_chunk: str, model_name: str = OLLAMA_MODEL) -> List[float]:
    """
    Generates vector embedding for a single text chunk using Ollama local API.
    Calls: ollama.embed(model='qwen3-embedding:8b', input=text_chunk)
    """
    try:
        response = ollama.embed(model=model_name, input=text_chunk)
        
        # Handle dict response format from ollama.embed
        if isinstance(response, dict):
            if "embeddings" in response and len(response["embeddings"]) > 0:
                return response["embeddings"][0]
            elif "embedding" in response:
                return response["embedding"]
        
        # Handle object response format
        if hasattr(response, "embeddings") and len(response.embeddings) > 0:
            return response.embeddings[0]
        if hasattr(response, "embedding"):
            return response.embedding

        raise ValueError(f"Unrecognized embedding response format: {response}")
    except Exception as e:
        raise RuntimeError(
            f"Failed to generate embedding with Ollama model '{model_name}'.\n"
            f"Ensure Ollama is running (`ollama serve`) and model is pulled (`ollama pull {model_name}`).\n"
            f"Original Error: {e}"
        )


def process_and_embed_dataset(
    input_file: Path = DEFAULT_INPUT_FILE,
    output_file: Path = DEFAULT_OUTPUT_FILE,
    model_name: str = OLLAMA_MODEL
) -> List[Dict[str, Any]]:
    """
    Main pipeline:
    1. Loads Telangana welfare schemes JSON.
    2. Builds formatted context passages.
    3. Calls local Ollama `qwen3-embedding:8b`.
    4. Formats clean vector store payloads.
    5. Saves output to disk.
    """
    schemes = load_schemes(input_file)
    vector_records = []

    print(f"\nGenerating embeddings using Ollama local model: '{model_name}'...\n")

    for idx, scheme in enumerate(schemes, start=1):
        scheme_name = scheme.get("scheme_name", "Unknown Scheme")
        print(f"[{idx}/{len(schemes)}] Processing: {scheme_name}...")

        # 1. Prepare dense passage for semantic search
        passage_text = create_search_passage(scheme)

        # 2. Local vector generation via Ollama
        vector = generate_embedding(text_chunk=passage_text, model_name=model_name)

        # 3. Clean vector store entity structure
        record = {
            "id": str(uuid.uuid4()),
            "scheme_name": scheme_name,
            "category": scheme.get("category", "General"),
            "content": passage_text,
            "embedding": vector,
            "embedding_model": model_name,
            "dimensions": len(vector),
            "metadata": {
                "source": "Government of Telangana Welfare Portal",
                "eligibility_count": len(scheme.get("eligibility_criteria", [])),
                "benefits_count": len(scheme.get("benefits", [])),
                "required_documents": scheme.get("required_documents", [])
            }
        }
        vector_records.append(record)

    # 4. Save formatted vector payloads
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(vector_records, f, indent=2, ensure_ascii=False)

    print(f"\n[SUCCESS] Successfully embedded {len(vector_records)} schemes.")
    print(f"[OUTPUT] Vector store dataset saved to: {output_file}")
    if vector_records:
        print(f"[INFO] Embedding Dimensions: {vector_records[0]['dimensions']} floats per vector.\n")

    return vector_records


if __name__ == "__main__":
    in_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT_FILE
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT_FILE

    try:
        process_and_embed_dataset(input_file=in_path, output_file=out_path)
    except Exception as err:
        print(f"\n[FATAL] Script stopped: {err}", file=sys.stderr)
        sys.exit(1)
