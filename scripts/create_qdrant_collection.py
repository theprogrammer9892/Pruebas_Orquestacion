from qdrant_client.models import (
    Distance,
    PayloadSchemaType,
    VectorParams,
)

from app.core.config import settings
from app.db.qdrant import get_qdrant_client


def resolve_distance(distance_value: str) -> Distance:
    normalized = distance_value.upper().strip()

    if normalized == "COSINE":
        return Distance.COSINE

    if normalized == "DOT":
        return Distance.DOT

    if normalized == "EUCLID":
        return Distance.EUCLID

    raise ValueError(f"Unsupported Qdrant distance: {distance_value}")


def collection_exists(collection_name: str) -> bool:
    client = get_qdrant_client()
    collections = client.get_collections().collections
    return any(collection.name == collection_name for collection in collections)


def create_collection_if_missing() -> None:
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection

    if collection_exists(collection_name):
        print(f"Collection already exists: {collection_name}")
        return

    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=settings.qdrant_vector_size,
            distance=resolve_distance(settings.qdrant_distance),
        ),
    )

    print(f"Collection created: {collection_name}")


def create_payload_indexes() -> None:
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection

    payload_indexes = {
        "doc_type": PayloadSchemaType.KEYWORD,
        "video_id": PayloadSchemaType.KEYWORD,
        "source_pk": PayloadSchemaType.KEYWORD,
        "programa": PayloadSchemaType.KEYWORD,
        "categoria": PayloadSchemaType.KEYWORD,
        "origen": PayloadSchemaType.KEYWORD,
    }

    for field_name, schema_type in payload_indexes.items():
        try:
            client.create_payload_index(
                collection_name=collection_name,
                field_name=field_name,
                field_schema=schema_type,
            )
            print(f"Payload index created: {field_name}")
        except Exception as exc:
            message = str(exc).lower()

            if "already exists" in message or "already has" in message:
                print(f"Payload index already exists: {field_name}")
            else:
                raise


def main() -> None:
    create_collection_if_missing()
    create_payload_indexes()
    print("Qdrant collection setup completed.")


if __name__ == "__main__":
    main()