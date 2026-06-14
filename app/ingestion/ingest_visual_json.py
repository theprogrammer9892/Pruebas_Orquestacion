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
from app.normalization.timestamp_parser import frame_id_to_seconds
from app.utils.json_loader import load_json_file


VISUAL_FILE_TYPE = "visual_json"


def as_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        return [payload]

    raise ValueError("El JSON visual debe ser un objeto o una lista de objetos.")


def extract_video_id(video_payload: dict[str, Any]) -> str:
    video_id = (
        video_payload.get("id")
        or video_payload.get("video_id")
        or video_payload.get("video_name")
        or video_payload.get("video_nombre")
    )

    if not video_id:
        raise ValueError("No se encontró video_id/id/video_name/video_nombre en JSON visual.")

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
            video_url = COALESCE(EXCLUDED.video_url, video.video_url),
            categoria = COALESCE(EXCLUDED.categoria, video.categoria),
            origen = COALESCE(EXCLUDED.origen, video.origen),
            programa = COALESCE(EXCLUDED.programa, video.programa),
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


def upsert_frame(
    cur,
    video_id: str,
    frame_payload: dict[str, Any],
) -> int:
    frame_id = frame_payload.get("frame_id")

    if not frame_id:
        raise ValueError("Frame sin frame_id.")

    description = frame_payload.get("description")

    if not description:
        raise ValueError(f"Frame sin description: {frame_id}")

    tags = frame_payload.get("tags") or []

    cur.execute(
        """
        INSERT INTO frame_visual (
            video_id,
            frame_id,
            frame_segundo,
            description,
            description_normalizada,
            tags
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (video_id, frame_id)
        DO UPDATE SET
            frame_segundo = EXCLUDED.frame_segundo,
            description = EXCLUDED.description,
            description_normalizada = EXCLUDED.description_normalizada,
            tags = EXCLUDED.tags
        RETURNING frame_pk;
        """,
        (
            video_id,
            frame_id,
            frame_id_to_seconds(frame_id),
            description,
            normalize_text(description),
            Jsonb(tags),
        ),
    )

    row = cur.fetchone()
    frame_pk = int(row["frame_pk"])

    for tag_text in tags:
        tag_id = insert_tag_if_needed(cur, str(tag_text))
        assign_tag(
            cur=cur,
            tag_id=tag_id,
            video_id=video_id,
            source_type="frame",
            source_pk=str(frame_pk),
        )

    return frame_pk


def ingest_visual_video(cur, video_payload: dict[str, Any]) -> None:
    video_id = upsert_video(cur, video_payload)

    frames = video_payload.get("frames") or []

    for frame_payload in frames:
        upsert_frame(cur, video_id, frame_payload)


def ingest_visual_json_file(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    file_hash = get_file_hash(path)

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            if was_file_ingested(cur, file_hash, VISUAL_FILE_TYPE):
                return {
                    "status": "skipped",
                    "reason": "file already ingested",
                    "file_path": str(path),
                    "file_hash": file_hash,
                }

            register_file_processing(cur, path, VISUAL_FILE_TYPE, file_hash)

            try:
                payload = load_json_file(path)
                videos = as_list(payload)

                for video_payload in videos:
                    ingest_visual_video(cur, video_payload)

                mark_file_success(cur, file_hash, VISUAL_FILE_TYPE)
                conn.commit()

                return {
                    "status": "success",
                    "file_path": str(path),
                    "file_hash": file_hash,
                    "videos_processed": len(videos),
                }

            except Exception as exc:
                mark_file_error(cur, file_hash, VISUAL_FILE_TYPE, str(exc))
                conn.commit()

                return {
                    "status": "error",
                    "file_path": str(path),
                    "file_hash": file_hash,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                }