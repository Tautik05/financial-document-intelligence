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
    render_element,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)


def audit_source_tables(elements):
    """
    Find identical tables in the original parsed
    document elements.
    """

    table_occurrences = {}

    for index, element in enumerate(elements):

        if element["type"] != "table":
            continue

        rendered = render_element(
            element
        ).strip()

        if not rendered:
            continue

        table_occurrences.setdefault(
            rendered,
            [],
        ).append(index)

    duplicates = {
        table_text: indices
        for table_text, indices
        in table_occurrences.items()
        if len(indices) > 1
    }

    print()
    print("=" * 80)
    print("SOURCE TABLE DUPLICATION AUDIT")
    print("=" * 80)

    print(
        f"Total table elements: "
        f"{sum(len(v) for v in table_occurrences.values())}"
    )

    print(
        f"Unique tables: "
        f"{len(table_occurrences)}"
    )

    print(
        f"Duplicated source tables: "
        f"{len(duplicates)}"
    )

    if not duplicates:
        print()
        print(
            "NO DUPLICATED TABLES FOUND IN SOURCE ELEMENTS."
        )
        return

    print()
    print("=" * 80)
    print("DUPLICATED TABLE DETAILS")
    print("=" * 80)

    for number, (
        table_text,
        indices,
    ) in enumerate(
        duplicates.items(),
        start=1,
    ):

        print()
        print(
            f"DUPLICATE TABLE #{number}"
        )

        print(
            f"Source element indices: "
            f"{indices}"
        )

        print(
            f"Occurrences: "
            f"{len(indices)}"
        )

        for index in indices:

            element = elements[index]

            print()
            print(
                f"Element index: {index}"
            )

            print(
                f"Hierarchy: "
                f"{element.get('hierarchy')}"
            )

        print()
        print("Table preview:")

        print(
            table_text[:1000]
        )

        print("-" * 80)


if __name__ == "__main__":

    elements = parse_docx_structure(
        FILE_PATH
    )

    audit_source_tables(
        elements
    )