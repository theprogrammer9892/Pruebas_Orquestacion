from app.answering.answer_builder import build_answer


def print_section(title: str) -> None:
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def print_answer(answer: dict) -> None:
    print("QUERY:", answer["query"])
    print("ANSWER:", answer["answer"])
    print("CONFIDENCE:", answer["confidence"])
    print("VIDEO_COUNT:", answer["video_count"])
    print("STRONG_VIDEO_COUNT:", answer.get("strong_video_count"))
    print("CANDIDATE_VIDEO_COUNT:", answer.get("candidate_video_count"))
    print("RESULT_COUNT:", answer["result_count"])

    print("\nRESULTADOS:")

    for idx, row in enumerate(answer["results"], start=1):
        print("-" * 100)
        print(f"RESULTADO {idx}")
        print(f"video_id: {row.get('video_id')}")
        print(f"programa: {row.get('programa')}")
        print(f"doc_type: {row.get('doc_type')}")
        print(f"sources: {row.get('sources')}")
        print(f"confidence: {row.get('confidence')}")

        if row.get("entity"):
            print(f"entity: {row.get('entity')}")
            print(f"mention_text: {row.get('mention_text')}")

        if row.get("bloque"):
            print(f"bloque: {row.get('bloque')}")

        if row.get("timestamp"):
            print(f"timestamp: {row.get('timestamp')}")
            print(f"timestamp_seconds: {row.get('timestamp_seconds')}")

        if row.get("frame_id"):
            print(f"frame_id: {row.get('frame_id')}")

        print(f"evidence: {row.get('evidence')}")

    print("\nLIMITACIONES:")
    for item in answer["limitations"]:
        print(f"- {item}")


def main() -> None:
    tests = [
        "Chamaco",
        "Colorado",
        "Chifa Gates",
        "ataque extorsivo contra un chofer de transporte público",
        "motocicleta caída en la pista junto a una persona",
    ]

    for query in tests:
        print_section(f"ANSWER BUILDER: {query}")
        print_answer(build_answer(query=query, limit=5))


if __name__ == "__main__":
    main()