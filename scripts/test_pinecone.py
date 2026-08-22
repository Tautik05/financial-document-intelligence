import statistics
import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)




from app.ingestion.structure import (
    parse_docx_structure,
)

from app.chunking.structure_aware import (
    chunk_structured_elements,
)

from app.retrieval.vector_store import (
    add_documents,
)

from langchain_core.documents import (
    Document,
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

        metadata = chunk["metadata"]

        document_metadata = {
            "document_id": DOCUMENT_ID,
            "company": "Microsoft",
            "report_year": 2023,
            "document_type": "annual_report",
            "chunk_id": metadata["chunk_id"],
            "has_table": metadata["has_table"],
        }

        if metadata["section"] is not None:
            document_metadata["section"] = (
                metadata["section"]
            )

        if metadata["major_heading"] is not None:
            document_metadata["major_heading"] = (
                metadata["major_heading"]
            )

        if metadata["minor_heading"] is not None:
            document_metadata["minor_heading"] = (
                metadata["minor_heading"]
            )

        document = Document(
            page_content=chunk["text"],
            metadata=document_metadata,
        )

        documents.append(document)

    return documents


if __name__ == "__main__":

    print("=" * 80)
    print("PINECONE INGESTION TEST")
    print("=" * 80)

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

    documents = (
        build_langchain_documents(
            chunks
        )
    )

    print(
        f"LangChain Documents: "
        f"{len(documents)}"
    )

    print(
        "\nUploading documents to Pinecone..."
    )

    vector_store = add_documents(
        documents=documents,
        document_id=DOCUMENT_ID,
    )

    print(
        "\n" + "=" * 80
    )

    print(
        "PASS: Documents successfully "
        "stored in Pinecone."
    )