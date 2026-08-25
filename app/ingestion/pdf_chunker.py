from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


# ============================================================================
# CONFIGURATION
# ============================================================================


DEFAULT_TARGET_CHUNK_SIZE = 1400
DEFAULT_MAX_CHUNK_SIZE = 1800
DEFAULT_CHUNK_OVERLAP = 150

DEFAULT_MAX_TABLE_CHARS = 1800

MIN_TEXT_CHUNK_CHARS = 80
MIN_TABLE_CHUNK_CHARS = 20


# ============================================================================
# DATA MODEL
# ============================================================================


@dataclass
class DocumentChunk:

    chunk_id: str

    text: str

    chunk_type: str

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


# ============================================================================
# TEXT NORMALIZATION
# ============================================================================


def normalize_whitespace(
    text: str,
) -> str:

    if not text:
        return ""

    text = text.replace(
        "\u00a0",
        " ",
    )

    text = text.replace(
        "\u200b",
        "",
    )

    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()


def normalize_common_pdf_artifacts(
    text: str,
) -> str:

    text = normalize_whitespace(
        text
    )

    if not text:
        return ""

    replacements = {
        "N ame": "Name",
        "U S": "US",
        "U K": "UK",
        "U AE": "UAE",
        "N SDL": "NSDL",
        "C DSL": "CDSL",
        "D IN": "DIN",
        "A I": "AI",
        "A PI": "API",
        "L LM": "LLM",
        "G PU": "GPU",
        "C PU": "CPU",
        "M VP": "MVP",
        "S EC": "SEC",
        "F TE": "FTE",
        "G RI": "GRI",
        "I SO": "ISO",
    }

    for source, target in replacements.items():

        text = re.sub(
            rf"\b{re.escape(source)}\b",
            target,
            text,
        )

    return text.strip()


# ============================================================================
# ACCESSORS
# ============================================================================


def get_metadata(
    element: dict[str, Any],
) -> dict[str, Any]:

    metadata = element.get(
        "metadata",
        {},
    )

    return (
        metadata
        if isinstance(metadata, dict)
        else {}
    )


def get_structure_type(
    element: dict[str, Any],
) -> str:

    return str(
        get_metadata(
            element
        ).get(
            "structure_type",
            "",
        )
    )


def get_text(
    element: dict[str, Any],
) -> str:

    value = element.get(
        "text"
    )

    if not isinstance(
        value,
        str,
    ):
        return ""

    return normalize_common_pdf_artifacts(
        value
    )


def get_source(
    element: dict[str, Any],
) -> str:

    return str(
        get_metadata(
            element
        ).get(
            "source",
            "unknown",
        )
    )


def get_page(
    element: dict[str, Any],
) -> int | None:

    page = get_metadata(
        element
    ).get(
        "page"
    )

    return (
        page
        if isinstance(page, int)
        else None
    )


def get_element_index(
    element: dict[str, Any],
) -> int | None:

    index = get_metadata(
        element
    ).get(
        "element_index"
    )

    return (
        index
        if isinstance(index, int)
        else None
    )


# ============================================================================
# CHUNK IDS
# ============================================================================


def build_chunk_id(
    source: str,
    chunk_number: int,
) -> str:

    filename = (
        source
        .replace("\\", "/")
        .split("/")[-1]
    )

    filename = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        filename,
    )

    return (
        f"{filename}"
        f"_chunk_{chunk_number:05d}"
    )


# ============================================================================
# SENTENCE SPLITTING
# ============================================================================


_ABBREVIATIONS = {
    "mr",
    "mrs",
    "ms",
    "dr",
    "prof",
    "inc",
    "ltd",
    "co",
    "corp",
    "no",
    "fig",
    "figs",
    "sec",
    "art",
    "approx",
    "e.g",
    "i.e",
    "vs",
    "etc",
    "u.s",
    "u.k",
}


def _looks_like_abbreviation(
    text: str,
) -> bool:

    cleaned = text.lower().strip()

    cleaned = re.sub(
        r"[^a-z0-9.]+$",
        "",
        cleaned,
    )

    return cleaned in _ABBREVIATIONS


def split_sentences(
    text: str,
) -> list[str]:

    text = normalize_whitespace(
        text
    )

    if not text:
        return []

    sentences: list[str] = []

    current: list[str] = []

    tokens = text.split()

    for token in tokens:

        current.append(
            token
        )

        if not re.search(
            r"[.!?][\"'”’)]*$",
            token,
        ):
            continue

        candidate = token.rstrip(
            "\"'”’)]"
        )

        candidate = re.sub(
            r"[.!?]+$",
            "",
            candidate,
        )

        if _looks_like_abbreviation(
            candidate
        ):
            continue

        sentence = " ".join(
            current
        ).strip()

        if sentence:
            sentences.append(
                sentence
            )

        current = []

    if current:

        sentence = " ".join(
            current
        ).strip()

        if sentence:
            sentences.append(
                sentence
            )

    return sentences


# ============================================================================
# LONG SENTENCE SPLITTING
# ============================================================================


def split_long_sentence(
    text: str,
    max_chars: int,
) -> list[str]:

    words = text.split()

    if not words:
        return []

    chunks: list[str] = []

    current_words: list[str] = []
    current_length = 0

    for word in words:

        additional = (
            len(word)
            + (
                1
                if current_words
                else 0
            )
        )

        if (
            current_words
            and
            current_length
            + additional
            > max_chars
        ):

            chunks.append(
                " ".join(
                    current_words
                )
            )

            current_words = []
            current_length = 0

        current_words.append(
            word
        )

        current_length += additional

    if current_words:

        chunks.append(
            " ".join(
                current_words
            )
        )

    return chunks


def split_long_text(
    text: str,
    max_chars: int,
) -> list[str]:

    text = normalize_whitespace(
        text
    )

    if not text:
        return []

    if len(text) <= max_chars:
        return [text]

    sentences = split_sentences(
        text
    )

    if len(sentences) <= 1:

        return split_long_sentence(
            text,
            max_chars,
        )

    chunks: list[str] = []

    current: list[str] = []
    current_length = 0

    for sentence in sentences:

        additional = (
            len(sentence)
            + (
                1
                if current
                else 0
            )
        )

        if (
            current
            and
            current_length
            + additional
            > max_chars
        ):

            chunks.append(
                " ".join(
                    current
                ).strip()
            )

            current = []
            current_length = 0

        current.append(
            sentence
        )

        current_length += additional

    if current:

        chunks.append(
            " ".join(
                current
            ).strip()
        )

    return chunks


# ============================================================================
# BULLETS
# ============================================================================


def is_bullet(
    text: str,
) -> bool:

    stripped = text.lstrip()

    return bool(
        re.match(
            r"^(?:[-•▪◦‣*]|\d+[.)])\s+",
            stripped,
        )
    )


def is_probable_list_continuation(
    previous: str | None,
    current: str,
) -> bool:

    if previous is None:
        return False

    return (
        is_bullet(previous)
        and is_bullet(current)
    )


# ============================================================================
# TABLE SERIALIZATION
# ============================================================================


def normalize_table_row(
    row: list[Any],
) -> list[str]:

    cells: list[str] = []

    for cell in row:

        if cell is None:

            cells.append("")

            continue

        cells.append(
            normalize_common_pdf_artifacts(
                str(cell)
            )
        )

    return cells


def serialize_table_rows(
    element: dict[str, Any],
) -> list[list[str]]:

    rows = element.get(
        "rows",
        [],
    )

    if not isinstance(
        rows,
        list,
    ):
        return []

    serialized = []

    for row in rows:

        if not isinstance(
            row,
            list,
        ):
            continue

        cells = normalize_table_row(
            row
        )

        if not any(
            cell.strip()
            for cell in cells
        ):
            continue

        serialized.append(
            cells
        )

    return serialized


def format_table_row(
    row: list[str],
) -> str:

    non_empty = [
        cell.strip()
        for cell in row
        if cell.strip()
    ]

    if not non_empty:
        return ""

    if len(non_empty) == 2:

        return (
            f"{non_empty[0]}: "
            f"{non_empty[1]}"
        )

    return " | ".join(
        non_empty
    )


def split_table_row(
    row_text: str,
    max_chars: int,
) -> list[str]:

    row_text = normalize_whitespace(
        row_text
    )

    if not row_text:
        return []

    if len(row_text) <= max_chars:
        return [row_text]

    return split_long_text(
        row_text,
        max_chars,
    )


def chunk_table(
    element: dict[str, Any],
    max_chars: int,
) -> list[str]:

    rows = serialize_table_rows(
        element
    )

    if not rows:
        return []

    formatted_rows = []

    for row in rows:

        row_text = format_table_row(
            row
        )

        if row_text:
            formatted_rows.append(
                row_text
            )

    if not formatted_rows:
        return []

    header = formatted_rows[0]

    body = formatted_rows[1:]

    if len(header) > max_chars:

        header_pieces = split_table_row(
            header,
            max_chars,
        )

        chunks = [
            piece
            for piece in header_pieces
            if len(piece)
            >= MIN_TABLE_CHUNK_CHARS
        ]

        current: list[str] = []
        current_length = 0

        for row in body:

            pieces = split_table_row(
                row,
                max_chars,
            )

            for piece in pieces:

                additional = (
                    len(piece)
                    + (
                        1
                        if current
                        else 0
                    )
                )

                if (
                    current
                    and
                    current_length
                    + additional
                    > max_chars
                ):

                    chunks.append(
                        "\n".join(
                            current
                        )
                    )

                    current = []
                    current_length = 0

                current.append(
                    piece
                )

                current_length += additional

        if current:

            chunks.append(
                "\n".join(current)
            )

        return chunks

    chunks: list[str] = []

    current_rows: list[str] = []

    current_length = len(
        header
    )

    for row in body:

        pieces = split_table_row(
            row,
            max_chars,
        )

        for piece in pieces:

            additional = (
                len(piece)
                + 1
            )

            if (
                current_rows
                and
                current_length
                + additional
                > max_chars
            ):

                chunks.append(
                    "\n".join(
                        [
                            header,
                            *current_rows,
                        ]
                    )
                )

                current_rows = []

                current_length = len(
                    header
                )

            if (
                not current_rows
                and
                current_length
                + additional
                > max_chars
            ):

                chunks.append(
                    piece
                )

                current_length = len(
                    header
                )

                continue

            current_rows.append(
                piece
            )

            current_length += additional

    if current_rows:

        chunks.append(
            "\n".join(
                [
                    header,
                    *current_rows,
                ]
            )
        )

    if not chunks and len(header) >= MIN_TABLE_CHUNK_CHARS:

        chunks.append(
            header
        )

    return chunks


# ============================================================================
# METADATA
# ============================================================================


def build_metadata(
    elements: list[dict[str, Any]],
    chunk_type: str,
    section_title: str | None,
) -> dict[str, Any]:

    if not elements:
        return {}

    pages = [
        get_page(element)
        for element in elements
        if get_page(element) is not None
    ]

    indexes = [
        get_element_index(element)
        for element in elements
        if get_element_index(element) is not None
    ]

    confidences = []

    for element in elements:

        confidence = get_metadata(
            element
        ).get(
            "structure_confidence"
        )

        if isinstance(
            confidence,
            (int, float),
        ):
            confidences.append(
                float(confidence)
            )

    metadata = {
        "source": get_source(
            elements[0]
        ),

        "chunk_type": chunk_type,

        "page_start": (
            min(pages)
            if pages
            else None
        ),

        "page_end": (
            max(pages)
            if pages
            else None
        ),

        "element_start": (
            min(indexes)
            if indexes
            else None
        ),

        "element_end": (
            max(indexes)
            if indexes
            else None
        ),

        "section": section_title,
    }

    if confidences:

        metadata[
            "min_structure_confidence"
        ] = min(confidences)

        metadata[
            "avg_structure_confidence"
        ] = (
            sum(confidences)
            / len(confidences)
        )

    return metadata


