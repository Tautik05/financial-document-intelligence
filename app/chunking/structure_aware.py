from typing import Any


DEFAULT_MAX_CHARS = 3000
DEFAULT_MIN_CHARS = 500
DEFAULT_OVERLAP_PARAGRAPHS = 1
MIN_OVERLAP_PARAGRAPH_CHARS = 100


# ============================================================================
# ELEMENT RENDERING
# ============================================================================


def format_table(
    element: dict[str, Any],
) -> str:
    """
    Convert a structured table into searchable text.

    Tables are atomic retrieval elements and are never split.
    """

    rows = element.get("rows", [])

    formatted_rows = []

    for row in rows:

        cells = [
            str(cell).strip()
            for cell in row
        ]

        formatted_rows.append(
            " | ".join(cells)
        )

    return "\n".join(
        formatted_rows
    )


def render_element(
    element: dict[str, Any],
) -> str:
    """
    Render one structured element into retrieval text.
    """

    element_type = element["type"]

    if element_type in {
        "heading",
        "paragraph",
    }:

        return element.get(
            "text",
            "",
        ).strip()

    if element_type == "table":

        return format_table(
            element
        ).strip()

    return ""


def estimate_element_length(
    element: dict[str, Any],
) -> int:
    """
    Return the actual rendered character length of an element.
    """

    return len(
        render_element(element)
    )


# ============================================================================
# HIERARCHY
# ============================================================================


def get_hierarchy(
    element: dict[str, Any],
) -> dict[str, Any]:
    """
    Return normalized hierarchy metadata.
    """

    hierarchy = element.get(
        "hierarchy",
        {},
    )

    return {
        "section": hierarchy.get(
            "section"
        ),
        "major": hierarchy.get(
            "major"
        ),
        "minor": hierarchy.get(
            "minor"
        ),
    }


def hierarchy_matches(
    first: dict[str, Any],
    second: dict[str, Any],
) -> bool:
    """
    Compare complete structural hierarchy.
    """

    return (
        get_hierarchy(first)
        == get_hierarchy(second)
    )


def same_chunk_context(
    first: dict[str, Any],
    second: dict[str, Any],
) -> bool:
    """
    Determine whether two elements belong to the same
    semantic subsection.

    Section + major + minor must match.
    """

    first_hierarchy = get_hierarchy(
        first
    )

    second_hierarchy = get_hierarchy(
        second
    )

    return (
        first_hierarchy["section"]
        == second_hierarchy["section"]
        and
        first_hierarchy["major"]
        == second_hierarchy["major"]
        and
        first_hierarchy["minor"]
        == second_hierarchy["minor"]
    )


# ============================================================================
# CHUNK CONSTRUCTION
# ============================================================================


def build_chunk(
    elements: list[dict[str, Any]],
    hierarchy: dict[str, Any],
    chunk_id: int,
    overlap_element_count: int = 0,
) -> dict[str, Any]:
    """
    Build a normalized retrieval chunk.
    """

    text_parts = []

    element_types = []

    for element in elements:

        element_types.append(
            element["type"]
        )

        text = render_element(
            element
        )

        if text:

            text_parts.append(
                text
            )

    text = "\n\n".join(
        text_parts
    )

    return {
        "text": text,

        "elements": elements,

        "metadata": {
            "chunk_id": chunk_id,

            "section": hierarchy.get(
                "section"
            ),

            "major_heading": hierarchy.get(
                "major"
            ),

            "minor_heading": hierarchy.get(
                "minor"
            ),

            "element_types": element_types,

            "element_count": len(
                elements
            ),

            "has_table": (
                "table"
                in element_types
            ),

            "has_heading": (
                "heading"
                in element_types
            ),

            "overlap_element_count": (
                overlap_element_count
            ),
        },
    }


# ============================================================================
# STRUCTURAL HELPERS
# ============================================================================


def is_section_heading(
    element: dict[str, Any],
) -> bool:
    return (
        element["type"] == "heading"
        and
        element.get("heading_type")
        == "section"
    )


def is_major_heading(
    element: dict[str, Any],
) -> bool:
    return (
        element["type"] == "heading"
        and
        element.get("heading_type")
        == "major"
    )


