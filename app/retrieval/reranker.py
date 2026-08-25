from __future__ import annotations

from typing import List, Tuple

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder


DEFAULT_RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class CrossEncoderReranker:
    """
    Experimental cross-encoder reranker.

    IMPORTANT:
    This module does not perform retrieval.

    It only reranks documents that have already been
    retrieved by the existing dense retriever.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_RERANKER_MODEL,
    ) -> None:
        self.model_name = model_name

        self.model = CrossEncoder(
            model_name,
            max_length=512,
        )

    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: int = 5,
    ) -> List[Tuple[Document, float]]:
        """
        Rerank retrieved documents using a cross-encoder.

        Returns:
            List of (Document, relevance_score)
            sorted from highest to lowest score.
        """

        if not documents:
            return []

        pairs = [
            (query, document.page_content)
            for document in documents
        ]

        scores = self.model.predict(
            pairs,
            show_progress_bar=False,
        )

        ranked = sorted(
            zip(documents, scores),
            key=lambda x: float(x[1]),
            reverse=True,
        )

        return [
            (document, float(score))
            for document, score in ranked[:top_k]
        ]