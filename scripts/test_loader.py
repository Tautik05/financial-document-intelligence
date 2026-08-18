import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ingestion.loader import load_docx


FILE_PATH = "data/raw/microsoft_2023_annual_report.docx"


if __name__ == "__main__":
    documents = load_docx(FILE_PATH)

    print(f"Documents loaded: {len(documents)}")

    for i, document in enumerate(documents[:3]):
        print("\n" + "=" * 80)
        print(f"Document {i + 1}")

        print("\nMetadata:")
        print(document.metadata)

        print("\nContent:")
        print(document.page_content[:1000])