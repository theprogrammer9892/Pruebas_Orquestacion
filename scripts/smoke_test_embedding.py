from app.core.config import settings
from app.embeddings.openrouter_embeddings import embedding_client


def main() -> None:
    texts = [
        "ataque extorsivo contra un chofer de transporte público",
        "motocicleta caída en la pista junto a una persona",
    ]

    print("Embedding model:", settings.EMBEDDING_MODEL)
    print("Embedding endpoint:", settings.OPENROUTER_EMBED_URL)
    print("Texts:", len(texts))

    embeddings = embedding_client.embed_texts(texts)

    print("Embeddings returned:", len(embeddings))

    for idx, embedding in enumerate(embeddings, start=1):
        print(f"Embedding {idx} dimension:", len(embedding))
        print(f"First 5 values:", embedding[:5])

    expected_size = settings.QDRANT_VECTOR_SIZE

    if embeddings:
        actual_size = len(embeddings[0])

        if actual_size != expected_size:
            print("")
            print("WARNING:")
            print(f"QDRANT_VECTOR_SIZE={expected_size}")
            print(f"Embedding dimension={actual_size}")
            print("Tu colección Qdrant debe tener la misma dimensión.")
        else:
            print("")
            print("OK: La dimensión coincide con QDRANT_VECTOR_SIZE.")


if __name__ == "__main__":
    main()