
import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)

from app.retrieval.vector_store import get_pdf_retriever
from tests.retrieval_eval.lnt_questions import QUESTIONS


INDEX_NAME = "financial-document-rag-pdf"
NAMESPACE = "lnt_2025_2026"
TOP_K = 5


def evaluate_question(retriever, item):
    question = item["question"]
    expected_ids = set(item["expected_chunk_ids"])

    docs = retriever.invoke(question)

    retrieved_ids = [
        doc.metadata.get("chunk_id")
        for doc in docs
    ]

    hit_at_1 = bool(expected_ids.intersection(retrieved_ids[:1]))
    hit_at_3 = bool(expected_ids.intersection(retrieved_ids[:3]))
    hit_at_5 = bool(expected_ids.intersection(retrieved_ids[:5]))

    rank = None

    for i, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in expected_ids:
            rank = i
            break

    return {
        "hit_at_1": hit_at_1,
        "hit_at_3": hit_at_3,
        "hit_at_5": hit_at_5,
        "rank": rank,
        "retrieved_ids": retrieved_ids,
    }


def main():
    print("=" * 80)
    print("PDF RAG — L&T RETRIEVAL QUALITY EVALUATION")
    print("=" * 80)

    print(f"\nPinecone index : {INDEX_NAME}")
    print(f"Namespace      : {NAMESPACE}")
    print(f"Top-K          : {TOP_K}")
    print(f"Questions      : {len(QUESTIONS)}")

    print("\n" + "=" * 80)

    print("\nConnecting to L&T namespace...")

    retriever = get_pdf_retriever(
        NAMESPACE,
        INDEX_NAME,
        k=TOP_K,
    )

    print("✓ Vector store connected")

    results = []

    for i, item in enumerate(QUESTIONS, start=1):

        print("\n" + "-" * 80)
        print(f"QUESTION {i}: {item['name']}")
        print("-" * 80)

        print(f"\nQuestion:\n  {item['question']}")
        print("\nRunning retrieval...")

        result = evaluate_question(retriever, item)
        results.append(result)

        if result["hit_at_5"]:
            print("\n✓ Relevant information found")

            print(f"  Rank  : {result['rank']}")
            print(f"  Hit@1 : {'✓' if result['hit_at_1'] else '✗'}")
            print(f"  Hit@3 : {'✓' if result['hit_at_3'] else '✗'}")
            print("  Hit@5 : ✓")

        else:
            print("\n✗ Relevant information NOT found in Top-5")

            print("\nRetrieved chunks:")
            for rank, chunk_id in enumerate(
                result["retrieved_ids"],
                start=1,
            ):
                print(f"  {rank}. {chunk_id}")

    evaluated = len(results)

    hit_at_1 = sum(r["hit_at_1"] for r in results) / evaluated
    hit_at_3 = sum(r["hit_at_3"] for r in results) / evaluated
    hit_at_5 = sum(r["hit_at_5"] for r in results) / evaluated

    print("\n")
    print("=" * 80)
    print("L&T RETRIEVAL EVALUATION SUMMARY")
    print("=" * 80)

    print(f"\nQuestions evaluated : {evaluated}")
    print(f"Hit@1              : {hit_at_1:.2%}")
    print(f"Hit@3              : {hit_at_3:.2%}")
    print(f"Hit@5              : {hit_at_5:.2%}")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()