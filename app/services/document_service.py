from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.database.models import (
    Document,
    DocumentStatus,
)

from app.storage.pdf_storage import (
    upload_pdf,
    delete_pdf,
)


DOCUMENT_TTL_HOURS = 12


def create_document(
    db: Session,
    filename: str,
    file_bytes: bytes,
) -> Document:
    """
    Create a new document and store its PDF.

    The document initially enters PROCESSING state.

    Database metadata and the original PDF are associated
    using the same document_id.
    """

    if not filename:
        raise ValueError(
            "filename cannot be empty"
        )

    if not file_bytes:
        raise ValueError(
            "file_bytes cannot be empty"
        )

    # ------------------------------------------------------------------
    # 1. Generate document identity
    # ------------------------------------------------------------------

    document_id = uuid.uuid4()

    # ------------------------------------------------------------------
    # 2. Calculate lifecycle timestamps
    # ------------------------------------------------------------------

    created_at = datetime.now(
        timezone.utc
    )

    expires_at = (
        created_at
        + timedelta(
            hours=DOCUMENT_TTL_HOURS
        )
    )

    # ------------------------------------------------------------------
    # 3. Upload PDF to Supabase
    # ------------------------------------------------------------------

    storage_key = upload_pdf(
        document_id=str(document_id),
        file_bytes=file_bytes,
    )

    try:

        # --------------------------------------------------------------
        # 4. Create database record
        # --------------------------------------------------------------

        document = Document(
            document_id=document_id,
            original_filename=filename,
            storage_key=storage_key,
            status=DocumentStatus.PROCESSING,
            created_at=created_at,
            expires_at=expires_at,
        )

        db.add(document)

        db.commit()

        db.refresh(document)

        return document

    except Exception:

        # --------------------------------------------------------------
        # 5. Compensating cleanup
        #
        # If PostgreSQL fails after the PDF was uploaded,
        # remove the orphaned PDF from Supabase.
        # --------------------------------------------------------------

        try:
            delete_pdf(
                storage_key
            )
        except Exception:
            # Do not hide the original database error.
            pass

        db.rollback()

        raise