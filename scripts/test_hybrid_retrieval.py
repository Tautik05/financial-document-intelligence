import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from langchain_core.documents import Document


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


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)

DOCUMENT_ID = "microsoft_2023"


def build_langchain_documents(
    chunks,
) -> list[Document]:
    """
    Convert structured chunks into LangChain Documents.
    """

    documents = []

    for chunk in chunks:

        metadata = chunk[
            "metadata"
        ]

        documents.append(
            Document(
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
                    "section": metadata[
                        "section"
                    ],
                    "major_heading": metadata[
                        "major_heading"
                    ],
                    "minor_heading": metadata[
                        "minor_heading"
                    ],
                    "has_table": metadata[
                        "has_table"
                    ],
                },
            )
        )

    return documents


QUESTIONS = [
    "What was Microsoft's total revenue in fiscal year 2023?",
    "What were Microsoft's three reportable segments?",
    "What was Intelligent Cloud revenue in fiscal years 2023, 2022, and 2021?",
    "What does Microsoft say about its approach to responsible AI?",
    "What products and services are included in Microsoft's Productivity and Business Processes segment?",
    "What was Microsoft's operating income in fiscal year 2023?",
    "What was Microsoft's revenue in fiscal year 2022?",
    "What does Microsoft's More Personal Computing segment include?",
    "What does Microsoft's Intelligent Cloud segment include?",
    "What does Microsoft's Productivity and Business Processes segment primarily comprise?",
    "How much did Microsoft revenue increase in fiscal year 2023?",
    "How much did Microsoft's cost of revenue increase in fiscal year 2023?",
    "How much did Microsoft's gross margin increase in fiscal year 2023?",
    "What was Microsoft's Microsoft Cloud gross margin percentage in fiscal year 2023?",
    "What was Productivity and Business Processes revenue in fiscal years 2023, 2022, and 2021?",
    "What was More Personal Computing revenue in fiscal years 2023, 2022, and 2021?",
    "What was Microsoft's total operating income in fiscal years 2023, 2022, and 2021?",
    "What was the revenue growth of Productivity and Business Processes in fiscal year 2023?",
    "What was the revenue growth of Intelligent Cloud in fiscal year 2023?",
    "What was the revenue change for More Personal Computing in fiscal year 2023?",
    "What is Microsoft's mission?",
    "What does Microsoft say about AI transforming productivity?",
    "Since when has Microsoft worked on its responsible AI practice?",
    "What does Microsoft say about AI governance and regulation?",
    "What are Microsoft's ambitions for the Intelligent Cloud and Intelligent Edge?",
    "What products are part of Microsoft's productivity and collaboration offerings?",
    "What products are included in Microsoft's More Personal Computing segment?",
    "What does Microsoft say about its cloud business?",
    "How does Microsoft help customers develop and deploy AI safely?",
    "What does Microsoft say about its approach to technology and society?",
]


if __name__ == "__main__":

    print("=" * 100)
    print("HYBRID RETRIEVAL TEST")
    print("=" * 100)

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

    documents = build_langchain_documents(
        chunks
    )

    print(
        f"LangChain Documents: "
        f"{len(documents)}"
    )

    print(
        "\nCreating BM25 retriever..."
    )

    bm25_retriever = create_bm25_retriever(
        documents,
        k=10,
    )

    print(
        "BM25 retriever created."
    )

    print(
        "\nConnecting to Pinecone..."
    )

    vector_retriever = get_retriever(
        document_id=DOCUMENT_ID,
        k=10,
    )

    print(
        "Vector retriever created."
    )

    print(
        "\nRunning hybrid retrieval tests..."
    )

    for question in QUESTIONS:

        print("\n" + "=" * 100)

        print(
            f"QUESTION:\n{question}"
        )

        results = hybrid_retrieve(
            query=question,
            vector_retriever=vector_retriever,
            bm25_retriever=bm25_retriever,
            k=5,
        )

        for rank, document in enumerate(
            results,
            start=1,
        ):

            metadata = document.metadata

            print(
                f"\nRESULT #{rank}"
            )

            print("-" * 80)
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
                document.page_content[:1500]
            )

    print(
        "\n" + "=" * 100
    )

    print(
        "HYBRID RETRIEVAL TEST COMPLETE"
    )