import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from langchain_core.documents import (
    Document,
)

from app.ingestion.structure import (
    parse_docx_structure,
)

from app.chunking.structure_aware import (
    chunk_structured_elements,
)

from app.retrieval.vector_store import (
    get_retriever,
)

from app.retrieval.hybrid import (
    create_bm25_retriever,
    hybrid_retrieve,
)

from app.evaluation.retrieval import (
    load_benchmark,
    resolve_expected_chunk_ids,
    calculate_hit_at_k,
    calculate_metrics,
    calculate_category_metrics,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)

BENCHMARK_PATH = (
    "data/evaluation/"
    "retrieval_benchmark.json"
)

DOCUMENT_ID = (
    "microsoft_2023"
)

FINAL_K = 10


def build_langchain_documents(
    chunks,
) -> list[Document]:
    """
    Convert structured chunks into LangChain Documents.

    These documents are used by BM25.
    """

    documents = []

    for chunk in chunks:

        metadata = chunk[
            "metadata"
        ]

        document = Document(
            page_content=chunk[
                "text"
            ],
            metadata={
                "document_id": DOCUMENT_ID,
                "company": "Microsoft",
                "report_year": 2023,
                "document_type": (
                    "annual_report"
                ),
                "chunk_id": metadata[
                    "chunk_id"
                ],
                "section": metadata.get(
                    "section"
                ),
                "major_heading": metadata.get(
                    "major_heading"
                ),
                "minor_heading": metadata.get(
                    "minor_heading"
                ),
                "has_table": metadata.get(
                    "has_table",
                    False,
                ),
            },
        )

        documents.append(
            document
        )

    return documents


def evaluate_vector_retrieval(
    questions,
    vector_retriever,
):
    """
    Evaluate Pinecone vector retrieval.
    """

    results = []

    for question in questions:

        retrieved_documents = (
            vector_retriever.invoke(
                question["question"]
            )
        )[:FINAL_K]

        retrieved_chunk_ids = [
            int(
                document.metadata[
                    "chunk_id"
                ]
            )
            for document
            in retrieved_documents
        ]

        expected_chunk_ids = [
            int(chunk_id)
            for chunk_id
            in question[
                "expected_chunk_ids"
            ]
        ]

        result = {
            "id": question["id"],
            "category": question[
                "category"
            ],
            "question": question[
                "question"
            ],
            "expected_chunk_ids": (
                expected_chunk_ids
            ),
            "retrieved_chunk_ids": (
                retrieved_chunk_ids
            ),
        }

        for k in (
            1,
            3,
            5,
            10,
        ):

            result[
                f"hit_at_{k}"
            ] = calculate_hit_at_k(
                retrieved_chunk_ids,
                expected_chunk_ids,
                k,
            )

        results.append(
            result
        )

    return results


def evaluate_hybrid_retrieval(
    questions,
    vector_retriever,
    bm25_retriever,
):
    """
    Evaluate hybrid retrieval using
    vector search + BM25 + RRF.
    """

    results = []

    for question in questions:

        retrieved_documents = (
            hybrid_retrieve(
                query=question[
                    "question"
                ],
                vector_retriever=(
                    vector_retriever
                ),
                bm25_retriever=(
                    bm25_retriever
                ),
                k=FINAL_K,
            )
        )

        retrieved_chunk_ids = [
            int(
                document.metadata[
                    "chunk_id"
                ]
            )
            for document
            in retrieved_documents
        ]

        expected_chunk_ids = [
            int(chunk_id)
            for chunk_id
            in question[
                "expected_chunk_ids"
            ]
        ]

        result = {
            "id": question["id"],
            "category": question[
                "category"
            ],
            "question": question[
                "question"
            ],
            "expected_chunk_ids": (
                expected_chunk_ids
            ),
            "retrieved_chunk_ids": (
                retrieved_chunk_ids
            ),
        }

        for k in (
            1,
            3,
            5,
            10,
        ):

            result[
                f"hit_at_{k}"
            ] = calculate_hit_at_k(
                retrieved_chunk_ids,
                expected_chunk_ids,
                k,
            )

        results.append(
            result
        )

    return results


