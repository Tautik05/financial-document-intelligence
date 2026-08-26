from fastapi import (
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)

from app.database.connection import (
    get_db,
)

from app.services.document_service import (
    create_document,
)


app = FastAPI(
    title="Financial Document Intelligence",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


@app.post("/api/documents")
def upload_document(
    file: UploadFile = File(...),
):
    ...