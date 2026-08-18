from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


def iter_block_items(document):
    """
    Yield paragraphs and tables in the order they appear
    in the DOCX document.
    """

    body = document.element.body

    for child in body.iterchildren():

        if isinstance(child, CT_P):
            yield Paragraph(child, document)

        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def parse_docx(file_path: str) -> list[dict]:
    """
    Extract paragraphs and tables from a DOCX document while
    preserving their original order and useful metadata.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() != ".docx":
        raise ValueError(
            f"Expected a DOCX file, got: {path.suffix}"
        )

    document = Document(path)

    elements = []

    for index, block in enumerate(iter_block_items(document)):

        if isinstance(block, Paragraph):

            text = block.text.strip()

            if not text:
                continue

            elements.append(
                {
                    "type": "paragraph",
                    "text": text,
                    "metadata": {
                        "source": path.name,
                        "element_index": index,
                        "style": block.style.name,
                    },
                }
            )

        elif isinstance(block, Table):

            rows = []

            for row in block.rows:
                rows.append(
                    [
                        cell.text.strip()
                        for cell in row.cells
                    ]
                )

            elements.append(
                {
                    "type": "table",
                    "rows": rows,
                    "metadata": {
                        "source": path.name,
                        "element_index": index,
                    },
                }
            )

    return elements