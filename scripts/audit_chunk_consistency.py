import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)

from app.ingestion.structure import (
    parse_docx_structure,
)

from app.chunking.structure_aware import (
    chunk_structured_elements,
    get_rendered_parts,
    render_element,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)

MAX_CHARS = 3000
MIN_CHARS = 500


# ============================================================
# CHUNK REPRESENTATION AUDIT
# ============================================================


def print_chunk_representation_audit(
    chunks,
):
    """
    Verify that chunk text, elements, and metadata
    remain internally consistent.
    """

    print()
    print("=" * 80)
    print("CHUNK REPRESENTATION AUDIT")
    print("=" * 80)

    violations = []

    for chunk in chunks:

        chunk_id = chunk[
            "metadata"
        ]["chunk_id"]

        elements = chunk.get(
            "elements",
            [],
        )

        rendered_parts = []

        for element in elements:

            text = render_element(
                element
            ).strip()

            if text:
                rendered_parts.append(
                    text
                )

        rendered_text = "\n\n".join(
            rendered_parts
        )

        actual_types = [
            element["type"]
            for element in elements
        ]

        metadata_types = chunk[
            "metadata"
        ]["element_types"]

        # ----------------------------------------------------
        # Element type consistency
        # ----------------------------------------------------

        if actual_types != metadata_types:

            violations.append(
                (
                    chunk_id,
                    "element_types",
                    actual_types,
                    metadata_types,
                )
            )

        # ----------------------------------------------------
        # Text consistency
        # ----------------------------------------------------

        if (
            rendered_text
            != chunk["text"].strip()
        ):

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
        f"Total chunks checked: "
        f"{len(chunks)}"
    )

    print(
        f"Representation violations: "
        f"{len(violations)}"
    )

    if not violations:

        print()
        print(
            "PASS: Chunk text, elements, and "
            "metadata are consistent."
        )

        return

    print()
    print(
        "FAIL: Representation inconsistencies found."
    )

    for violation in violations[:20]:

        print(
            violation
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

    print()
    print("=" * 80)
    print("OVERLAP STATISTICS")
    print("=" * 80)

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

        print()
        print(
            "Overlapping chunk pairs:"
        )

        for (
            previous_index,
            current_index,
            length,
        ) in overlapping_pairs:

            print(
                f"Chunk "
                f"{previous_index} -> "
                f"{current_index}: "
                f"{length} chars"
            )

    else:

        print()
        print(
            "No intentional paragraph overlap detected."
        )


# ============================================================
# MAIN
# ============================================================


if __name__ == "__main__":

    elements = parse_docx_structure(
        FILE_PATH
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

    print_overlap_statistics(
        chunks
    )