from supabase import Client, create_client

from app.config import (
    SUPABASE_BUCKET_NAME,
    SUPABASE_SECRET_KEY,
    SUPABASE_URL,
    validate_settings,
)


def create_supabase_client() -> Client:
    """
    Create a Supabase client for backend-only
    storage operations.
    """

    validate_settings()

    return create_client(
        SUPABASE_URL,
        SUPABASE_SECRET_KEY,
    )


# ============================================================================
# STORAGE PATH
# ============================================================================


def build_storage_key(
    document_id: str,
) -> str:
    """
    Build the object key used to store a document in Supabase Storage.

    Each document gets its own logical folder.
    """

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    return (
        f"documents/"
        f"{document_id}/"
        f"report.pdf"
    )


# ============================================================================
# UPLOAD
# ============================================================================


def upload_pdf(
    document_id: str,
    file_bytes: bytes,
) -> str:
    """
    Upload a PDF to Supabase Storage.

    Returns
    -------
    str
        Storage key of the uploaded PDF.
    """

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    if not file_bytes:
        raise ValueError(
            "file_bytes cannot be empty"
        )

    supabase = create_supabase_client()

    storage_key = build_storage_key(
        document_id
    )

    response = (
        supabase.storage
        .from_(SUPABASE_BUCKET_NAME)
        .upload(
            path=storage_key,
            file=file_bytes,
            file_options={
                "content-type": "application/pdf",
                "upsert": False,
            },
        )
    )

    if response is None:
        raise RuntimeError(
            "Supabase Storage upload failed."
        )

    return storage_key


# ============================================================================
# DOWNLOAD
# ============================================================================


def download_pdf(
    storage_key: str,
) -> bytes:
    """
    Download a PDF from Supabase Storage.
    """

    if not storage_key:
        raise ValueError(
            "storage_key cannot be empty"
        )

    supabase = create_supabase_client()

    response = (
        supabase.storage
        .from_(SUPABASE_BUCKET_NAME)
        .download(
            storage_key
        )
    )

    if not response:
        raise RuntimeError(
            "Supabase Storage download failed."
        )

    return response


# ============================================================================
# DELETE
# ============================================================================


def delete_pdf(
    storage_key: str,
) -> None:
    """
    Permanently delete a PDF from Supabase Storage.
    """

    if not storage_key:
        raise ValueError(
            "storage_key cannot be empty"
        )

    supabase = create_supabase_client()

    response = (
        supabase.storage
        .from_(SUPABASE_BUCKET_NAME)
        .remove(
            [storage_key]
        )
    )

    if response is None:
        raise RuntimeError(
            "Supabase Storage deletion failed."
        )    