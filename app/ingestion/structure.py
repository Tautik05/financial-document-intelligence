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


# Known document-level financial report sections.
#
# These are intentionally explicit rather than trying to infer every
# uppercase paragraph as a section. This prevents ordinary uppercase
# headings from accidentally becoming document sections.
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


# Obvious document/table labels that should not become headings even when
# formatting happens to be bold.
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
            yield Paragraph(child, document)

        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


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
    """

    runs = get_paragraph_formatting(paragraph)

    if not runs:
        return "unknown"

    # Every meaningful run must be bold.
    bold_runs = [
        run
        for run in runs
        if run["bold"] is True
    ]

    if len(bold_runs) != len(runs):
        return "unknown"

    # Bold + italic -> lower-level heading.
    italic_runs = [
        run
        for run in runs
        if run["italic"] is True
    ]

    if len(italic_runs) == len(runs):
        return "minor"

    # Bold + non-italic -> higher-level heading.
    return "major"


# ---------------------------------------------------------------------------
# Heading detection
# ---------------------------------------------------------------------------

def is_note_heading(text):
    """
    Check whether text is an explicit financial statement note heading.
    """

    return bool(
        NOTE_PATTERN.match(text.strip())
    )


def is_document_section_heading(text):
    """
    Check whether text represents a document-level section.
    """

    normalized = " ".join(text.strip().split())

    for pattern in DOCUMENT_SECTION_PATTERNS:

        if pattern.match(normalized):
            return True

    return False


def is_false_positive_heading(text):
    """
    Reject obvious table/financial labels that should not become headings.
    """

    normalized = " ".join(
        text.strip().lower().split()
    )

    return normalized in FALSE_POSITIVE_HEADINGS


def is_potential_heading(paragraph):
    """
    Detect heading candidates using conservative heuristics.

    This function determines whether a paragraph looks like a heading.
    Hierarchy is handled separately.
    """

    text = paragraph.text.strip()

    if not text:
        return False

    # Obvious false positives.
    if is_false_positive_heading(text):
        return False

    # Explicit NOTE headings are always candidates.
    if is_note_heading(text):
        return True

    # Known document-level sections are always candidates.
    if is_document_section_heading(text):
        return True

    # Long prose is unlikely to be a heading.
    if len(text) > 120:
        return False

    # Bullet/list items are not headings.
    if text.startswith(
        (
            "•",
            "-",
            "–",
            "▪",
            "○",
            "·",
        )
    ):
        return False

    formatting = get_heading_formatting(
        paragraph
    )

    if formatting == "unknown":
        return False

    # Avoid treating long sentences as headings.
    if len(text.split()) > 15:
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

    text = paragraph.text.strip()

    if not is_potential_heading(paragraph):

        return {
            "is_heading": False,
            "heading_type": None,
        }

    # Explicit financial statement notes.
    if is_note_heading(text):

        return {
            "is_heading": True,
            "heading_type": "section",
        }

    # Document-level sections.
    if is_document_section_heading(text):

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

    Example:

        section = NOTES TO FINANCIAL STATEMENTS
            major = Revenue
                minor = Revenue Recognition

    Non-heading elements inherit the currently active hierarchy.
    """

    current_section = None
    current_major = None
    current_minor = None

    for element in elements:

        if element["type"] == "heading":

            heading_type = element["heading_type"]
            text = element["text"]

            # ---------------------------------------------------------------
            # Section
            # ---------------------------------------------------------------

            if heading_type == "section":

                current_section = text
                current_major = None
                current_minor = None

            # ---------------------------------------------------------------
            # Major
            # ---------------------------------------------------------------

            elif heading_type == "major":

                current_major = text
                current_minor = None

            # ---------------------------------------------------------------
            # Minor
            # ---------------------------------------------------------------

            elif heading_type == "minor":

                current_minor = text

        # Store the CURRENT hierarchy.
        #
        # This is done after processing headings so the heading itself
        # receives its own hierarchy.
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
                cell.text.strip()
                for cell in row.cells
            ]
        )

    return rows


# ---------------------------------------------------------------------------
# Main parser
# ---------------------------------------------------------------------------

def parse_docx_structure(file_path: str) -> list[dict]:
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

        # ================================================================
        # Paragraph
        # ================================================================

        if isinstance(block, Paragraph):

            text = block.text.strip()

            if not text:
                continue

            classification = classify_heading(
                block
            )

            is_heading = classification[
                "is_heading"
            ]

            elements.append(
                {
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
                        "style": block.style.name,
                        "formatting": (
                            get_paragraph_formatting(
                                block
                            )
                        ),
                    },
                }
            )

        # ================================================================
        # Table
        # ================================================================

        elif isinstance(block, Table):

            elements.append(
                {
                    "type": "table",

                    "rows": parse_table(block),

                    "metadata": {
                        "source": path.name,
                        "element_index": index,
                    },
                }
            )

    return add_hierarchy(elements)