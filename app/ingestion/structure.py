from pathlib import Path
import re

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


NOTE_PATTERN = re.compile(
    r"^NOTE\s+\d+\s*[—-]",
    re.IGNORECASE,
)


def iter_block_items(document):
    """Yield paragraphs and tables in document order."""

    body = document.element.body

    for child in body.iterchildren():

        if isinstance(child, CT_P):
            yield Paragraph(child, document)

        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def get_paragraph_formatting(paragraph):
    """Extract useful formatting information from runs."""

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


def is_note_heading(text):
    """Check whether text is an explicit financial-statement note."""

    return bool(NOTE_PATTERN.match(text.strip()))


def get_heading_formatting(paragraph):
    """
    Determine the dominant formatting of a paragraph.

    Returns:
        major
        minor
        unknown
    """

    runs = get_paragraph_formatting(paragraph)

    if not runs:
        return "unknown"

    # We only consider runs containing actual text.
    bold_runs = [
        run for run in runs
        if run["bold"] is True
    ]

    if len(bold_runs) != len(runs):
        return "unknown"

    italic_runs = [
        run for run in runs
        if run["italic"] is True
    ]

    # Bold + italic → lower-level heading candidate.
    if len(italic_runs) == len(runs):
        return "minor"

    # Bold + non-italic → higher-level heading candidate.
    return "major"


def is_potential_heading(paragraph):
    """
    Detect heading candidates using conservative heuristics.

    This function does not attempt to determine hierarchy.
    """

    text = paragraph.text.strip()

    if not text:
        return False

    # Explicit NOTE headings are always candidates.
    if is_note_heading(text):
        return True

    # Long prose is unlikely to be a heading.
    if len(text) > 120:
        return False

    # Bullet/list items are not headings.
    if text.startswith(
        ("•", "-", "–", "▪")
    ):
        return False

    formatting = get_heading_formatting(
        paragraph
    )

    if formatting == "unknown":
        return False

    # Avoid treating very long sentences as headings.
    if len(text.split()) > 15:
        return False

    return True


def classify_heading(paragraph):
    """
    Classify a detected heading.

    Returns:
        {
            "is_heading": bool,
            "heading_type": str | None
        }
    """

    text = paragraph.text.strip()

    if not is_potential_heading(paragraph):
        return {
            "is_heading": False,
            "heading_type": None,
        }

    if is_note_heading(text):
        return {
            "is_heading": True,
            "heading_type": "section",
        }

    formatting = get_heading_formatting(
        paragraph
    )

    return {
        "is_heading": True,
        "heading_type": formatting,
    }


def add_hierarchy(elements):
    """
    Add hierarchical section context to parsed elements.

    Hierarchy:

        section
            major
                minor

    Non-heading elements inherit the currently
    active hierarchy.
    """

    current_section = None
    current_major = None
    current_minor = None

    for element in elements:

        element["hierarchy"] = {
            "section": current_section,
            "major": current_major,
            "minor": current_minor,
        }

        if element["type"] != "heading":
            continue

        heading_type = element["heading_type"]
        text = element["text"]

        if heading_type == "section":

            current_section = text
            current_major = None
            current_minor = None

        elif heading_type == "major":

            current_major = text
            current_minor = None

        elif heading_type == "minor":

            current_minor = text

        # Store the heading's own hierarchy after
        # updating the active context.
        element["hierarchy"] = {
            "section": current_section,
            "major": current_major,
            "minor": current_minor,
        }

    return elements


def parse_docx_structure(file_path: str) -> list[dict]:
    """
    Parse a DOCX into ordered structural elements.

    The parser preserves:
    - paragraphs
    - headings
    - tables
    - formatting metadata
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

            classification = classify_heading(
                block
            )

            elements.append(
                {
                    "type": (
                        "heading"
                        if classification["is_heading"]
                        else "paragraph"
                    ),
                    "text": text,
                    "heading_type": (
                        classification[
                            "heading_type"
                        ]
                        if classification["is_heading"]
                        else None
                    ),
                    "metadata": {
                        "source": path.name,
                        "element_index": index,
                        "style": block.style.name,
                        "formatting": (
                            get_paragraph_formatting(
                                block
                            )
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

    return add_hierarchy(elements)