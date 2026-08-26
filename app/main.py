from __future__ import annotations

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)

from sqlalchemy.orm import Session

from app.database.connection import (
    get_db,
)

from app.services.document_service import (
    create_document,
)


# ============================================================================
# APPLICATION
# ============================================================================

app = FastAPI(
    title="Financial Document Intelligence API",
    version="1.0.0",
)


# ============================================================================
# HEALTH
# ============================================================================


@app.get("/health")
def health_check() -> dict[str, str]:

    return {
        "status": "ok"
    }


# ============================================================================
# DOCUMENT UPLOAD
# ============================================================================


@app.post("/api/documents")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload and process a financial PDF.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    if not file.filename.lower().endswith(
        ".pdf"
    ):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported.",
        )

    try:

        pdf_bytes = await file.read()

        document = create_document(
            db=db,
            filename=file.filename,
            pdf_bytes=pdf_bytes,
        )

        return {
            "document_id": str(
                document.document_id
            ),
            "filename": (
                document.original_filename
            ),
            "status": (
                document.status.value
            ),
            "created_at": (
                document.created_at
            ),
            "expires_at": (
                document.expires_at
            ),
        }

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        print(
            "DOCUMENT PROCESSING ERROR:",
            repr(exc),
        )

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc