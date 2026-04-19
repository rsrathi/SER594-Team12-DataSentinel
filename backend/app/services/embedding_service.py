import json
import re
import uuid
from pathlib import Path

from app.services.chroma_client import get_docs_collection, get_schema_collection

def _chunk_text(text: str, max_chars: int = 800, overlap: int = 100) -> list[str]:
    text = text.strip()
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 > max_chars and current:
            chunks.append(current.strip())
            current = current[-overlap:].lstrip() + " " + sentence
        else:
            current = (current + " " + sentence).strip()

    if current:
        chunks.append(current.strip())

    return chunks


def _schema_to_text(dataset_id: int, filename: str, schema: dict) -> str:
    lines = [f"Dataset: {filename} (id={dataset_id})"]
    lines.append(f"Rows: {schema.get('row_count', 'unknown')}")
    lines.append("Columns:")
    for col in schema.get("columns", []):
        samples_str = ", ".join(col.get("sample_values") or [])
        nullable_flag = "nullable" if col["nullable"] == "true" else "not null"
        lines.append(
            f"  - {col['name']} ({col['inferred_type']}, {nullable_flag})"
            + (f" — samples: {samples_str}" if samples_str else "")
        )
    return "\n".join(lines)


def embed_schema(dataset_id: int, filename: str, schema: dict) -> int:
    text = _schema_to_text(dataset_id, filename, schema)
    chunks = _chunk_text(text)
    collection = get_schema_collection()

    ids = [f"dataset-{dataset_id}-chunk-{i}" for i in range(len(chunks))]
    metadatas = [
        {"dataset_id": dataset_id, "filename": filename, "chunk_index": i}
        for i in range(len(chunks))
    ]

    collection.upsert(documents=chunks, ids=ids, metadatas=metadatas)
    return len(chunks)


def embed_document(content: str, source_name: str, user_id: int) -> int:
    chunks = _chunk_text(content)
    collection = get_docs_collection()

    base_id = f"doc-{user_id}-{source_name}"
    ids = [f"{base_id}-chunk-{i}" for i in range(len(chunks))]
    metadatas = [
        {"source": source_name, "user_id": user_id, "chunk_index": i}
        for i in range(len(chunks))
    ]

    collection.upsert(documents=chunks, ids=ids, metadatas=metadatas)
    return len(chunks)
