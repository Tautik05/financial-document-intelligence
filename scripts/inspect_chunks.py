import statistics
import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)

from app.chunking.structure_aware import (
    chunk_structured_elements,
    get_rendered_parts,
    render_element,
)

from app.ingestion.structure import (
    parse_docx_structure,
)




FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)


MAX_CHARS = 3000
MIN_CHARS = 500


# ============================================================
# BASIC STATISTICS
# ============================================================


def print_chunk_statistics(
    chunks,
):
    """
    Print overall chunk statistics.
    """

    print(
        "\nChunk statistics:"
    )

    print(
        "=" * 100
    )

    print(
        f"Total chunks: "
        f"{len(chunks)}"
    )

    if not chunks:
        return

    lengths = [
        len(chunk["text"])
        for chunk in chunks
    ]

    print(
        f"Minimum characters: "
        f"{min(lengths)}"
    )

    print(
        f"Maximum characters: "
        f"{max(lengths)}"
    )

    print(
        f"Average characters: "
        f"{sum(lengths) / len(lengths):.1f}"
    )

    print(
        f"Median characters: "
        f"{statistics.median(lengths):.0f}"
    )


# ============================================================
# ELEMENT TYPE STATISTICS
# ============================================================


def print_element_type_statistics(
    chunks,
):
    """
    Show how document elements are represented
    across chunks.
    """

    print(
        "\nChunk element types:"
    )

    print(
        "=" * 100
    )

    counts = {}

    for chunk in chunks:

        for element_type in chunk[
            "metadata"
        ]["element_types"]:

            counts[element_type] = (
                counts.get(
                    element_type,
                    0,
                )
                + 1
            )

    for element_type, count in counts.items():

        print(
            f"{element_type}: "
            f"{count}"
        )


# ============================================================
# TABLE STATISTICS
# ============================================================


def print_table_statistics(
    chunks,
):
    """
    Show table-related chunk statistics.
    """

    print(
        "\nTable statistics:"
    )

    print(
        "=" * 100
    )

    table_chunks = [
        chunk
        for chunk in chunks
        if chunk["metadata"]["has_table"]
    ]

    print(
        f"Chunks containing tables: "
        f"{len(table_chunks)}"
    )

    if not table_chunks:
        return

    table_only = [
        chunk
        for chunk in table_chunks
        if chunk["metadata"]["element_types"]
        == ["table"]
    ]

    mixed = [
        chunk
        for chunk in table_chunks
        if chunk["metadata"]["element_types"]
        != ["table"]
    ]

    print(
        f"Table-only chunks: "
        f"{len(table_only)}"
    )

    print(
        f"Mixed table chunks: "
        f"{len(mixed)}"
    )

    table_lengths = [
        len(chunk["text"])
        for chunk in table_only
    ]

    if table_lengths:

        print(
            f"Smallest table chunk: "
            f"{min(table_lengths)} chars"
        )

        print(
            f"Largest table chunk: "
            f"{max(table_lengths)} chars"
        )


# ============================================================
# OVERLAP STATISTICS
# ============================================================


def print_overlap_statistics(
    chunks,
):
    """
    Measure intentional paragraph overlap between
    adjacent chunks.
    """

    print(
        "\nOverlap statistics:"
    )

    print(
        "=" * 100
    )

    overlap_count = 0
    total_overlap_characters = 0
    overlapping_pairs = []

    for index in range(
        1,
        len(chunks),
    ):

        previous = chunks[
            index - 1
        ]

        current = chunks[
            index
        ]

        overlap_element_count = (
            current["metadata"].get(
                "overlap_element_count",
                0,
            )
        )

        if overlap_element_count <= 0:
            continue

        previous_parts = (
            get_rendered_parts(
                previous
            )
        )

        current_parts = (
            get_rendered_parts(
                current
            )
        )

        previous_paragraphs = [
            text
            for (
                _,
                text,
                element_type,
            ) in previous_parts
            if element_type == "paragraph"
        ]

        current_paragraphs = [
            text
            for (
                _,
                text,
                element_type,
            ) in current_parts
            if element_type == "paragraph"
        ]

        if not previous_paragraphs:
            continue

        if not current_paragraphs:
            continue

        previous_tail = (
            previous_paragraphs[-1]
        )

        current_head = (
            current_paragraphs[0]
        )

        if previous_tail == current_head:

            overlap_count += 1

            total_overlap_characters += (
                len(current_head)
            )

            overlapping_pairs.append(
                (
                    index - 1,
                    index,
                    len(current_head),
                )
            )

    print(
        f"Chunks containing overlap: "
        f"{overlap_count}"
    )

    print(
        f"Total overlap characters: "
        f"{total_overlap_characters}"
    )

    if overlapping_pairs:

        print(
            "\nOverlapping chunk pairs:"
        )

        for (
            previous_index,
            current_index,
            length,
        ) in overlapping_pairs[:10]:

            print(
                f"Chunk "
                f"{previous_index} -> "
                f"{current_index}: "
                f"{length} chars"
            )

    else:

        print(
            "\nNo intentional paragraph overlap detected."
        )


