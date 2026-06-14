from typing import Any

from app.db.postgres import get_postgres_connection
from app.retrieval.lexical_search import count_text_mentions, search_text_segments


def _format_timestamp(seconds: float | int | None) -> str | None:
    if seconds is None:
        return None

    total_seconds = int(float(seconds))
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _to_float_or_none(value: Any) -> float | None:
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _clean_text(text: str | None) -> str:
    if not text:
        return ""

    return " ".join(str(text).split()).strip()


def _get_result_score(row: dict[str, Any]) -> float:
    """
    Score simple para ordenar evidencias textuales.

    Prioriza:
    1. coincidencia exacta por palabra;
    2. coincidencia exacta por frase;
    3. coincidencia de todos los términos;
    4. full-text;
    5. trigram.
    """
    exact_word_score = _to_float_or_none(row.get("exact_word_score")) or 0
    exact_phrase_score = _to_float_or_none(row.get("exact_phrase_score")) or 0
    all_terms_score = _to_float_or_none(row.get("all_terms_score")) or 0
    lexical_score = _to_float_or_none(row.get("lexical_score")) or 0
    trigram_score = _to_float_or_none(row.get("trigram_score")) or 0

    return (
        exact_word_score * 5
        + exact_phrase_score * 4
        + all_terms_score * 2
        + lexical_score
        + trigram_score
    )


def _is_near_duplicate(
    row: dict[str, Any],
    selected: list[dict[str, Any]],
    min_gap_seconds: int,
) -> bool:
    """
    Detecta si un segmento es casi duplicado de otro ya seleccionado.

    Regla:
    - mismo video;
    - mismo bloque;
    - diferencia temporal menor o igual a min_gap_seconds.
    """
    video_id = row.get("video_id")
    bloque_id = row.get("bloque_id")
    inicio = _to_float_or_none(row.get("inicio_segundo"))

    for existing in selected:
        same_video = existing.get("video_id") == video_id
        same_block = existing.get("bloque_id") == bloque_id
        existing_inicio = _to_float_or_none(existing.get("inicio_segundo"))

        if (
            same_video
            and same_block
            and inicio is not None
            and existing_inicio is not None
        ):
            if abs(inicio - existing_inicio) <= min_gap_seconds:
                return True

    return False


def _deduplicate_base_results(
    rows: list[dict[str, Any]],
    max_results: int,
    min_gap_seconds: int = 90,
) -> list[dict[str, Any]]:
    """
    Deduplica y prioriza diversidad por video.

    Regla:
    1. Primero intenta seleccionar un resultado por video.
    2. Luego, si todavía falta completar max_results, agrega otros bloques relevantes.
    3. Evita segmentos casi iguales dentro del mismo video/bloque.
    """
    selected: list[dict[str, Any]] = []
    deferred_rows: list[dict[str, Any]] = []
    selected_video_ids: set[str] = set()

    for row in rows:
        video_id = str(row.get("video_id") or "")

        if _is_near_duplicate(
            row=row,
            selected=selected,
            min_gap_seconds=min_gap_seconds,
        ):
            continue

        if video_id and video_id not in selected_video_ids:
            selected.append(row)
            selected_video_ids.add(video_id)

            if len(selected) >= max_results:
                return selected
        else:
            deferred_rows.append(row)

    for row in deferred_rows:
        if _is_near_duplicate(
            row=row,
            selected=selected,
            min_gap_seconds=min_gap_seconds,
        ):
            continue

        selected.append(row)

        if len(selected) >= max_results:
            break

    return selected