# ============================================================================
# OVERLAP
# ============================================================================


def build_sentence_overlap(
    text: str,
    overlap_chars: int,
) -> str:

    """
    Return a sentence-aligned suffix suitable for the beginning of
    the next chunk.

    We deliberately never cut through the middle of a sentence.
    """

    if overlap_chars <= 0:
        return ""

    sentences = split_sentences(
        text
    )

    if not sentences:
        return ""

    selected: list[str] = []
    length = 0

    for sentence in reversed(
        sentences
    ):

        additional = (
            len(sentence)
            + (
                1
                if selected
                else 0
            )
        )

        if (
            selected
            and
            length
            + additional
            > overlap_chars
        ):
            break

        selected.insert(
            0,
            sentence,
        )

        length += additional

    return " ".join(
        selected
    ).strip()


# ============================================================================
# MAIN CHUNKER
# ============================================================================


def chunk_document(
    elements: list[dict[str, Any]],
    target_chunk_size: int = DEFAULT_TARGET_CHUNK_SIZE,
    max_chunk_size: int = DEFAULT_MAX_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    max_table_chars: int = DEFAULT_MAX_TABLE_CHARS,
) -> list[DocumentChunk]:

    if not elements:
        return []

    if target_chunk_size <= 0:
        raise ValueError(
            "target_chunk_size must be positive"
        )

    if max_chunk_size < target_chunk_size:
        raise ValueError(
            "max_chunk_size must be >= target_chunk_size"
        )

    if chunk_overlap < 0:
        raise ValueError(
            "chunk_overlap must be non-negative"
        )

    if chunk_overlap >= max_chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than max_chunk_size"
        )

    if max_table_chars <= 0:
        raise ValueError(
            "max_table_chars must be positive"
        )

    chunks: list[
        DocumentChunk
    ] = []

    chunk_number = 1

    current_elements: list[
        dict[str, Any]
    ] = []

    current_units: list[str] = []

    current_length = 0

    current_section: str | None = None

    # ------------------------------------------------------------------
    # Emit one chunk.
    # ------------------------------------------------------------------

    def emit(
        text: str,
        source_elements: list[
            dict[str, Any]
        ],
        chunk_type: str = "text",
        metadata_extra: dict[str, Any] | None = None,
    ) -> None:

        nonlocal chunk_number

        text = normalize_whitespace(
            text
        )

        if not text:
            return

        metadata = build_metadata(
            source_elements,
            chunk_type,
            current_section,
        )

        if metadata_extra:
            metadata.update(
                metadata_extra
            )

        chunk_id = build_chunk_id(
            get_source(
                source_elements[0]
            ),
            chunk_number,
        )

        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                text=text,
                chunk_type=chunk_type,
                metadata=metadata,
            )
        )

        chunk_number += 1

    # ------------------------------------------------------------------
    # Flush current semantic buffer.
    # ------------------------------------------------------------------

    def flush_text() -> None:

        nonlocal current_elements
        nonlocal current_units
        nonlocal current_length

        if not current_units:
            return

        text = "\n\n".join(
            current_units
        ).strip()

        if not text:

            current_elements = []
            current_units = []
            current_length = 0

            return

        pieces = split_long_text(
            text,
            max_chunk_size,
        )

        previous_piece = None

        for piece in pieces:

            if (
                len(piece)
                < MIN_TEXT_CHUNK_CHARS
            ):
                continue

            # ----------------------------------------------------------
            # Sentence-aware overlap.
            #
            # Overlap is only added when this is NOT the first piece.
            # ----------------------------------------------------------

            output_text = piece

            if (
                previous_piece
                and chunk_overlap > 0
            ):

                overlap = (
                    build_sentence_overlap(
                        previous_piece,
                        chunk_overlap,
                    )
                )

                if overlap:

                    candidate = (
                        overlap
                        + "\n\n"
                        + piece
                    )

                    if (
                        len(candidate)
                        <= max_chunk_size
                    ):
                        output_text = candidate

            emit(
                output_text,
                current_elements,
                "text",
            )

            previous_piece = piece

        current_elements = []
        current_units = []
        current_length = 0

    # ------------------------------------------------------------------
    # Add text unit.
    # ------------------------------------------------------------------

    def add_text_unit(
        element: dict[str, Any],
        text: str,
    ) -> None:

        nonlocal current_length

        text = normalize_common_pdf_artifacts(
            text
        )

        if not text:
            return

        # --------------------------------------------------------------
        # Oversized semantic unit.
        # --------------------------------------------------------------

        if len(text) > max_chunk_size:

            flush_text()

            pieces = split_long_text(
                text,
                max_chunk_size,
            )

            previous_piece = None

            for piece in pieces:

                if (
                    len(piece)
                    < MIN_TEXT_CHUNK_CHARS
                ):
                    continue

                output_text = piece

                if (
                    previous_piece
                    and chunk_overlap > 0
                ):

                    overlap = (
                        build_sentence_overlap(
                            previous_piece,
                            chunk_overlap,
                        )
                    )

                    if overlap:

                        candidate = (
                            overlap
                            + "\n\n"
                            + piece
                        )

                        if (
                            len(candidate)
                            <= max_chunk_size
                        ):
                            output_text = candidate

                emit(
                    output_text,
                    [element],
                    "text",
                )

                previous_piece = piece

            return

        additional = (
            len(text)
            + (
                2
                if current_units
                else 0
            )
        )

        # --------------------------------------------------------------
        # Normal target-based packing.
        # --------------------------------------------------------------

        if (
            current_units
            and
            current_length
            + additional
            > target_chunk_size
        ):

            flush_text()

        current_elements.append(
            element
        )

        current_units.append(
            text
        )

        current_length += (
            len(text)
            + (
                2
                if len(current_units) > 1
                else 0
            )
        )

    # ------------------------------------------------------------------
    # Main loop.
    # ------------------------------------------------------------------

    for element in elements:

        structure_type = (
            get_structure_type(
                element
            )
        )

        # --------------------------------------------------------------
        # Non-retrievable elements.
        # --------------------------------------------------------------

        if structure_type in {
            "empty",
            "page_number",
            "header",
            "footer",
            "low_quality_text",
            "footnote",
            "fragment",
            "low_quality_table",
        }:

            continue

        # --------------------------------------------------------------
        # SECTION
        # --------------------------------------------------------------

        if structure_type == "section":

            flush_text()

            section_title = (
                normalize_common_pdf_artifacts(
                    get_text(element)
                )
            )

            if not section_title:
                continue

            current_section = (
                section_title
            )

            # Keep the section title attached to the following content.
            add_text_unit(
                element,
                section_title,
            )

            continue

        # --------------------------------------------------------------
        # TABLE
        # --------------------------------------------------------------

        if structure_type == "table":

            flush_text()

            table_chunks = chunk_table(
                element,
                max_table_chars,
            )

            element_metadata = (
                get_metadata(
                    element
                )
            )

            for table_text in table_chunks:

                table_text = normalize_whitespace(
                    table_text
                )

                if (
                    len(table_text)
                    < MIN_TABLE_CHUNK_CHARS
                ):
                    continue

                table_pieces = (
                    split_long_text(
                        table_text,
                        max_table_chars,
                    )
                    if len(table_text)
                    > max_table_chars
                    else [table_text]
                )

                for piece in table_pieces:

                    if (
                        len(piece)
                        < MIN_TABLE_CHUNK_CHARS
                    ):
                        continue

                    emit(
                        piece,
                        [element],
                        "table",
                        {
                            "table_index":
                                element_metadata.get(
                                    "table_index"
                                ),

                            "table_quality":
                                element_metadata.get(
                                    "table_quality"
                                ),
                        },
                    )

            continue

        # --------------------------------------------------------------
        # PARAGRAPH
        # --------------------------------------------------------------

        if structure_type == "paragraph":

            text = get_text(
                element
            )

            if not text:
                continue

            add_text_unit(
                element,
                text,
            )

    flush_text()

    return chunks