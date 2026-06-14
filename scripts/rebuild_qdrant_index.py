import argparse

from app.indexing.qdrant_indexer import rebuild_qdrant_index


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--max-text",
        type=int,
        default=None,
        help="Máximo de segmentos textuales a indexar.",
    )

    parser.add_argument(
        "--max-visual",
        type=int,
        default=None,
        help="Máximo de frames visuales a indexar.",
    )

    args = parser.parse_args()

    result = rebuild_qdrant_index(
        max_text_segments=args.max_text,
        max_visual_frames=args.max_visual,
    )

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()