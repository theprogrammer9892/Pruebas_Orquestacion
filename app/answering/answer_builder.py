import re
from typing import Any

from app.retrieval.hybrid_search import hybrid_search


def _format_timestamp(seconds: float | int | None) -> str | None:
    """
    Convierte segundos a formato HH:MM:SS aproximado.
    """
    if seconds is None:
        return None

    total_seconds = int(float(seconds))

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _estimate_confidence(row: dict[str, Any]) -> str:
    """
    Estima confianza según las fuentes que recuperaron el candidato.

    Reglas:
    - entity + lexical       -> alta
    - visual + semantic      -> alta
    - entity solo            -> alta
    - lexical solo           -> media
    - visual solo            -> media
    - semantic solo          -> media
    """
    sources = set(row.get("sources") or [])

    if "entity" in sources and "lexical" in sources:
        return "alta"

    if "visual" in sources and "semantic" in sources:
        return "alta"

    if "entity" in sources:
        return "alta"

    if "lexical" in sources:
        return "media"

    if "visual" in sources:
        return "media"

    if "semantic" in sources:
        return "media"

    return "baja"


def _clean_indexed_text(text: str) -> str:
    """
    Limpia textos indexados en Qdrant.

    Ejemplo de entrada:
    Tipo: segmento textual
    Programa: ...
    Texto: contenido real

    Devuelve:
    contenido real
    """
    if not text:
        return ""

    cleaned = text.replace("\n", " ").strip()

    match_text = re.search(
        r"\bTexto:\s*(.+)$",
        cleaned,
        flags=re.IGNORECASE,
    )

    if match_text:
        cleaned = match_text.group(1).strip()

    match_visual = re.search(
        r"\bDescripción visual:\s*(.+?)(?:\s+Tags visuales:|$)",
        cleaned,
        flags=re.IGNORECASE,
    )

    if match_visual:
        cleaned = match_visual.group(1).strip()

    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned


def _build_evidence_text(row: dict[str, Any]) -> str:
    """
    Construye evidencia corta desde el texto recuperado.
    """
    text = row.get("text") or ""
    text = _clean_indexed_text(text)

    if len(text) > 500:
        return text[:500].rstrip() + "..."

    return text


