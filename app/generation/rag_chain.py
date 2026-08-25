from langchain_core.output_parsers import StrOutputParser

from app.generation.llm import create_llm
from app.generation.prompts import RAG_PROMPT
from app.retrieval.vector_store import get_pdf_retriever


DEFAULT_INDEX_NAME = "financial-document-rag-pdf"
DEFAULT_TOP_K = 5


def format_documents(documents) -> str:
    """
    Format retrieved documents into a structured context
    that can be provided to the LLM.

    Each chunk includes useful source metadata so that the
    model can distinguish sections and pages.
    """

    formatted_documents = []

    for rank, document in enumerate(documents, start=1):
        metadata = document.metadata

        chunk_id = metadata.get(
            "chunk_id",
            "unknown",
        )

        section = metadata.get(
            "section",
            "Unknown section",
        )

        page_start = metadata.get(
            "page_start",
        )

        page_end = metadata.get(
            "page_end",
        )

        chunk_type = metadata.get(
            "chunk_type",
            "unknown",
        )

        source = metadata.get(
            "source",
            "Unknown source",
        )

        if page_start is None:
            page_information = "Unknown page"

        elif page_end is None or page_start == page_end:
            page_information = f"Page {page_start}"

        else:
            page_information = (
                f"Pages {page_start}-{page_end}"
            )

        formatted_documents.append(
            f"""
SOURCE {rank}
--------------------
Chunk ID: {chunk_id}
Section: {section}
Pages: {page_information}
Chunk type: {chunk_type}
Source: {source}

Content:
{document.page_content}
"""
        )

    return "\n".join(
        formatted_documents
    )


def answer_question(
    document_id: str,
    question: str,
    index_name: str = DEFAULT_INDEX_NAME,
    k: int = DEFAULT_TOP_K,
) -> dict:
    """
    Retrieve relevant chunks from a specific PDF namespace
    and generate a grounded answer using Gemini.

    Parameters
    ----------
    document_id:
        Unique identifier of the uploaded document.

    question:
        User's question.

    index_name:
        Pinecone index containing the document vectors.

    k:
        Number of chunks retrieved for generation.

    Returns
    -------
    dict
        {
            "answer": str,
            "sources": list,
        }
    """

    if not document_id:
        raise ValueError(
            "document_id must not be empty."
        )

    if not question or not question.strip():
        raise ValueError(
            "question must not be empty."
        )

    # ------------------------------------------------------------------
    # 1. Create document-scoped retriever
    # ------------------------------------------------------------------

    retriever = get_pdf_retriever(
        document_id=document_id,
        index_name=index_name,
        k=k,
    )

    # ------------------------------------------------------------------
    # 2. Retrieve relevant document chunks
    # ------------------------------------------------------------------

    documents = retriever.invoke(
        question
    )

    if not documents:
        return {
            "answer": (
                "I could not find relevant information "
                "in the uploaded document."
            ),
            "sources": [],
        }

    # ------------------------------------------------------------------
    # 3. Format retrieved chunks for the LLM
    # ------------------------------------------------------------------

    context = format_documents(
        documents
    )

    # ------------------------------------------------------------------
    # 4. Create LLM
    # ------------------------------------------------------------------

    llm = create_llm()

    # ------------------------------------------------------------------
    # 5. Build RAG chain
    # ------------------------------------------------------------------

    chain = (
        RAG_PROMPT
        | llm
        | StrOutputParser()
    )

    # ------------------------------------------------------------------
    # 6. Generate grounded answer
    # ------------------------------------------------------------------

    answer = chain.invoke(
        {
            "context": context,
            "question": question,
        }
    )

    # ------------------------------------------------------------------
    # 7. Extract source metadata for UI/API
    # ------------------------------------------------------------------

    sources = []

    for rank, document in enumerate(
        documents,
        start=1,
    ):
        metadata = document.metadata

        sources.append(
            {
                "rank": rank,
                "chunk_id": metadata.get(
                    "chunk_id"
                ),
                "page_start": metadata.get(
                    "page_start"
                ),
                "page_end": metadata.get(
                    "page_end"
                ),
                "section": metadata.get(
                    "section"
                ),
                "chunk_type": metadata.get(
                    "chunk_type"
                ),
                "source": metadata.get(
                    "source"
                ),
            }
        )

    # ------------------------------------------------------------------
    # 8. Return answer + sources
    # ------------------------------------------------------------------

    return {
        "answer": answer.strip(),
        "sources": sources,
    }