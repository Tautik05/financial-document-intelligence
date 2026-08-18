from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


def iter_block_items(document):
    """Yield paragraphs and tables in document order."""

    body = document.element.body

    for child in body.iterchildren():

        if isinstance(child, CT_P):
            yield Paragraph(child, document)

        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def get_paragraph_formatting(paragraph):
    """Extract useful run-level formatting information."""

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

    return runs


def is_potential_heading(paragraph):
    """
    Heuristic heading detector.

    This is intentionally conservative.
    We will evaluate and improve it using the actual
    Microsoft annual report.
    """

    text = paragraph.text.strip()

    if not text:
        return False

    # Very long paragraphs are unlikely to be headings.
    if len(text) > 120:
        return False

    # Bullet points are not headings.
    if text.startswith(("•", "-", "–", "▪")):
        return False

    runs = get_paragraph_formatting(paragraph)

    if not runs:
        return False

    # Ignore paragraphs containing mixed formatting for now.
    if not all(run["bold"] for run in runs):
        return False

    # Heading candidates should generally be short.
    if len(text.split()) > 12:
        return False

    return True


def parse_docx_structure(file_path: str) -> list[dict]:
    """
    Parse a DOCX into structured elements.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    document = Document(path)

    elements = []

    for index, block in enumerate(
        iter_block_items(document)
    ):

        if isinstance(block, Paragraph):

            text = block.text.strip()

            if not text:
                continue

            element_type = (
                "heading"
                if is_potential_heading(block)
                else "paragraph"
            )

            elements.append(
                {
                    "type": element_type,
                    "text": text,
                    "metadata": {
                        "source": path.name,
                        "element_index": index,
                        "style": block.style.name,
                        "formatting": get_paragraph_formatting(
                            block
                        ),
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