def _normalize_result(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza un resultado híbrido para respuesta final.
    """
    inicio = row.get("inicio_segundo")
    fin = row.get("fin_segundo")
    frame_segundo = row.get("frame_segundo")

    if inicio is not None:
        timestamp = _format_timestamp(inicio)
        timestamp_seconds = inicio
    elif frame_segundo is not None:
        timestamp = _format_timestamp(frame_segundo)
        timestamp_seconds = frame_segundo
    else:
        timestamp = None
        timestamp_seconds = None

    confidence = _estimate_confidence(row)

    return {
        "video_id": row.get("video_id"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),
        "video_url": row.get("video_url"),
        "doc_type": row.get("doc_type"),
        "source_pk": row.get("source_pk"),
        "bloque": row.get("bloque_titulo"),
        "timestamp": timestamp,
        "timestamp_seconds": timestamp_seconds,
        "inicio_segundo": inicio,
        "fin_segundo": fin,
        "frame_id": row.get("frame_id"),
        "frame_segundo": frame_segundo,
        "entity": row.get("entity"),
        "entity_type": row.get("entity_type"),
        "mention_text": row.get("mention_text"),
        "sources": row.get("sources") or [],
        "source_ranks": row.get("source_ranks") or {},
        "hybrid_score": row.get("hybrid_score"),
        "confidence": confidence,
        "evidence": _build_evidence_text(row),
    }


def _deduplicate_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Evita repeticiones exactas por documento.
    """
    seen: set[tuple[str, str, str]] = set()
    unique_results: list[dict[str, Any]] = []

    for row in results:
        key = (
            str(row.get("video_id")),
            str(row.get("doc_type")),
            str(row.get("source_pk")),
        )

        if key in seen:
            continue

        seen.add(key)
        unique_results.append(row)

    return unique_results


def _get_video_count(results: list[dict[str, Any]]) -> int:
    """
    Cuenta videos únicos dentro de una lista de resultados.
    """
    return len(
        {
            row["video_id"]
            for row in results
            if row.get("video_id")
        }
    )


def _build_answer_text(
    query: str,
    results: list[dict[str, Any]],
    strong_results: list[dict[str, Any]],
    candidate_results: list[dict[str, Any]],
) -> str:
    """
    Genera texto de respuesta sin LLM.

    Distingue:
    - evidencia fuerte: entity, entity+lexical, visual+semantic
    - evidencia relevante/candidata: semantic, lexical o visual aislado
    """
    strong_video_count = _get_video_count(strong_results)
    candidate_video_count = _get_video_count(candidate_results)

    if strong_results and candidate_results:
        return (
            f"Se encontró evidencia fuerte en {strong_video_count} video(s) "
            f"para la consulta: {query}. Además, hay candidatos adicionales "
            f"en {candidate_video_count} video(s) que requieren revisión."
        )

    if strong_results:
        return (
            f"Se encontró evidencia fuerte en {strong_video_count} video(s) "
            f"para la consulta: {query}."
        )

    if candidate_results:
        return (
            f"Se encontraron resultados relevantes en {candidate_video_count} video(s) "
            f"para la consulta: {query}. Estos resultados deben tratarse como evidencia "
            f"de confianza media porque provienen de una sola fuente de recuperación."
        )

    return (
        f"No se encontraron evidencias suficientes para responder la consulta: {query}."
    )


def build_answer(
    query: str,
    limit: int = 5,
    display_query: str | None = None,
) -> dict[str, Any]:
    """
    Construye una respuesta final basada en hybrid_search.

    No llama a un LLM.
    No inventa información.
    Solo responde con evidencia recuperada.

    Parámetros:
    - query: consulta limpia usada para buscar.
    - display_query: consulta original que se mostrará en la respuesta.
      Ejemplo:
      query="chifa gates"
      display_query="¿Qué se dijo sobre Chifa Gates?"
    """
    query = query.strip()
    display_query = display_query or query

    if not query:
        return {
            "query": display_query,
            "search_query": query,
            "answer": "La consulta está vacía.",
            "result_count": 0,
            "video_count": 0,
            "strong_video_count": 0,
            "candidate_video_count": 0,
            "confidence": "baja",
            "results": [],
            "strong_results": [],
            "candidate_results": [],
            "limitations": [
                "No se ejecutó búsqueda porque la consulta no contiene texto."
            ],
        }

    raw_results = hybrid_search(
        query=query,
        limit=limit,
    )

    normalized_results = [
        _normalize_result(row)
        for row in raw_results
    ]

    normalized_results = _deduplicate_results(normalized_results)

    strong_results = [
        row
        for row in normalized_results
        if row.get("confidence") == "alta"
    ]

    candidate_results = [
        row
        for row in normalized_results
        if row.get("confidence") != "alta"
    ]

    if not normalized_results:
        return {
            "query": display_query,
            "search_query": query,
            "answer": "No se encontraron evidencias suficientes para responder la consulta.",
            "result_count": 0,
            "video_count": 0,
            "strong_video_count": 0,
            "candidate_video_count": 0,
            "confidence": "baja",
            "results": [],
            "strong_results": [],
            "candidate_results": [],
            "limitations": [
                "No se encontraron resultados en entity_search, lexical_search, visual_search ni semantic_search."
            ],
        }

    if strong_results:
        confidence = "alta"
    elif candidate_results:
        confidence = "media"
    else:
        confidence = "baja"

    answer = _build_answer_text(
        query=display_query,
        results=normalized_results,
        strong_results=strong_results,
        candidate_results=candidate_results,
    )

    return {
        "query": display_query,
        "search_query": query,
        "answer": answer,
        "result_count": len(normalized_results),
        "video_count": _get_video_count(normalized_results),
        "strong_video_count": _get_video_count(strong_results),
        "candidate_video_count": _get_video_count(candidate_results),
        "confidence": confidence,
        "results": normalized_results,
        "strong_results": strong_results,
        "candidate_results": candidate_results,
        "limitations": [
            "La respuesta se basa en resultados recuperados desde índices textuales, visuales, de entidades y/o Qdrant.",
            "Los resultados de alta confianza tienen respaldo múltiple o provienen de entity_search.",
            "Los resultados semánticos aislados se tratan como candidatos, no como conteo exacto.",
            "Para conteos exactos finales se debe usar count_entity_mentions, count_text_mentions o count_visual_mentions según el tipo de pregunta.",
        ],
    }