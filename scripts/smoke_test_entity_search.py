from app.retrieval.entity_search import count_entity_mentions, search_entities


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
        print(f"entity: {row['canonical_name']}")
        print(f"entity_type: {row['entity_type']}")
        print(f"mention: {row['mention_text']}")
        print(f"confidence: {row['confidence']}")
        print(f"video_id: {row['video_id']}")
        print(f"programa: {row['programa']}")
        print(f"source_type: {row['source_type']}")
        print(f"source_pk: {row['source_pk']}")

        if row.get("contexto"):
            print(f"tiempo: {row['inicio_segundo']} - {row['fin_segundo']}")
            print(f"contexto: {row['contexto']}")

        if row.get("bloque_titulo"):
            print(f"bloque: {row['bloque_titulo']}")

        if row.get("description"):
            print(f"frame_id: {row['frame_id']}")
            print(f"frame_segundo: {row['frame_segundo']}")
            print(f"description: {row['description']}")


def main() -> None:
    print_section("ENTITY SEARCH: Chamaco")
    print_results(search_entities("Chamaco", limit=5))
    print(count_entity_mentions("Chamaco"))

    print_section("ENTITY SEARCH: Colorado")
    print_results(search_entities("Colorado", limit=5))
    print(count_entity_mentions("Colorado"))

    print_section("ENTITY SEARCH: Chifa Gates")
    print_results(search_entities("Chifa Gates", limit=5))
    print(count_entity_mentions("Chifa Gates"))


if __name__ == "__main__":
    main()