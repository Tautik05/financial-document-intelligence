import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.generation.rag_chain import (
    answer_question,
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
        "END-TO-END RAG TEST"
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

        answer, documents = (
            answer_question(
                question=question,
                document_id=DOCUMENT_ID,
                k=5,
            )
        )

        print(
            "\nANSWER"
        )

        print(
            "-" * 100
        )

        print(
            answer
        )

        print(
            "\nSOURCE CHUNKS"
        )

        print(
            "-" * 100
        )

        for document in documents:

            metadata = document.metadata

            print(
                f"Chunk: "
                f"{metadata.get('chunk_id')}"
            )

            print(
                f"Section: "
                f"{metadata.get('section')}"
            )

            print()

    print(
        "\n" + "=" * 100
    )

    print(
        "END-TO-END RAG TEST COMPLETE"
    )

    print(
        "=" * 100
    )