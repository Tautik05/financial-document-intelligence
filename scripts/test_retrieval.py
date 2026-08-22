import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.retrieval.vector_store import (
    create_vector_store,
)


DOCUMENT_ID = "microsoft_2023"


QUESTIONS = [
    "What was Microsoft's total revenue in fiscal year 2023?",
    "What were Microsoft's three reportable segments?",
    "What was Intelligent Cloud revenue in fiscal years 2023, 2022, and 2021?",
    "What does Microsoft say about its approach to responsible AI?",
    "What products and services are included in Microsoft's Productivity and Business Processes segment?",
]


def print_result(
    question: str,
    results,
) -> None:

    print("\n" + "=" * 100)

    print(
        f"QUESTION:\n{question}"
    )

    print("=" * 100)

    if not results:

        print(
            "\nNo results returned."
        )

        return

    for index, document in enumerate(
        results,
        start=1,
    ):

        print(
            f"\nRESULT #{index}"
        )

        print(
            "-" * 80
        )

        metadata = (
            document.metadata
        )

        print(
            f"Chunk ID: "
            f"{metadata.get('chunk_id')}"
        )

        print(
            f"Section: "
            f"{metadata.get('section')}"
        )

        print(
            f"Major: "
            f"{metadata.get('major_heading')}"
        )

        print(
            f"Minor: "
            f"{metadata.get('minor_heading')}"
        )

        print(
            f"Has table: "
            f"{metadata.get('has_table')}"
        )

        print(
            "\nContent:"
        )

        print(
            document.page_content[:1200]
        )


if __name__ == "__main__":

    print("=" * 100)

    print(
        "FINANCIAL RAG RETRIEVAL TEST"
    )

    print("=" * 100)

    print(
        f"\nDocument ID: "
        f"{DOCUMENT_ID}"
    )

    print(
        "\nConnecting to Pinecone..."
    )

    vector_store = create_vector_store(
        document_id=DOCUMENT_ID
    )

    retriever = (
        vector_store.as_retriever(
            search_kwargs={
                "k": 5
            }
        )
    )

    print(
        "Retriever created."
    )

    print(
        "\nRunning retrieval tests..."
    )

    for question in QUESTIONS:

        results = retriever.invoke(
            question
        )

        print_result(
            question,
            results,
        )

    print(
        "\n" + "=" * 100
    )

    print(
        "RETRIEVAL TEST COMPLETE"
    )

    print("=" * 100)