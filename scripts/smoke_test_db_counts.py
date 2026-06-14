from app.db.postgres import get_postgres_connection


TABLES = [
    "video",
    "bloque",
    "segmento_textual",
    "frame_visual",
    "tag",
    "tag_assignment",
    "entity",
    "entity_alias",
    "entity_mention",
    "ingestion_file_registry",
]


def main() -> None:
    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            for table in TABLES:
                cur.execute(f"SELECT COUNT(*) AS total FROM {table};")
                row = cur.fetchone()
                print(f"{table}: {row['total']}")


if __name__ == "__main__":
    main()