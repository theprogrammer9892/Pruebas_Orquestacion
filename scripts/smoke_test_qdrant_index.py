from app.indexing.qdrant_indexer import rebuild_qdrant_index


def main() -> None:
    result = rebuild_qdrant_index(
        max_text_segments=100,
        max_visual_frames=100,
    )

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()