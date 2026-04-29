import re

from app.services.chroma_client import get_docs_collection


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
