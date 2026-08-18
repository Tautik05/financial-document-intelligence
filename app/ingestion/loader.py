from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader
from langchain_core.documents import Document


def load_docx(file_path: str) -> list[Document]:
    """
    Load a DOCX file using LangChain's document loader.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() != ".docx":
        raise ValueError(f"Expected a DOCX file, got: {path.suffix}")

    loader = Docx2txtLoader(str(path))

    documents = loader.load()

    return documents