import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ingestion.docx_parser import parse_docx


FILE_PATH = "data/raw/microsoft_2023_annual_report.docx"


if __name__ == "__main__":
    elements = parse_docx(FILE_PATH)

    paragraph_count = 0
    table_count = 0
    styles = {}

    for element in elements:

        if element["type"] == "paragraph":
            paragraph_count += 1

            style = element["metadata"]["style"]
            styles[style] = styles.get(style, 0) + 1

        elif element["type"] == "table":
            table_count += 1

    print(f"Total elements: {len(elements)}")
    print(f"Paragraphs: {paragraph_count}")
    print(f"Tables: {table_count}")

    print("\nParagraph styles:")
    for style, count in sorted(
        styles.items(),
        key=lambda item: item[1],
        reverse=True,
    ):
        print(f"{style}: {count}")

    print("\nFirst 10 elements:")
    print("=" * 80)

    for i, element in enumerate(elements[:10]):

        print(f"\nElement {i + 1}")
        print(f"Type: {element['type']}")
        print(f"Metadata: {element['metadata']}")

        if element["type"] == "paragraph":
            print(f"Text: {element['text'][:300]}")

        elif element["type"] == "table":
            print(f"Rows: {len(element['rows'])}")

            for row in element["rows"][:5]:
                print(row)

    print("\nFirst 5 tables:")
    print("=" * 80)

    table_number = 0

    for element in elements:

        if element["type"] != "table":
            continue

        table_number += 1

        print(f"\nTable {table_number}")
        print(f"Element index: {element['metadata']['element_index']}")
        print(f"Rows: {len(element['rows'])}")

        for row in element["rows"][:8]:
            print(row)

        if table_number == 5:
            break