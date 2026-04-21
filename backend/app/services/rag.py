from app.services.chroma_client import get_schema_collection


def index_dataset_schema(dataset_id: int, schema_text: str) -> None:
    collection = get_schema_collection()
    collection.upsert(
        ids=[f"dataset_{dataset_id}"],
        documents=[schema_text],
        metadatas=[{"dataset_id": dataset_id}],
    )


def retrieve_context(dataset_id: int, query: str, n_results: int = 5) -> list[str]:
    collection = get_schema_collection()
    results = collection.query(
        query_texts=[query],
        n_results=n_results,
        where={"dataset_id": dataset_id},
    )
    return results.get("documents", [[]])[0]
