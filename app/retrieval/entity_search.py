from typing import Any

from app.db.postgres import get_postgres_connection
from app.normalization.text_cleaner import normalize_text


def search_entities(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Busca entidades por coincidencia exacta normalizada o alias exacto.

    Regla:
    - Entity search debe ser de alta precisión.
    - No usa ILIKE parcial.
    - Evita falsos positivos como:
      Colorado -> objetos colorados
    """
    normalized_query = normalize_text(query)

    if not normalized_query:
        return []

    sql = """
    WITH raw_matches AS (
        SELECT
            e.entity_id,
            e.canonical_name,
            e.entity_type,
            1.00 AS match_score
        FROM entity e
        WHERE e.normalized_name = %s

        UNION ALL

        SELECT
            e.entity_id,
            e.canonical_name,
            e.entity_type,
            CASE
                WHEN e.entity_type = 'PERSON' THEN 0.99
                ELSE 0.95
            END AS match_score
        FROM entity e
        JOIN entity_alias ea
            ON ea.entity_id = e.entity_id
        WHERE ea.alias_normalized = %s
    ),
    matched_entities AS (
        SELECT
            entity_id,
            canonical_name,
            entity_type,
            MAX(match_score) AS match_score
        FROM raw_matches
        GROUP BY
            entity_id,
            canonical_name,
            entity_type
    )
    SELECT
        me.entity_id,
        me.canonical_name,
        me.entity_type,
        CASE
            WHEN me.entity_type = 'PERSON' THEN 3
            WHEN me.entity_type = 'TAG_ENTITY' THEN 2
            ELSE 1
        END AS entity_priority,
        me.match_score,

        em.video_id,
        em.source_type,
        em.source_pk,
        em.mention_text,
        em.confidence,

        v.video_nombre,
        v.video_url,
        v.programa,
        v.categoria,
        v.origen,

        s.segmento_id,
        s.inicio_segundo,
        s.fin_segundo,
        s.contexto,

        b.bloque_id,
        b.bloque_titulo,

        f.frame_pk,
        f.frame_id,
        f.frame_segundo,
        f.description

    FROM matched_entities me
    JOIN entity_mention em
        ON em.entity_id = me.entity_id
    JOIN video v
        ON v.video_id = em.video_id

    LEFT JOIN segmento_textual s
        ON em.source_type = 'segmento'
       AND s.segmento_id::text = em.source_pk

    LEFT JOIN bloque b
        ON (
            em.source_type = 'bloque'
            AND b.bloque_id::text = em.source_pk
        )
        OR (
            em.source_type = 'segmento'
            AND s.bloque_id = b.bloque_id
        )

    LEFT JOIN frame_visual f
        ON em.source_type = 'frame'
       AND f.frame_pk::text = em.source_pk

    ORDER BY
        entity_priority DESC,
        me.match_score DESC,
        em.confidence DESC,
        em.video_id ASC,
        em.source_type ASC,
        em.source_pk ASC
    LIMIT %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    normalized_query,
                    normalized_query,
                    limit,
                ),
            )
            return list(cur.fetchall())


def count_entity_mentions(query: str) -> dict[str, Any]:
    """
    Cuenta en cuántos videos aparece una entidad o alias exacto.
    """
    normalized_query = normalize_text(query)

    if not normalized_query:
        return {
            "query": query,
            "normalized_query": normalized_query,
            "video_count": 0,
            "mention_count": 0,
        }

    sql = """
    WITH raw_matches AS (
        SELECT e.entity_id
        FROM entity e
        WHERE e.normalized_name = %s

        UNION

        SELECT e.entity_id
        FROM entity e
        JOIN entity_alias ea
            ON ea.entity_id = e.entity_id
        WHERE ea.alias_normalized = %s
    )
    SELECT
        COUNT(DISTINCT em.video_id) AS video_count,
        COUNT(*) AS mention_count
    FROM entity_mention em
    JOIN raw_matches rm
        ON rm.entity_id = em.entity_id;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    normalized_query,
                    normalized_query,
                ),
            )
            row = cur.fetchone()

    return {
        "query": query,
        "normalized_query": normalized_query,
        "video_count": row["video_count"],
        "mention_count": row["mention_count"],
    }