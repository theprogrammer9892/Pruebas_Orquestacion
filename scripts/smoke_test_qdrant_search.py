from app.retrieval.semantic_search import semantic_search


def print_section(title: str) -> None:
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def print_results(results: list[dict]) -> None:
    if not results:
        print("No results found.")
        return

    for idx, row in enumerate(results, start=1):
        print("-" * 100)
        print(f"RESULTADO {idx}")
        print(f"score: {row.get('score')}")
        print(f"doc_type: {row.get('doc_type')}")
        print(f"video_id: {row.get('video_id')}")
        print(f"programa: {row.get('programa')}")
        print(f"source_pk: {row.get('source_pk')}")

        if row.get("inicio_segundo") is not None:
            print(f"tiempo: {row.get('inicio_segundo')} - {row.get('fin_segundo')}")

        if row.get("frame_id"):
            print(f"frame_id: {row.get('frame_id')}")
            print(f"frame_segundo: {row.get('frame_segundo')}")

        if row.get("bloque_titulo"):
            print(f"bloque: {row.get('bloque_titulo')}")

        text = row.get("text") or row.get("description") or ""
        print(f"text: {text[:700]}")


def main() -> None:
    print_section("SEMANTIC SEARCH: ataque extorsivo a chofer")
    print_results(
        semantic_search(
            query="ataque extorsivo contra un chofer de transporte público",
            limit=5,
        )
    )

    print_section("SEMANTIC SEARCH VISUAL: motocicleta caída")
    print_results(
        semantic_search(
            query="motocicleta caída en la pista junto a una persona",
            limit=5,
            doc_type="visual_frame",
        )
    )

    print_section("SEMANTIC SEARCH TEXT: Chamaco")
    print_results(
        semantic_search(
            query="José Maneiro alias Chamaco",
            limit=5,
            doc_type="text_segment",
        )
    )


if __name__ == "__main__":
    main()