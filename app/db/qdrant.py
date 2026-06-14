from functools import lru_cache
from typing import Any

from qdrant_client import QdrantClient

from app.core.config import settings


@lru_cache
def get_qdrant_client() -> QdrantClient:
    """
    Crea un cliente de Qdrant reutilizable.

    Si QDRANT_API_KEY está vacío en .env, se usa None.
    Esto es correcto para Qdrant local sin API key.
    """
    return QdrantClient(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY or None,
        timeout=60,
    )


def ping_qdrant() -> dict[str, Any]:
    """
    Verifica conectividad básica con Qdrant.

    También informa si la colección configurada existe.
    """
    try:
        client = get_qdrant_client()

        collections_response = client.get_collections()
        collection_names = [
            collection.name
            for collection in collections_response.collections
        ]

        return {
            "status": "ok",
            "qdrant_url": settings.QDRANT_URL,
            "configured_collection": settings.QDRANT_COLLECTION,
            "collection_exists": settings.QDRANT_COLLECTION in collection_names,
            "collections": collection_names,
        }

    except Exception as exc:
        return {
            "status": "error",
            "qdrant_url": settings.QDRANT_URL,
            "error_type": type(exc).__name__,
            "message": str(exc),
        }