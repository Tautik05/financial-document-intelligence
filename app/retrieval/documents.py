from typing import Any

from langchain_core.documents import Document


def chunks_to_documents(
    chunks: list[dict[str, Any]],
    document_id: str,
    company: str,
    report_year: int,
    document_type: str = "annual_report",
) -> list[Document]:
    """
    Convert our custom financial-report chunks into
    LangChain Document objects.

    The existing parser and chunker remain completely
    independent of LangChain.
    """

    documents = []

    for chunk in chunks:

        metadata = chunk["metadata"]

        document_metadata = {
            "document_id": document_id,
            "company": company,
            "report_year": report_year,
            "document_type": document_type,

            "chunk_id": metadata["chunk_id"],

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

            "has_heading": metadata.get(
                "has_heading",
                False,
            ),
        }

        documents.append(
            Document(
                page_content=chunk["text"],
                metadata=document_metadata,
            )
        )

    return documents