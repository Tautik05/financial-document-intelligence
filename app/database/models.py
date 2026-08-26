from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    Text,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


# ============================================================================
# DOCUMENT STATUS
# ============================================================================


class DocumentStatus(str, enum.Enum):
    """
    Lifecycle states for an uploaded financial document.
    """

    PROCESSING = "PROCESSING"
    READY = "READY"
    FAILED = "FAILED"
    DELETING = "DELETING"
    DELETED = "DELETED"


# ============================================================================
# DOCUMENT MODEL
# ============================================================================


class Document(Base):
    """
    Database representation of an uploaded financial document.

    PostgreSQL stores document lifecycle metadata.
    The actual PDF is stored separately.

    Pinecone embeddings are isolated using document_id
    as the namespace.
    """

    __tablename__ = "documents"

    # ------------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------------

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # ------------------------------------------------------------------------
    # File information
    # ------------------------------------------------------------------------

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    storage_key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # ------------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------------

    status: Mapped[DocumentStatus] = mapped_column(
        Enum(
            DocumentStatus,
            name="document_status",
            native_enum=True,
            create_constraint=False,
        ),
        nullable=False,
        default=DocumentStatus.PROCESSING,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )