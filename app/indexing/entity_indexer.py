import re
from typing import Any

from app.db.postgres import get_postgres_connection
from app.normalization.text_cleaner import normalize_text

NAME_TOKEN = r"[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñ]+"

ALIAS_PATTERN = re.compile(
    rf"(?P<canonical>{NAME_TOKEN}(?:\s+{NAME_TOKEN}){{1,4}})"
    rf"\s*,?\s+(?i:alias)\s+"
    rf"(?P<alias>{NAME_TOKEN}(?:\s+{NAME_TOKEN}){{0,3}})"
)


def upsert_entity(
    cur,
    canonical_name: str,
    entity_type: str,
) -> int:
    normalized_name = normalize_text(canonical_name)

    cur.execute(
        """
        INSERT INTO entity (
            canonical_name,
            entity_type,
            normalized_name
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (normalized_name, entity_type)
        DO UPDATE SET
            canonical_name = EXCLUDED.canonical_name
        RETURNING entity_id;
        """,
        (
            canonical_name,
            entity_type,
            normalized_name,
        ),
    )

    row = cur.fetchone()
    return int(row["entity_id"])


def upsert_alias(
    cur,
    entity_id: int,
    alias_text: str,
) -> None:
    alias_normalized = normalize_text(alias_text)

    cur.execute(
        """
        INSERT INTO entity_alias (
            entity_id,
            alias_text,
            alias_normalized
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (entity_id, alias_normalized)
        DO UPDATE SET
            alias_text = EXCLUDED.alias_text;
        """,
        (
            entity_id,
            alias_text,
            alias_normalized,
        ),
    )


def insert_entity_mention(
    cur,
    entity_id: int,
    video_id: str,
    source_type: str,
    source_pk: str,
    mention_text: str,
    confidence: float,
) -> None:
    cur.execute(
        """
        INSERT INTO entity_mention (
            entity_id,
            video_id,
            source_type,
            source_pk,
            mention_text,
            confidence
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING;
        """,
        (
            entity_id,
            video_id,
            source_type,
            source_pk,
            mention_text,
            confidence,
        ),
    )


def index_entities_from_tags_bulk(cur) -> dict[str, int]:
    """
    Indexa entidades desde tags en modo masivo.

    Corrige duplicados por tag_normalized antes de insertar en entity.
    Esto evita:
    ON CONFLICT DO UPDATE command cannot affect row a second time
    """

    # 1. Entidades únicas desde tags normalizados.
    # Si varios tag_text comparten el mismo tag_normalized,
    # elegimos un canonical_name representativo de forma determinística.
    cur.execute(
        """
        WITH tag_candidates AS (
            SELECT
                t.tag_normalized,
                (
                    array_agg(
                        t.tag_text
                        ORDER BY length(t.tag_text) DESC, t.tag_text ASC
                    )
                )[1] AS canonical_name
            FROM tag t
            WHERE t.tag_normalized IS NOT NULL
              AND length(t.tag_normalized) >= 3
            GROUP BY t.tag_normalized
        )
        INSERT INTO entity (
            canonical_name,
            entity_type,
            normalized_name
        )
        SELECT
            tc.canonical_name,
            'TAG_ENTITY' AS entity_type,
            tc.tag_normalized AS normalized_name
        FROM tag_candidates tc
        ON CONFLICT (normalized_name, entity_type)
        DO UPDATE SET
            canonical_name = EXCLUDED.canonical_name;
        """
    )

    tag_entities_inserted_or_updated = cur.rowcount

    # 2. Alias únicos desde tags.
    # También deduplicamos por entity_id + alias_normalized.
    cur.execute(
        """
        WITH alias_candidates AS (
            SELECT
                e.entity_id,
                t.tag_normalized AS alias_normalized,
                (
                    array_agg(
                        t.tag_text
                        ORDER BY length(t.tag_text) DESC, t.tag_text ASC
                    )
                )[1] AS alias_text
            FROM tag t
            JOIN entity e
                ON e.normalized_name = t.tag_normalized
               AND e.entity_type = 'TAG_ENTITY'
            WHERE t.tag_normalized IS NOT NULL
              AND length(t.tag_normalized) >= 3
            GROUP BY
                e.entity_id,
                t.tag_normalized
        )
        INSERT INTO entity_alias (
            entity_id,
            alias_text,
            alias_normalized
        )
        SELECT
            ac.entity_id,
            ac.alias_text,
            ac.alias_normalized
        FROM alias_candidates ac
        ON CONFLICT (entity_id, alias_normalized)
        DO UPDATE SET
            alias_text = EXCLUDED.alias_text;
        """
    )

    tag_aliases_inserted_or_updated = cur.rowcount

    # 3. Menciones desde tag_assignment.
    # Aquí sí usamos DISTINCT para evitar duplicados exactos.
    cur.execute(
        """
        INSERT INTO entity_mention (
            entity_id,
            video_id,
            source_type,
            source_pk,
            mention_text,
            confidence
        )
        SELECT DISTINCT
            e.entity_id,
            ta.video_id,
            ta.source_type,
            ta.source_pk,
            t.tag_text AS mention_text,
            0.60 AS confidence
        FROM tag_assignment ta
        JOIN tag t
            ON t.tag_id = ta.tag_id
        JOIN entity e
            ON e.normalized_name = t.tag_normalized
           AND e.entity_type = 'TAG_ENTITY'
        WHERE t.tag_normalized IS NOT NULL
          AND length(t.tag_normalized) >= 3
        ON CONFLICT DO NOTHING;
        """
    )

    tag_mentions_inserted = cur.rowcount

    return {
        "tag_entities_inserted_or_updated": tag_entities_inserted_or_updated,
        "tag_aliases_inserted_or_updated": tag_aliases_inserted_or_updated,
        "tag_mentions_inserted": tag_mentions_inserted,
    }


