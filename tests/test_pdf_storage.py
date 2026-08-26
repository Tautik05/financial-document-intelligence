from pathlib import Path
import uuid
import sys

# Allow imports from project root
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

from app.storage.pdf_storage import (
    upload_pdf,
    download_pdf,
    delete_pdf,
)


TEST_PDF = Path(
    "tests/GOOG-10-Q-Q1-2026.pdf"
)


def main() -> None:

    if not TEST_PDF.exists():
        raise FileNotFoundError(
            f"Test PDF not found: {TEST_PDF}"
        )

    document_id = str(
        uuid.uuid4()
    )

    print(
        f"Testing document: {document_id}"
    )

    # ------------------------------------------------------------
    # 1. Read local test PDF
    # ------------------------------------------------------------

    file_bytes = TEST_PDF.read_bytes()

    print(
        f"PDF size: {len(file_bytes)} bytes"
    )

    # ------------------------------------------------------------
    # 2. Upload
    # ------------------------------------------------------------

    storage_key = upload_pdf(
        document_id=document_id,
        file_bytes=file_bytes,
    )

    print(
        f"Uploaded: {storage_key}"
    )

    # ------------------------------------------------------------
    # 3. Download
    # ------------------------------------------------------------

    downloaded_bytes = download_pdf(
        storage_key
    )

    print(
        f"Downloaded: "
        f"{len(downloaded_bytes)} bytes"
    )

    if downloaded_bytes != file_bytes:
        raise RuntimeError(
            "Downloaded PDF does not match "
            "the uploaded PDF."
        )

    print(
        "Upload/download verification passed."
    )

    # ------------------------------------------------------------
    # 4. Delete
    # ------------------------------------------------------------

    delete_pdf(
        storage_key
    )

    print(
        "PDF deleted successfully."
    )


if __name__ == "__main__":
    main()