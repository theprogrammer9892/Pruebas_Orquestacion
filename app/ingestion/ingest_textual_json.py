from pathlib import Path
from typing import Any

from psycopg.types.json import Jsonb

from app.db.postgres import get_postgres_connection
from app.ingestion.file_registry import (
    get_file_hash,
    mark_file_error,
    mark_file_success,
    register_file_processing,
    was_file_ingested,
)
from app.normalization.text_cleaner import normalize_tag, normalize_text
from app.utils.json_loader import load_json_file


TEXTUAL_FILE_TYPE = "textual_json"


def as_list(payload: Any) -> list[dict[str, Any]]:
    """
    Permite procesar un JSON individual o una lista de JSONs.
    """
    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        return [payload]

    raise ValueError("El JSON textual debe ser un objeto o una lista de objetos.")


def extract_video_id(video_payload: dict[str, Any]) -> str:
    video_id = (
        video_payload.get("id")
        or video_payload.get("video_id")
        or video_payload.get("video_name")
        or video_payload.get("video_nombre")
    )

    if not video_id:
        raise ValueError("No se encontró video_id/id/video_name/video_nombre en JSON textual.")

    return str(video_id)


def upsert_video(cur, video_payload: dict[str, Any]) -> str:
    video_id = extract_video_id(video_payload)

    video_nombre = (
        video_payload.get("video_nombre")
        or video_payload.get("video_name")
        or video_id
    )

    cur.execute(
        """
        INSERT INTO video (
            video_id,
            video_nombre,
            video_url,
            categoria,
            origen,
            programa,
            updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, now())
        ON CONFLICT (video_id)
        DO UPDATE SET
            video_nombre = EXCLUDED.video_nombre,
            video_url = EXCLUDED.video_url,
            categoria = EXCLUDED.categoria,
            origen = EXCLUDED.origen,
            programa = EXCLUDED.programa,
            updated_at = now();
        """,
        (
            video_id,
            video_nombre,
            video_payload.get("video_url"),
            video_payload.get("categoria"),
            video_payload.get("origen"),
            video_payload.get("programa"),
        ),
    )

    return video_id


def insert_tag_if_needed(cur, tag_text: str) -> int:
    tag_normalized = normalize_tag(tag_text)

    cur.execute(
        """
        INSERT INTO tag (tag_text, tag_normalized)
        VALUES (%s, %s)
        ON CONFLICT (tag_text)
        DO UPDATE SET tag_normalized = EXCLUDED.tag_normalized
        RETURNING tag_id;
        """,
        (tag_text, tag_normalized),
    )

    row = cur.fetchone()
    return int(row["tag_id"])


def assign_tag(
    cur,
    tag_id: int,
    video_id: str,
    source_type: str,
    source_pk: str,
) -> None:
    cur.execute(
        """
        INSERT INTO tag_assignment (
            tag_id,
            video_id,
            source_type,
            source_pk
        )
        VALUES (%s, %s, %s, %s);
        """,
        (tag_id, video_id, source_type, source_pk),
    )


def insert_bloque(
    cur,
    video_id: str,
    bloque_payload: dict[str, Any],
) -> int:
    tags = bloque_payload.get("tags") or []

    cur.execute(
        """
        INSERT INTO bloque (
            video_id,
            bloque_titulo,
            inicio_segundo,
            fin_segundo,
            tags
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING bloque_id;
        """,
        (
            video_id,
            bloque_payload.get("bloque") or "SIN_TITULO",
            bloque_payload.get("inicio_segundo"),
            bloque_payload.get("fin_segundo"),
            Jsonb(tags),
        ),
    )

    row = cur.fetchone()
    bloque_id = int(row["bloque_id"])

    for tag_text in tags:
        tag_id = insert_tag_if_needed(cur, str(tag_text))
        assign_tag(
            cur=cur,
            tag_id=tag_id,
            video_id=video_id,
            source_type="bloque",
            source_pk=str(bloque_id),
        )

    return bloque_id


def insert_segmento(
    cur,
    video_id: str,
    bloque_id: int,
    segmento_payload: dict[str, Any],
) -> int:
    contexto = segmento_payload.get("contexto")

    if not contexto:
        return -1

    cur.execute(
        """
        INSERT INTO segmento_textual (
            video_id,
            bloque_id,
            segmento_original_id,
            inicio_segundo,
            fin_segundo,
            contexto,
            contexto_normalizado
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING segmento_id;
        """,
        (
            video_id,
            bloque_id,
            segmento_payload.get("id"),
            segmento_payload.get("inicio_segundo"),
            segmento_payload.get("fin_segundo"),
            contexto,
            normalize_text(contexto),
        ),
    )

    row = cur.fetchone()
    return int(row["segmento_id"])


def ingest_textual_video(cur, video_payload: dict[str, Any]) -> None:
    video_id = upsert_video(cur, video_payload)

    bloques = video_payload.get("bloques") or []

    for bloque_payload in bloques:
        bloque_id = insert_bloque(cur, video_id, bloque_payload)

        segmentos = bloque_payload.get("segmentos") or []

        for segmento_payload in segmentos:
            insert_segmento(
                cur=cur,
                video_id=video_id,
                bloque_id=bloque_id,
                segmento_payload=segmento_payload,
            )


def ingest_textual_json_file(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    file_hash = get_file_hash(path)

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            if was_file_ingested(cur, file_hash, TEXTUAL_FILE_TYPE):
                return {
                    "status": "skipped",
                    "reason": "file already ingested",
                    "file_path": str(path),
                    "file_hash": file_hash,
                }

            register_file_processing(cur, path, TEXTUAL_FILE_TYPE, file_hash)

            try:
                payload = load_json_file(path)
                videos = as_list(payload)

                for video_payload in videos:
                    ingest_textual_video(cur, video_payload)

                mark_file_success(cur, file_hash, TEXTUAL_FILE_TYPE)
                conn.commit()

                return {
                    "status": "success",
                    "file_path": str(path),
                    "file_hash": file_hash,
                    "videos_processed": len(videos),
                }

            except Exception as exc:
                mark_file_error(cur, file_hash, TEXTUAL_FILE_TYPE, str(exc))
                conn.commit()

                return {
                    "status": "error",
                    "file_path": str(path),
                    "file_hash": file_hash,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                }