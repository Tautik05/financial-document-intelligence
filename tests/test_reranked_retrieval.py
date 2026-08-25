from __future__ import annotations

import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

from app.retrieval.vector_store import get_pdf_retriever
from app.retrieval.reranker import CrossEncoderReranker


INDEX_NAME = "financial-document-rag-pdf"

# IMPORTANT:
# We deliberately retrieve more candidates than the normal
# pipeline so the reranker has room to improve ranking.
CANDIDATE_K = 15

FINAL_K = 5


EVALUATION_SET = {
    "L&T": {
        "document_id": "lnt_2025_2026",
        "questions": [
            {
                "label": "Total revenue",
                "question": "What was L&T's total revenue?",
            },
            {
                "label": "Net profit",
                "question": "What was L&T's net profit?",
            },
            {
                "label": "Recurring profit after tax",
                "question": "What was L&T Group's recurring profit after tax?",
            },
            {
                "label": "Standalone business",
                "question": "What segments contributed to L&T's standalone business?",
            },
            {
                "label": "Revenue from operations",
                "question": "What was L&T's revenue from operations?",
            },
        ],
    },
    "Infosys": {
        "document_id": "infosys_2025_2026",
        "questions": [
            {
                "label": "Revenue from operations",
                "question": "What was Infosys's revenue from operations?",
            },
            {
                "label": "Net profit",
                "question": "What was Infosys's net profit?",
            },
            {
                "label": "Operating margin",
                "question": "What was Infosys's operating margin?",
            },
            {
                "label": "Employee count",
                "question": "How many employees did Infosys have?",
            },
            {
                "label": "Client base",
                "question": "How many clients did Infosys have at the end of the year?",
            },
        ],
    },
    "Alphabet": {
        "document_id": "alphabet_2025_2026",
        "questions": [
            {
                "label": "Total revenue",
                "question": "What was Alphabet's total revenue?",
            },
            {
                "label": "Google Search revenue",
                "question": "How much revenue did Alphabet generate from Google Search?",
            },
            {
                "label": "Google Cloud revenue",
                "question": "What was Alphabet's Google Cloud revenue?",
            },
            {
                "label": "Operating income",
                "question": "What was Alphabet's operating income?",
            },
            {
                "label": "Net income",
                "question": "What was Alphabet's net income?",
            },
        ],
    },
    "Adobe": {
        "document_id": "adobe_2025_2026",
        "questions": [
            {
                "label": "Total revenue",
                "question": "What was Adobe's total revenue?",
            },
            {
                "label": "Subscription revenue",
                "question": "What was Adobe's subscription revenue?",
            },
            {
                "label": "Regional revenue",
                "question": "Which geographic region generated the most revenue for Adobe?",
            },
            {
                "label": "Digital Media revenue",
                "question": "What was Adobe's Digital Media revenue?",
            },
            {
                "label": "Research and development",
                "question": "How much did Adobe spend on research and development?",
            },
        ],
    },
}


def find_rank(
    document_id: str,
    documents,
    target_document_id: str,
) -> int | None:
    """
    Placeholder-compatible rank lookup.

    The evaluation dataset currently uses the retrieved
    document IDs as the evidence labels.

    For this experiment we identify a relevant result using
    the existing evaluation convention: the document must
    contain evidence for the question.

    Since automatic semantic relevance labels would introduce
    another model into the evaluation, this experiment prints
    rankings and allows direct inspection.

    We therefore return the rank only when a known expected
    chunk is configured below.
    """

    return None


def print_document(
    rank: int,
    document,
    score: float | None = None,
) -> None:

    metadata = document.metadata

    print(
        f"\n  Rank {rank}"
        + (
            f" | Reranker score: {score:.4f}"
            if score is not None
            else ""
        )
    )

    print(
        f"  Chunk   : {metadata.get('chunk_id')}"
    )

    print(
        f"  Pages   : "
        f"{metadata.get('page_start')}-"
        f"{metadata.get('page_end')}"
    )

    print(
        f"  Section : "
        f"{metadata.get('section', 'N/A')}"
    )


def main() -> None:

    print("=" * 80)
    print("PDF RAG — CROSS-ENCODER RERANKING EXPERIMENT")
    print("=" * 80)

    print()
    print(f"Index           : {INDEX_NAME}")
    print(f"Candidate Top-K : {CANDIDATE_K}")
    print(f"Final Top-K     : {FINAL_K}")
    print()

    print(
        "IMPORTANT: Existing retrieval pipeline is NOT modified."
    )

    print(
        "This test compares dense retrieval candidates "
        "against cross-encoder reranking."
    )

    print("=" * 80)

    print("\nLoading cross-encoder...")
    reranker = CrossEncoderReranker()

    print("✓ Cross-encoder loaded")

    for company, config in EVALUATION_SET.items():

        document_id = config["document_id"]

        print("\n")
        print("#" * 80)
        print(f"# {company.upper()}")
        print("#" * 80)

        print(
            f"\nConnecting to namespace: {document_id}"
        )

        retriever = get_pdf_retriever(
            document_id=document_id,
            index_name=INDEX_NAME,
            k=CANDIDATE_K,
        )

        print("✓ Vector store connected")

        for index, item in enumerate(
            config["questions"],
            start=1,
        ):

            question = item["question"]
            label = item["label"]

            print("\n")
            print("-" * 80)
            print(
                f"{company} — QUESTION {index}: {label}"
            )
            print("-" * 80)

            print(f"\nQuestion:\n  {question}")

            print(
                "\nRunning dense retrieval "
                f"(Top-{CANDIDATE_K})..."
            )

            documents = retriever.invoke(question)

            print(
                f"✓ Retrieved {len(documents)} candidates"
            )

            print("\nDENSE RETRIEVAL ORDER")
            print("-" * 80)

            for rank, document in enumerate(
                documents,
                start=1,
            ):
                print_document(
                    rank,
                    document,
                )

            print(
                "\nRunning cross-encoder reranking..."
            )

            reranked = reranker.rerank(
                query=question,
                documents=documents,
                top_k=FINAL_K,
            )

            print(
                f"\nRERANKED TOP-{FINAL_K}"
            )
            print("-" * 80)

            for rank, (
                document,
                score,
            ) in enumerate(
                reranked,
                start=1,
            ):
                print_document(
                    rank,
                    document,
                    score,
                )

    print("\n")
    print("=" * 80)
    print("CROSS-ENCODER RERANKING EXPERIMENT COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()