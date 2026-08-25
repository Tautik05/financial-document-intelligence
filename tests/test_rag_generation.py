import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.generation.rag_chain import answer_question


def main():
    document_id = "alphabet_2025_2026"

    questions = [
        "What was Alphabet's total revenue?",
        "What was Alphabet's net income?",
        "What was Alphabet's Google Cloud revenue?",
    ]

    print("=" * 80)
    print("PDF RAG — GENERATION EVALUATION")
    print("=" * 80)

    for question in questions:

        print("\n" + "-" * 80)
        print("QUESTION")
        print("-" * 80)

        print(question)

        result = answer_question(
            document_id=document_id,
            question=question,
        )

        print("\nANSWER")
        print("-" * 80)

        print(result["answer"])

        print("\nSOURCES")
        print("-" * 80)

        for source in result["sources"]:

            page_start = source["page_start"]
            page_end = source["page_end"]

            if page_start == page_end:
                pages = str(page_start)
            else:
                pages = f"{page_start}-{page_end}"

            print(
                f"Rank {source['rank']} | "
                f"Pages {pages} | "
                f"Section: {source['section']} | "
                f"Chunk: {source['chunk_id']}"
            )

    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()