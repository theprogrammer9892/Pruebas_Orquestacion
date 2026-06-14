from typing import Any

from app.core.config import settings
from app.db.postgres import get_postgres_connection
from app.normalization.text_cleaner import normalize_text


def search_visual_frames(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Busca en frames visuales ya descritos en el JSON visual.

    Importante:
    - No analiza el video crudo.
    - Busca sobre description_normalizada y tags.
    - El threshold trigram viene desde settings.
    """
    normalized_query = normalize_text(query)

    if not normalized_query:
        return []

    like_query = f"%{normalized_query}%"

    sql = """
    WITH q AS (
        SELECT websearch_to_tsquery('spanish', %s) AS tsq
    )
    SELECT
        f.frame_pk,
        f.video_id,
        v.video_nombre,
        v.video_url,
        v.programa,
        v.categoria,
        v.origen,
        f.frame_id,
        f.frame_segundo,
        f.description,
        f.tags,

        CASE
            WHEN to_tsvector('spanish', coalesce(f.description_normalizada, '')) @@ q.tsq
            THEN ts_rank_cd(
                to_tsvector('spanish', coalesce(f.description_normalizada, '')),
                q.tsq
            )
            ELSE 0
        END AS lexical_score,

        similarity(f.description_normalizada, %s) AS trigram_score

    FROM frame_visual f
    JOIN video v
        ON v.video_id = f.video_id
    CROSS JOIN q
    WHERE
        to_tsvector('spanish', coalesce(f.description_normalizada, '')) @@ q.tsq
        OR f.description_normalizada ILIKE %s
        OR f.tags::text ILIKE %s
        OR similarity(f.description_normalizada, %s) > %s
    ORDER BY
        lexical_score DESC,
        trigram_score DESC,
        f.video_id ASC,
        f.frame_segundo ASC
    LIMIT %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    normalized_query,
                    normalized_query,
                    like_query,
                    like_query,
                    normalized_query,
                    settings.VISUAL_TRIGRAM_THRESHOLD,
                    limit,
                ),
            )
            return list(cur.fetchall())


def count_visual_mentions(query: str) -> dict[str, Any]:
    """
    Cuenta en cuántos videos y frames aparece algo según el índice visual.

    Advertencia:
    Esto cuenta apariciones en el JSON visual disponible.
    No prueba exhaustivamente el video crudo.
    """
    normalized_query = normalize_text(query)

    if not normalized_query:
        return {
            "query": query,
            "normalized_query": normalized_query,
            "video_count": 0,
            "frame_count": 0,
        }

    like_query = f"%{normalized_query}%"

    sql = """
    WITH q AS (
        SELECT websearch_to_tsquery('spanish', %s) AS tsq
    )
    SELECT
        COUNT(DISTINCT f.video_id) AS video_count,
        COUNT(*) AS frame_count
    FROM frame_visual f
    CROSS JOIN q
    WHERE
        to_tsvector('spanish', coalesce(f.description_normalizada, '')) @@ q.tsq
        OR f.description_normalizada ILIKE %s
        OR f.tags::text ILIKE %s
        OR similarity(f.description_normalizada, %s) > %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    normalized_query,
                    like_query,
                    like_query,
                    normalized_query,
                    settings.VISUAL_TRIGRAM_THRESHOLD,
                ),
            )
            row = cur.fetchone()

    return {
        "query": query,
        "normalized_query": normalized_query,
        "video_count": row["video_count"],
        "frame_count": row["frame_count"],
    }