from pathlib import Path

from app.db.postgres import get_postgres_connection


MIGRATIONS_DIR = Path("sql/migrations")


def main() -> None:
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    if not migration_files:
        print("No migration files found.")
        return

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            for migration_file in migration_files:
                sql = migration_file.read_text(encoding="utf-8")

                print(f"Running migration: {migration_file.name}")
                cur.execute(sql)

        conn.commit()

    print("Migrations completed successfully.")


if __name__ == "__main__":
    main()