# ============================================================
# SAMPLE CHUNKS
# ============================================================


def print_sample_chunks(
    chunks,
    limit=10,
):
    """
    Print sample chunks for manual inspection.
    """

    print(
        "\nSample chunks:"
    )

    print(
        "=" * 100
    )

    for index, chunk in enumerate(
        chunks[:limit]
    ):

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Element types: "
            f"{metadata['element_types']}"
        )

        print(
            f"Characters: "
            f"{len(chunk['text'])}"
        )

        print(
            f"Text:\n"
            f"{chunk['text'][:1000]}"
        )


# ============================================================
# SMALL CHUNK AUDIT
# ============================================================


def print_small_chunk_audit(
    chunks,
    threshold=100,
):
    """
    Inspect chunks below the suspicious-size threshold.

    Small chunks are not automatically errors.

    Some are legitimate:
        - short financial table introductions
        - document signatures
        - references
        - 'Not applicable.'
        - statement references

    The purpose of this audit is to identify candidates
    that may require special handling.
    """

    small_chunks = [
        chunk
        for chunk in chunks
        if len(
            chunk["text"].strip()
        ) < threshold
    ]

    print(
        "\nSmall chunk audit:"
    )

    print(
        "=" * 100
    )

    print(
        f"Chunks below "
        f"{threshold} characters: "
        f"{len(small_chunks)}"
    )

    if not small_chunks:
        return

    for chunk in small_chunks:

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Element types: "
            f"{metadata['element_types']}"
        )

        print(
            f"Characters: "
            f"{len(chunk['text'])}"
        )

        print(
            f"Text: "
            f"{chunk['text']!r}"
        )


# ============================================================
# LARGE CHUNK AUDIT
# ============================================================


def print_large_chunk_audit(
    chunks,
    threshold=MAX_CHARS,
):
    """
    Inspect chunks approaching or exceeding max_chars.
    """

    large_chunks = [
        chunk
        for chunk in chunks
        if len(
            chunk["text"].strip()
        ) > threshold
    ]

    print(
        "\nLarge chunk audit:"
    )

    print(
        "=" * 100
    )

    print(
        f"Chunks above "
        f"{threshold} characters: "
        f"{len(large_chunks)}"
    )

    for chunk in large_chunks:

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"Characters: "
            f"{len(chunk['text'])}"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Element types: "
            f"{metadata['element_types']}"
        )


# ============================================================
# HEADING-ONLY AUDIT
# ============================================================


def print_heading_only_audit(
    chunks,
):
    """
    Detect chunks containing only a heading.

    These are usually undesirable because a heading
    should remain attached to its following content.
    """

    heading_only = [
        chunk
        for chunk in chunks
        if chunk["metadata"][
            "element_types"
        ] == ["heading"]
    ]

    print(
        "\nHeading-only chunk audit:"
    )

    print(
        "=" * 100
    )

    print(
        f"Heading-only chunks: "
        f"{len(heading_only)}"
    )

    for chunk in heading_only:

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Text: "
            f"{chunk['text']!r}"
        )


# ============================================================
# SECTION STATISTICS
# ============================================================


def print_section_chunk_statistics(
    chunks,
):
    """
    Show how chunks are distributed across sections.
    """

    print(
        "\nSection chunk statistics:"
    )

    print(
        "=" * 100
    )

    section_counts = {}

    for chunk in chunks:

        section = chunk[
            "metadata"
        ]["section"]

        if section is None:
            section = "[NO SECTION]"

        section_counts[section] = (
            section_counts.get(
                section,
                0,
            )
            + 1
        )

    for section, count in (
        section_counts.items()
    ):

        print(
            f"{count:3d} chunks | "
            f"{section}"
        )


# ============================================================
# NOTE 19 INSPECTION
# ============================================================


def inspect_note_19(
    chunks,
):
    """
    Inspect chunks belonging to NOTE 19.

    This is a useful structural test because NOTE 19
    contains headings, paragraphs, and multiple tables.
    """

    target = "NOTE 19"

    print(
        "\nNOTE 19 chunk inspection:"
    )

    print(
        "=" * 100
    )

    note_chunks = [
        chunk
        for chunk in chunks
        if target.lower()
        in (
            chunk["metadata"][
                "section"
            ]
            or ""
        ).lower()
    ]

    print(
        f"Chunks containing "
        f"'{target}' in section metadata: "
        f"{len(note_chunks)}"
    )

    for chunk in note_chunks:

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Element types: "
            f"{metadata['element_types']}"
        )

        print(
            f"Characters: "
            f"{len(chunk['text'])}"
        )

        print(
            f"Text:\n"
            f"{chunk['text'][:1500]}"
        )




# ============================================================
# HEADING ATTACHMENT AUDIT
# ============================================================


def print_heading_attachment_audit(
    chunks,
):
    """
    Verify that headings are not emitted as standalone chunks
    and show how headings are attached to content.
    """

    print(
        "\nHeading attachment audit:"
    )

    print(
        "=" * 100
    )

    heading_only = []

    heading_with_content = []

    for chunk in chunks:

        element_types = chunk[
            "metadata"
        ]["element_types"]

        if element_types == ["heading"]:

            heading_only.append(
                chunk
            )

        elif "heading" in element_types:

            heading_with_content.append(
                chunk
            )

    print(
        f"Heading-only chunks: "
        f"{len(heading_only)}"
    )

    print(
        f"Heading + content chunks: "
        f"{len(heading_with_content)}"
    )

    if heading_only:

        print(
            "\nRemaining heading-only chunks:"
        )

        for chunk in heading_only:

            metadata = chunk[
                "metadata"
            ]

            print(
                f"\nChunk "
                f"{metadata['chunk_id']}"
            )

            print(
                f"Section: "
                f"{metadata['section']}"
            )

            print(
                f"Major: "
                f"{metadata['major_heading']}"
            )

            print(
                f"Minor: "
                f"{metadata['minor_heading']}"
            )

            print(
                f"Text: "
                f"{chunk['text']!r}"
            )


# ============================================================
# CONTROLLED OVERLAP AUDIT
# ============================================================


def print_controlled_overlap_audit(
    chunks,
):
    """
    Audit paragraph-level overlap between adjacent chunks.
    """

    print(
        "\nControlled overlap audit:"
    )

    print(
        "=" * 100
    )

    overlap_chunks = [
        chunk
        for chunk in chunks
        if chunk["metadata"].get(
            "overlap_element_count",
            0,
        ) > 0
    ]

    print(
        f"Chunks containing overlap: "
        f"{len(overlap_chunks)}"
    )

    total_overlap_elements = sum(
        chunk["metadata"].get(
            "overlap_element_count",
            0,
        )
        for chunk in chunks
    )

    print(
        f"Total overlapped paragraphs: "
        f"{total_overlap_elements}"
    )

    for chunk in overlap_chunks[:10]:

        metadata = chunk[
            "metadata"
        ]

        print(
            f"\nChunk "
            f"{metadata['chunk_id']}: "
            f"{metadata['overlap_element_count']} "
            f"overlapped paragraph(s)"
        )

        print(
            f"Section: "
            f"{metadata['section']}"
        )

        print(
            f"Major: "
            f"{metadata['major_heading']}"
        )

        print(
            f"Minor: "
            f"{metadata['minor_heading']}"
        )

        print(
            f"Text start:\n"
            f"{chunk['text'][:700]}"
        )


# ============================================================
# STRUCTURAL BOUNDARY AUDIT
# ============================================================


def print_structural_boundary_audit(
    chunks,
):
    """
    Verify that adjacent chunks do not cross structural
    hierarchy boundaries through overlap.
    """

    print(
        "\nStructural boundary audit:"
    )

    print(
        "=" * 100
    )

    violations = []

    for index in range(
        1,
        len(chunks),
    ):

        previous = chunks[
            index - 1
        ]

        current = chunks[
            index
        ]

        overlap_count = current[
            "metadata"
        ].get(
            "overlap_element_count",
            0,
        )

        if overlap_count <= 0:
            continue

        previous_metadata = previous[
            "metadata"
        ]

        current_metadata = current[
            "metadata"
        ]

        same_section = (
            previous_metadata[
                "section"
            ]
            == current_metadata[
                "section"
            ]
        )

        same_major = (
            previous_metadata[
                "major_heading"
            ]
            == current_metadata[
                "major_heading"
            ]
        )

        same_minor = (
            previous_metadata[
                "minor_heading"
            ]
            == current_metadata[
                "minor_heading"
            ]
        )

        if not (
            same_section
            and same_major
            and same_minor
        ):

            violations.append(
                (
                    index - 1,
                    index,
                )
            )

    print(
        f"Cross-boundary overlap violations: "
        f"{len(violations)}"
    )

    if violations:

        for previous_index, current_index in (
            violations[:10]
        ):

            print(
                f"Violation: "
                f"{previous_index} -> "
                f"{current_index}"
            )

    else:

        print(
            "No structural boundary overlap detected."
        )

def inspect_heading_context(
    elements,
    target_headings,
):
    """
    Inspect the original structural elements surrounding
    suspicious heading-only chunks.
    """

    print(
        "\nHeading context inspection:"
    )

    print(
        "=" * 100
    )

    targets = {
        heading.lower()
        for heading in target_headings
    }

    for index, element in enumerate(
        elements
    ):

        if element["type"] != "heading":
            continue

        text = element.get(
            "text",
            "",
        ).strip()

        if text.lower() not in targets:
            continue

        print(
            f"\nHeading at element index "
            f"{index}: {text}"
        )

        print(
            "-" * 80
        )

        start = max(
            0,
            index - 2,
        )

        end = min(
            len(elements),
            index + 4,
        )

        for context_index in range(
            start,
            end,
        ):

            context_element = elements[
                context_index
            ]

            print(
                f"\n[{context_index}] "
                f"type="
                f"{context_element['type']}"
            )

            print(
                f"text="
                f"{context_element.get('text', '')[:300]!r}"
            )

            print(
                f"heading_type="
                f"{context_element.get('heading_type')}"
            )

            print(
                f"hierarchy="
                f"{context_element.get('hierarchy')}"
            )



def print_table_duplication_audit(
    chunks,
):
    """
    Detect identical table text appearing in multiple chunks.

    This is important because tables must remain atomic and
    should not be duplicated through chunk overlap.
    """

    print(
        "\nTable duplication audit:"
    )

    print(
        "=" * 100
    )

    table_occurrences = {}

    for chunk in chunks:

        if not chunk["metadata"][
            "has_table"
        ]:
            continue

        parts = get_rendered_parts(
            chunk
        )

        for (
            element,
            text,
            element_type,
        ) in parts:

            if element_type != "table":
                continue

            normalized = text.strip()
            

            if not normalized:
                continue

            table_occurrences.setdefault(
                normalized,
                [],
            ).append(
                chunk["metadata"][
                    "chunk_id"
                ]
            )

    duplicates = {
        table_text: chunk_ids
        for table_text, chunk_ids
        in table_occurrences.items()
        if len(chunk_ids) > 1
    }

    print(
        f"Unique tables detected: "
        f"{len(table_occurrences)}"
    )

    print(
        f"Duplicated tables: "
        f"{len(duplicates)}"
    )

    if not duplicates:

        print(
            "No duplicated table content detected."
        )

        return

    for table_text, chunk_ids in list(
        duplicates.items()
    )[:10]:

        print(
            f"\nChunks: {chunk_ids}"
        )

        print(
            f"Table preview:\n"
            f"{table_text[:500]}"
        )   


# ============================================================
# SOURCE TABLE DUPLICATION AUDIT
# ============================================================


def print_source_table_duplication_audit(
    elements,
):
    """
    Detect identical tables in the original structured
    document elements before chunking.

    This determines whether table duplication is introduced
    by parsing or by chunk construction.
    """

    print(
        "\nSource table duplication audit:"
    )

    print(
        "=" * 100
    )

    table_occurrences = {}

    for index, element in enumerate(
        elements
    ):

        if element["type"] != "table":
            continue

        rows = element.get(
            "rows",
            [],
        )

        if not rows:
            continue

        normalized_rows = []

        for row in rows:

            normalized_row = [
                str(cell).strip()
                for cell in row
            ]

            normalized_rows.append(
                normalized_row
            )

        # Use tuple representation because it is hashable.
        table_key = tuple(
            tuple(row)
            for row in normalized_rows
        )

        table_occurrences.setdefault(
            table_key,
            [],
        ).append(
            index
        )

    duplicates = {
        table_key: indices
        for table_key, indices
        in table_occurrences.items()
        if len(indices) > 1
    }

    print(
        f"Unique source tables: "
        f"{len(table_occurrences)}"
    )

    print(
        f"Duplicated source tables: "
        f"{len(duplicates)}"
    )

    if not duplicates:

        print(
            "No duplicated tables in the source elements."
        )

        return

    for table_key, indices in list(
        duplicates.items()
    )[:10]:

        print(
            f"\nSource element indices: "
            f"{indices}"
        )

        print(
            "Table preview:"
        )

        for row in table_key[:10]:

            print(
                " | ".join(row)
            )


def print_source_table_context(
    elements,
):
    """
    Print hierarchy context for duplicated source tables.
    """

    print(
        "\nDuplicated source table context:"
    )

    print(
        "=" * 100
    )

    table_occurrences = {}

    for index, element in enumerate(
        elements
    ):

        if element["type"] != "table":
            continue

        rows = element.get(
            "rows",
            [],
        )

        normalized_rows = tuple(
            tuple(
                str(cell).strip()
                for cell in row
            )
            for row in rows
        )

        table_occurrences.setdefault(
            normalized_rows,
            [],
        ).append(index)

    for table_key, indices in (
        table_occurrences.items()
    ):

        if len(indices) <= 1:
            continue

        print(
            f"\nTable appears at "
            f"element indices: {indices}"
        )

        for index in indices:

            element = elements[index]

            print(
                f"\nElement {index}"
            )

            print(
                f"Hierarchy: "
                f"{element.get('hierarchy')}"
            )

            print(
                f"Rows: "
                f"{len(element.get('rows', []))}"
            )

            print(
                "Preview:"
            )

            for row in element.get(
                "rows",
                [],
            )[:5]:

                print(
                    " | ".join(
                        str(cell).strip()
                        for cell in row
                    )
                )


def print_chunk_representation_audit(
    chunks,
):
    """
    Verify that chunk text, elements, and metadata
    remain internally consistent.
    """

    print(
        "\nChunk representation audit:"
    )

    print(
        "=" * 100
    )

    violations = []

    for chunk in chunks:

        chunk_id = chunk[
            "metadata"
        ]["chunk_id"]

        elements = chunk.get(
            "elements",
            [],
        )

        rendered_text = "\n\n".join(
            render_element(
                element
            ).strip()
            for element in elements
            if render_element(
                element
            ).strip()
        )

        actual_types = [
            element["type"]
            for element in elements
        ]

        metadata_types = chunk[
            "metadata"
        ]["element_types"]

        # ---------------------------------------------------------------
        # Element type consistency.
        # ---------------------------------------------------------------

        if actual_types != metadata_types:

            violations.append(
                (
                    chunk_id,
                    "element_types",
                    actual_types,
                    metadata_types,
                )
            )

        # ---------------------------------------------------------------
        # Text consistency.
        # ---------------------------------------------------------------

        if rendered_text != chunk[
            "text"
        ].strip():

            violations.append(
                (
                    chunk_id,
                    "text",
                    len(rendered_text),
                    len(
                        chunk["text"].strip()
                    ),
                )
            )

    print(
        f"Representation violations: "
        f"{len(violations)}"
    )

    if not violations:

        print(
            "Chunk text, elements, and metadata "
            "are consistent."
        )

        return

    for violation in violations[:20]:

        print(
            violation
        )

# ============================================================
# MAIN
# ============================================================


if __name__ == "__main__":

    elements = parse_docx_structure(
        FILE_PATH
    )

    print_source_table_duplication_audit(
        elements
    )

    chunks = chunk_structured_elements(
        elements,
        max_chars=MAX_CHARS,
        min_chars=MIN_CHARS,
        overlap_paragraphs=1,
    )


    print_chunk_representation_audit(
        chunks
    )

    print_chunk_statistics(
        chunks
    )

    print_element_type_statistics(
        chunks
    )

    print_table_statistics(
        chunks
    )

    print_overlap_statistics(
        chunks
    )

    print_sample_chunks(
        chunks,
        limit=10,
    )

    print_small_chunk_audit(
        chunks,
        threshold=100,
    )

    print_large_chunk_audit(
        chunks,
        threshold=MAX_CHARS,
    )

    print_heading_only_audit(
        chunks
    )

    print_heading_attachment_audit(
        chunks
    )

    print_controlled_overlap_audit(
        chunks
    )

    print_structural_boundary_audit(
        chunks
    )

    inspect_note_19(
        chunks
    )

    print_section_chunk_statistics(
        chunks
    )

    inspect_heading_context(
        elements,
        [
            "Corporate Social Responsibility",
            "Volume Licensing Programs",
            "Reportable Segments",
            "Material Cash Requirements and Other Obligations",
            "Revenue",
            "Financial Instruments",
        ],
    )

    print_table_duplication_audit(
        chunks
    )

    print_source_table_context(
       elements
    )

