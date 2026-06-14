from typing import Any


def _truncate_text(text: str | None, max_chars: int = 1200) -> str:
    if not text:
        return ""

    clean_text = " ".join(str(text).split())

    if len(clean_text) <= max_chars:
        return clean_text

    return clean_text[:max_chars].rstrip() + "..."


def _safe_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _extract_count(response: dict[str, Any]) -> dict[str, Any]:
    count = response.get("count") or {}

    compact_count = {
        "video_count": response.get("video_count")
        or count.get("video_count")
        or 0,
        "segment_count": response.get("segment_count")
        or count.get("segment_count"),
        "frame_count": count.get("frame_count"),
        "selected_source": count.get("selected_source"),
        "has_strong_entity": count.get("has_strong_entity"),
    }

    return {
        key: value
        for key, value in compact_count.items()
        if value is not None
    }


def _compact_textual_result(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "video_id": row.get("video_id"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),
        "bloque": row.get("bloque_titulo") or row.get("bloque"),
        "timestamp": row.get("timestamp"),
        "timestamp_seconds": row.get("timestamp_seconds"),
        "matched_context": row.get("matched_context") or row.get("contexto"),
        "evidence": _truncate_text(
            row.get("expanded_context")
            or row.get("evidence")
            or row.get("contexto")
            or row.get("matched_context"),
            max_chars=1400,
        ),
        "confidence": row.get("confidence"),
        "source": row.get("source") or row.get("doc_type"),
        "video_url": row.get("video_url"),
    }


def _compact_general_result(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "video_id": row.get("video_id"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),
        "bloque": row.get("bloque") or row.get("bloque_titulo"),
        "timestamp": row.get("timestamp"),
        "timestamp_seconds": row.get("timestamp_seconds"),
        "frame_id": row.get("frame_id"),
        "doc_type": row.get("doc_type"),
        "sources": row.get("sources"),
        "evidence": _truncate_text(
            row.get("evidence")
            or row.get("text")
            or row.get("contexto")
            or row.get("description"),
            max_chars=1000,
        ),
        "confidence": row.get("confidence"),
        "video_url": row.get("video_url"),
    }


def _compact_entity_or_raw_result(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "video_id": row.get("video_id"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),
        "bloque": row.get("bloque_titulo"),
        "timestamp_seconds": row.get("inicio_segundo"),
        "entity": row.get("canonical_name") or row.get("entity"),
        "entity_type": row.get("entity_type"),
        "mention_text": row.get("mention_text"),
        "evidence": _truncate_text(
            row.get("contexto")
            or row.get("description")
            or row.get("bloque_titulo"),
            max_chars=700,
        ),
        "confidence": row.get("confidence"),
        "video_url": row.get("video_url"),
    }


def _compact_evidence(response: dict[str, Any], max_items: int = 5) -> list[dict[str, Any]]:
    route = response.get("route")
    results = response.get("results") or []

    if route == "textual_answer_builder":
        return [
            _compact_textual_result(row)
            for row in results[:max_items]
        ]

    if route == "answer_builder":
        strong_results = response.get("strong_results") or []
        candidate_results = response.get("candidate_results") or []

        selected_rows = strong_results[:max_items]

        if len(selected_rows) < max_items:
            selected_rows.extend(candidate_results[: max_items - len(selected_rows)])

        return [
            _compact_general_result(row)
            for row in selected_rows
        ]

    if route == "count_entity_or_text_mentions":
        return [
            _compact_entity_or_raw_result(row)
            for row in results[:max_items]
        ]

    return [
        _compact_entity_or_raw_result(row)
        for row in results[:max_items]
    ]


def compact_search_response(
    response: dict[str, Any],
    max_evidence_items: int = 5,
) -> dict[str, Any]:
    """
    Compacta la respuesta interna del backend para consumo externo.

    Uso:
    - OpenWebUI Pipe.
    - UI simple.
    - respuestas donde no se necesita debug completo.

    No modifica la lógica de búsqueda.
    Solo reduce y normaliza la salida.
    """
    count = _extract_count(response)
    evidence = _compact_evidence(
        response=response,
        max_items=max_evidence_items,
    )

    compact = {
        "query": response.get("query"),
        "target": response.get("target"),
        "search_query": response.get("search_query"),
        "intent": response.get("intent"),
        "route": response.get("route"),
        "answer": response.get("answer"),
        "confidence": response.get("confidence"),
        "count": count,
        "result_count": response.get("result_count")
        or len(response.get("results") or []),
        "video_count": response.get("video_count")
        or count.get("video_count"),
        "result_video_count": response.get("result_video_count"),
        "evidence": evidence,
        "limitations": response.get("limitations") or [],
    }

    return {
        key: value
        for key, value in compact.items()
        if value is not None
    }