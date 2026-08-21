import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.chunking.structure_aware import (
    chunk_structured_elements,
)

from app.ingestion.structure import (
    parse_docx_structure,
)

from app.retrieval.documents import (
    chunks_to_documents,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)


if __name__ == "__main__":

    elements = parse_docx_structure(
        FILE_PATH
    )

    chunks = chunk_structured_elements(
        elements,
        max_chars=3000,
        min_chars=500,
        overlap_paragraphs=1,
    )

    documents = chunks_to_documents(
        chunks=chunks,
        document_id="microsoft_2023",
        company="Microsoft",
        report_year=2023,
    )

    print(
        "=" * 80
    )

    print(
        "LANGCHAIN DOCUMENT TEST"
    )

    print(
        "=" * 80
    )

    print(
        f"Chunks: {len(chunks)}"
    )

    print(
        f"LangChain Documents: "
        f"{len(documents)}"
    )

    if documents:

        document = documents[0]

        print(
            "\nFirst Document"
        )

        print(
            "-" * 80
        )

        print(
            f"Type: "
            f"{type(document).__name__}"
        )

        print(
            f"Characters: "
            f"{len(document.page_content)}"
        )

        print(
            "\nMetadata:"
        )

        for key, value in (
            document.metadata.items()
        ):

            print(
                f"{key}: {value}"
            )

        print(
            "\nContent preview:"
        )

        print(
            document.page_content[:500]
        )

    assert len(documents) == len(chunks)

    for document in documents:

        assert document.page_content.strip()

        assert (
            "document_id"
            in document.metadata
        )

        assert (
            "company"
            in document.metadata
        )

        assert (
            "report_year"
            in document.metadata
        )

        assert (
            "chunk_id"
            in document.metadata
        )

    print(
        "\nPASS: LangChain document "
        "conversion is consistent."
    )