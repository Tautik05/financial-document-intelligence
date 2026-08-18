import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from app.ingestion.structure import (
    inspect_paragraph_formatting,
)


FILE_PATH = (
    "data/raw/"
    "microsoft_2023_annual_report.docx"
)


if __name__ == "__main__":

    paragraphs = inspect_paragraph_formatting(
        FILE_PATH
    )

    print(f"Paragraphs inspected: {len(paragraphs)}")

    for paragraph in paragraphs:

        text = paragraph["text"]

        # Only inspect short paragraphs because
        # headings are usually relatively short.
        if len(text) > 100:
            continue

        print("\n" + "=" * 80)
        print(f"Index: {paragraph['index']}")
        print(f"Text: {text}")
        print(f"Style: {paragraph['style']}")

        for run in paragraph["runs"]:
            print(
                f"  Run: {run['text']!r} | "
                f"bold={run['bold']} | "
                f"italic={run['italic']} | "
                f"size={run['font_size']} | "
                f"font={run['font_name']}"
            )