from typing import Any

from app.core.config import settings
from app.retrieval.entity_search import search_entities
from app.retrieval.lexical_search import search_text_segments
from app.retrieval.semantic_search import semantic_search
from app.retrieval.visual_search import search_visual_frames


def _safe_float(value: Any) -> float:
    """
    Convierte valores numéricos a float de forma segura.
    Evita errores si llega None, Decimal, string vacío, etc.
    """
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _safe_str(value: Any) -> str | None:
    """
    Convierte valores a string solo si existen.
    """
    if value is None:
        return None

    return str(value)


def _make_result_key(row: dict[str, Any]) -> tuple[str, str, str]:
    """
    Crea una clave estable para fusionar resultados de varias fuentes.

    La idea es que si lexical y semantic devuelven el mismo segmento,
    se combinen en un solo resultado con sources=['lexical', 'semantic'].
    """
    video_id = _safe_str(row.get("video_id")) or ""
    doc_type = _safe_str(row.get("doc_type")) or ""
    source_pk = _safe_str(row.get("source_pk")) or ""

    return video_id, doc_type, source_pk


def _rrf_score(rank: int, weight: float) -> float:
    """
    Reciprocal Rank Fusion ponderado.

    Cuanto menor el rank, mayor el score.
    """
    return weight * (1.0 / (settings.HYBRID_RRF_K + rank))


def _get_entity_doc_type(row: dict[str, Any]) -> str:
    """
    Convierte source_type del índice de entidades a doc_type interno.

    Si la entidad viene de un segmento, usamos text_segment para que pueda
    fusionarse con lexical_search cuando ambos apuntan al mismo segmento.
    """
    source_type = str(row.get("source_type") or "").lower()

    if source_type == "segmento":
        return "text_segment"

    if source_type == "bloque":
        return "block_entity"

    if source_type == "frame":
        return "visual_frame"

    return "entity"


