from pathlib import Path

from app.utils.hashing import calculate_file_sha256


def get_file_hash(file_path: str | Path) -> str:
    return calculate_file_sha256(file_path)


def was_file_ingested(cur, file_hash: str, file_type: str) -> bool:
    """
    Verifica si un archivo ya fue ingerido exitosamente.
    """
    cur.execute(
        """
        SELECT 1
        FROM ingestion_file_registry
        WHERE file_hash = %s
          AND file_type = %s
          AND status = 'success'
        LIMIT 1;
        """,
        (file_hash, file_type),
    )

    return cur.fetchone() is not None


def register_file_processing(
    cur,
    file_path: str | Path,
    file_type: str,
    file_hash: str,
) -> None:
    """
    Registra archivo como 'processing'.
    Si ya existe, actualiza estado.
    """
    cur.execute(
        """
        INSERT INTO ingestion_file_registry (
            file_path,
            file_type,
            file_hash,
            status,
            error_message,
            ingested_at
        )
        VALUES (%s, %s, %s, 'processing', NULL, NULL)
        ON CONFLICT (file_hash, file_type)
        DO UPDATE SET
            file_path = EXCLUDED.file_path,
            status = 'processing',
            error_message = NULL,
            ingested_at = NULL;
        """,
        (str(file_path), file_type, file_hash),
    )


def mark_file_success(cur, file_hash: str, file_type: str) -> None:
    cur.execute(
        """
        UPDATE ingestion_file_registry
        SET status = 'success',
            error_message = NULL,
            ingested_at = now()
        WHERE file_hash = %s
          AND file_type = %s;
        """,
        (file_hash, file_type),
    )


def mark_file_error(
    cur,
    file_hash: str,
    file_type: str,
    error_message: str,
) -> None:
    cur.execute(
        """
        UPDATE ingestion_file_registry
        SET status = 'error',
            error_message = %s,
            ingested_at = now()
        WHERE file_hash = %s
          AND file_type = %s;
        """,
        (error_message, file_hash, file_type),
    )