def _fetch_context_segments(
    video_id: str,
    bloque_id: Any,
    center_second: float | None,
    center_segmento_id: Any | None = None,
    before_seconds: int = 35,
    after_seconds: int = 85,
    before_limit: int = 8,
    after_limit: int = 14,
) -> list[dict[str, Any]]:
    """
    Busca segmentos vecinos del mismo video/bloque alrededor del timestamp encontrado.

    Corrección importante:
    - No usa un único ORDER ASC LIMIT, porque eso puede cortar el segmento central.
    - Trae segmentos anteriores por separado.
    - Trae el segmento central y posteriores por separado.
    - Une todo, elimina duplicados y ordena por tiempo.

    Así el expanded_context siempre contiene la mención encontrada.
    """
    if center_second is None:
        where_clauses = ["s.video_id = %s"]
        params: list[Any] = [video_id]

        if bloque_id is not None:
            where_clauses.append("s.bloque_id = %s")
            params.append(bloque_id)

        where_sql = " AND ".join(where_clauses)

        sql = f"""
        SELECT
            s.segmento_id,
            s.video_id,
            s.bloque_id,
            s.inicio_segundo,
            s.fin_segundo,
            s.contexto,
            b.bloque_titulo
        FROM segmento_textual s
        LEFT JOIN bloque b
            ON b.bloque_id = s.bloque_id
        WHERE {where_sql}
        ORDER BY
            s.inicio_segundo ASC
        LIMIT %s;
        """

        params.append(before_limit + after_limit)

        with get_postgres_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params))
                return list(cur.fetchall())

    start_second = max(0, center_second - before_seconds)
    end_second = center_second + after_seconds

    base_where = ["s.video_id = %s"]
    base_params: list[Any] = [video_id]

    if bloque_id is not None:
        base_where.append("s.bloque_id = %s")
        base_params.append(bloque_id)

    base_where_sql = " AND ".join(base_where)

    before_sql = f"""
    SELECT
        s.segmento_id,
        s.video_id,
        s.bloque_id,
        s.inicio_segundo,
        s.fin_segundo,
        s.contexto,
        b.bloque_titulo
    FROM segmento_textual s
    LEFT JOIN bloque b
        ON b.bloque_id = s.bloque_id
    WHERE
        {base_where_sql}
        AND s.inicio_segundo >= %s
        AND s.inicio_segundo < %s
    ORDER BY
        s.inicio_segundo DESC
    LIMIT %s;
    """

    center_sql = f"""
    SELECT
        s.segmento_id,
        s.video_id,
        s.bloque_id,
        s.inicio_segundo,
        s.fin_segundo,
        s.contexto,
        b.bloque_titulo
    FROM segmento_textual s
    LEFT JOIN bloque b
        ON b.bloque_id = s.bloque_id
    WHERE
        {base_where_sql}
        AND (
            s.segmento_id = %s
            OR (
                s.inicio_segundo <= %s
                AND s.fin_segundo >= %s
            )
        )
    ORDER BY
        s.inicio_segundo ASC
    LIMIT 3;
    """

    after_sql = f"""
    SELECT
        s.segmento_id,
        s.video_id,
        s.bloque_id,
        s.inicio_segundo,
        s.fin_segundo,
        s.contexto,
        b.bloque_titulo
    FROM segmento_textual s
    LEFT JOIN bloque b
        ON b.bloque_id = s.bloque_id
    WHERE
        {base_where_sql}
        AND s.inicio_segundo >= %s
        AND s.inicio_segundo <= %s
    ORDER BY
        s.inicio_segundo ASC
    LIMIT %s;
    """

    before_params = [
        *base_params,
        start_second,
        center_second,
        before_limit,
    ]

    center_params = [
        *base_params,
        center_segmento_id,
        center_second,
        center_second,
    ]

    after_params = [
        *base_params,
        center_second,
        end_second,
        after_limit,
    ]

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(before_sql, tuple(before_params))
            before_rows = list(cur.fetchall())

            cur.execute(center_sql, tuple(center_params))
            center_rows = list(cur.fetchall())

            cur.execute(after_sql, tuple(after_params))
            after_rows = list(cur.fetchall())

    rows: list[dict[str, Any]] = []
    rows.extend(reversed(before_rows))
    rows.extend(center_rows)
    rows.extend(after_rows)

    seen_segment_ids: set[Any] = set()
    unique_rows: list[dict[str, Any]] = []

    for row in rows:
        segmento_id = row.get("segmento_id")

        if segmento_id in seen_segment_ids:
            continue

        seen_segment_ids.add(segmento_id)
        unique_rows.append(row)

    unique_rows.sort(
        key=lambda row: float(row.get("inicio_segundo") or 0)
    )

    return unique_rows


def _build_expanded_context(context_rows: list[dict[str, Any]]) -> str:
    """
    Construye un texto continuo con timestamps para auditoría.
    """
    parts: list[str] = []

    for row in context_rows:
        inicio = _to_float_or_none(row.get("inicio_segundo"))
        timestamp = _format_timestamp(inicio)
        contexto = _clean_text(row.get("contexto"))

        if not contexto:
            continue

        if timestamp:
            parts.append(f"[{timestamp}] {contexto}")
        else:
            parts.append(contexto)

    return "\n".join(parts).strip()


