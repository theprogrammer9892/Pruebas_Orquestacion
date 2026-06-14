from app.indexing.entity_indexer import rebuild_entity_index


def main() -> None:
    result = rebuild_entity_index()

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()