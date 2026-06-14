import re
from typing import Any

from app.answering.answer_builder import build_answer
from app.normalization.text_cleaner import normalize_text
from app.retrieval.combined_count import count_entity_or_text_mentions
from app.retrieval.entity_search import search_entities
from app.retrieval.lexical_search import count_text_mentions, search_text_segments
from app.retrieval.visual_search import count_visual_mentions
from app.answering.textual_answer_builder import build_textual_answer


COUNT_PATTERNS = [
    "cuantos",
    "cuantas",
    "cuánto",
    "cuánta",
    "cuántos",
    "cuántas",
    "cuantas veces",
    "cuántas veces",
    "en cuantos videos",
    "en cuántos videos",
    "cantidad de videos",
    "numero de videos",
    "número de videos",
]

VISUAL_PATTERNS = [
    "aparece",
    "aparecen",
    "se ve",
    "se observa",
    "sale",
    "salen",
    "visible",
    "imagen",
    "frame",
    "pantalla",
    "visual",
]

TEXT_PATTERNS = [
    "menciona",
    "mencionan",
    "menciono",
    "mencionó",
    "se menciona",
    "se menciono",
    "se mencionó",
    "dice",
    "dijo",
    "frase",
    "texto exacto",
    "transcripcion",
    "transcripción",
    "habla de",
    "hablo de",
    "habló de",
    "se dijo",
    "qué se dijo",
    "que se dijo",
    "comentó",
    "comento",
    "se comentó",
    "se comento",
    "informó",
    "informo",
    "se informó",
    "se informo",
    "declaró",
    "declaro",
    "se declaró",
    "se declaro",
]

QUESTION_WORDS = {
    "En",
    "Qué",
    "Que",
    "Dónde",
    "Donde",
    "Cuántos",
    "Cuantas",
    "Cuántas",
    "Cuantos",
}


def _contains_any(normalized_query: str, patterns: list[str]) -> bool:
    return any(normalize_text(pattern) in normalized_query for pattern in patterns)


def _extract_quoted_text(query: str) -> str | None:
    match = re.search(r'"([^"]+)"|“([^”]+)”|\'([^\']+)\'', query)

    if not match:
        return None

    for group in match.groups():
        if group:
            return group.strip()

    return None