def _normalize_entity_result(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza resultados de entity_search al formato común del híbrido.
    """
    doc_type = _get_entity_doc_type(row)

    if doc_type == "text_segment":
        source_pk = row.get("segmento_id") or row.get("source_pk")
    elif doc_type == "visual_frame":
        source_pk = row.get("frame_pk") or row.get("source_pk") or row.get("frame_id")
    else:
        source_pk = row.get("source_pk") or row.get("bloque_id") or row.get("entity_id")

    text = (
        row.get("contexto")
        or row.get("description")
        or row.get("bloque_titulo")
        or row.get("mention_text")
        or row.get("canonical_name")
        or ""
    )

    return {
        "video_id": row.get("video_id"),
        "video_nombre": row.get("video_nombre"),
        "video_url": row.get("video_url"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),

        "doc_type": doc_type,
        "source_pk": _safe_str(source_pk),

        "bloque_id": row.get("bloque_id"),
        "bloque_titulo": row.get("bloque_titulo"),

        "inicio_segundo": row.get("inicio_segundo"),
        "fin_segundo": row.get("fin_segundo"),

        "frame_pk": row.get("frame_pk"),
        "frame_id": row.get("frame_id"),
        "frame_segundo": row.get("frame_segundo"),

        "entity": row.get("canonical_name"),
        "entity_type": row.get("entity_type"),
        "mention_text": row.get("mention_text"),

        "text": text,
        "raw": row,
    }


def _normalize_lexical_result(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza resultados de lexical_search al formato común del híbrido.
    """
    source_pk = row.get("segmento_id") or row.get("source_pk")

    return {
        "video_id": row.get("video_id"),
        "video_nombre": row.get("video_nombre"),
        "video_url": row.get("video_url"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),

        "doc_type": "text_segment",
        "source_pk": _safe_str(source_pk),

        "bloque_id": row.get("bloque_id"),
        "bloque_titulo": row.get("bloque_titulo"),

        "inicio_segundo": row.get("inicio_segundo"),
        "fin_segundo": row.get("fin_segundo"),

        "frame_pk": None,
        "frame_id": None,
        "frame_segundo": None,

        "entity": None,
        "entity_type": None,
        "mention_text": None,

        "text": row.get("contexto") or "",
        "raw": row,
    }


def _normalize_visual_result(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza resultados de visual_search al formato común del híbrido.
    """
    source_pk = (
        row.get("frame_pk")
        or row.get("source_pk")
        or row.get("frame_id")
    )

    return {
        "video_id": row.get("video_id"),
        "video_nombre": row.get("video_nombre"),
        "video_url": row.get("video_url"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),

        "doc_type": "visual_frame",
        "source_pk": _safe_str(source_pk),

        "bloque_id": row.get("bloque_id"),
        "bloque_titulo": row.get("bloque_titulo"),

        "inicio_segundo": None,
        "fin_segundo": None,

        "frame_pk": row.get("frame_pk"),
        "frame_id": row.get("frame_id"),
        "frame_segundo": row.get("frame_segundo"),

        "entity": None,
        "entity_type": None,
        "mention_text": None,

        "text": row.get("description") or row.get("contexto") or "",
        "raw": row,
    }


def _normalize_semantic_result(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza resultados de Qdrant/semantic_search al formato común.
    """
    doc_type = row.get("doc_type") or "semantic"
    source_pk = row.get("source_pk")

    text = (
        row.get("text")
        or row.get("contexto")
        or row.get("description")
        or ""
    )

    return {
        "video_id": row.get("video_id"),
        "video_nombre": row.get("video_nombre"),
        "video_url": row.get("video_url"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),

        "doc_type": doc_type,
        "source_pk": _safe_str(source_pk),

        "bloque_id": row.get("bloque_id"),
        "bloque_titulo": row.get("bloque_titulo"),

        "inicio_segundo": row.get("inicio_segundo"),
        "fin_segundo": row.get("fin_segundo"),

        "frame_pk": row.get("frame_pk"),
        "frame_id": row.get("frame_id"),
        "frame_segundo": row.get("frame_segundo"),

        "entity": row.get("entity"),
        "entity_type": row.get("entity_type"),
        "mention_text": row.get("mention_text"),

        "text": text,
        "semantic_score": row.get("score"),
        "point_id": row.get("point_id"),
        "raw": row,
    }


def _has_strong_entity_match(entity_results: list[dict[str, Any]]) -> bool:
    """
    Determina si entity_search encontró una entidad fuerte.

    Casos:
    - Chamaco -> José Maneiro / PERSON -> fuerte.
    - Colorado -> José Guzmán / PERSON -> fuerte.
    - Keiko -> TAG_ENTITY solamente -> débil.

    Si solo hay TAG_ENTITY de bloque, no se considera fuerte.
    """
    strong_entity_types = {
        "PERSON",
        "ORG",
        "ORGANIZATION",
        "LOCATION",
        "CASE",
    }

    for row in entity_results:
        entity_type = str(row.get("entity_type") or "").upper()
        source_type = str(row.get("source_type") or "").lower()
        confidence = _safe_float(row.get("confidence"))

        if entity_type in strong_entity_types:
            return True

        if entity_type != "TAG_ENTITY" and confidence >= 0.90:
            return True

        if source_type == "segmento" and entity_type != "TAG_ENTITY":
            return True

    return False


def _get_entity_context(entity_results: list[dict[str, Any]]) -> dict[str, set[str]]:
    """
    Extrae el contexto donde apareció una entidad fuerte.

    Esto sirve para que, si Colorado aparece como entidad fuerte en un bloque,
    no aceptemos resultados lexicales de otros bloques donde solo sale 'color'.
    """
    context = {
        "video_ids": set(),
        "bloque_ids": set(),
        "segmento_ids": set(),
        "frame_pks": set(),
    }

    for row in entity_results:
        video_id = _safe_str(row.get("video_id"))
        bloque_id = _safe_str(row.get("bloque_id"))
        segmento_id = _safe_str(row.get("segmento_id") or row.get("source_pk"))
        frame_pk = _safe_str(row.get("frame_pk"))

        if video_id:
            context["video_ids"].add(video_id)

        if bloque_id:
            context["bloque_ids"].add(bloque_id)

        if segmento_id:
            context["segmento_ids"].add(segmento_id)

        if frame_pk:
            context["frame_pks"].add(frame_pk)

    return context


def _lexical_belongs_to_entity_context(
    lexical_row: dict[str, Any],
    entity_context: dict[str, set[str]],
) -> bool:
    """
    Valida si un resultado lexical pertenece al contexto de una entidad fuerte.

    Regla:
    - Si coincide exactamente con segmento_id, se acepta.
    - Si coincide video_id + bloque_id, se acepta.
    - Si no coincide, se descarta.
    """
    video_id = _safe_str(lexical_row.get("video_id"))
    bloque_id = _safe_str(lexical_row.get("bloque_id"))
    segmento_id = _safe_str(lexical_row.get("segmento_id") or lexical_row.get("source_pk"))

    if segmento_id and segmento_id in entity_context["segmento_ids"]:
        return True

    if (
        video_id
        and bloque_id
        and video_id in entity_context["video_ids"]
        and bloque_id in entity_context["bloque_ids"]
    ):
        return True

    return False


def _add_result(
    accumulator: dict[tuple[str, str, str], dict[str, Any]],
    row: dict[str, Any],
    source_name: str,
    rank: int,
    weight: float,
) -> None:
    """
    Inserta o fusiona un resultado en el acumulador híbrido.
    """
    key = _make_result_key(row)

    if key not in accumulator:
        accumulator[key] = {
            **row,
            "sources": [],
            "source_ranks": {},
            "hybrid_score": 0.0,
        }

    accumulator[key]["hybrid_score"] += _rrf_score(rank=rank, weight=weight)
    accumulator[key]["source_ranks"][source_name] = rank

    if source_name not in accumulator[key]["sources"]:
        accumulator[key]["sources"].append(source_name)

    # Conserva texto útil si el resultado base llegó sin evidencia.
    if not accumulator[key].get("text") and row.get("text"):
        accumulator[key]["text"] = row.get("text")

    # Conserva bloque si falta.
    if not accumulator[key].get("bloque_titulo") and row.get("bloque_titulo"):
        accumulator[key]["bloque_titulo"] = row.get("bloque_titulo")


def hybrid_search(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Ejecuta búsqueda híbrida sobre:
    - entity_search
    - lexical_search
    - visual_search
    - semantic_search/Qdrant

    Regla crítica:
    - Si hay entidad fuerte, se prioriza entity y se filtra lexical al contexto.
    - Si solo hay TAG_ENTITY débil, se permite lexical amplio.
    - Si no hay entidad fuerte, se permite visual + semantic.
    """
    query = query.strip()

    if not query:
        return []

    accumulator: dict[tuple[str, str, str], dict[str, Any]] = {}

    entity_results = search_entities(
        query=query,
        limit=limit,
    )

    has_entity_match = len(entity_results) > 0
    has_strong_entity_match = _has_strong_entity_match(entity_results)
    entity_context = _get_entity_context(entity_results)

    for rank, row in enumerate(entity_results, start=1):
        normalized_row = _normalize_entity_result(row)

        _add_result(
            accumulator=accumulator,
            row=normalized_row,
            source_name="entity",
            rank=rank,
            weight=settings.HYBRID_WEIGHT_ENTITY,
        )

    lexical_results = search_text_segments(
        query=query,
        limit=limit,
    )

    for rank, row in enumerate(lexical_results, start=1):
        if (
            has_entity_match
            and has_strong_entity_match
            and not _lexical_belongs_to_entity_context(
                lexical_row=row,
                entity_context=entity_context,
            )
        ):
            continue

        normalized_row = _normalize_lexical_result(row)

        _add_result(
            accumulator=accumulator,
            row=normalized_row,
            source_name="lexical",
            rank=rank,
            weight=settings.HYBRID_WEIGHT_LEXICAL,
        )

    # Si hay entidad fuerte, evitamos abrir visual/semantic porque puede meter ruido.
    # Ejemplo: Colorado -> no queremos resultados de "color".
    should_use_broad_retrieval = not has_strong_entity_match

    if should_use_broad_retrieval:
        visual_results = search_visual_frames(
            query=query,
            limit=limit,
        )

        for rank, row in enumerate(visual_results, start=1):
            normalized_row = _normalize_visual_result(row)

            _add_result(
                accumulator=accumulator,
                row=normalized_row,
                source_name="visual",
                rank=rank,
                weight=settings.HYBRID_WEIGHT_VISUAL,
            )

        semantic_results = semantic_search(
            query=query,
            limit=limit,
        )

        for rank, row in enumerate(semantic_results, start=1):
            normalized_row = _normalize_semantic_result(row)

            _add_result(
                accumulator=accumulator,
                row=normalized_row,
                source_name="semantic",
                rank=rank,
                weight=settings.HYBRID_WEIGHT_SEMANTIC,
            )

    results = list(accumulator.values())

    results.sort(
        key=lambda row: (
            row.get("hybrid_score") or 0,
            len(row.get("sources") or []),
        ),
        reverse=True,
    )

    return results[:limit]