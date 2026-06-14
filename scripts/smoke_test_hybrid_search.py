from app.retrieval.hybrid_search import hybrid_search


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
        print(f"hybrid_score: {row.get('hybrid_score')}")
        print(f"sources: {row.get('sources')}")
        print(f"source_ranks: {row.get('source_ranks')}")
        print(f"doc_type: {row.get('doc_type')}")
        print(f"video_id: {row.get('video_id')}")
        print(f"programa: {row.get('programa')}")
        print(f"source_pk: {row.get('source_pk')}")

        if row.get("entity"):
            print(f"entity: {row.get('entity')}")
            print(f"entity_type: {row.get('entity_type')}")
            print(f"mention_text: {row.get('mention_text')}")

        if row.get("inicio_segundo") is not None:
            print(f"tiempo: {row.get('inicio_segundo')} - {row.get('fin_segundo')}")

        if row.get("frame_id"):
            print(f"frame_id: {row.get('frame_id')}")
            print(f"frame_segundo: {row.get('frame_segundo')}")

        if row.get("bloque_titulo"):
            print(f"bloque: {row.get('bloque_titulo')}")

        text = row.get("text") or ""
        print(f"text: {text[:700]}")


def main() -> None:
    tests = [
        "Chamaco",
        "Colorado",
        "Chifa Gates",
        "ataque extorsivo contra un chofer de transporte público",
        "motocicleta caída en la pista junto a una persona",
    ]

    for query in tests:
        print_section(f"HYBRID SEARCH: {query}")
        print_results(hybrid_search(query, limit=5))


if __name__ == "__main__":
    main()