def _normalize_context_segments(
    context_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []

    for row in context_rows:
        inicio = _to_float_or_none(row.get("inicio_segundo"))
        fin = _to_float_or_none(row.get("fin_segundo"))

        normalized.append(
            {
                "segmento_id": row.get("segmento_id"),
                "video_id": row.get("video_id"),
                "bloque_id": row.get("bloque_id"),
                "bloque_titulo": row.get("bloque_titulo"),
                "timestamp": _format_timestamp(inicio),
                "timestamp_seconds": inicio,
                "inicio_segundo": inicio,
                "fin_segundo": fin,
                "contexto": row.get("contexto"),
            }
        )

    return normalized


def _normalize_textual_context_result(
    base_row: dict[str, Any],
    context_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    inicio = _to_float_or_none(base_row.get("inicio_segundo"))
    fin = _to_float_or_none(base_row.get("fin_segundo"))

    expanded_context = _build_expanded_context(context_rows)

    return {
        "segmento_id": base_row.get("segmento_id"),
        "video_id": base_row.get("video_id"),
        "video_nombre": base_row.get("video_nombre"),
        "video_url": base_row.get("video_url"),
        "programa": base_row.get("programa"),
        "categoria": base_row.get("categoria"),
        "origen": base_row.get("origen"),
        "bloque_id": base_row.get("bloque_id"),
        "bloque_titulo": base_row.get("bloque_titulo"),
        "timestamp": _format_timestamp(inicio),
        "timestamp_seconds": inicio,
        "inicio_segundo": inicio,
        "fin_segundo": fin,
        "matched_context": base_row.get("contexto"),
        "expanded_context": expanded_context,
        "context_segments": _normalize_context_segments(context_rows),
        "context_segment_count": len(context_rows),
        "score": _get_result_score(base_row),
        "scores": {
            "exact_word_score": _to_float_or_none(base_row.get("exact_word_score")),
            "exact_phrase_score": _to_float_or_none(base_row.get("exact_phrase_score")),
            "lexical_score": _to_float_or_none(base_row.get("lexical_score")),
            "all_terms_score": _to_float_or_none(base_row.get("all_terms_score")),
            "trigram_score": _to_float_or_none(base_row.get("trigram_score")),
        },
        "source": "text_context_window",
        "confidence": "alta"
        if (
            _to_float_or_none(base_row.get("exact_word_score")) == 1
            or _to_float_or_none(base_row.get("exact_phrase_score")) == 1
        )
        else "media",
    }


def build_textual_answer(
    query: str,
    target: str,
    search_query: str,
    limit: int = 5,
    reason: str | None = None,
    context_before_seconds: int = 45,
    context_after_seconds: int = 75,
) -> dict[str, Any]:
    """
    Builder textual con contexto ampliado.

    Uso principal:
    - ¿Qué se dijo sobre Keiko?
    - ¿Qué se comentó sobre Chifa Gates?
    - ¿Qué mencionaron sobre Colorado?
    - ¿Qué frase dijo X?

    No usa frames visuales.
    No usa Qdrant directamente.
    Usa PostgreSQL + search_text_segments.
    """
    search_query = search_query.strip()

    if not search_query:
        return {
            "query": query,
            "target": target,
            "search_query": search_query,
            "intent": "textual_search",
            "route": "textual_answer_builder",
            "answer": "La consulta textual está vacía.",
            "confidence": "baja",
            "count": {
                "query": search_query,
                "video_count": 0,
                "segment_count": 0,
            },
            "result_count": 0,
            "video_count": 0,
            "result_video_count": 0,
            "segment_count": 0,
            "results": [],
            "reason": reason,
            "limitations": [
                "No se ejecutó búsqueda porque la consulta no contiene texto útil."
            ],
        }

    count_result = count_text_mentions(search_query)

    # Pool más grande para permitir diversidad por video antes de deduplicar.
    raw_rows = search_text_segments(
        search_query,
        limit=max(limit * 5, 25),
    )

    deduplicated_rows = _deduplicate_base_results(
        rows=raw_rows,
        max_results=limit,
    )

    results: list[dict[str, Any]] = []

    for row in deduplicated_rows:
        video_id = row.get("video_id")
        bloque_id = row.get("bloque_id")
        inicio = _to_float_or_none(row.get("inicio_segundo"))

        if not video_id:
            continue

        context_rows = _fetch_context_segments(
            video_id=video_id,
            bloque_id=bloque_id,
            center_second=inicio,
            center_segmento_id=row.get("segmento_id"),
            before_seconds=context_before_seconds,
            after_seconds=context_after_seconds,
        )

        if not context_rows:
            context_rows = [row]

        results.append(
            _normalize_textual_context_result(
                base_row=row,
                context_rows=context_rows,
            )
        )

    video_count = _to_int(count_result.get("video_count"))
    segment_count = _to_int(count_result.get("segment_count"))

    result_video_count = len(
        {
            result["video_id"]
            for result in results
            if result.get("video_id")
        }
    )

    if video_count > 0:
        answer = (
            f"Se encontraron menciones textuales sobre '{target}' en "
            f"{video_count} video(s) y {segment_count} segmento(s). "
            f"Se devuelven {len(results)} contexto(s) ampliado(s) "
            f"en {result_video_count} video(s) para revisar qué se dijo."
        )
        confidence = "alta"
    else:
        answer = (
            f"No se encontraron menciones textuales suficientes sobre '{target}' "
            f"en la transcripción indexada."
        )
        confidence = "baja"

    return {
        "query": query,
        "target": target,
        "search_query": search_query,
        "intent": "textual_search",
        "route": "textual_answer_builder",
        "answer": answer,
        "confidence": confidence,
        "count": count_result,
        "result_count": len(results),
        "video_count": video_count,
        "result_video_count": result_video_count,
        "segment_count": segment_count,
        "results": results,
        "reason": reason,
        "limitations": [
            "Esta ruta usa solo transcripción textual.",
            "No incluye frames visuales ni evidencia visual.",
            "Cada resultado contiene contexto ampliado alrededor de la mención encontrada.",
            "Para conteos exactos se usa count_text_mentions sobre PostgreSQL.",
        ],
    }