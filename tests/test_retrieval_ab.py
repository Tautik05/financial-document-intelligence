"""
PDF RAG — RETRIEVAL A/B EVALUATION

Pipeline A:
    Dense Retrieval -> Top-K

Pipeline B:
    Dense Retrieval -> Top-15
                     -> Cross-Encoder Reranking
                     -> Top-K

This file is experimental only.
It does NOT modify the production retrieval pipeline.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------
# Project root
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------
# Existing application imports
# ---------------------------------------------------------------------

from app.retrieval.vector_store import get_pdf_retriever


# ---------------------------------------------------------------------
# Cross-encoder
# ---------------------------------------------------------------------

from sentence_transformers import CrossEncoder


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

INDEX_NAME = "financial-document-rag-pdf"

DENSE_K = 15
FINAL_K = 5

RERANKER_MODEL = "BAAI/bge-reranker-base"


# ---------------------------------------------------------------------
# Evaluation dataset
# ---------------------------------------------------------------------
#
# IMPORTANT:
# These are intentionally general financial questions.
# We are NOT adding lexical hints or company-specific keywords.
#
# relevant_chunks contains the chunk IDs that contain the actual
# answer/evidence for the question.
#
# ---------------------------------------------------------------------

QUESTIONS: Dict[str, List[Dict]] = {

    "lnt_2025_2026": [

        {
            "name": "Total revenue",
            "question": "What was L&T's total revenue?",
            "relevant_chunks": [
                "lnt_2025_2026_annual_report_pdf_chunk_00107",
            ],
        },

        {
            "name": "Net profit",
            "question": "What was L&T's net profit?",
            "relevant_chunks": [
                "lnt_2025_2026_annual_report_pdf_chunk_00025",
            ],
        },

        {
            "name": "Recurring profit after tax",
            "question": "What was L&T Group's recurring profit after tax?",
            "relevant_chunks": [
                "lnt_2025_2026_annual_report_pdf_chunk_00025",
            ],
        },

        {
            "name": "Standalone business",
            "question": "What segments contributed to L&T's standalone business?",
            "relevant_chunks": [
                "lnt_2025_2026_annual_report_pdf_chunk_00121",
            ],
        },

        {
            "name": "Infrastructure Projects revenue",
            "question": (
                "What was the revenue from L&T's "
                "Infrastructure Projects segment?"
            ),
            "relevant_chunks": [
                # Add the correct chunk ID here if your previous
                # retrieval test identified a more specific chunk.
                "lnt_2025_2026_annual_report_pdf_chunk_00121",
            ],
        },
    ],


    "infosys_2025_2026": [

        {
            "name": "Revenue from operations",
            "question": "What was Infosys's revenue from operations?",
            "relevant_chunks": [
                "infosys_2025_2026_annual_report_pdf_chunk_00144",
            ],
        },

        {
            "name": "Net profit",
            "question": "What was Infosys's net profit?",
            "relevant_chunks": [
                # We will verify this chunk if necessary.
                "infosys_2025_2026_annual_report_pdf_chunk_00207",
            ],
        },

        {
            "name": "Operating margin",
            "question": "What was Infosys's operating margin?",
            "relevant_chunks": [],
        },

        {
            "name": "Employee count",
            "question": "How many employees did Infosys have?",
            "relevant_chunks": [],
        },

        {
            "name": "Client base",
            "question": "How many clients did Infosys have at the end of the year?",
            "relevant_chunks": [],
        },
    ],


    "alphabet_2025_2026": [

        {
            "name": "Total revenue",
            "question": "What was Alphabet's total revenue?",
            "relevant_chunks": [
                "alphabet_2025_2026_annual_report_pdf_chunk_00192",
            ],
        },

        {
            "name": "Google Search revenue",
            "question": "How much revenue did Alphabet generate from Google Search?",
            "relevant_chunks": [],
        },

        {
            "name": "Google Cloud revenue",
            "question": "What was Alphabet's Google Cloud revenue?",
            "relevant_chunks": [
                "alphabet_2025_2026_annual_report_pdf_chunk_00154",
            ],
        },

        {
            "name": "Operating income",
            "question": "What was Alphabet's operating income?",
            "relevant_chunks": [
                "alphabet_2025_2026_annual_report_pdf_chunk_00193",
            ],
        },

        {
            "name": "Net income",
            "question": "What was Alphabet's net income?",
            "relevant_chunks": [
                "alphabet_2025_2026_annual_report_pdf_chunk_00193",
            ],
        },
    ],


    "adobe_2025_2026": [

        {
            "name": "Total revenue",
            "question": "What was Adobe's total revenue?",
            "relevant_chunks": [],
        },

        {
            "name": "Subscription revenue",
            "question": "What was Adobe's subscription revenue?",
            "relevant_chunks": [
                "adobe_2025_2026_annual_report_pdf_chunk_00161",
            ],
        },

        {
            "name": "Regional revenue",
            "question": (
                "Which geographic region generated "
                "the most revenue for Adobe?"
            ),
            "relevant_chunks": [],
        },

        {
            "name": "Digital Media revenue",
            "question": "What was Adobe's Digital Media revenue?",
            "relevant_chunks": [
                "adobe_2025_2026_annual_report_pdf_chunk_00160",
                "adobe_2025_2026_annual_report_pdf_chunk_00161",
            ],
        },

        {
            "name": "Research and development",
            "question": "How much did Adobe spend on research and development?",
            "relevant_chunks": [
                "adobe_2025_2026_annual_report_pdf_chunk_00165",
            ],
        },
    ],
}


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def chunk_id(doc) -> str:
    """
    Safely obtain the chunk ID from document metadata.
    """
    return doc.metadata.get("chunk_id", "")


def is_relevant(doc, relevant_chunks: List[str]) -> bool:
    """
    Determine whether a retrieved document contains the known
    answer-bearing chunk.
    """
    if not relevant_chunks:
        return False

    return chunk_id(doc) in relevant_chunks


def calculate_rank(
    docs,
    relevant_chunks: List[str],
) -> int | None:
    """
    Return 1-based rank of the first relevant chunk.
    Return None if no relevant chunk is found.
    """
    for rank, doc in enumerate(docs, start=1):
        if is_relevant(doc, relevant_chunks):
            return rank

    return None


def hit_at_k(rank: int | None, k: int) -> bool:
    """
    Hit@K.
    """
    return rank is not None and rank <= k


def reciprocal_rank(rank: int | None) -> float:
    """
    Reciprocal Rank used for MRR.
    """
    if rank is None:
        return 0.0

    return 1.0 / rank


# ---------------------------------------------------------------------
# Reranker
# ---------------------------------------------------------------------

def load_reranker() -> CrossEncoder:
    print()
    print("Loading cross-encoder:")
    print(f"  {RERANKER_MODEL}")
    print()

    return CrossEncoder(RERANKER_MODEL)


def rerank_documents(
    query: str,
    documents,
    reranker: CrossEncoder,
    top_k: int,
):
    """
    Rerank dense-retrieved candidates using a cross-encoder.
    """

    if not documents:
        return []

    pairs = [
        (query, doc.page_content)
        for doc in documents
    ]

    scores = reranker.predict(pairs)

    scored_documents = list(
        zip(documents, scores)
    )

    scored_documents.sort(
        key=lambda x: float(x[1]),
        reverse=True,
    )

    return [
        doc
        for doc, _score in scored_documents[:top_k]
    ]


# ---------------------------------------------------------------------
# Pretty printing
# ---------------------------------------------------------------------

def print_result(
    company: str,
    question_data: Dict,
    dense_docs,
    reranked_docs,
):
    question = question_data["question"]
    relevant_chunks = question_data["relevant_chunks"]

    dense_rank = calculate_rank(
        dense_docs,
        relevant_chunks,
    )

    reranked_rank = calculate_rank(
        reranked_docs,
        relevant_chunks,
    )

    print()
    print("=" * 80)
    print(f"{company.upper()} — {question_data['name']}")
    print("=" * 80)

    print()
    print("Question:")
    print(f"  {question}")

    print()
    print("DENSE")
    print("-" * 80)

    if dense_rank is None:
        print("  Relevant chunk: NOT FOUND")
    else:
        print(f"  Relevant rank: {dense_rank}")

    print(
        f"  Hit@1: {'✓' if hit_at_k(dense_rank, 1) else '✗'}"
    )
    print(
        f"  Hit@3: {'✓' if hit_at_k(dense_rank, 3) else '✗'}"
    )
    print(
        f"  Hit@5: {'✓' if hit_at_k(dense_rank, 5) else '✗'}"
    )

    print()
    print("RERANKED")
    print("-" * 80)

    if reranked_rank is None:
        print("  Relevant chunk: NOT FOUND")
    else:
        print(f"  Relevant rank: {reranked_rank}")

    print(
        f"  Hit@1: {'✓' if hit_at_k(reranked_rank, 1) else '✗'}"
    )
    print(
        f"  Hit@3: {'✓' if hit_at_k(reranked_rank, 3) else '✗'}"
    )
    print(
        f"  Hit@5: {'✓' if hit_at_k(reranked_rank, 5) else '✗'}"
    )

    print()
    print("RANK CHANGE")
    print("-" * 80)

    if dense_rank is None and reranked_rank is None:
        print("  No relevant chunk found by either pipeline.")

    elif dense_rank is None:
        print(
            "  ✓ Reranker recovered relevant evidence."
        )

    elif reranked_rank is None:
        print(
            "  ✗ Reranker lost relevant evidence."
        )

    elif reranked_rank < dense_rank:
        print(
            f"  ✓ Improved: {dense_rank} → {reranked_rank}"
        )

    elif reranked_rank > dense_rank:
        print(
            f"  ✗ Worse: {dense_rank} → {reranked_rank}"
        )

    else:
        print(
            f"  = Unchanged: rank {dense_rank}"
        )


# ---------------------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------------------

def main():

    print("=" * 80)
    print("PDF RAG — DENSE vs CROSS-ENCODER A/B EVALUATION")
    print("=" * 80)

    print()
    print(f"Index       : {INDEX_NAME}")
    print(f"Dense Top-K : {DENSE_K}")
    print(f"Final Top-K : {FINAL_K}")
    print(f"Questions   : 20")
    print(f"Reranker    : {RERANKER_MODEL}")

    print()
    print("=" * 80)
    print("Loading reranker")
    print("=" * 80)

    reranker = load_reranker()

    # -----------------------------------------------------------------
    # Aggregate metrics
    # -----------------------------------------------------------------

    total_questions = 0

    dense_hit1 = 0
    dense_hit3 = 0
    dense_hit5 = 0

    rerank_hit1 = 0
    rerank_hit3 = 0
    rerank_hit5 = 0

    dense_mrr = 0.0
    rerank_mrr = 0.0

    improvements = 0
    regressions = 0
    unchanged = 0

    # -----------------------------------------------------------------
    # Evaluate each company
    # -----------------------------------------------------------------

    for company, questions in QUESTIONS.items():

        print()
        print()
        print("#" * 80)
        print(f"# {company.upper()}")
        print("#" * 80)

        print()
        print("Connecting to namespace...")

        retriever = get_pdf_retriever(
            company,
            INDEX_NAME,
            k=DENSE_K,
        )

        print("✓ Vector store connected")

        for question_data in questions:

            total_questions += 1

            question = question_data["question"]
            relevant_chunks = question_data["relevant_chunks"]

            print()
            print("-" * 80)
            print(
                f"QUESTION {total_questions}: "
                f"{question_data['name']}"
            )
            print("-" * 80)

            print()
            print(f"Query: {question}")

            # ---------------------------------------------------------
            # Dense retrieval
            # ---------------------------------------------------------

            dense_docs = retriever.invoke(question)

            # ---------------------------------------------------------
            # Cross-encoder reranking
            # ---------------------------------------------------------

            reranked_docs = rerank_documents(
                query=question,
                documents=dense_docs,
                reranker=reranker,
                top_k=FINAL_K,
            )

            # ---------------------------------------------------------
            # Ranks
            # ---------------------------------------------------------

            dense_rank = calculate_rank(
                dense_docs,
                relevant_chunks,
            )

            rerank_rank = calculate_rank(
                reranked_docs,
                relevant_chunks,
            )

            # ---------------------------------------------------------
            # Dense metrics
            # ---------------------------------------------------------

            if hit_at_k(dense_rank, 1):
                dense_hit1 += 1

            if hit_at_k(dense_rank, 3):
                dense_hit3 += 1

            if hit_at_k(dense_rank, 5):
                dense_hit5 += 1

            dense_mrr += reciprocal_rank(dense_rank)

            # ---------------------------------------------------------
            # Reranked metrics
            # ---------------------------------------------------------

            if hit_at_k(rerank_rank, 1):
                rerank_hit1 += 1

            if hit_at_k(rerank_rank, 3):
                rerank_hit3 += 1

            if hit_at_k(rerank_rank, 5):
                rerank_hit5 += 1

            rerank_mrr += reciprocal_rank(rerank_rank)

            # ---------------------------------------------------------
            # Compare
            # ---------------------------------------------------------

            if (
                dense_rank is not None
                and rerank_rank is not None
                and rerank_rank < dense_rank
            ):
                improvements += 1

            elif (
                dense_rank is not None
                and rerank_rank is not None
                and rerank_rank > dense_rank
            ):
                regressions += 1

            elif (
                dense_rank == rerank_rank
            ):
                unchanged += 1

            # ---------------------------------------------------------
            # Print result
            # ---------------------------------------------------------

            print_result(
                company,
                question_data,
                dense_docs,
                reranked_docs,
            )

    # -----------------------------------------------------------------
    # Final metrics
    # -----------------------------------------------------------------

    print()
    print()
    print("=" * 80)
    print("FINAL A/B EVALUATION")
    print("=" * 80)

    print()
    print(f"Questions evaluated : {total_questions}")

    print()
    print("-" * 80)
    print("DENSE RETRIEVAL")
    print("-" * 80)

    print(
        f"Hit@1 : "
        f"{dense_hit1 / total_questions * 100:.2f}%"
    )

    print(
        f"Hit@3 : "
        f"{dense_hit3 / total_questions * 100:.2f}%"
    )

    print(
        f"Hit@5 : "
        f"{dense_hit5 / total_questions * 100:.2f}%"
    )

    print(
        f"MRR   : "
        f"{dense_mrr / total_questions:.4f}"
    )

    print()
    print("-" * 80)
    print("DENSE + CROSS-ENCODER")
    print("-" * 80)

    print(
        f"Hit@1 : "
        f"{rerank_hit1 / total_questions * 100:.2f}%"
    )

    print(
        f"Hit@3 : "
        f"{rerank_hit3 / total_questions * 100:.2f}%"
    )

    print(
        f"Hit@5 : "
        f"{rerank_hit5 / total_questions * 100:.2f}%"
    )

    print(
        f"MRR   : "
        f"{rerank_mrr / total_questions:.4f}"
    )

    print()
    print("-" * 80)
    print("RANKING CHANGES")
    print("-" * 80)

    print(f"Improved   : {improvements}")
    print(f"Regressed  : {regressions}")
    print(f"Unchanged  : {unchanged}")

    print()
    print("=" * 80)
    print("EXPERIMENT COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()