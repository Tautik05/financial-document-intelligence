import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from pinecone import Pinecone, ServerlessSpec

from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document



from app.config import (
    PINECONE_API_KEY,
    validate_settings,
)
from app.embeddings.bge import (
    create_embedding_model,
)


INDEX_NAME = (
    "financial-document-rag-bge"
)

EMBEDDING_DIMENSION = 384

METRIC = "cosine"

CLOUD = "aws"

REGION = "us-east-1"


def create_pinecone_client() -> Pinecone:
    """
    Create a Pinecone client using the configured API key.
    """

    validate_settings()

    return Pinecone(
        api_key=PINECONE_API_KEY
    )


def ensure_index(
    pinecone_client: Pinecone,
) -> None:
    """
    Create the Pinecone index if it does not already exist.
    """

    existing_indexes = (
        pinecone_client.list_indexes()
    )

    existing_names = {
        index["name"]
        for index in existing_indexes
    }

    if INDEX_NAME in existing_names:
        print(
            f"Pinecone index already exists: "
            f"{INDEX_NAME}"
        )
        return

    print(
        f"Creating Pinecone index: "
        f"{INDEX_NAME}"
    )

    pinecone_client.create_index(
        name=INDEX_NAME,
        dimension=EMBEDDING_DIMENSION,
        metric=METRIC,
        spec=ServerlessSpec(
            cloud=CLOUD,
            region=REGION,
        ),
    )

    print(
        "Pinecone index created."
    )


def create_vector_store(
    document_id: str,
) -> PineconeVectorStore:
    """
    Connect to the Pinecone vector store for one document.

    Each uploaded document receives its own namespace.
    """

    pinecone_client = (
        create_pinecone_client()
    )

    ensure_index(
        pinecone_client
    )

    embeddings = (
        create_embedding_model()
    )

    return PineconeVectorStore(
        index_name=INDEX_NAME,
        embedding=embeddings,
        namespace=document_id,
    )


def add_documents(
    documents: list[Document],
    document_id: str,
    batch_size: int = 50,
) -> PineconeVectorStore:
    """
    Embed and store LangChain Documents in Pinecone
    using controlled batches.

    Documents are processed in batches to avoid sending
    too many embedding requests to the Gemini API at once.
    """

    vector_store = create_vector_store(
        document_id=document_id
    )

    total_documents = len(documents)

    print(
        f"Embedding and uploading "
        f"{total_documents} documents..."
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

        batch = documents[
            start:end
        ]

        print(
            f"Processing documents "
            f"{start + 1}-{end} "
            f"of {total_documents}..."
        )

        vector_store.add_documents(
            batch
        )

    print(
        "All documents uploaded successfully."
    )

    return vector_store


def get_retriever(
    document_id: str,
    k: int = 5,
):
    """
    Create a similarity retriever scoped to one document.
    """

    vector_store = create_vector_store(
        document_id=document_id
    )

    return vector_store.as_retriever(
        search_kwargs={
            "k": k
        }
    )