def extract_aliases_from_text(contexto: str) -> list[dict[str, str]]:
    """
    Extrae patrones genéricos del tipo:
    - José Maneiro, alias Chamaco
    - José Guzmán, alias Colorado

    No usa nombres hardcodeados.
    """
    matches: list[dict[str, str]] = []

    if not contexto:
        return matches

    for match in ALIAS_PATTERN.finditer(contexto):
        canonical = match.group("canonical").strip(" ,.")
        alias = match.group("alias").strip(" ,.")

        if canonical and alias:
            matches.append(
                {
                    "canonical": canonical,
                    "alias": alias,
                }
            )

    return matches


def index_alias_entities_from_segments(cur) -> int:
    """
    Extrae entidades de segmentos con patrón:
    'Nombre Apellido, alias Alias'

    No hardcodea personas.
    """

    cur.execute(
        """
        SELECT
            segmento_id,
            video_id,
            contexto
        FROM segmento_textual
        WHERE contexto ILIKE '%alias%';
        """
    )

    rows = cur.fetchall()
    inserted_mentions = 0

    for row in rows:
        aliases = extract_aliases_from_text(row["contexto"])

        for alias_item in aliases:
            canonical = alias_item["canonical"]
            alias = alias_item["alias"]

            entity_id = upsert_entity(
                cur=cur,
                canonical_name=canonical,
                entity_type="PERSON",
            )

            upsert_alias(
                cur=cur,
                entity_id=entity_id,
                alias_text=canonical,
            )

            upsert_alias(
                cur=cur,
                entity_id=entity_id,
                alias_text=alias,
            )

            insert_entity_mention(
                cur=cur,
                entity_id=entity_id,
                video_id=row["video_id"],
                source_type="segmento",
                source_pk=str(row["segmento_id"]),
                mention_text=canonical,
                confidence=0.95,
            )

            insert_entity_mention(
                cur=cur,
                entity_id=entity_id,
                video_id=row["video_id"],
                source_type="segmento",
                source_pk=str(row["segmento_id"]),
                mention_text=alias,
                confidence=0.95,
            )

            inserted_mentions += 2

    return inserted_mentions


def rebuild_entity_index() -> dict[str, Any]:
    """
    Reconstruye índice de entidades desde:
    - tags
    - segmentos con patrón alias

    No borra datos automáticamente.
    Si quieres reconstrucción limpia, trunca antes las tablas entity_*.
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            # Evita que una consulta se quede colgada indefinidamente.
            cur.execute("SET LOCAL statement_timeout = '120s';")

            tag_stats = index_entities_from_tags_bulk(cur)
            alias_mentions = index_alias_entities_from_segments(cur)

        conn.commit()

    return {
        "status": "success",
        **tag_stats,
        "alias_mentions_indexed": alias_mentions,
    }