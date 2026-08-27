from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ============================================================================
# DOCUMENT RESPONSE
# ============================================================================

class DocumentResponse(BaseModel):
    """
    API response representing an uploaded financial document.
    """

    document_id: UUID
    filename: str
    status: str
    created_at: datetime
    expires_at: datetime
    deleted_at: datetime | None = None


# ============================================================================
# QUERY REQUEST
# ============================================================================

class QueryRequest(BaseModel):
    """
    Request body for asking a question about a document.
    """

    question: str = Field(
        ...,
        min_length=1,
        description="Question to ask about the financial document.",
    )


# ============================================================================
# SOURCE RESPONSE
# ============================================================================

class SourceResponse(BaseModel):
    """
    Source metadata returned by the RAG pipeline.
    """

    rank: int
    chunk_id: str | None = None
    page_start: int | None = None
    page_end: int | None = None
    section: str | None = None
    chunk_type: str | None = None
    source: str | None = None


# ============================================================================
# QUERY RESPONSE
# ============================================================================

class QueryResponse(BaseModel):
    """
    API response containing a grounded RAG answer and its sources.
    """

    document_id: UUID
    question: str
    answer: str
    sources: list[SourceResponse]