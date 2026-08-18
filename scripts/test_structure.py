import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from app.ingestion.structure import (
    parse_docx_structure,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)


if __name__ == "__main__":

    elements = parse_docx_structure(FILE_PATH)

    counts = {}

    for element in elements:

        element_type = element["type"]

        counts[element_type] = (
            counts.get(element_type, 0) + 1
        )

    print("Element counts:")
    print("-" * 40)

    for element_type, count in counts.items():
        print(f"{element_type}: {count}")

    print("\nSample contextual elements:")
    print("=" * 100)

    count = 0

    for element in elements:

        if element["type"] not in (
            "paragraph",
            "table",
        ):
            continue

        hierarchy = element["hierarchy"]

        if hierarchy["section"] is None:
            continue

        print(
            f"\nType: {element['type']}"
        )

        print(
            f"Section: {hierarchy['section']}"
        )

        print(
            f"Major: {hierarchy['major']}"
        )

        print(
            f"Minor: {hierarchy['minor']}"
        )

        if element["type"] == "paragraph":
            print(
                f"Text: {element['text'][:300]}"
            )

        else:
            print(
                f"Rows: {len(element['rows'])}"
            )

        count += 1

        if count >= 15:
            break