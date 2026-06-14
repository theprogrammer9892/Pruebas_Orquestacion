from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


def get_postgres_connection() -> psycopg.Connection:
    """
    Crea una conexión directa a PostgreSQL usando DATABASE_URL.

    Importante:
    - No mantiene una conexión global abierta.
    - Cada uso debe cerrar la conexión.
    - Para producción luego podemos agregar pool de conexiones.
    """
    return psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
        connect_timeout=5,
    )


def ping_postgres() -> dict[str, Any]:
    """
    Verifica conectividad básica con PostgreSQL.

    Retorna un diccionario serializable para health checks y smoke tests.
    """
    try:
        with get_postgres_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        current_database() AS database_name,
                        current_user AS user_name,
                        version() AS postgres_version;
                    """
                )
                row = cur.fetchone()

        return {
            "status": "ok",
            "database_name": row["database_name"],
            "user_name": row["user_name"],
            "postgres_version": row["postgres_version"],
        }

    except Exception as exc:
        return {
            "status": "error",
            "error_type": type(exc).__name__,
            "message": str(exc),
        }