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

    print("\nDetected headings:")
    print("=" * 80)

    heading_count = 0

    for element in elements:

        if element["type"] != "heading":
            continue

        heading_count += 1

        print(
            f"{heading_count:03d}. "
            f"{element['text']}"
        )