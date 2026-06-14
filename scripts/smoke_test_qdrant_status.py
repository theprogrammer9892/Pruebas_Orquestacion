from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.core.config import settings
from app.db.qdrant import get_qdrant_client


def count_by_doc_type(doc_type: str) -> int:
    client = get_qdrant_client()

    result = client.count(
        collection_name=settings.QDRANT_COLLECTION,
        count_filter=Filter(
            must=[
                FieldCondition(
                    key="doc_type",
                    match=MatchValue(value=doc_type),
                )
            ]
        ),
        exact=True,
    )

    return result.count


def main() -> None:
    client = get_qdrant_client()

    info = client.get_collection(settings.QDRANT_COLLECTION)

    print("collection:", settings.QDRANT_COLLECTION)
    print("points_count:", info.points_count)
    print("vectors_count:", info.vectors_count)

    print("")
    print("text_segment:", count_by_doc_type("text_segment"))
    print("visual_frame:", count_by_doc_type("visual_frame"))


if __name__ == "__main__":
    main()