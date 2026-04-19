import os

import chromadb
from chromadb.config import Settings as ChromaSettings

SCHEMA_COLLECTION = "dataset_schemas"
DOCS_COLLECTION = "documentation"


def _make_embedding_fn():
    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key:
        from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
        return OpenAIEmbeddingFunction(
            api_key=api_key,
            model_name="text-embedding-ada-002",
        )
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    return DefaultEmbeddingFunction()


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
    ef = _make_embedding_fn()
    return client.get_or_create_collection(
        name=SCHEMA_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


def get_docs_collection():
    client = get_chroma_client()
    ef = _make_embedding_fn()
    return client.get_or_create_collection(
        name=DOCS_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )
