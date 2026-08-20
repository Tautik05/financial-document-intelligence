from pathlib import Path
import re

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

NOTE_PATTERN = re.compile(
    r"^NOTE\s+\d+\s*[—-]",
    re.IGNORECASE,
)


DOCUMENT_SECTION_PATTERNS = [
    re.compile(r"^A NEW ERA OF AI$"),
    re.compile(r"^OUR OPPORTUNITY$"),
    re.compile(r"^OUR RESPONSIBILITY$"),
    re.compile(r"^OUR CULTURE$"),
    re.compile(
        r"^ISSUER PURCHASES OF EQUITY SECURITIES,"
        r"\s*DIVIDENDS,\s*AND STOCK PERFORMANCE$"
    ),
    re.compile(r"^BUSINESS$"),
    re.compile(
        r"^MANAGEMENT[’']S DISCUSSION AND ANALYSIS"
    ),
    re.compile(
        r"^STATEMENT OF MANAGEMENT[’']S RESPONSIBILITY"
    ),
    re.compile(
        r"^QUANTITATIVE AND QUALITATIVE DISCLOSURES"
    ),
    re.compile(
        r"^FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA$"
    ),
    re.compile(r"^NOTES TO FINANCIAL STATEMENTS$"),
    re.compile(
        r"^REPORT OF INDEPENDENT REGISTERED PUBLIC ACCOUNTING FIRM$"
    ),
    re.compile(
        r"^CHANGES IN AND DISAGREEMENTS WITH ACCOUNTANTS"
    ),
    re.compile(r"^CONTROLS AND PROCEDURES$"),
    re.compile(
        r"^REPORT OF MANAGEMENT ON INTERNAL CONTROL"
    ),
    re.compile(
        r"^DIRECTORS AND EXECUTIVE OFFICERS OF MICROSOFT CORPORATION$"
    ),
    re.compile(r"^INVESTOR RELATIONS$"),
]


FALSE_POSITIVE_HEADINGS = {
    "total",
    "subtotal",
}


# ---------------------------------------------------------------------------
# Document iteration
# ---------------------------------------------------------------------------

def iter_block_items(document):
    """
    Yield paragraphs and tables in their original document order.
    """

    body = document.element.body

    for child in body.iterchildren():

        if isinstance(child, CT_P):
            yield Paragraph(
                child,
                document,
            )

        elif isinstance(child, CT_Tbl):
            yield Table(
                child,
                document,
            )


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def get_paragraph_formatting(paragraph):
    """
    Extract useful formatting information from paragraph runs.
    """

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


def get_heading_formatting(paragraph):
    """
    Determine the dominant formatting of a paragraph.

    Returns:

        major
        minor
        unknown

    The parser deliberately uses conservative rules.
    """

    runs = get_paragraph_formatting(
        paragraph
    )

    if not runs:
        return "unknown"

    meaningful_runs = [
        run
        for run in runs
        if run["text"].strip()
    ]

    if not meaningful_runs:
        return "unknown"

    # Every meaningful run must be bold.
    if not all(
        run["bold"] is True
        for run in meaningful_runs
    ):
        return "unknown"

    # Bold + italic -> lower-level heading.
    if all(
        run["italic"] is True
        for run in meaningful_runs
    ):
        return "minor"

    # Bold + non-italic -> major heading.
    return "major"


# ---------------------------------------------------------------------------
# Heading detection
# ---------------------------------------------------------------------------

def normalize_text(text: str) -> str:
    """
    Normalize whitespace without changing semantic content.
    """

    return " ".join(
        text.strip().split()
    )


def is_note_heading(text):
    """
    Check whether text is an explicit financial statement note heading.
    """

    return bool(
        NOTE_PATTERN.match(
            normalize_text(text)
        )
    )


def is_document_section_heading(text):
    """
    Check whether text represents a document-level section.
    """

    normalized = normalize_text(
        text
    )

    return any(
        pattern.match(normalized)
        for pattern in DOCUMENT_SECTION_PATTERNS
    )


def is_false_positive_heading(text):
    """
    Reject obvious table/financial labels that should not become headings.
    """

    normalized = normalize_text(
        text
    ).lower()

    return normalized in FALSE_POSITIVE_HEADINGS


def looks_like_list_item(text):
    """
    Detect common list/bullet items.
    """

    return text.startswith(
        (
            "•",
            "-",
            "–",
            "▪",
            "○",
            "·",
        )
    )


def is_potential_heading(paragraph):
    """
    Detect heading candidates using conservative heuristics.

    Hierarchy is assigned separately.
    """

    text = normalize_text(
        paragraph.text
    )

    if not text:
        return False

    if is_false_positive_heading(
        text
    ):
        return False

    if looks_like_list_item(
        text
    ):
        return False

    # Explicit financial statement notes.
    if is_note_heading(
        text
    ):
        return True

    # Known document sections.
    if is_document_section_heading(
        text
    ):
        return True

    # Long prose is unlikely to be a heading.
    if len(text) > 120:
        return False

    # Long sentences are unlikely to be headings.
    if len(text.split()) > 15:
        return False

    formatting = get_heading_formatting(
        paragraph
    )

    if formatting == "unknown":
        return False

    return True


def classify_heading(paragraph):
    """
    Classify a paragraph.

    Returns:

        {
            "is_heading": bool,
            "heading_type": str | None
        }

    Heading types:

        section
        major
        minor
    """

    text = normalize_text(
        paragraph.text
    )

    if not is_potential_heading(
        paragraph
    ):
        return {
            "is_heading": False,
            "heading_type": None,
        }

    # Explicit NOTE headings are document sections.
    if is_note_heading(
        text
    ):
        return {
            "is_heading": True,
            "heading_type": "section",
        }

    # Known document-level sections.
    if is_document_section_heading(
        text
    ):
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


# ---------------------------------------------------------------------------
# Hierarchy
# ---------------------------------------------------------------------------

def add_hierarchy(elements):
    """
    Add hierarchical context to every parsed element.

    Hierarchy:

        section
            major
                minor

    Every element receives the hierarchy that is active
    at its position in the source document.
    """

    current_section = None
    current_major = None
    current_minor = None

    for element in elements:

        if element["type"] == "heading":

            heading_type = element.get(
                "heading_type"
            )

            text = element.get(
                "text",
                "",
            )

            # -----------------------------------------------------------
            # Section
            # -----------------------------------------------------------

            if heading_type == "section":

                current_section = text
                current_major = None
                current_minor = None

            # -----------------------------------------------------------
            # Major
            # -----------------------------------------------------------

            elif heading_type == "major":

                current_major = text
                current_minor = None

            # -----------------------------------------------------------
            # Minor
            # -----------------------------------------------------------

            elif heading_type == "minor":

                current_minor = text

        element["hierarchy"] = {
            "section": current_section,
            "major": current_major,
            "minor": current_minor,
        }

    return elements


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

def parse_table(table):
    """
    Convert a DOCX table into a list of rows.

    Each row is represented as a list of cell strings.
    """

    rows = []

    for row in table.rows:

        rows.append(
            [
                normalize_text(
                    cell.text
                )
                for cell in row.cells
            ]
        )

    return rows


# ---------------------------------------------------------------------------
# Main parser
# ---------------------------------------------------------------------------

def parse_docx_structure(
    file_path: str,
) -> list[dict]:

    """
    Parse a DOCX into ordered structural elements.

    Preserves:

        - paragraphs
        - headings
        - tables
        - formatting metadata
        - heading hierarchy
        - source metadata
        - original document order
    """

    path = Path(
        file_path
    )

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    document = Document(
        path
    )

    elements = []

    for index, block in enumerate(
        iter_block_items(
            document
        )
    ):

        # ===============================================================
        # Paragraph
        # ===============================================================

        if isinstance(
            block,
            Paragraph,
        ):

            text = normalize_text(
                block.text
            )

            if not text:
                continue

            classification = classify_heading(
                block
            )

            is_heading = classification[
                "is_heading"
            ]

            element = {
                "type": (
                    "heading"
                    if is_heading
                    else "paragraph"
                ),

                "text": text,

                "heading_type": (
                    classification[
                        "heading_type"
                    ]
                    if is_heading
                    else None
                ),

                "metadata": {
                    "source": path.name,

                    "element_index": index,

                    "style": (
                        block.style.name
                        if block.style
                        else None
                    ),

                    "formatting": (
                        get_paragraph_formatting(
                            block
                        )
                    ),
                },
            }

            elements.append(
                element
            )

        # ===============================================================
        # Table
        # ===============================================================

        elif isinstance(
            block,
            Table,
        ):

            elements.append(
                {
                    "type": "table",

                    "rows": parse_table(
                        block
                    ),

                    "metadata": {
                        "source": path.name,

                        "element_index": index,
                    },
                }
            )

    return add_hierarchy(
        elements
    )