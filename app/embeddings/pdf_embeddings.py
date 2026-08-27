from __future__ import annotations
from functools import lru_cache
import sys
from pathlib import Path

from sentence_transformers import SentenceTransformer
from langchain_core.embeddings import Embeddings

from app.ingestion.pdf_chunker import DocumentChunk


# ============================================================================
# PROJECT PATH
# ============================================================================

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[2]
    ),
)


# ============================================================================
# CONFIGURATION
# ============================================================================

DEFAULT_EMBEDDING_MODEL = (
    "BAAI/bge-small-en-v1.5"
)

DEFAULT_BATCH_SIZE = 32

DEFAULT_EMBEDDING_DIMENSION = 384


# ============================================================================
# PDF EMBEDDINGS
# ============================================================================

class PDFEmbeddings(Embeddings):
    """
    BGE embedding model for the financial-document RAG pipeline.

    This class implements LangChain's Embeddings interface while also
    providing PDF-specific helper methods for the project's custom
    DocumentChunk objects.

    LangChain requires:

        embed_documents()
        embed_query()

    Under the hood, embeddings are generated using:

        SentenceTransformer
        BAAI/bge-small-en-v1.5

    The resulting embeddings are L2-normalized and therefore suitable
    for cosine similarity retrieval.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:

        if not model_name:
            raise ValueError(
                "model_name cannot be empty"
            )

        if batch_size <= 0:
            raise ValueError(
                "batch_size must be positive"
            )

        self.model_name = model_name

        self.batch_size = batch_size

        self.embedding_dimension = (
            DEFAULT_EMBEDDING_DIMENSION
        )

        self.model = SentenceTransformer(
            model_name
        )

    # =========================================================================
    # INTERNAL VALIDATION
    # =========================================================================

    @staticmethod
    def _validate_text(
        text: str,
        field_name: str,
    ) -> str:
        """
        Validate and normalize one text input.
        """

        if not isinstance(
            text,
            str,
        ):
            raise TypeError(
                f"{field_name} must be a string"
            )

        text = text.strip()

        if not text:
            raise ValueError(
                f"{field_name} cannot be empty"
            )

        return text

    @classmethod
    def _validate_texts(
        cls,
        texts: list[str],
    ) -> list[str]:
        """
        Validate and normalize a list of text inputs.
        """

        if not isinstance(
            texts,
            list,
        ):
            raise TypeError(
                "texts must be a list of strings"
            )

        if not texts:
            return []

        cleaned_texts: list[str] = []

        for index, text in enumerate(
            texts
        ):

            cleaned_texts.append(
                cls._validate_text(
                    text,
                    f"texts[{index}]",
                )
            )

        return cleaned_texts

    # =========================================================================
    # LANGCHAIN EMBEDDING INTERFACE
    # =========================================================================

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings for a batch of documents.

        This is the method LangChain's vector stores call when they
        need to embed documents before indexing them.

        Example:

            vector_store.add_documents(
                documents
            )

        internally becomes approximately:

            texts
                ↓
            embed_documents(texts)
                ↓
            vectors
                ↓
            Pinecone
        """

        cleaned_texts = (
            self._validate_texts(
                texts
            )
        )

        if not cleaned_texts:
            return []

        embeddings = self.model.encode(
            cleaned_texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

        vectors = embeddings.tolist()

        return vectors

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        """
        Generate an embedding for a user query.

        This is the method LangChain's retriever/vector store calls
        when performing semantic search.

        Example:

            retriever.invoke(
                "What was the company's revenue?"
            )

        internally uses:

            query
                ↓
            embed_query(query)
                ↓
            query vector
                ↓
            Pinecone similarity search
        """

        text = self._validate_text(
            text,
            "query",
        )

        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

        return embedding.tolist()

    # =========================================================================
    # PDF-SPECIFIC METHODS
    # =========================================================================

    def embed_chunks(
        self,
        chunks: list[DocumentChunk],
    ) -> list[list[float]]:
        """
        Generate embeddings for the project's custom
        DocumentChunk objects.

        This method is NOT required by LangChain.

        It exists as a convenience method for testing and
        for components of our custom PDF pipeline.
        """

        if not chunks:
            return []

        texts: list[str] = []

        for chunk in chunks:

            if not isinstance(
                chunk,
                DocumentChunk,
            ):
                raise TypeError(
                    "All items must be "
                    "DocumentChunk objects"
                )

            text = self._validate_text(
                chunk.text,
                f"chunk {chunk.chunk_id}",
            )

            texts.append(
                text
            )

        return self.embed_documents(
            texts
        )

    def embed_chunk(
        self,
        chunk: DocumentChunk,
    ) -> list[float]:
        """
        Generate an embedding for a single
        PDF DocumentChunk.

        This is a convenience method for testing.
        """

        if not isinstance(
            chunk,
            DocumentChunk,
        ):
            raise TypeError(
                "chunk must be a DocumentChunk"
            )

        text = self._validate_text(
            chunk.text,
            f"chunk {chunk.chunk_id}",
        )

        # A document chunk is a document, not a query.
        return self.embed_documents(
            [text]
        )[0]

    # =========================================================================
    # MODEL INFORMATION
    # =========================================================================

    def get_embedding_dimension(
        self,
    ) -> int:
        """
        Return the dimensionality of the embedding vectors.
        """

        return self.embedding_dimension


# ============================================================================
# FACTORY
# ============================================================================

@lru_cache(maxsize=1)
def create_pdf_embedding_model(
    model_name: str = DEFAULT_EMBEDDING_MODEL,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> PDFEmbeddings:
    
    """
    Lazily create and cache the BGE embedding model.

    The model is loaded on the first call and reused for all
    subsequent embedding and retrieval operations within the
    same backend process.
    """

    return PDFEmbeddings(
        model_name=model_name,
        batch_size=batch_size,
    )


def create_embedding_model(
    model_name: str = DEFAULT_EMBEDDING_MODEL,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> PDFEmbeddings:
    """
    Backward-compatible factory for the embedding model.
    """

    return create_pdf_embedding_model(
        model_name=model_name,
        batch_size=batch_size,
    )