def _clean_target_text(text: str) -> str:
    """
    Limpia una pregunta para obtener el objetivo de búsqueda.

    Ejemplos:
    - ¿En cuántos videos aparece Chamaco? -> chamaco
    - ¿Dónde aparece una motocicleta caída? -> motocicleta caida
    - ¿Qué se dijo sobre Chifa Gates? -> chifa gates
    """
    cleaned = text.strip()
    cleaned = cleaned.replace("¿", "").replace("?", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    target = normalize_text(cleaned)

    remove_phrases = [
        "en cuantos videos",
        "en cuántos videos",
        "cuantos videos",
        "cuántos videos",
        "cuantas veces",
        "cuántas veces",
        "cantidad de videos",
        "numero de videos",
        "número de videos",
        "donde",
        "dónde",
        "que se dijo sobre",
        "qué se dijo sobre",
        "que se dijo",
        "qué se dijo",
        "sobre",
        "acerca de",
        "respecto a",
        "aparece",
        "aparecen",
        "se ve",
        "se observa",
        "sale",
        "salen",
        "hay",
        "se menciona",
        "se menciono",
        "se mencionó",
        "menciona",
        "mencionan",
        "menciono",
        "mencionó",
        "dice",
        "dijo",
        "habla de",
        "hablo de",
        "habló de",
        "se dijo",
        "comentó",
        "comento",
        "se comentó",
        "se comento",
        "informó",
        "informo",
        "se informó",
        "se informo",
        "declaró",
        "declaro",
        "se declaró",
        "se declaro",
    ]

    for phrase in remove_phrases:
        target = target.replace(normalize_text(phrase), " ")

    target = re.sub(
        r"\b(un|una|unos|unas|el|la|los|las|a|al|de|del|en|por|que|con)\b",
        " ",
        target,
    )

    target = re.sub(r"\s+", " ", target).strip()

    return target


def _looks_like_named_entity(original_query: str, target: str) -> bool:
    """
    Detecta si el objetivo parece persona/caso/alias.

    Importante:
    - Chamaco -> True
    - Colorado -> True
    - Chifa Gates -> True si viene con mayúsculas o está en entity_search.
    - motocicleta -> False
    - motocicleta caida -> False si no está capitalizado ni en entity_search.
    """
    if not target:
        return False

    capitalized_tokens = re.findall(
        r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b",
        original_query,
    )

    useful_capitalized_tokens = [
        token
        for token in capitalized_tokens
        if token not in QUESTION_WORDS
    ]

    return len(useful_capitalized_tokens) > 0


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


def _remove_nested_results(count_result: dict[str, Any]) -> dict[str, Any]:
    """
    Evita duplicar results dentro de count y fuera de count.

    Antes:
    - count.results
    - results

    Ahora:
    - count solo contiene conteos y auditoría.
    - results contiene evidencias.
    """
    clean_count = dict(count_result)
    clean_count.pop("results", None)
    return clean_count


def _normalize_textual_result(row: dict[str, Any]) -> dict[str, Any]:
    inicio = _to_float_or_none(row.get("inicio_segundo"))
    fin = _to_float_or_none(row.get("fin_segundo"))

    return {
        "segmento_id": row.get("segmento_id"),
        "video_id": row.get("video_id"),
        "video_nombre": row.get("video_nombre"),
        "video_url": row.get("video_url"),
        "programa": row.get("programa"),
        "categoria": row.get("categoria"),
        "origen": row.get("origen"),
        "bloque_id": row.get("bloque_id"),
        "bloque_titulo": row.get("bloque_titulo"),
        "timestamp": _format_timestamp(inicio),
        "timestamp_seconds": inicio,
        "inicio_segundo": inicio,
        "fin_segundo": fin,
        "contexto": row.get("contexto"),
        "evidence": row.get("contexto"),
        "scores": {
            "exact_word_score": _to_float_or_none(row.get("exact_word_score")),
            "exact_phrase_score": _to_float_or_none(row.get("exact_phrase_score")),
            "lexical_score": _to_float_or_none(row.get("lexical_score")),
            "all_terms_score": _to_float_or_none(row.get("all_terms_score")),
            "trigram_score": _to_float_or_none(row.get("trigram_score")),
        },
        "source": "text_segment",
        "confidence": "alta"
        if _to_float_or_none(row.get("exact_word_score")) == 1
        or _to_float_or_none(row.get("exact_phrase_score")) == 1
        else "media",
    }


def _build_textual_answer(
    query: str,
    target: str,
    search_query: str,
    limit: int,
    reason: str,
) -> dict[str, Any]:
    """
    Responde preguntas tipo:
    - ¿Qué se dijo sobre Keiko?
    - ¿Qué se mencionó sobre Chifa Gates?
    - ¿Qué dijo X?
    - ¿Qué frase exacta dijo X?

    Usa solo transcripción textual.
    No usa visual_search.
    No usa búsqueda híbrida visual.
    """
    count_result = count_text_mentions(search_query)
    raw_results = search_text_segments(search_query, limit=limit)

    results = [
        _normalize_textual_result(row)
        for row in raw_results
    ]

    video_count = _to_int(count_result.get("video_count"))
    segment_count = _to_int(count_result.get("segment_count"))

    if video_count > 0:
        answer = (
            f"Se encontraron menciones textuales sobre '{target}' en "
            f"{video_count} video(s) y {segment_count} segmento(s). "
            f"Se devuelven {len(results)} evidencia(s) textuales ordenadas por relevancia."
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
        "route": "textual_search_segments",
        "answer": answer,
        "confidence": confidence,
        "count": count_result,
        "result_count": len(results),
        "video_count": video_count,
        "segment_count": segment_count,
        "results": results,
        "reason": reason,
        "limitations": [
            "Esta ruta usa solo transcripción textual.",
            "No incluye frames visuales ni evidencia visual.",
            "Para conteos exactos se usa count_text_mentions sobre PostgreSQL.",
        ],
    }


def classify_query(query: str) -> dict[str, Any]:
    """
    Clasifica la intención de la consulta.

    Tipos:
    - count_entity
    - count_text
    - count_visual
    - textual_search
    - general_search
    """
    query = query.strip()
    normalized_query = normalize_text(query)

    quoted_text = _extract_quoted_text(query)

    is_count = _contains_any(normalized_query, COUNT_PATTERNS)
    has_visual_signal = _contains_any(normalized_query, VISUAL_PATTERNS)
    has_text_signal = _contains_any(normalized_query, TEXT_PATTERNS)

    if quoted_text:
        target = quoted_text
    else:
        target = _clean_target_text(query)

    if not target:
        target = query

    entity_results = search_entities(target, limit=3)
    is_named_entity = _looks_like_named_entity(query, target)

    # ─────────────────────────────
    # CONTEOS
    # ─────────────────────────────
    if is_count:
        if quoted_text:
            return {
                "intent": "count_text",
                "route": "count_text_mentions",
                "target": quoted_text,
                "search_query": quoted_text,
                "reason": "La consulta contiene texto entre comillas; se trata como frase textual exacta.",
            }

        # Prioridad 1:
        # Si la consulta tiene señal visual y el objetivo NO parece entidad nombrada,
        # debe ir a conteo visual aunque exista como TAG_ENTITY.
        #
        # Ejemplo:
        # - ¿En cuántos videos aparece una motocicleta? -> count_visual
        if has_visual_signal and not is_named_entity:
            return {
                "intent": "count_visual",
                "route": "count_visual_mentions",
                "target": target,
                "search_query": target,
                "reason": "La consulta usa señales visuales como aparece/se ve/sale y el objetivo no parece entidad nombrada.",
            }

        # Prioridad 2:
        # Si la consulta tiene señal textual y el objetivo NO parece entidad nombrada,
        # debe ir a conteo textual aunque exista como TAG_ENTITY.
        #
        # Ejemplo:
        # - ¿En cuántos videos se menciona extorsión? -> count_text
        if has_text_signal and not is_named_entity:
            return {
                "intent": "count_text",
                "route": "count_text_mentions",
                "target": target,
                "search_query": target,
                "reason": "La consulta usa señales textuales como menciona/dijo/frase y el objetivo no parece entidad nombrada.",
            }

        # Prioridad 3:
        # Si el objetivo sí parece entidad nombrada o coincide con entidades,
        # usamos conteo combinado entity/text.
        #
        # Ejemplos:
        # - Colorado -> entity
        # - Chamaco -> entity
        # - Keiko -> entity_or_text, luego combined_count decide text
        # - Chifa Gates -> entity_or_text
        if entity_results or is_named_entity:
            return {
                "intent": "count_entity",
                "route": "count_entity_or_text_mentions",
                "target": target,
                "search_query": target,
                "reason": "El objetivo coincide con una entidad, alias o caso indexado, o parece una entidad nombrada.",
            }

        # Prioridad 4:
        # Si no hay entidad, pero sí señal textual, conteo textual.
        if has_text_signal:
            return {
                "intent": "count_text",
                "route": "count_text_mentions",
                "target": target,
                "search_query": target,
                "reason": "La consulta usa señales textuales como menciona/dijo/frase.",
            }

        # Prioridad 5:
        # Si no hay entidad, pero sí señal visual, conteo visual.
        if has_visual_signal:
            return {
                "intent": "count_visual",
                "route": "count_visual_mentions",
                "target": target,
                "search_query": target,
                "reason": "La consulta usa señales visuales como aparece/se ve/sale.",
            }

        return {
            "intent": "count_text",
            "route": "count_text_mentions",
            "target": target,
            "search_query": target,
            "reason": "No se detectó entidad ni señal visual clara; se usa conteo textual por defecto.",
        }

    # ─────────────────────────────
    # BÚSQUEDAS TEXTUALES
    # ─────────────────────────────
    if quoted_text:
        return {
            "intent": "textual_search",
            "route": "textual_search_segments",
            "target": quoted_text,
            "search_query": quoted_text,
            "reason": "La consulta contiene texto entre comillas; se busca en transcripción textual.",
        }

    if has_text_signal:
        return {
            "intent": "textual_search",
            "route": "textual_search_segments",
            "target": target,
            "search_query": target,
            "reason": "La consulta pregunta qué se dijo/mencionó/comentó; se usa solo transcripción textual.",
        }

    # ─────────────────────────────
    # BÚSQUEDAS GENERALES / VISUALES / HÍBRIDAS
    # ─────────────────────────────
    if has_visual_signal:
        return {
            "intent": "general_search",
            "route": "answer_builder",
            "target": target,
            "search_query": target,
            "reason": "La consulta usa señales visuales; se usa búsqueda híbrida textual/visual/semántica.",
        }

    if entity_results and is_named_entity:
        return {
            "intent": "general_search",
            "route": "answer_builder",
            "target": target,
            "search_query": target,
            "reason": "La consulta no pide conteo, pero el objetivo coincide con una entidad/caso.",
        }

    return {
        "intent": "general_search",
        "route": "answer_builder",
        "target": query,
        "search_query": query,
        "reason": "La consulta no parece pedir un conteo exacto ni una ruta textual específica.",
    }


def route_query(query: str, limit: int = 5) -> dict[str, Any]:
    """
    Ejecuta la ruta correcta según la intención.

    Para conteos exactos usa SQL.
    Para preguntas de texto usa search_text_segments.
    Para búsquedas generales usa answer_builder.
    """
    classification = classify_query(query)

    intent = classification["intent"]
    route = classification["route"]
    target = classification["target"]
    search_query = classification.get("search_query", target)

    if intent == "count_entity":
        count_result = count_entity_or_text_mentions(
            query=search_query,
            limit=limit,
        )

        selected_source = count_result["selected_source"]
        video_count = count_result["video_count"]

        if selected_source == "text":
            answer = (
                f"'{target}' aparece o se menciona en {video_count} video(s). "
                f"El conteo principal se tomó desde la transcripción textual porque "
                f"encontró más videos que el índice de entidades."
            )
        else:
            answer = (
                f"'{target}' aparece en {video_count} video(s) "
                f"según el índice de entidades."
            )

        return {
            "query": query,
            "target": target,
            "search_query": search_query,
            "intent": intent,
            "route": "count_entity_or_text_mentions",
            "answer": answer,
            "confidence": "alta" if video_count > 0 else "baja",
            "count": _remove_nested_results(count_result),
            "results": count_result["results"],
            "reason": classification["reason"],
        }

    if intent == "count_text":
        count_result = count_text_mentions(search_query)

        return {
            "query": query,
            "target": target,
            "search_query": search_query,
            "intent": intent,
            "route": route,
            "answer": (
                f"'{target}' se menciona en {count_result['video_count']} video(s) "
                f"y {count_result['segment_count']} segmento(s) textuales."
            ),
            "confidence": "alta" if count_result["video_count"] > 0 else "baja",
            "count": count_result,
            "results": [],
            "reason": classification["reason"],
        }

    if intent == "count_visual":
        count_result = count_visual_mentions(search_query)

        return {
            "query": query,
            "target": target,
            "search_query": search_query,
            "intent": intent,
            "route": route,
            "answer": (
                f"'{target}' aparece visualmente en {count_result['video_count']} video(s) "
                f"y {count_result['frame_count']} frame(s), según el JSON visual indexado."
            ),
            "confidence": "media" if count_result["video_count"] > 0 else "baja",
            "count": count_result,
            "results": [],
            "reason": classification["reason"],
            "limitations": [
                "Este conteo depende del JSON visual disponible.",
                "No equivale a detección exhaustiva sobre video crudo.",
            ],
        }

    if intent == "textual_search":
        return build_textual_answer(
            query=query,
            target=target,
            search_query=search_query,
            limit=limit,
            reason=classification["reason"],
        )

    answer = build_answer(
        query=search_query,
        limit=limit,
        display_query=query,
    )

    return {
        **answer,
        "target": target,
        "search_query": search_query,
        "intent": intent,
        "route": route,
        "reason": classification["reason"],
    }