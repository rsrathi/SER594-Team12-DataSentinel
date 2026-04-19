import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from app.core.config import settings

_client: chromadb.ClientAPI | None = None
_collection = None
COLLECTION_NAME = "dataset_schemas"


def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.CHROMA_DB_DIR)
        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=DefaultEmbeddingFunction(),
        )
    return _collection


def index_dataset_schema(dataset_id: int, schema_text: str) -> None:
    collection = _get_collection()
    collection.upsert(
        ids=[f"dataset_{dataset_id}"],
        documents=[schema_text],
        metadatas=[{"dataset_id": dataset_id}],
    )


def retrieve_context(dataset_id: int, query: str, n_results: int = 5) -> list[str]:
    collection = _get_collection()
    results = collection.query(
        query_texts=[query],
        n_results=n_results,
        where={"dataset_id": dataset_id},
    )
    return results.get("documents", [[]])[0]
