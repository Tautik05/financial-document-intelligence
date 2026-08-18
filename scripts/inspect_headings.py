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

    for index, element in enumerate(elements):

        if element["type"] != "heading":
            continue

        print("\n" + "=" * 100)

        print(
            f"HEADING #{index + 1}: "
            f"{element['text']}"
        )

        print("-" * 100)

        start = max(0, index - 1)
        end = min(len(elements), index + 3)

        for nearby in elements[start:end]:

            if nearby["type"] == "heading":

                print(
                    f"[HEADING] "
                    f"{nearby['text']}"
                )

            elif nearby["type"] == "paragraph":

                print(
                    f"[PARAGRAPH] "
                    f"{nearby['text'][:300]}"
                )

            elif nearby["type"] == "table":

                print(
                    f"[TABLE] "
                    f"{len(nearby['rows'])} rows"
                )