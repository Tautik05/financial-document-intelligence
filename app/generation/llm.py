import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from langchain_google_genai import (
    ChatGoogleGenerativeAI,
)

from app.config import (
    validate_settings,
)


DEFAULT_LLM_MODEL = (
    "gemini-3.6-flash"
)


def create_llm() -> ChatGoogleGenerativeAI:
    """
    Create the Gemini LLM used for
    grounded RAG answer generation.
    """

    validate_settings()

    return ChatGoogleGenerativeAI(
        model=DEFAULT_LLM_MODEL,
    )