from pinecone import Pinecone
from pathlib import Path
import sys

# Allow imports from project root
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

from app.config import (
    PINECONE_API_KEY,
    validate_settings,
)


INDEX_NAME = "financial-document-rag-pdf"

DOCUMENT_ID = (
    "306333d3-4c80-4902-bbe3-dbf8c57cee4e"
)


def main():

    validate_settings()

    pc = Pinecone(
        api_key=PINECONE_API_KEY
    )

    index = pc.Index(
        INDEX_NAME
    )

    stats = index.describe_index_stats()

    print("\nNamespaces:")
    print("=" * 60)

    for namespace, information in (
        stats.get("namespaces", {})
        .items()
    ):

        print(
            f"{namespace}: "
            f"{information.get('vector_count')}"
        )

    print("\nTarget namespace:")
    print("=" * 60)

    target = (
        stats
        .get("namespaces", {})
        .get(DOCUMENT_ID)
    )

    print(target)


if __name__ == "__main__":
    main()