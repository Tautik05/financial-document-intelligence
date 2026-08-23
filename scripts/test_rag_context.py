import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.generation.rag_chain import (
    retrieve_documents,
    format_documents,
)


DOCUMENT_ID = (
    "microsoft_2023"
)


QUESTIONS = [
    "What was Microsoft's total revenue in fiscal year 2023?",
    "What were Microsoft's three reportable segments?",
    "What was Intelligent Cloud revenue in fiscal years 2023, 2022, and 2021?",
    "What does Microsoft say about its approach to responsible AI?",
]


if __name__ == "__main__":

    print(
        "=" * 100
    )

    print(
        "RAG CONTEXT TEST"
    )

    print(
        "=" * 100
    )

    for question in QUESTIONS:

        print(
            "\n" + "=" * 100
        )

        print(
            f"QUESTION:\n{question}"
        )

        print(
            "=" * 100
        )

        documents = retrieve_documents(
            question=question,
            document_id=DOCUMENT_ID,
            k=5,
        )

        print(
            f"\nRetrieved documents: "
            f"{len(documents)}"
        )

        context = format_documents(
            documents
        )

        print(
            "\nCONTEXT"
        )

        print(
            "-" * 100
        )

        print(context)

    print(
        "\n" + "=" * 100
    )

    print(
        "RAG CONTEXT TEST COMPLETE"
    )

    print(
        "=" * 100
    )