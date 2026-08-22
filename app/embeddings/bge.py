import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)



from sentence_transformers import SentenceTransformer


DEFAULT_EMBEDDING_MODEL = (
    "BAAI/bge-small-en-v1.5"
)


class BGEEmbeddings:
    """
    LangChain-compatible embedding wrapper
    around a local SentenceTransformer model.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
    ):
        self.model = SentenceTransformer(
            model_name
        )

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Embed multiple documents.
        """

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embeddings.tolist()

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        """
        Embed a single query.
        """

        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embedding.tolist()


def create_embedding_model():
    """
    Create the local BGE embedding model.
    """

    return BGEEmbeddings()