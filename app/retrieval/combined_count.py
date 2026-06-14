from typing import Any

from app.retrieval.entity_search import count_entity_mentions, search_entities
from app.retrieval.lexical_search import count_text_mentions, search_text_segments


STRONG_ENTITY_TYPES = {
    "PERSON",
    "ORG",
    "ORGANIZATION",
    "LOCATION",
    "CASE",
}


def _safe_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _has_strong_entity_match(entity_results: list[dict[str, Any]]) -> bool:
    """
    Determina si entity_search encontró una entidad fuerte.

    Ejemplos:
    - Colorado -> José Guzmán / PERSON -> fuerte.
    - Chamaco -> José Maneiro / PERSON -> fuerte.
    - Keiko -> TAG_ENTITY solamente -> débil.
    """
    for row in entity_results:
        entity_type = str(row.get("entity_type") or "").upper()
        confidence = _safe_float(row.get("confidence"))
        source_type = str(row.get("source_type") or "").lower()

        if entity_type in STRONG_ENTITY_TYPES:
            return True

        if entity_type != "TAG_ENTITY" and confidence >= 0.90:
            return True

        if source_type == "segmento" and entity_type != "TAG_ENTITY":
            return True

    return False


def count_entity_or_text_mentions(
    query: str,
    limit: int = 5,
) -> dict[str, Any]:
    """
    Conteo combinado para nombres, aliases y casos.

    Regla:
    - Si existe una entidad fuerte, se prioriza entity_count.
    - Si solo existe TAG_ENTITY débil y text_count encuentra más videos,
      se usa text_count.
    - Devuelve ambos conteos para auditoría.
    """
    entity_count = count_entity_mentions(query)
    text_count = count_text_mentions(query)

    entity_video_count = int(entity_count.get("video_count") or 0)
    text_video_count = int(text_count.get("video_count") or 0)

    entity_results = search_entities(query, limit=limit)
    has_strong_entity = _has_strong_entity_match(entity_results)

    if has_strong_entity and entity_video_count > 0:
        selected_source = "entity"
        selected_video_count = entity_video_count
        selected_results = entity_results

    elif text_video_count > entity_video_count:
        selected_source = "text"
        selected_video_count = text_video_count
        selected_results = search_text_segments(query, limit=limit)

    else:
        selected_source = "entity"
        selected_video_count = entity_video_count
        selected_results = entity_results

    return {
        "query": query,
        "selected_source": selected_source,
        "video_count": selected_video_count,
        "entity_count": entity_count,
        "text_count": text_count,
        "has_strong_entity": has_strong_entity,
        "results": selected_results,
    }