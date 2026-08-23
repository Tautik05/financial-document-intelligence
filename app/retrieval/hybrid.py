from typing import List

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_community.retrievers import BM25Retriever


def create_bm25_retriever(
    documents: list[Document],
    k: int = 10,
) -> BM25Retriever:
    """
    Create a BM25 lexical retriever over the supplied documents.

    BM25 is useful for exact financial terminology, numbers,
    company names, segment names, and accounting terminology.
    """

    retriever = BM25Retriever.from_documents(
        documents
    )

    retriever.k = k

    return retriever


def reciprocal_rank_fusion(
    vector_documents: list[Document],
    bm25_documents: list[Document],
    k: int = 10,
    rrf_constant: int = 60,
) -> list[Document]:
    """
    Combine vector and BM25 rankings using
    Reciprocal Rank Fusion (RRF).

    RRF score:

        score(d) = sum(1 / (k + rank))

    where rank starts at 1.

    Documents appearing highly in both retrieval systems
    receive stronger combined scores.
    """

    scores = {}

    documents = {}

    # ---------------------------------------------------------
    # Vector results
    # ---------------------------------------------------------

    for rank, document in enumerate(
        vector_documents,
        start=1,
    ):

        document_id = (
            document.metadata["chunk_id"]
        )

        score = (
            1.0
            / (
                rrf_constant
                + rank
            )
        )

        scores[document_id] = (
            scores.get(
                document_id,
                0.0,
            )
            + score
        )

        documents[document_id] = document

    # ---------------------------------------------------------
    # BM25 results
    # ---------------------------------------------------------

    for rank, document in enumerate(
        bm25_documents,
        start=1,
    ):

        document_id = (
            document.metadata["chunk_id"]
        )

        score = (
            1.0
            / (
                rrf_constant
                + rank
            )
        )

        scores[document_id] = (
            scores.get(
                document_id,
                0.0,
            )
            + score
        )

        documents[document_id] = document

    # ---------------------------------------------------------
    # Sort by fused score
    # ---------------------------------------------------------

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True,
    )

    return [
        documents[document_id]
        for document_id in ranked_ids[:k]
    ]


def hybrid_retrieve(
    query: str,
    vector_retriever,
    bm25_retriever: BM25Retriever,
    k: int = 10,
) -> list[Document]:
    """
    Retrieve documents using both vector similarity
    and BM25 lexical search, then fuse the rankings.
    """

    vector_documents = (
        vector_retriever.invoke(
            query
        )
    )

    bm25_documents = (
        bm25_retriever.invoke(
            query
        )
    )

    return reciprocal_rank_fusion(
        vector_documents=vector_documents,
        bm25_documents=bm25_documents,
        k=k,
    )