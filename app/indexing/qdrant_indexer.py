import uuid
from typing import Any

from qdrant_client.models import PointStruct

from app.core.config import settings
from app.db.postgres import get_postgres_connection
from app.db.qdrant import get_qdrant_client
from app.embeddings.openrouter_embeddings import embedding_client


def _make_point_id(doc_type: str, source_pk: int | str) -> str:
    """
    Crea un ID estable para Qdrant.
    Si se vuelve a ejecutar, el punto se actualiza y no se duplica.
    """
    raw_id = f"video-search-rag:{doc_type}:{source_pk}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, raw_id))


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None

    return float(value)


def _clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Quita valores None para evitar payloads sucios en Qdrant.
    """
    return {
        key: value
        for key, value in payload.items()
        if value is not None
    }


def _build_text_segment_document(row: dict[str, Any]) -> dict[str, Any]:
    text = "\n".join(
        [
            "Tipo: segmento textual",
            f"Programa: {row.get('programa') or ''}",
            f"Categoría: {row.get('categoria') or ''}",
            f"Origen: {row.get('origen') or ''}",
            f"Bloque: {row.get('bloque_titulo') or ''}",
            f"Texto: {row.get('contexto') or ''}",
        ]
    ).strip()

    payload = _clean_payload(
        {
            "doc_type": "text_segment",
            "source_pk": str(row["segmento_id"]),
            "video_id": row["video_id"],
            "video_nombre": row.get("video_nombre"),
            "video_url": row.get("video_url"),
            "programa": row.get("programa"),
            "categoria": row.get("categoria"),
            "origen": row.get("origen"),
            "bloque_id": row.get("bloque_id"),
            "bloque_titulo": row.get("bloque_titulo"),
            "inicio_segundo": _safe_float(row.get("inicio_segundo")),
            "fin_segundo": _safe_float(row.get("fin_segundo")),
            "text": text,
        }
    )

    return {
        "point_id": _make_point_id("text_segment", row["segmento_id"]),
        "text": text,
        "payload": payload,
    }


def _build_visual_frame_document(row: dict[str, Any]) -> dict[str, Any]:
    tags = row.get("tags") or []

    if isinstance(tags, list):
        tags_text = ", ".join(str(tag) for tag in tags)
    else:
        tags_text = str(tags)

    text = "\n".join(
        [
            "Tipo: frame visual",
            f"Programa: {row.get('programa') or ''}",
            f"Categoría: {row.get('categoria') or ''}",
            f"Origen: {row.get('origen') or ''}",
            f"Frame: {row.get('frame_id') or ''}",
            f"Descripción visual: {row.get('description') or ''}",
            f"Tags visuales: {tags_text}",
        ]
    ).strip()

    payload = _clean_payload(
        {
            "doc_type": "visual_frame",
            "source_pk": str(row["frame_pk"]),
            "video_id": row["video_id"],
            "video_nombre": row.get("video_nombre"),
            "video_url": row.get("video_url"),
            "programa": row.get("programa"),
            "categoria": row.get("categoria"),
            "origen": row.get("origen"),
            "frame_id": row.get("frame_id"),
            "frame_segundo": _safe_float(row.get("frame_segundo")),
            "description": row.get("description"),
            "tags": tags,
            "text": text,
        }
    )

    return {
        "point_id": _make_point_id("visual_frame", row["frame_pk"]),
        "text": text,
        "payload": payload,
    }


def fetch_text_segments_after(last_segmento_id: int, limit: int) -> list[dict[str, Any]]:
    sql = """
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
        s.contexto
    FROM segmento_textual s
    JOIN video v
        ON v.video_id = s.video_id
    LEFT JOIN bloque b
        ON b.bloque_id = s.bloque_id
    WHERE s.segmento_id > %s
      AND coalesce(trim(s.contexto), '') <> ''
    ORDER BY s.segmento_id ASC
    LIMIT %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (last_segmento_id, limit))
            return list(cur.fetchall())


