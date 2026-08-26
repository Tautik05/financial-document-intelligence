from __future__ import annotations

import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.database.models import (
    Document,
    DocumentStatus,
)

from app.storage.pdf_storage import (
    upload_pdf,
    download_pdf,
    delete_pdf,
    build_storage_key,
)

from app.ingestion.pdf_parser import (
    parse_pdf,
)

from app.ingestion.structure_analyzer import (
    analyze_structure,
)

from app.ingestion.pdf_chunker import (
    chunk_document,
)

from app.retrieval.vector_store import (
    add_pdf_chunks,
)


# ============================================================================
# CONFIGURATION
# ============================================================================

DOCUMENT_EXPIRATION_HOURS = 12

PINECONE_INDEX_NAME = (
    "financial-document-rag-pdf"
)


# ============================================================================
# DOCUMENT PROCESSING
# ============================================================================


def process_document(
    document: Document,
    db: Session,
) -> Document:
    """
    Process an already-created document.

    Pipeline:

        Supabase
            ↓
        temporary processing file
            ↓
        PDF parser
            ↓
        structure analyzer
            ↓
        chunker
            ↓
        embeddings
            ↓
        Pinecone
            ↓
        READY

    The temporary file exists only during processing.
    The permanent PDF remains in Supabase Storage.
    """

    temporary_path: Path | None = None

    try:

        # --------------------------------------------------------------
        # 1. Download PDF from Supabase
        # --------------------------------------------------------------

        pdf_bytes = download_pdf(
            document.storage_key
        )

        if not pdf_bytes:
            raise RuntimeError(
                "Downloaded PDF is empty."
            )

        # --------------------------------------------------------------
        # 2. Create temporary processing file
        # --------------------------------------------------------------

        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False,
        ) as temporary_file:

            temporary_file.write(
                pdf_bytes
            )

            temporary_path = Path(
                temporary_file.name
            )

        # --------------------------------------------------------------
        # 3. Parse PDF
        # --------------------------------------------------------------

        elements = parse_pdf(
            str(temporary_path)
        )

        if not elements:
            raise RuntimeError(
                "PDF parser produced no elements."
            )

        # --------------------------------------------------------------
        # 4. Analyze document structure
        # --------------------------------------------------------------

        analyzed_elements = (
            analyze_structure(
                elements
            )
        )

        if not analyzed_elements:
            raise RuntimeError(
                "Structure analyzer produced no elements."
            )

        # --------------------------------------------------------------
        # 5. Chunk document
        # --------------------------------------------------------------

        chunks = chunk_document(
            analyzed_elements
        )

        if not chunks:
            raise RuntimeError(
                "Chunker produced no chunks."
            )

        print(
            f"Generated {len(chunks)} "
            f"chunks for document "
            f"{document.document_id}"
        )

        # --------------------------------------------------------------
        # 6. Generate embeddings + upload to Pinecone
        #
        # IMPORTANT:
        # document_id becomes the Pinecone namespace.
        # --------------------------------------------------------------

        add_pdf_chunks(
            chunks=chunks,
            document_id=str(
                document.document_id
            ),
            index_name=PINECONE_INDEX_NAME,
        )

        # --------------------------------------------------------------
        # 7. Mark document READY
        # --------------------------------------------------------------

        document.status = (
            DocumentStatus.READY
        )

        db.commit()
        db.refresh(document)

        return document

    except Exception:

        # --------------------------------------------------------------
        # Processing failed.
        # --------------------------------------------------------------

        document.status = (
            DocumentStatus.FAILED
        )

        db.commit()

        raise

    finally:

        # --------------------------------------------------------------
        # 8. Always remove temporary file
        # --------------------------------------------------------------

        if (
            temporary_path is not None
            and temporary_path.exists()
        ):

            try:
                temporary_path.unlink()
            except OSError:
                pass


# ============================================================================
# CREATE DOCUMENT
# ============================================================================



def create_document(
    db: Session,
    filename: str,
    pdf_bytes: bytes,
) -> Document:

    if not filename:
        raise ValueError(
            "filename must not be empty."
        )

    if not filename.lower().endswith(".pdf"):
        raise ValueError(
            "Only PDF files are supported."
        )

    if not pdf_bytes:
        raise ValueError(
            "PDF file is empty."
        )

    print("1. Received PDF:", filename)
    print("2. PDF size:", len(pdf_bytes))

    document_id = uuid.uuid4()

    print(
        "3. Generated document_id:",
        document_id,
    )

    storage_key = build_storage_key(
        str(document_id)
    )

    print(
        "4. Storage key:",
        storage_key,
    )

    now = datetime.now(
        timezone.utc
    )

    expires_at = (
        now
        + timedelta(
            hours=DOCUMENT_EXPIRATION_HOURS
        )
    )

    document = Document(
        document_id=document_id,
        original_filename=filename,
        storage_key=storage_key,
        status=DocumentStatus.PROCESSING,
        created_at=now,
        expires_at=expires_at,
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    print(
        "5. PostgreSQL record created"
    )

    try:

        upload_pdf(
            document_id=str(document_id),
            file_bytes=pdf_bytes,
        )

        print(
            "6. PDF uploaded to Supabase"
        )

        return process_document(
            document=document,
            db=db,
        )

    except Exception:

        document.status = (
            DocumentStatus.FAILED
        )

        db.commit()

        try:
            delete_pdf(storage_key)
        except Exception:
            pass

        raise