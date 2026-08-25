from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[2]
    ),
)

from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document

from app.config import (
    PINECONE_API_KEY,
    validate_settings,
)

from app.embeddings.pdf_embeddings import (
    create_pdf_embedding_model,
)

from app.ingestion.pdf_chunker import (
    DocumentChunk,
)


# ============================================================================
# CONFIGURATION
# ============================================================================

EMBEDDING_DIMENSION = 384

METRIC = "cosine"

CLOUD = "aws"

REGION = "us-east-1"

DEFAULT_BATCH_SIZE = 50


# ============================================================================
# PINECONE CLIENT
# ============================================================================

def create_pinecone_client() -> Pinecone:
    """
    Create a Pinecone client using the configured API key.
    """

    validate_settings()

    return Pinecone(
        api_key=PINECONE_API_KEY
    )


# ============================================================================
# INDEX
# ============================================================================

def ensure_index(
    pinecone_client: Pinecone,
    index_name: str,
) -> None:
    """
    Create a Pinecone index if it does not already exist.
    """

    if not index_name:
        raise ValueError(
            "index_name cannot be empty"
        )

    existing_indexes = (
        pinecone_client.list_indexes()
    )

    existing_names = {
        index["name"]
        for index in existing_indexes
    }

    if index_name in existing_names:

        print(
            f"Pinecone index already exists: "
            f"{index_name}"
        )

        return

    print(
        f"Creating Pinecone index: "
        f"{index_name}"
    )

    pinecone_client.create_index(
        name=index_name,
        dimension=EMBEDDING_DIMENSION,
        metric=METRIC,
        spec=ServerlessSpec(
            cloud=CLOUD,
            region=REGION,
        ),
    )

    print(
        f"Pinecone index created: "
        f"{index_name}"
    )


# ============================================================================
# VECTOR STORE
# ============================================================================

def create_pdf_vector_store(
    document_id: str,
    index_name: str,
) -> PineconeVectorStore:
    """
    Create a LangChain Pinecone vector store for one PDF.

    Each PDF is isolated using its own Pinecone namespace.
    """

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    if not index_name:
        raise ValueError(
            "index_name cannot be empty"
        )

    pinecone_client = (
        create_pinecone_client()
    )

    ensure_index(
        pinecone_client,
        index_name,
    )

    embeddings = (
        create_pdf_embedding_model()
    )

    return PineconeVectorStore(
        index_name=index_name,
        embedding=embeddings,
        namespace=document_id,
    )

# ============================================================================
# DOCUMENT CONVERSION
# ============================================================================

def sanitize_pinecone_metadata(
    metadata: dict,
) -> dict:
    """
    Sanitize metadata before sending it to Pinecone.

    Pinecone supports metadata values of:
        - string
        - number
        - boolean
        - list of strings

    None values and unsupported objects are removed.
    """

    sanitized = {}

    for key, value in metadata.items():

        if value is None:
            continue

        if isinstance(
            value,
            (str, int, float, bool),
        ):
            sanitized[key] = value
            continue

        if isinstance(value, list):

            if all(
                isinstance(item, str)
                for item in value
            ):
                sanitized[key] = value

            continue

    return sanitized


def convert_chunks_to_documents(
    chunks: list[DocumentChunk],
    document_id: str,
) -> list[Document]:
    """
    Convert custom DocumentChunk objects into
    LangChain Document objects.

    LangChain is used at the vector-store boundary.
    """

    if not chunks:
        return []

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    documents: list[Document] = []

    for chunk in chunks:

        if not isinstance(
            chunk,
            DocumentChunk,
        ):
            raise TypeError(
                "All items must be DocumentChunk objects"
            )

        text = chunk.text.strip()

        if not text:
            raise ValueError(
                f"Empty chunk text: "
                f"{chunk.chunk_id}"
            )

        metadata = dict(
            chunk.metadata
        )

        metadata["chunk_id"] = (
            chunk.chunk_id
        )

        metadata["chunk_type"] = (
            chunk.chunk_type
        )

        metadata["document_id"] = (
            document_id
        )

        metadata = (
            sanitize_pinecone_metadata(
                metadata
            )
        )

        documents.append(
            Document(
                page_content=text,
                metadata=metadata,
            )
        )

    return documents


# ============================================================================
# ADD PDF CHUNKS
# ============================================================================

def add_pdf_chunks(
    chunks: list[DocumentChunk],
    document_id: str,
    index_name: str,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> PineconeVectorStore:
    """
    Convert, embed, and upload PDF chunks to a dedicated
    Pinecone index.
    """

    if not chunks:
        raise ValueError(
            "chunks cannot be empty"
        )

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    if not index_name:
        raise ValueError(
            "index_name cannot be empty"
        )

    if batch_size <= 0:
        raise ValueError(
            "batch_size must be positive"
        )

    documents = (
        convert_chunks_to_documents(
            chunks,
            document_id,
        )
    )

    return add_documents(
        documents=documents,
        document_id=document_id,
        index_name=index_name,
        batch_size=batch_size,
    )


# ============================================================================
# ADD LANGCHAIN DOCUMENTS
# ============================================================================

def add_documents(
    documents: list[Document],
    document_id: str,
    index_name: str,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> PineconeVectorStore:
    """
    Embed and upload LangChain Documents to a dedicated
    Pinecone index.

    The actual embedding and Pinecone operations are handled
    by LangChain's PineconeVectorStore.
    """

    if not documents:
        raise ValueError(
            "documents cannot be empty"
        )

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    if not index_name:
        raise ValueError(
            "index_name cannot be empty"
        )

    if batch_size <= 0:
        raise ValueError(
            "batch_size must be positive"
        )

    sanitized_documents: list[Document] = []

    for document in documents:

        if not isinstance(
            document,
            Document,
        ):
            raise TypeError(
                "All items must be LangChain Document objects"
            )

        if not document.page_content.strip():
            raise ValueError(
                "Document page_content cannot be empty"
            )

        metadata = dict(
            document.metadata
        )

        metadata["document_id"] = (
            document_id
        )

        metadata = (
            sanitize_pinecone_metadata(
                metadata
            )
        )

        sanitized_documents.append(
            Document(
                page_content=document.page_content,
                metadata=metadata,
            )
        )

    vector_store = (
        create_pdf_vector_store(
            document_id=document_id,
            index_name=index_name,
        )
    )

    total_documents = len(
        sanitized_documents
    )

    print(
        f"Embedding and uploading "
        f"{total_documents} PDF chunks..."
    )

    for start in range(
        0,
        total_documents,
        batch_size,
    ):

        end = min(
            start + batch_size,
            total_documents,
        )

        batch = sanitized_documents[
            start:end
        ]

        print(
            f"Processing chunks "
            f"{start + 1}-{end} "
            f"of {total_documents}..."
        )

        vector_store.add_documents(
            batch
        )

    print(
        f"Successfully uploaded "
        f"{total_documents} chunks to "
        f"{index_name}"
    )

    return vector_store


# ============================================================================
# RETRIEVER
# ============================================================================

def get_pdf_retriever(
    document_id: str,
    index_name: str,
    k: int = 5,
):
    """
    Create a LangChain similarity retriever
    for one financial PDF.
    """

    if not document_id:
        raise ValueError(
            "document_id cannot be empty"
        )

    if not index_name:
        raise ValueError(
            "index_name cannot be empty"
        )

    if k <= 0:
        raise ValueError(
            "k must be positive"
        )

    vector_store = (
        create_pdf_vector_store(
            document_id=document_id,
            index_name=index_name,
        )
    )

    return vector_store.as_retriever(
        search_kwargs={
            "k": k
        }
    )