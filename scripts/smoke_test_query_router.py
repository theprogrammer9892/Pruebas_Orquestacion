from app.routing.query_router import route_query


def print_section(title: str) -> None:
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def print_response(response: dict) -> None:
    print("QUERY:", response.get("query"))
    print("TARGET:", response.get("target"))
    print("INTENT:", response.get("intent"))
    print("ROUTE:", response.get("route"))
    print("CONFIDENCE:", response.get("confidence"))
    print("ANSWER:", response.get("answer"))
    print("REASON:", response.get("reason"))

    if response.get("count"):
        print("COUNT:", response["count"])

    results = response.get("results") or []

    if results:
        print("\nRESULTADOS:")
        for idx, row in enumerate(results, start=1):
            print("-" * 100)
            print(f"RESULTADO {idx}")

            if "video_id" in row:
                print(f"video_id: {row.get('video_id')}")

            if "programa" in row:
                print(f"programa: {row.get('programa')}")

            if "canonical_name" in row:
                print(f"entity: {row.get('canonical_name')}")

            if "mention_text" in row:
                print(f"mention: {row.get('mention_text')}")

            if "bloque_titulo" in row:
                print(f"bloque: {row.get('bloque_titulo')}")

            if "contexto" in row:
                print(f"contexto: {row.get('contexto')}")

            if "evidence" in row:
                print(f"evidence: {row.get('evidence')}")


def main() -> None:
    tests = [
        "¿En cuántos videos aparece Chamaco?",
        "¿En cuántos videos aparece Colorado?",
        "¿En cuántos videos se menciona extorsión?",
        "¿En cuántos videos aparece una motocicleta?",
        "¿En cuántos videos dijo \"Chifa Gates\"?",
        "¿Dónde aparece una motocicleta caída?",
        "¿Qué se dijo sobre Chifa Gates?",
        "ataque extorsivo contra un chofer de transporte público",
    ]

    for query in tests:
        print_section(f"QUERY ROUTER: {query}")
        response = route_query(query=query, limit=5)
        print_response(response)


if __name__ == "__main__":
    main()