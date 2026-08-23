from langchain_core.documents import Document

from app.retrieval.vector_store import (
    get_retriever,
)

from app.generation.prompts import (
    RAG_PROMPT,
)

from app.generation.llm import (
    create_llm,
)


def format_documents(
    documents: list[Document],
) -> str:
    """
    Convert retrieved documents into a
    structured context string for the LLM.
    """

    context_parts = []

    for document in documents:

        metadata = document.metadata

        chunk_id = metadata.get(
            "chunk_id"
        )

        section = metadata.get(
            "section"
        )

        major_heading = metadata.get(
            "major_heading"
        )

        minor_heading = metadata.get(
            "minor_heading"
        )

        context_parts.append(
            f"""
[CHUNK {chunk_id}]

Section:
{section}

Major Heading:
{major_heading}

Minor Heading:
{minor_heading}

Content:
{document.page_content}
""".strip()
        )

    return "\n\n".join(
        context_parts
    )



def retrieve_documents(
    question: str,
    document_id: str,
    k: int = 5,
) -> list[Document]:
    """
    Retrieve relevant chunks from Pinecone.
    """

    retriever = get_retriever(
        document_id=document_id,
        k=k,
    )

    return retriever.invoke(
        question
    )


def generate_answer(
    question: str,
    documents: list[Document],
) -> str:
    """
    Generate a grounded answer using the
    retrieved document context.
    """

    context = format_documents(
        documents
    )

    prompt = RAG_PROMPT.invoke(
        {
            "context": context,
            "question": question,
        }
    )

    llm = create_llm()

    response = llm.invoke(
        prompt
    )

    content = response.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for part in content:

            if isinstance(part, dict):

                text = part.get("text")

                if text:
                    text_parts.append(
                        text
                    )

        return "".join(
            text_parts
        )

    return str(content)


def answer_question(
    question: str,
    document_id: str,
    k: int = 5,
) -> tuple[str, list[Document]]:
    """
    Execute the complete RAG pipeline.

    Returns:
        answer:
            Generated answer.

        documents:
            Retrieved source documents.
    """

    documents = retrieve_documents(
        question=question,
        document_id=document_id,
        k=k,
    )

    answer = generate_answer(
        question=question,
        documents=documents,
    )

    return answer, documents