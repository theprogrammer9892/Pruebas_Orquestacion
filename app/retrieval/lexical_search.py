import re
from typing import Any

from app.core.config import settings
from app.db.postgres import get_postgres_connection
from app.normalization.text_cleaner import normalize_text


def _get_query_tokens(normalized_query: str) -> list[str]:
    """
    Divide la query normalizada en tokens útiles.

    El tamaño mínimo del token viene desde configuración.
    Esto evita que palabras demasiado cortas generen ruido.
    """
    return [
        token
        for token in normalized_query.split()
        if len(token) >= settings.MIN_QUERY_TOKEN_LENGTH
    ]


def _get_trigram_threshold(normalized_query: str) -> float:
    """
    Calcula el umbral dinámico de pg_trgm según longitud de query.

    Motivo:
    - Queries cortas como 'Chamaco', 'Keiko', 'Chao' pueden producir falsos positivos.
    - Para queries cortas usamos un umbral más alto.
    - Para queries largas permitimos umbral más bajo porque hay más contexto.
    """
    query_length = len(normalized_query)

    if query_length < settings.TEXT_TRIGRAM_SHORT_QUERY_MAX_LENGTH:
        return settings.TEXT_TRIGRAM_SHORT_QUERY_THRESHOLD

    if query_length < settings.TEXT_TRIGRAM_MEDIUM_QUERY_MAX_LENGTH:
        return settings.TEXT_TRIGRAM_MEDIUM_QUERY_THRESHOLD

    return settings.TEXT_TRIGRAM_LONG_QUERY_THRESHOLD


def _build_exact_word_pattern(normalized_query: str) -> str:
    """
    Construye un patrón regex estricto para conteos y búsquedas exactas.

    Ejemplos:
    - 'colorado' cuenta 'alias colorado', pero no cuenta 'color'.
    - 'keiko' cuenta 'keiko fujimori'.
    - 'chifa gates' cuenta la frase completa con espacios variables.
    """
    normalized_query = normalize_text(normalized_query).strip()

    if not normalized_query:
        return ""

    terms = [
        re.escape(term)
        for term in normalized_query.split()
        if term
    ]

    if not terms:
        return ""

    phrase_pattern = r"[[:space:]]+".join(terms)

    return rf"(^|[^a-z0-9áéíóúñ]){phrase_pattern}([^a-z0-9áéíóúñ]|$)"


def search_text_segments(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Busca segmentos textuales en PostgreSQL.

    Orden de prioridad:
    1. Coincidencia exacta por palabra/frase.
    2. Coincidencia exacta normalizada por substring.
    3. Full-text search.
    4. Coincidencia de todos los términos relevantes.
    5. Similaridad trigram controlada por umbral configurable.

    Regla importante:
    - Si la consulta es de una sola palabra, NO se usa full-text/trigram como filtro
      principal, para evitar falsos positivos como:
        'colorado' -> 'color'
    """
    normalized_query = normalize_text(query).strip()

    if not normalized_query:
        return []

    tokens = _get_query_tokens(normalized_query)
    like_query = f"%{normalized_query}%"
    trigram_threshold = _get_trigram_threshold(normalized_query)
    exact_word_pattern = _build_exact_word_pattern(normalized_query)

    is_single_word_query = len(normalized_query.split()) == 1

    sql = """
    WITH q AS (
        SELECT websearch_to_tsquery('spanish', %s) AS tsq
    ),
    terms AS (
        SELECT %s::text[] AS tokens
    )
    SELECT
        s.segmento_id,
        s.video_id,
        v.video_nombre,
        v.video_url,
        v.programa,
        v.categoria,
        v.origen,
        b.bloque_id,
        b.bloque_titulo,
        s.inicio_segundo,
        s.fin_segundo,
        s.contexto,

        CASE
            WHEN coalesce(s.contexto_normalizado, '') ~ %s
            THEN 1
            ELSE 0
        END AS exact_word_score,

        CASE
            WHEN coalesce(s.contexto_normalizado, '') ILIKE %s
            THEN 1
            ELSE 0
        END AS exact_phrase_score,

        CASE
            WHEN to_tsvector('spanish', coalesce(s.contexto_normalizado, '')) @@ q.tsq
            THEN ts_rank_cd(
                to_tsvector('spanish', coalesce(s.contexto_normalizado, '')),
                q.tsq
            )
            ELSE 0
        END AS lexical_score,

        CASE
            WHEN cardinality(terms.tokens) > 0
             AND NOT EXISTS (
                SELECT 1
                FROM unnest(terms.tokens) AS token
                WHERE coalesce(s.contexto_normalizado, '') NOT ILIKE '%%' || token || '%%'
             )
            THEN 1
            ELSE 0
        END AS all_terms_score,

        similarity(coalesce(s.contexto_normalizado, ''), %s) AS trigram_score

    FROM segmento_textual s
    JOIN video v
        ON v.video_id = s.video_id
    LEFT JOIN bloque b
        ON b.bloque_id = s.bloque_id
    CROSS JOIN q
    CROSS JOIN terms
    WHERE
        (
            %s::boolean = TRUE
            AND (
                coalesce(s.contexto_normalizado, '') ~ %s
                OR coalesce(s.contexto_normalizado, '') ILIKE %s
            )
        )
        OR
        (
            %s::boolean = FALSE
            AND (
                coalesce(s.contexto_normalizado, '') ~ %s
                OR coalesce(s.contexto_normalizado, '') ILIKE %s
                OR to_tsvector('spanish', coalesce(s.contexto_normalizado, '')) @@ q.tsq
                OR (
                    cardinality(terms.tokens) > 0
                    AND NOT EXISTS (
                        SELECT 1
                        FROM unnest(terms.tokens) AS token
                        WHERE coalesce(s.contexto_normalizado, '') NOT ILIKE '%%' || token || '%%'
                    )
                )
                OR similarity(coalesce(s.contexto_normalizado, ''), %s) >= %s
            )
        )
    ORDER BY
        exact_word_score DESC,
        exact_phrase_score DESC,
        lexical_score DESC,
        all_terms_score DESC,
        trigram_score DESC,
        s.video_id ASC,
        s.inicio_segundo ASC
    LIMIT %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    normalized_query,
                    tokens,
                    exact_word_pattern,
                    like_query,
                    normalized_query,
                    is_single_word_query,
                    exact_word_pattern,
                    like_query,
                    is_single_word_query,
                    exact_word_pattern,
                    like_query,
                    normalized_query,
                    trigram_threshold,
                    limit,
                ),
            )
            return list(cur.fetchall())


def count_text_mentions(query: str) -> dict[str, Any]:
    """
    Cuenta menciones textuales exactas en segmentos.

    Importante:
    - No usa trigram.
    - No usa full-text search.
    - No usa similitud.
    - No debe contar 'color' como si fuera 'colorado'.
    """
    normalized_query = normalize_text(query).strip()

    if not normalized_query:
        return {
            "query": query,
            "normalized_query": normalized_query,
            "video_count": 0,
            "segment_count": 0,
        }

    exact_word_pattern = _build_exact_word_pattern(normalized_query)

    sql = """
    SELECT
        COUNT(DISTINCT s.video_id) AS video_count,
        COUNT(*) AS segment_count
    FROM segmento_textual s
    WHERE coalesce(s.contexto_normalizado, '') ~ %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (exact_word_pattern,))
            row = cur.fetchone()

    return {
        "query": query,
        "normalized_query": normalized_query,
        "video_count": int(row["video_count"] or 0),
        "segment_count": int(row["segment_count"] or 0),
    }