from app.db.postgres import ping_postgres
from app.db.qdrant import ping_qdrant


def print_section(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def main() -> None:
    print_section("POSTGRESQL CONNECTION TEST")
    postgres_result = ping_postgres()
    for key, value in postgres_result.items():
        print(f"{key}: {value}")

    print_section("QDRANT CONNECTION TEST")
    qdrant_result = ping_qdrant()
    for key, value in qdrant_result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()