def is_minor_heading(
    element: dict[str, Any],
) -> bool:
    return (
        element["type"] == "heading"
        and
        element.get("heading_type")
        == "minor"
    )


# ============================================================================
# CHUNKING
# ============================================================================


def chunk_structured_elements(
    elements: list[dict[str, Any]],
    max_chars: int = DEFAULT_MAX_CHARS,
    min_chars: int = DEFAULT_MIN_CHARS,
    overlap_paragraphs: int = DEFAULT_OVERLAP_PARAGRAPHS,
) -> list[dict[str, Any]]:
    """
    Convert structured document elements into
    hierarchy-aware retrieval chunks.

    Generic financial-document chunking strategy:

    1. Section headings establish document context.
    2. Major headings establish parent subsection context.
    3. Minor headings establish child subsection context.
    4. Parent headings are retained with child subsections.
    5. Heading-only chunks are never intentionally emitted.
    6. Tables remain atomic.
    7. Tables stay with explanatory text when safe.
    8. Semantic boundaries have priority over exact character limits.
    9. Chunks target approximately max_chars.
    10. Paragraph overlap is applied after structural assembly.
    11. Overlap never crosses hierarchy boundaries.
    12. Tables are never used as overlap.
    """

    if max_chars <= 0:
        raise ValueError(
            "max_chars must be greater than 0."
        )

    if min_chars < 0:
        raise ValueError(
            "min_chars cannot be negative."
        )

    if min_chars > max_chars:
        raise ValueError(
            "min_chars cannot be greater than max_chars."
        )

    if overlap_paragraphs < 0:
        raise ValueError(
            "overlap_paragraphs cannot be negative."
        )

    chunks = []

    current_elements = []

    current_hierarchy = {
        "section": None,
        "major": None,
        "minor": None,
    }

    current_length = 0

    # ------------------------------------------------------------------------
    # Parent heading currently active.
    #
    # These are actual structured elements, not strings.
    # ------------------------------------------------------------------------

    active_major = None
    active_minor = None

    # =========================================================================
    # HELPERS
    # =========================================================================

    def set_hierarchy(
        element: dict[str, Any],
    ) -> None:

        nonlocal current_hierarchy

        current_hierarchy = get_hierarchy(
            element
        )

    def append_element(
        element: dict[str, Any],
    ) -> None:

        nonlocal current_length

        element_length = estimate_element_length(
            element
        )

        if current_elements:

            current_length += 2

        current_length += element_length

        current_elements.append(
            element
        )

    def flush() -> None:

        nonlocal current_elements
        nonlocal current_length

        if not current_elements:
            return

        # ---------------------------------------------------------------
        # Never intentionally emit a heading-only chunk.
        #
        # This is handled by the structural logic before flush().
        # This guard exists as a final invariant.
        # ---------------------------------------------------------------

        element_types = [
            element["type"]
            for element in current_elements
        ]

        if element_types == ["heading"]:

            current_elements = []

            current_length = 0

            return

        chunk = build_chunk(
            elements=current_elements,
            hierarchy=current_hierarchy,
            chunk_id=len(chunks),
        )

        if chunk["text"].strip():

            chunks.append(
                chunk
            )

        current_elements = []

        current_length = 0

    def start_chunk(
        element: dict[str, Any],
    ) -> None:

        nonlocal current_elements
        nonlocal current_length

        set_hierarchy(
            element
        )

        current_elements = [
            element
        ]

        current_length = (
            estimate_element_length(
                element
            )
        )

    def would_exceed(
        element: dict[str, Any],
    ) -> bool:

        element_length = (
            estimate_element_length(
                element
            )
        )

        separator_length = (
            2
            if current_elements
            else 0
        )

        return (
            current_length
            + separator_length
            + element_length
            > max_chars
        )

    def add_parent_headings_for_minor(
        minor_heading: dict[str, Any],
    ) -> None:

        """
        Start a new minor subsection while retaining
        its major parent heading as retrieval context.
        """

        nonlocal current_elements
        nonlocal current_length
        nonlocal current_hierarchy

        current_elements = []

        current_length = 0

        parent = active_major

        if parent is not None:

            append_element(
                parent
            )

        append_element(
            minor_heading
        )

        current_hierarchy = get_hierarchy(
            minor_heading
        )

    # =========================================================================
    # MAIN LOOP
    # =========================================================================

    for element in elements:

        element_type = element[
            "type"
        ]

        # =====================================================================
        # SECTION
        # =====================================================================

        if is_section_heading(
            element
        ):

            flush()

            active_major = None
            active_minor = None

            current_hierarchy = get_hierarchy(
                element
            )

            # Section headings are context metadata.
            continue

        # =====================================================================
        # MAJOR HEADING
        # =====================================================================

        if is_major_heading(
            element
        ):

            # A new major subsection closes the previous
            # semantic region.

            flush()

            active_major = element
            active_minor = None

            start_chunk(
                element
            )

            continue

        # =====================================================================
        # MINOR HEADING
        # =====================================================================

        if is_minor_heading(
            element
        ):

            # ---------------------------------------------------------------
            # If the current chunk contains only its parent major heading,
            # keep both headings together.
            #
            # Example:
            #
            # Revenue
            # Product Revenue and Service Revenue
            # paragraph...
            # ---------------------------------------------------------------

            current_is_only_major = (
                len(current_elements) == 1
                and
                current_elements[0]["type"]
                == "heading"
                and
                active_major is not None
                and
                current_elements[0] is active_major
            )

            if current_is_only_major:

                append_element(
                    element
                )

            else:

                # -----------------------------------------------------------
                # Previous subsection is complete.
                #
                # Start a new chunk containing the parent heading + child.
                # -----------------------------------------------------------

                flush()

                add_parent_headings_for_minor(
                    element
                )

            active_minor = element

            current_hierarchy = get_hierarchy(
                element
            )

            continue

        # =====================================================================
        # TABLE
        # =====================================================================

        if element_type == "table":

            table_length = estimate_element_length(
                element
            )

            # ---------------------------------------------------------------
            # Empty buffer.
            # ---------------------------------------------------------------

            if not current_elements:

                set_hierarchy(
                    element
                )

                start_chunk(
                    element
                )

                flush()

                continue

            # ---------------------------------------------------------------
            # Heading + table.
            #
            # Keep the table with its heading even if this exceeds max_chars.
            # The table is atomic.
            # ---------------------------------------------------------------

            heading_only = all(
                item["type"] == "heading"
                for item in current_elements
            )

            if heading_only:

                append_element(
                    element
                )

                flush()

                continue

            # ---------------------------------------------------------------
            # Table + explanatory prose.
            #
            # Attach when the resulting chunk stays within max_chars.
            # ---------------------------------------------------------------

            if not would_exceed(
                element
            ):

                append_element(
                    element
                )

                flush()

                continue

            # ---------------------------------------------------------------
            # Otherwise flush prose and keep table atomic.
            # ---------------------------------------------------------------

            flush()

            set_hierarchy(
                element
            )

            start_chunk(
                element
            )

            flush()

            continue

        # =====================================================================
        # PARAGRAPH
        # =====================================================================

        if element_type == "paragraph":

            paragraph_length = (
                estimate_element_length(
                    element
                )
            )

            if paragraph_length == 0:
                continue

            # ---------------------------------------------------------------
            # No active chunk.
            # ---------------------------------------------------------------

            if not current_elements:

                set_hierarchy(
                    element
                )

                start_chunk(
                    element
                )

                continue

            # ---------------------------------------------------------------
            # Heading + first paragraph.
            #
            # Always attach it.
            # ---------------------------------------------------------------

            if (
                current_elements
                and
                current_elements[-1][
                    "type"
                ] == "heading"
            ):

                append_element(
                    element
                )

                continue

            # ---------------------------------------------------------------
            # Normal paragraph.
            # ---------------------------------------------------------------

            if not would_exceed(
                element
            ):

                append_element(
                    element
                )

                continue

            # ---------------------------------------------------------------
            # Chunk is already meaningful.
            # ---------------------------------------------------------------

            if current_length >= min_chars:

                previous_hierarchy = (
                    current_hierarchy.copy()
                )

                flush()

                current_hierarchy = (
                    previous_hierarchy
                )

                start_chunk(
                    element
                )

                continue

            # ---------------------------------------------------------------
            # Small structural chunk.
            #
            # Permit modest overflow to avoid pathological tiny chunks.
            #
            # This is intentionally limited to one additional paragraph.
            # ---------------------------------------------------------------

            append_element(
                element
            )

    # =========================================================================
    # FINAL CHUNK
    # =========================================================================

    flush()

    # =========================================================================
    # SMALL CHUNK MERGING
    # =========================================================================

    chunks = merge_small_chunks(
        chunks,
        min_chars,
        max_chars,
    )

    # =========================================================================
    # PARAGRAPH OVERLAP
    # =========================================================================

    chunks = add_paragraph_overlap(
        chunks,
        overlap_paragraphs,
    )

    # =========================================================================
    # STABLE IDs
    # =========================================================================

    for index, chunk in enumerate(
        chunks
    ):

        chunk["metadata"][
            "chunk_id"
        ] = index

    return chunks