def fetch_visual_frames_after(last_frame_pk: int, limit: int) -> list[dict[str, Any]]:
    sql = """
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
        f.tags
    FROM frame_visual f
    JOIN video v
        ON v.video_id = f.video_id
    WHERE f.frame_pk > %s
      AND coalesce(trim(f.description), '') <> ''
    ORDER BY f.frame_pk ASC
    LIMIT %s;
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (last_frame_pk, limit))
            return list(cur.fetchall())


def upsert_documents_to_qdrant(documents: list[dict[str, Any]]) -> int:
    if not documents:
        return 0

    texts = [document["text"] for document in documents]
    embeddings = embedding_client.embed_texts(texts)

    if len(embeddings) != len(documents):
        raise RuntimeError(
            f"Cantidad inconsistente: documents={len(documents)}, "
            f"embeddings={len(embeddings)}"
        )

    points: list[PointStruct] = []

    for document, vector in zip(documents, embeddings):
        if len(vector) != settings.QDRANT_VECTOR_SIZE:
            raise RuntimeError(
                f"Dimensión inválida. Esperado={settings.QDRANT_VECTOR_SIZE}, "
                f"recibido={len(vector)}"
            )

        points.append(
            PointStruct(
                id=document["point_id"],
                vector=vector,
                payload=document["payload"],
            )
        )

    client = get_qdrant_client()

    client.upsert(
        collection_name=settings.QDRANT_COLLECTION,
        points=points,
        wait=True,
    )

    return len(points)


def index_text_segments(max_records: int | None = None) -> int:
    batch_size = settings.EMBEDDING_BATCH_SIZE
    last_segmento_id = 0
    indexed = 0

    while True:
        if max_records is not None:
            remaining = max_records - indexed

            if remaining <= 0:
                break

            fetch_limit = min(batch_size, remaining)
        else:
            fetch_limit = batch_size

        rows = fetch_text_segments_after(
            last_segmento_id=last_segmento_id,
            limit=fetch_limit,
        )

        if not rows:
            break

        documents = [_build_text_segment_document(row) for row in rows]
        indexed_now = upsert_documents_to_qdrant(documents)

        indexed += indexed_now
        last_segmento_id = int(rows[-1]["segmento_id"])

        print(
            f"text_segment indexed_now={indexed_now} "
            f"total_indexed={indexed} last_segmento_id={last_segmento_id}"
        )

        if len(rows) < fetch_limit:
            break

    return indexed


def index_visual_frames(max_records: int | None = None) -> int:
    batch_size = settings.EMBEDDING_BATCH_SIZE
    last_frame_pk = 0
    indexed = 0

    while True:
        if max_records is not None:
            remaining = max_records - indexed

            if remaining <= 0:
                break

            fetch_limit = min(batch_size, remaining)
        else:
            fetch_limit = batch_size

        rows = fetch_visual_frames_after(
            last_frame_pk=last_frame_pk,
            limit=fetch_limit,
        )

        if not rows:
            break

        documents = [_build_visual_frame_document(row) for row in rows]
        indexed_now = upsert_documents_to_qdrant(documents)

        indexed += indexed_now
        last_frame_pk = int(rows[-1]["frame_pk"])

        print(
            f"visual_frame indexed_now={indexed_now} "
            f"total_indexed={indexed} last_frame_pk={last_frame_pk}"
        )

        if len(rows) < fetch_limit:
            break

    return indexed


def rebuild_qdrant_index(
    max_text_segments: int | None = None,
    max_visual_frames: int | None = None,
) -> dict[str, Any]:
    """
    Hace upsert en Qdrant.

    No borra la colección.
    Usa IDs estables, por lo que reejecutar actualiza puntos existentes.
    """
    text_segments_indexed = index_text_segments(max_records=max_text_segments)
    visual_frames_indexed = index_visual_frames(max_records=max_visual_frames)

    return {
        "status": "success",
        "collection": settings.QDRANT_COLLECTION,
        "text_segments_indexed": text_segments_indexed,
        "visual_frames_indexed": visual_frames_indexed,
    }