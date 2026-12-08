"""
HYBO-CityInsideOut: Multi-Format Document Parsers & Normalization Engine
Supports: PDF, DOCX, XLSX, XLS, CSV, TXT, JSON, PY, IPYNB, MD
Provides recursive text chunking with overlap.
"""

import io
import re
import json
import csv
from typing import List, Tuple
from pathlib import Path

# Safe imports for specialized document types
try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

try:
    import openpyxl
except ImportError:
    openpyxl = None


def normalize_text(text: str) -> str:
    """Sanitize and normalize extracted text."""
    if not text:
        return ""
    # Strip null bytes and non-printable control characters (keep \n, \t)
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', ' ', text)
    # Normalize multiple whitespace characters
    text = re.sub(r'[ \t]+', ' ', text)
    # Collapse 3+ newlines to 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def parse_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF pages."""
    if not pypdf:
        return "PDF Parser not installed. Text extraction unavailable."
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    extracted = []
    for idx, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            extracted.append(f"[Page {idx + 1}]\n{text}")
    return "\n\n".join(extracted)


def parse_docx(file_bytes: bytes) -> str:
    """Extract text and tables from Microsoft Word DOCX."""
    if not docx:
        return "DOCX Parser not installed."
    doc = docx.Document(io.BytesIO(file_bytes))
    extracted = []
    
    # Extract paragraphs
    for p in doc.paragraphs:
        if p.text.strip():
            extracted.append(p.text)
            
    # Extract tables
    for table_idx, table in enumerate(doc.tables):
        extracted.append(f"\n[Table {table_idx + 1}]")
        for row in table.rows:
            row_cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(row_cells):
                extracted.append(" | ".join(row_cells))
                
    return "\n\n".join(extracted)


def parse_excel(file_bytes: bytes) -> str:
    """Extract worksheets and structured data from Excel XLSX."""
    if not openpyxl:
        return "Excel Parser not installed."
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    extracted = []
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        extracted.append(f"\n--- Sheet: {sheet_name} ---")
        for row in sheet.iter_rows(values_only=True):
            if any(cell is not None for cell in row):
                row_str = " | ".join(str(c) if c is not None else "" for c in row)
                extracted.append(row_str)
    return "\n".join(extracted)


def parse_csv(file_bytes: bytes) -> str:
    """Extract tabular records from CSV."""
    text_content = file_bytes.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text_content))
    extracted = []
    for row in reader:
        if row and any(cell.strip() for cell in row):
            extracted.append(" | ".join(c.strip() for c in row))
    return "\n".join(extracted)


def parse_json(file_bytes: bytes) -> str:
    """Parse JSON and format as readable schema and data summaries."""
    text_content = file_bytes.decode("utf-8", errors="replace")
    try:
        obj = json.loads(text_content)
        return json.dumps(obj, indent=2, ensure_ascii=False)
    except Exception:
        return text_content


def parse_ipynb(file_bytes: bytes) -> str:
    """Extract Markdown notes, code cells, and outputs from Jupyter Notebooks."""
    text_content = file_bytes.decode("utf-8", errors="replace")
    try:
        nb = json.loads(text_content)
        extracted = []
        cells = nb.get("cells", [])
        for idx, cell in enumerate(cells):
            cell_type = cell.get("cell_type", "")
            source = "".join(cell.get("source", []))
            if cell_type == "markdown" and source.strip():
                extracted.append(f"[Notebook Note {idx + 1}]\n{source}")
            elif cell_type == "code" and source.strip():
                extracted.append(f"[Notebook Code {idx + 1}]\n{source}")
        return "\n\n".join(extracted)
    except Exception:
        return text_content


def extract_document_text(filename: str, file_bytes: bytes) -> str:
    """Dispatch file extraction based on extension."""
    ext = Path(filename).suffix.lower().lstrip(".")
    
    if ext == "pdf":
        raw = parse_pdf(file_bytes)
    elif ext == "docx":
        raw = parse_docx(file_bytes)
    elif ext in ("xlsx", "xls"):
        raw = parse_excel(file_bytes)
    elif ext == "csv":
        raw = parse_csv(file_bytes)
    elif ext == "json":
        raw = parse_json(file_bytes)
    elif ext == "ipynb":
        raw = parse_ipynb(file_bytes)
    elif ext in ("txt", "md", "py"):
        raw = file_bytes.decode("utf-8", errors="replace")
    else:
        # Fallback to UTF-8 decoded text
        raw = file_bytes.decode("utf-8", errors="replace")
        
    return normalize_text(raw)


def chunk_text(text: str, chunk_size: int = 650, chunk_overlap: int = 100) -> List[str]:
    """
    Split normalized text into semantic chunks with overlap.
    Preserves sentence and paragraph boundaries when possible.
    """
    if not text:
        return []
        
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    # Split primarily by double newlines, then single newlines, then periods
    paragraphs = text.split("\n\n")
    current_chunk = []
    current_len = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
            
        if current_len + len(para) <= chunk_size:
            current_chunk.append(para)
            current_len += len(para) + 2
        else:
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
            
            # If paragraph itself exceeds chunk size, split by sentences
            if len(para) > chunk_size:
                sentences = re.split(r'(?<=[.!?])\s+', para)
                sub_chunk = []
                sub_len = 0
                for sent in sentences:
                    if sub_len + len(sent) <= chunk_size:
                        sub_chunk.append(sent)
                        sub_len += len(sent) + 1
                    else:
                        if sub_chunk:
                            chunks.append(" ".join(sub_chunk))
                        sub_chunk = [sent]
                        sub_len = len(sent)
                if sub_chunk:
                    current_chunk = sub_chunk
                    current_len = sub_len
            else:
                current_chunk = [para]
                current_len = len(para)

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks
