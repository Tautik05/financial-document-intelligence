from pathlib import Path

from docx import Document


def inspect_paragraph_formatting(file_path: str) -> list[dict]:
    """
    Inspect paragraph and run-level formatting in a DOCX file.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    document = Document(path)

    results = []

    for index, paragraph in enumerate(document.paragraphs):

        text = paragraph.text.strip()

        if not text:
            continue

        runs = []

        for run in paragraph.runs:
            if not run.text.strip():
                continue

            runs.append(
                {
                    "text": run.text,
                    "bold": run.bold,
                    "italic": run.italic,
                    "font_size": (
                        run.font.size.pt
                        if run.font.size
                        else None
                    ),
                    "font_name": run.font.name,
                }
            )

        results.append(
            {
                "index": index,
                "text": text,
                "style": paragraph.style.name,
                "runs": runs,
            }
        )

    return results