# ============================================================================
# SMALL CHUNK MERGING
# ============================================================================


def merge_small_chunks(
    chunks: list[dict[str, Any]],
    min_chars: int,
    max_chars: int,
) -> list[dict[str, Any]]:
    """
    Conservatively merge small chunks.

    Structural hierarchy must match exactly.

    Table-only chunks are preserved.
    """

    if len(chunks) <= 1:
        return chunks

    result = []

    for chunk in chunks:

        chunk_length = len(
            chunk["text"].strip()
        )

        # ---------------------------------------------------------------
        # Meaningful chunk.
        # ---------------------------------------------------------------

        if chunk_length >= min_chars:

            result.append(
                chunk
            )

            continue

        # ---------------------------------------------------------------
        # Never merge table-only chunks.
        # ---------------------------------------------------------------

        if (
            chunk["metadata"][
                "element_types"
            ]
            == ["table"]
        ):

            result.append(
                chunk
            )

            continue

        # ---------------------------------------------------------------
        # No previous chunk.
        # ---------------------------------------------------------------

        if not result:

            result.append(
                chunk
            )

            continue

        previous = result[-1]

        previous_metadata = previous[
            "metadata"
        ]

        current_metadata = chunk[
            "metadata"
        ]

        same_hierarchy = (
            previous_metadata[
                "section"
            ]
            == current_metadata[
                "section"
            ]
            and
            previous_metadata[
                "major_heading"
            ]
            == current_metadata[
                "major_heading"
            ]
            and
            previous_metadata[
                "minor_heading"
            ]
            == current_metadata[
                "minor_heading"
            ]
        )

        combined_length = (
            len(
                previous["text"].strip()
            )
            + 2
            + chunk_length
        )

        if (
            same_hierarchy
            and
            combined_length <= max_chars
        ):

            # ---------------------------------------------------------------
            # Merge text.
            # ---------------------------------------------------------------

            previous["text"] = (
                previous["text"].rstrip()
                + "\n\n"
                + chunk["text"].lstrip()
            )

            # ---------------------------------------------------------------
            # Merge actual elements.
            # ---------------------------------------------------------------

            previous["elements"] = (
                previous.get(
                    "elements",
                    [],
                )
                +
                chunk.get(
                    "elements",
                    [],
                )
            )

            # ---------------------------------------------------------------
            # Rebuild metadata from actual elements.
            # ---------------------------------------------------------------

            merged_types = [
                element["type"]
                for element in previous[
                    "elements"
                ]
            ]

            previous_metadata[
                "element_types"
            ] = merged_types

            previous_metadata[
                "element_count"
            ] = len(
                merged_types
            )

            previous_metadata[
                "has_table"
            ] = (
                "table"
                in merged_types
            )

            previous_metadata[
                "has_heading"
            ] = (
                "heading"
                in merged_types
            )

            continue

        result.append(
            chunk
        )

    return result


# ============================================================================
# OVERLAP
# ============================================================================


def get_rendered_parts(
    chunk: dict[str, Any],
) -> list[tuple[dict[str, Any], str, str]]:
    """
    Return the actual chunk elements together with their
    rendered text and element type.

    Returns:
        [
            (element, rendered_text, element_type),
            ...
        ]
    """

    result = []

    for element in chunk.get(
        "elements",
        [],
    ):

        text = render_element(
            element
        ).strip()

        if not text:
            continue

        result.append(
            (
                element,
                text,
                element["type"],
            )
        )

    return result


def add_paragraph_overlap(
    chunks: list[dict[str, Any]],
    overlap_paragraphs: int,
) -> list[dict[str, Any]]:
    """
    Add controlled paragraph overlap while keeping the chunk's
    text and element representation consistent.

    Overlap rules:

    - paragraph elements only
    - minimum paragraph size
    - never tables
    - never headings
    - never cross section
    - never cross major heading
    - never cross minor heading
    - overlap is represented in both `text` and `elements`
    """

    if (
        overlap_paragraphs <= 0
        or len(chunks) <= 1
    ):
        return chunks

    result = [
        chunks[0]
    ]

    for index in range(
        1,
        len(chunks),
    ):

        previous = result[-1]

        current = chunks[index]

        previous_metadata = (
            previous["metadata"]
        )

        current_metadata = (
            current["metadata"]
        )

        # ================================================================
        # STRUCTURAL BOUNDARY
        # ================================================================

        same_hierarchy = (
            previous_metadata["section"]
            == current_metadata["section"]
            and
            previous_metadata["major_heading"]
            == current_metadata["major_heading"]
            and
            previous_metadata["minor_heading"]
            == current_metadata["minor_heading"]
        )

        if not same_hierarchy:

            result.append(
                current
            )

            continue

        # ================================================================
        # NEVER OVERLAP TABLE CHUNKS
        # ================================================================

        if (
            previous_metadata["has_table"]
            or current_metadata["has_table"]
        ):

            result.append(
                current
            )

            continue

        # ================================================================
        # FIND TRAILING PARAGRAPH ELEMENTS
        # ================================================================

        previous_parts = get_rendered_parts(
            previous
        )

        candidates = []

        for (
            element,
            text,
            element_type,
        ) in reversed(
            previous_parts
        ):

            if element_type != "paragraph":
                continue

            if len(text) < MIN_OVERLAP_PARAGRAPH_CHARS:
                continue

            candidates.insert(
                0,
                (
                    element,
                    text,
                ),
            )

            if len(candidates) >= overlap_paragraphs:
                break

        if not candidates:

            result.append(
                current
            )

            continue

        # ================================================================
        # PREVENT DUPLICATION
        # ================================================================

        current_parts = get_rendered_parts(
            current
        )

        current_element_ids = {
            id(element)
            for (
                element,
                _,
                _,
            ) in current_parts
        }

        new_candidates = [
            (
                element,
                text,
            )
            for (
                element,
                text,
            ) in candidates
            if id(element)
            not in current_element_ids
        ]

        if not new_candidates:

            current["metadata"][
                "overlap_element_count"
            ] = 0

            result.append(
                current
            )

            continue

        # ================================================================
        # UPDATE ELEMENT REPRESENTATION
        # ================================================================

        overlap_elements = [
            element
            for (
                element,
                _,
            ) in new_candidates
        ]

        current["elements"] = (
            overlap_elements
            + current.get(
                "elements",
                [],
            )
        )

        # ================================================================
        # UPDATE TEXT REPRESENTATION
        # ================================================================

        overlap_text = "\n\n".join(
            text
            for (
                _,
                text,
            ) in new_candidates
        )

        current_text = current[
            "text"
        ].strip()

        current["text"] = (
            overlap_text
            + "\n\n"
            + current_text
        )

        # ================================================================
        # UPDATE METADATA
        # ================================================================

        current["metadata"][
            "overlap_element_count"
        ] = len(
            new_candidates
        )

        current["metadata"][
            "element_types"
        ] = [
            element["type"]
            for element in current[
                "elements"
            ]
        ]

        current["metadata"][
            "element_count"
        ] = len(
            current["elements"]
        )

        current["metadata"][
            "has_table"
        ] = (
            "table"
            in current["metadata"][
                "element_types"
            ]
        )

        current["metadata"][
            "has_heading"
        ] = (
            "heading"
            in current["metadata"][
                "element_types"
            ]
        )

        result.append(
            current
        )

    return result