def print_metrics(
    title,
    results,
):
    """
    Print overall retrieval metrics.
    """

    metrics = calculate_metrics(
        results
    )

    print(
        "\n" + "=" * 100
    )

    print(title)

    print(
        "=" * 100
    )

    print(
        f"Questions evaluated: "
        f"{len(results)}"
    )

    print(
        f"Hit@1:  "
        f"{metrics['hit_at_1']:.1f}%"
    )

    print(
        f"Hit@3:  "
        f"{metrics['hit_at_3']:.1f}%"
    )

    print(
        f"Hit@5:  "
        f"{metrics['hit_at_5']:.1f}%"
    )

    print(
        f"Hit@10: "
        f"{metrics['hit_at_10']:.1f}%"
    )


def print_comparison(
    vector_results,
    hybrid_results,
):
    """
    Compare vector and hybrid retrieval.
    """

    vector_metrics = (
        calculate_metrics(
            vector_results
        )
    )

    hybrid_metrics = (
        calculate_metrics(
            hybrid_results
        )
    )

    print(
        "\n" + "=" * 100
    )

    print(
        "VECTOR VS HYBRID RETRIEVAL"
    )

    print(
        "=" * 100
    )

    print(
        f"{'Metric':<15}"
        f"{'Vector':>15}"
        f"{'Hybrid':>15}"
        f"{'Change':>15}"
    )

    print("-" * 60)

    for k in (
        1,
        3,
        5,
        10,
    ):

        vector_score = (
            vector_metrics[
                f"hit_at_{k}"
            ]
        )

        hybrid_score = (
            hybrid_metrics[
                f"hit_at_{k}"
            ]
        )

        change = (
            hybrid_score
            - vector_score
        )

        print(
            f"{f'Hit@{k}':<15}"
            f"{vector_score:>14.1f}%"
            f"{hybrid_score:>14.1f}%"
            f"{change:>+14.1f}pp"
        )


def print_category_comparison(
    vector_results,
    hybrid_results,
):
    """
    Compare retrieval performance
    by benchmark category.
    """

    vector_categories = (
        calculate_category_metrics(
            vector_results
        )
    )

    hybrid_categories = (
        calculate_category_metrics(
            hybrid_results
        )
    )

    print(
        "\n" + "=" * 100
    )

    print(
        "CATEGORY COMPARISON — HIT@5"
    )

    print(
        "=" * 100
    )

    print(
        f"{'Category':<25}"
        f"{'Vector':>15}"
        f"{'Hybrid':>15}"
        f"{'Change':>15}"
    )

    print("-" * 70)

    for category in sorted(
        vector_categories
    ):

        vector_score = (
            vector_categories[
                category
            ]["hit_at_5"]
        )

        hybrid_score = (
            hybrid_categories[
                category
            ]["hit_at_5"]
        )

        change = (
            hybrid_score
            - vector_score
        )

        print(
            f"{category:<25}"
            f"{vector_score:>14.1f}%"
            f"{hybrid_score:>14.1f}%"
            f"{change:>+14.1f}pp"
        )


def print_changed_questions(
    vector_results,
    hybrid_results,
):
    """
    Show questions where hybrid retrieval
    changes the Hit@5 result.
    """

    vector_by_id = {
        result["id"]: result
        for result in vector_results
    }

    hybrid_by_id = {
        result["id"]: result
        for result in hybrid_results
    }

    improved = []
    degraded = []

    for question_id in vector_by_id:

        vector_hit = (
            vector_by_id[
                question_id
            ]["hit_at_5"]
        )

        hybrid_hit = (
            hybrid_by_id[
                question_id
            ]["hit_at_5"]
        )

        if (
            not vector_hit
            and hybrid_hit
        ):

            improved.append(
                question_id
            )

        elif (
            vector_hit
            and not hybrid_hit
        ):

            degraded.append(
                question_id
            )

    print(
        "\n" + "=" * 100
    )

    print(
        "HYBRID RETRIEVAL CHANGES — HIT@5"
    )

    print(
        "=" * 100
    )

    print(
        f"Improved questions: "
        f"{len(improved)}"
    )

    for question_id in improved:

        question = vector_by_id[
            question_id
        ]["question"]

        print(
            f"  + {question_id}: "
            f"{question}"
        )

    print(
        f"\nDegraded questions: "
        f"{len(degraded)}"
    )

    for question_id in degraded:

        question = vector_by_id[
            question_id
        ]["question"]

        print(
            f"  - {question_id}: "
            f"{question}"
        )


