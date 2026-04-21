import os

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

SCHEMA_COLLECTION = "dataset_schemas"
DOCS_COLLECTION = "documentation"


def get_chroma_client() -> chromadb.ClientAPI:
    host = os.getenv("CHROMA_HOST", "")
    port = int(os.getenv("CHROMA_PORT", "8001"))

    if host:
        return chromadb.HttpClient(host=host, port=port)

    db_dir = os.getenv("CHROMA_DB_DIR", "/data/chroma")
    os.makedirs(db_dir, exist_ok=True)
    return chromadb.PersistentClient(
        path=db_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_schema_collection():
    client = get_chroma_client()
    ef = DefaultEmbeddingFunction()
    return client.get_or_create_collection(
        name=SCHEMA_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


def get_docs_collection():
    client = get_chroma_client()
    ef = DefaultEmbeddingFunction()
    return client.get_or_create_collection(
        name=DOCS_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )
