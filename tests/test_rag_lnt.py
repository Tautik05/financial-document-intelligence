import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)

from app.generation.rag_chain import answer_question


DOCUMENT_ID = "lnt_2025_2026"


QUESTIONS = [
    "What was L&T's total revenue?",
    "What was L&T's net profit?",
    "What segments contributed to L&T's standalone business?",
]


def main():
    print("=" * 80)
    print("PDF RAG — L&T GENERATION EVALUATION")
    print("=" * 80)

    print(f"\nDocument ID : {DOCUMENT_ID}")
    print(f"Questions   : {len(QUESTIONS)}")

    for index, question in enumerate(QUESTIONS, start=1):

        print("\n" + "-" * 80)
        print(f"QUESTION {index}")
        print("-" * 80)

        print(f"\n{question}")

        print("\nGenerating answer...")

        result = answer_question(
            document_id=DOCUMENT_ID,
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
    print("L&T GENERATION EVALUATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()