def main():

    print(
        "=" * 100
    )

    print(
        "VECTOR VS HYBRID RETRIEVAL BENCHMARK"
    )

    print(
        "=" * 100
    )

    print(
        f"\nDocument: "
        f"{DOCUMENT_ID}"
    )

    # ======================================================================
    # PARSE
    # ======================================================================

    print(
        "\nParsing document..."
    )

    elements = parse_docx_structure(
        FILE_PATH
    )

    print(
        f"Structured elements: "
        f"{len(elements)}"
    )

    # ======================================================================
    # CHUNK
    # ======================================================================

    print(
        "\nChunking document..."
    )

    chunks = chunk_structured_elements(
        elements,
        max_chars=3000,
        min_chars=500,
        overlap_paragraphs=1,
    )

    print(
        f"Chunks: {len(chunks)}"
    )

    # ======================================================================
    # LANGCHAIN DOCUMENTS
    # ======================================================================

    documents = (
        build_langchain_documents(
            chunks
        )
    )

    print(
        f"LangChain Documents: "
        f"{len(documents)}"
    )

    # ======================================================================
    # BENCHMARK
    # ======================================================================

    benchmark = load_benchmark(
        BENCHMARK_PATH
    )

    questions = (
        resolve_expected_chunk_ids(
            chunks,
            benchmark,
        )
    )

    print(
        f"Benchmark questions: "
        f"{len(questions)}"
    )

    unresolved = [
        question
        for question in questions
        if not question[
            "expected_chunk_ids"
        ]
    ]

    if unresolved:

        print(
            "\nWARNING: "
            "Unresolved benchmark questions:"
        )

        for question in unresolved:

            print(
                f"  {question['id']}: "
                f"{question['question']}"
            )

        return

    print(
        "\nPASS: All benchmark questions "
        "resolved to source chunks."
    )

    # ======================================================================
    # VECTOR RETRIEVER
    # ======================================================================

    print(
        "\nConnecting to Pinecone..."
    )

    VECTOR_CANDIDATES = 20
    BM25_CANDIDATES = 20
    FINAL_K = 10

    vector_retriever = get_retriever(
        document_id=DOCUMENT_ID,
        k=VECTOR_CANDIDATES,
    )

    print(
        "Vector retriever created."
    )

    # ======================================================================
    # BM25
    # ======================================================================

    print(
        "\nCreating BM25 retriever..."
    )

    bm25_retriever = (
        create_bm25_retriever(
            documents,
            k=BM25_CANDIDATES,
        )
    )

    print(
        "BM25 retriever created."
    )

    # ======================================================================
    # VECTOR EVALUATION
    # ======================================================================

    print(
        "\nRunning vector retrieval benchmark..."
    )

    vector_results = (
        evaluate_vector_retrieval(
            questions,
            vector_retriever,
        )
    )

    # ======================================================================
    # HYBRID EVALUATION
    # ======================================================================

    print(
        "\nRunning hybrid retrieval benchmark..."
    )

    hybrid_results = (
        evaluate_hybrid_retrieval(
            questions,
            vector_retriever,
            bm25_retriever,
        )
    )

    # ======================================================================
    # RESULTS
    # ======================================================================

    print_metrics(
        "VECTOR RETRIEVAL RESULTS",
        vector_results,
    )

    print_metrics(
        "HYBRID RETRIEVAL RESULTS",
        hybrid_results,
    )

    print_comparison(
        vector_results,
        hybrid_results,
    )

    print_category_comparison(
        vector_results,
        hybrid_results,
    )

    print_changed_questions(
        vector_results,
        hybrid_results,
    )

    print(
        "\n" + "=" * 100
    )

    print(
        "RETRIEVAL BENCHMARK COMPLETE"
    )

    print(
        "=" * 100
    )


if __name__ == "__main__":

    main()