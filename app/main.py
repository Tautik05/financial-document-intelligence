from __future__ import annotations
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from uuid import UUID

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.database.models import (
    Document,
    DocumentStatus,
)

from app.services.document_service import (
    create_document,
)

from app.generation.rag_chain import (
    answer_question,
)

from app.schemas.document import (
    DocumentResponse,
    QueryRequest,
    QueryResponse,
)


# ============================================================================
# APPLICATION
# ============================================================================

app = FastAPI(
    title="Financial Document Intelligence API",
    version="1.0.0",
)


# ============================================================================
# FRONTEND
# ============================================================================

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static",
)


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(
        FRONTEND_DIR / "index.html"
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

@app.post(
    "/api/documents",
    response_model=DocumentResponse,
)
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

    if not file.filename.lower().endswith(".pdf"):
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
            "deleted_at": (
                document.deleted_at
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
            detail="Document processing failed.",
        ) from exc


# ============================================================================
# DOCUMENT QUERY
# ============================================================================

@app.post(
    "/api/documents/{document_id}/query",
    response_model=QueryResponse,
)
def query_document(
    document_id: UUID,
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    """
    Ask a question about an uploaded financial PDF.
    """

    # ------------------------------------------------------------------------
    # 1. Validate question
    # ------------------------------------------------------------------------

    if not request.question.strip():

        raise HTTPException(
            status_code=400,
            detail="Question must not be empty.",
        )

    # ------------------------------------------------------------------------
    # 2. Find document in PostgreSQL
    # ------------------------------------------------------------------------

    document = db.get(
        Document,
        document_id,
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    # ------------------------------------------------------------------------
    # 3. Make sure document is ready
    # ------------------------------------------------------------------------

    if document.status != DocumentStatus.READY:

        raise HTTPException(
            status_code=409,
            detail=(
                f"Document is not ready. "
                f"Current status: "
                f"{document.status.value}"
            ),
        )

    # ------------------------------------------------------------------------
    # 4. Run existing RAG pipeline
    # ------------------------------------------------------------------------

    try:

        result = answer_question(
            document_id=str(
                document.document_id
            ),
            question=request.question.strip(),
        )

        return {
            "document_id": str(
                document.document_id
            ),
            "question": (
                request.question.strip()
            ),
            "answer": result["answer"],
            "sources": result["sources"],
        }

    except Exception as exc:

        print(
            "QUERY PROCESSING ERROR:",
            repr(exc),
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to answer the question.",
        ) from exc


# ============================================================================
# DOCUMENT DETAILS
# ============================================================================

@app.get(
    "/api/documents/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Get the status and metadata of an uploaded document.
    """

    document = db.get(
        Document,
        document_id,
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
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
        "deleted_at": (
            document.deleted_at
        ),
    }