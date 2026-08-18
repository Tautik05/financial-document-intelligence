import sys
from pathlib import Path
from collections import Counter

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from app.ingestion.structure import parse_docx_structure


FILE_PATH = "data/raw/microsoft_2023_annual_report.docx"


if __name__ == "__main__":

    elements = parse_docx_structure(FILE_PATH)

    headings = [
        element
        for element in elements
        if element["type"] == "heading"
    ]

    patterns = Counter()

    for heading in headings:

        formatting = heading["metadata"].get(
            "formatting",
            []
        )

        if not formatting:
            continue

        # Use the first non-empty run as the
        # representative formatting.
        run = formatting[0]

        signature = (
            run["bold"],
            run["italic"],
            run["font_size"],
            run["font_name"],
        )

        patterns[signature] += 1

    print(f"Total detected headings: {len(headings)}")

    print("\nFormatting distribution:")
    print("=" * 80)

    for signature, count in patterns.most_common():

        bold, italic, size, font = signature

        print(
            f"Count={count:3d} | "
            f"bold={bold} | "
            f"italic={italic} | "
            f"size={size} | "
            f"font={font}"
        )