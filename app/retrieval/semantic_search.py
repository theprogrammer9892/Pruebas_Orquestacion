from typing import Any

from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.core.config import settings
from app.db.qdrant import get_qdrant_client
from app.embeddings.openrouter_embeddings import embedding_client


def semantic_search(
    query: str,
    limit: int = 10,
    doc_type: str | None = None,
) -> list[dict[str, Any]]:
    """
    Busca semánticamente en Qdrant.

    doc_type opcional:
    - text_segment
    - visual_frame
    """
    query = query.strip()

    if not query:
        return []

    query_vector = embedding_client.embed_query(query)

    if len(query_vector) != settings.QDRANT_VECTOR_SIZE:
        raise RuntimeError(
            f"Dimensión inválida para query. Esperado={settings.QDRANT_VECTOR_SIZE}, "
            f"recibido={len(query_vector)}"
        )

    query_filter = None

    if doc_type:
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="doc_type",
                    match=MatchValue(value=doc_type),
                )
            ]
        )

    client = get_qdrant_client()

    hits = client.search(
        collection_name=settings.QDRANT_COLLECTION,
        query_vector=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )

    results: list[dict[str, Any]] = []

    for hit in hits:
        payload = hit.payload or {}

        results.append(
            {
                "point_id": str(hit.id),
                "score": hit.score,
                **payload,
            }
        )

    return results