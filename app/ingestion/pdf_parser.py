from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf


# ============================================================================
# TEXT NORMALIZATION
# ============================================================================


def normalize_pdf_text(text: str) -> str:
    """
    Conservative normalization of PDF-extracted text.

    Removes invisible characters and normalizes whitespace.

    We intentionally do NOT attempt aggressive character-spacing repair
    here because doing so can damage legitimate PDF text.
    """

    if not text:
        return ""

    text = text.replace("\u00a0", " ")
    text = text.replace("\u200b", "")
    text = text.replace("\ufeff", "")

    return " ".join(text.split())


# ============================================================================
# GEOMETRY
# ============================================================================


def box_area(box: list[float]) -> float:
    """Return the area of a bounding box."""

    width = max(
        0.0,
        box[2] - box[0],
    )

    height = max(
        0.0,
        box[3] - box[1],
    )

    return width * height


def intersection_area(
    box1: list[float],
    box2: list[float],
) -> float:
    """Return the intersection area of two bounding boxes."""

    x0 = max(box1[0], box2[0])
    y0 = max(box1[1], box2[1])
    x1 = min(box1[2], box2[2])
    y1 = min(box1[3], box2[3])

    if x1 <= x0 or y1 <= y0:
        return 0.0

    return (
        (x1 - x0)
        * (y1 - y0)
    )


def boxes_overlap(
    box1: list[float],
    box2: list[float],
    threshold: float = 0.5,
) -> bool:
    """
    Determine whether box2 covers at least `threshold` fraction
    of box1's area.
    """

    area1 = box_area(box1)

    if area1 <= 0:
        return False

    overlap = intersection_area(
        box1,
        box2,
    )

    return (
        overlap / area1
        >= threshold
    )


# ============================================================================
# TYPOGRAPHY
# ============================================================================


def summarize_block_typography(
    block_spans: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Aggregate span-level typography into block-level features.
    """

    if not block_spans:
        return {
            "font_size_min": None,
            "font_size_max": None,
            "font_size_mean": None,
            "font_size_median": None,
            "bold_ratio": 0.0,
            "italic_ratio": 0.0,
            "fonts": [],
        }

    font_sizes = [
        float(span["font_size"])
        for span in block_spans
        if span.get("font_size", 0) > 0
    ]

    bold_count = sum(
        1
        for span in block_spans
        if span.get("bold", False)
    )

    italic_count = sum(
        1
        for span in block_spans
        if span.get("italic", False)
    )

    fonts = sorted(
        {
            str(span["font"])
            for span in block_spans
            if span.get("font")
        }
    )

    if font_sizes:

        ordered = sorted(
            font_sizes
        )

        middle = len(ordered) // 2

        if len(ordered) % 2 == 0:

            median_size = (
                ordered[middle - 1]
                + ordered[middle]
            ) / 2

        else:

            median_size = ordered[middle]

        mean_size = (
            sum(font_sizes)
            / len(font_sizes)
        )

        min_size = min(font_sizes)
        max_size = max(font_sizes)

    else:

        median_size = None
        mean_size = None
        min_size = None
        max_size = None

    count = len(block_spans)

    return {
        "font_size_min": min_size,
        "font_size_max": max_size,
        "font_size_mean": mean_size,
        "font_size_median": median_size,
        "bold_ratio": bold_count / count,
        "italic_ratio": italic_count / count,
        "fonts": fonts,
    }


# ============================================================================
# TEXT BLOCK EXTRACTION
# ============================================================================


def build_text_block(
    block: dict[str, Any],
    block_index: int,
    page_number: int,
    page_width: float,
    page_height: float,
    source: str,
    element_index: int,
) -> dict[str, Any] | None:
    """
    Convert one PyMuPDF text block into the internal element format.
    """

    if block.get("type") != 0:
        return None

    lines = block.get(
        "lines",
        [],
    )

    block_spans: list[
        dict[str, Any]
    ] = []

    line_texts: list[str] = []

    for line in lines:

        current_line: list[str] = []

        for span in line.get(
            "spans",
            [],
        ):

            raw_text = str(
                span.get(
                    "text",
                    "",
                )
            )

            if not raw_text:
                continue

            normalized = normalize_pdf_text(
                raw_text
            )

            if not normalized:
                continue

            current_line.append(
                normalized
            )

            bbox = span.get(
                "bbox"
            )

            if bbox is None:
                continue

            flags = int(
                span.get(
                    "flags",
                    0,
                )
            )

            block_spans.append(
                {
                    "text": normalized,
                    "bbox": [
                        float(bbox[0]),
                        float(bbox[1]),
                        float(bbox[2]),
                        float(bbox[3]),
                    ],
                    "font": str(
                        span.get(
                            "font",
                            "",
                        )
                    ),
                    "font_size": float(
                        span.get(
                            "size",
                            0.0,
                        )
                    ),
                    "flags": flags,
                    "bold": bool(
                        flags & 16
                    ),
                    "italic": bool(
                        flags & 2
                    ),
                    "block_index": block_index,
                }
            )

        if current_line:

            line_texts.append(
                " ".join(
                    current_line
                )
            )

    text = "\n".join(
        line_texts
    ).strip()

    if not text:
        return None

    bbox_raw = block.get(
        "bbox"
    )

    if bbox_raw is None:
        return None

    bbox = [
        float(bbox_raw[0]),
        float(bbox_raw[1]),
        float(bbox_raw[2]),
        float(bbox_raw[3]),
    ]

    typography = summarize_block_typography(
        block_spans
    )

    return {
        "type": "paragraph",
        "text": text,
        "heading_type": None,
        "bbox": bbox,
        "metadata": {
            "source": source,
            "element_index": element_index,
            "page": page_number,
            "page_width": page_width,
            "page_height": page_height,
            "block_index": block_index,
            "bbox": bbox,

            "line_count": len(line_texts),
            "span_count": len(block_spans),

            "font_size_min": typography[
                "font_size_min"
            ],

            "font_size_max": typography[
                "font_size_max"
            ],

            "font_size_mean": typography[
                "font_size_mean"
            ],

            "font_size_median": typography[
                "font_size_median"
            ],

            "bold_ratio": typography[
                "bold_ratio"
            ],

            "italic_ratio": typography[
                "italic_ratio"
            ],

            "fonts": typography[
                "fonts"
            ],

            "spans": block_spans,
        },
    }


# ============================================================================
# TABLE EXTRACTION
# ============================================================================


def extract_pdf_tables(
    page: pymupdf.Page,
) -> list[dict[str, Any]]:
    """
    Extract tables from a PDF page using PyMuPDF.
    """

    try:
        tables = page.find_tables()
    except Exception:
        return []

    extracted_tables: list[
        dict[str, Any]
    ] = []

    for table_index, table in enumerate(
        tables.tables
    ):

        try:
            rows = table.extract()
        except Exception:
            continue

        cleaned_rows: list[
            list[str]
        ] = []

        for row in rows:

            if not isinstance(
                row,
                list,
            ):
                continue

            cleaned_row: list[str] = []

            for cell in row:

                if cell is None:
                    cleaned_row.append("")
                    continue

                cleaned_row.append(
                    normalize_pdf_text(
                        str(cell)
                    )
                )

            cleaned_rows.append(
                cleaned_row
            )

        if not cleaned_rows:
            continue

        bbox = [
            float(table.bbox[0]),
            float(table.bbox[1]),
            float(table.bbox[2]),
            float(table.bbox[3]),
        ]

        extracted_tables.append(
            {
                "rows": cleaned_rows,
                "bbox": bbox,
                "table_index": table_index,
            }
        )

    return extracted_tables


# ============================================================================
# READING ORDER
# ============================================================================


def _vertical_overlap_ratio(
    box1: list[float],
    box2: list[float],
) -> float:
    """
    Calculate vertical overlap relative to the smaller box height.
    """

    top = max(
        box1[1],
        box2[1],
    )

    bottom = min(
        box1[3],
        box2[3],
    )

    if bottom <= top:
        return 0.0

    overlap = bottom - top

    height1 = max(
        1.0,
        box1[3] - box1[1],
    )

    height2 = max(
        1.0,
        box2[3] - box2[1],
    )

    return overlap / min(
        height1,
        height2,
    )


def detect_page_columns(
    elements: list[dict[str, Any]],
    page_width: float,
) -> list[tuple[float, float]]:
    """
    Detect broad horizontal content bands.

    This is intentionally heuristic and document-agnostic.

    We only recognize multiple columns when there is strong evidence
    of separated horizontal content regions.
    """

    if len(elements) < 6:
        return []

    intervals: list[
        tuple[float, float]
    ] = []

    for element in elements:

        bbox = element.get("bbox")

        if not bbox:
            continue

        x0, _, x1, _ = bbox

        width = x1 - x0

        # Full-width elements are not evidence of columns.
        if width >= page_width * 0.65:
            continue

        intervals.append(
            (
                float(x0),
                float(x1),
            )
        )

    if len(intervals) < 6:
        return []

    intervals.sort(
        key=lambda interval: interval[0]
    )

    # ------------------------------------------------------------------
    # Find the largest horizontal separation between content regions.
    # ------------------------------------------------------------------

    gaps: list[
        tuple[float, int]
    ] = []

    for index in range(
        len(intervals) - 1
    ):

        left = intervals[index]
        right = intervals[index + 1]

        gap = (
            right[0]
            - left[1]
        )

        gaps.append(
            (
                gap,
                index,
            )
        )

    if not gaps:
        return []

    largest_gap, split_index = max(
        gaps,
        key=lambda item: item[0],
    )

    # Require a meaningful gutter.
    if largest_gap < page_width * 0.08:
        return []

    left_intervals = intervals[
        : split_index + 1
    ]

    right_intervals = intervals[
        split_index + 1 :
    ]

    if (
        len(left_intervals) < 3
        or len(right_intervals) < 3
    ):
        return []

    left_min = min(
        x0
        for x0, _ in left_intervals
    )

    left_max = max(
        x1
        for _, x1 in left_intervals
    )

    right_min = min(
        x0
        for x0, _ in right_intervals
    )

    right_max = max(
        x1
        for _, x1 in right_intervals
    )

    # The two bands must remain reasonably separated.
    if (
        right_min - left_max
        < page_width * 0.05
    ):
        return []

    return [
        (
            left_min,
            left_max,
        ),
        (
            right_min,
            right_max,
        ),
    ]


def order_page_elements(
    elements: list[dict[str, Any]],
    page_width: float,
) -> list[dict[str, Any]]:
    """
    Reconstruct a conservative physical reading order.

    Single-column pages:
        top -> bottom -> left

    Two-column pages:
        left column top -> bottom,
        then right column top -> bottom

    Full-width elements are retained in the page stream and positioned
    according to their vertical location.
    """

    if len(elements) <= 1:
        return elements

    columns = detect_page_columns(
        elements,
        page_width,
    )

    if not columns:

        return sorted(
            elements,
            key=lambda element: (
                element["bbox"][1],
                element["bbox"][0],
            ),
        )

    left_column, right_column = columns

    def column_for(
        element: dict[str, Any],
    ) -> int | None:

        bbox = element["bbox"]

        x0, _, x1, _ = bbox

        width = x1 - x0

        # Full-width element.
        if width >= page_width * 0.65:
            return None

        center = (
            x0 + x1
        ) / 2

        if (
            left_column[0]
            <= center
            <= left_column[1]
        ):
            return 0

        if (
            right_column[0]
            <= center
            <= right_column[1]
        ):
            return 1

        return None

    full_width = []
    left = []
    right = []

    for element in elements:

        column = column_for(
            element
        )

        if column is None:
            full_width.append(
                element
            )

        elif column == 0:
            left.append(
                element
            )

        else:
            right.append(
                element
            )

    left.sort(
        key=lambda element: (
            element["bbox"][1],
            element["bbox"][0],
        )
    )

    right.sort(
        key=lambda element: (
            element["bbox"][1],
            element["bbox"][0],
        )
    )

    full_width.sort(
        key=lambda element: (
            element["bbox"][1],
            element["bbox"][0],
        )
    )

    # ------------------------------------------------------------------
    # Most two-column pages in reports use the columns as the primary
    # reading flow. Full-width blocks are inserted based on vertical
    # position where possible.
    #
    # We intentionally avoid aggressive interleaving because it can
    # destroy otherwise valid two-column reading order.
    # ------------------------------------------------------------------

    ordered: list[
        dict[str, Any]
    ] = []

    for element in full_width:

        y = element["bbox"][1]

        # Elements before the full-width block.
        left_before = [
            item
            for item in left
            if item["bbox"][1] < y
        ]

        right_before = [
            item
            for item in right
            if item["bbox"][1] < y
        ]

        if (
            not ordered
            and not left_before
            and not right_before
        ):
            ordered.append(element)
            continue

        # In the common case, process the full-width element between
        # completed column regions.
        if left_before or right_before:

            if not ordered:
                ordered.extend(
                    left_before
                )
                ordered.extend(
                    right_before
                )

                left = [
                    item
                    for item in left
                    if item not in left_before
                ]

                right = [
                    item
                    for item in right
                    if item not in right_before
                ]

            ordered.append(
                element
            )

        else:
            ordered.append(
                element
            )

    # Remaining column content.
    ordered.extend(left)
    ordered.extend(right)

    return ordered


# ============================================================================
# MAIN PDF PARSER
# ============================================================================


def parse_pdf(
    file_path: str,
) -> list[dict[str, Any]]:
    """
    Parse a PDF into an ordered stream of structural candidates.

    Extraction only.

    Structural classification remains the responsibility of
    structure_analyzer.py.
    """

    path = Path(
        file_path
    )

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if path.suffix.lower() != ".pdf":
        raise ValueError(
            f"Expected a PDF file, got: {path.suffix}"
        )

    document = pymupdf.open(
        str(path)
    )

    elements: list[
        dict[str, Any]
    ] = []

    try:

        for page_number, page in enumerate(
            document,
            start=1,
        ):

            page_elements: list[
                dict[str, Any]
            ] = []

            page_rect = page.rect

            page_width = float(
                page_rect.width
            )

            page_height = float(
                page_rect.height
            )

            tables = extract_pdf_tables(
                page
            )

            table_bboxes = [
                table["bbox"]
                for table in tables
            ]

            page_dict = page.get_text(
                "dict"
            )

            # ----------------------------------------------------------
            # Text blocks.
            #
            # element_index is temporary here. Final stable indices
            # are assigned AFTER reading-order reconstruction.
            # ----------------------------------------------------------

            for block_index, block in enumerate(
                page_dict.get(
                    "blocks",
                    [],
                )
            ):

                element = build_text_block(
                    block=block,
                    block_index=block_index,
                    page_number=page_number,
                    page_width=page_width,
                    page_height=page_height,
                    source=path.name,
                    element_index=-1,
                )

                if element is None:
                    continue

                bbox = element["bbox"]

                belongs_to_table = any(
                    boxes_overlap(
                        bbox,
                        table_bbox,
                        threshold=0.50,
                    )
                    for table_bbox in table_bboxes
                )

                if belongs_to_table:
                    continue

                page_elements.append(
                    element
                )

            # ----------------------------------------------------------
            # Tables.
            # ----------------------------------------------------------

            for table in tables:

                page_elements.append(
                    {
                        "type": "table",
                        "rows": table["rows"],
                        "heading_type": None,
                        "bbox": table["bbox"],
                        "metadata": {
                            "source": path.name,
                            "element_index": -1,
                            "page": page_number,
                            "page_width": page_width,
                            "page_height": page_height,
                            "table_index": table[
                                "table_index"
                            ],
                            "bbox": table["bbox"],
                        },
                    }
                )

            # ----------------------------------------------------------
            # Reading order.
            # ----------------------------------------------------------

            ordered_page_elements = (
                order_page_elements(
                    page_elements,
                    page_width,
                )
            )

            elements.extend(
                ordered_page_elements
            )

    finally:
        document.close()

    # ------------------------------------------------------------------
    # Assign FINAL stable element indices.
    # ------------------------------------------------------------------

    for index, element in enumerate(
        elements
    ):

        metadata = dict(
            element.get(
                "metadata",
                {},
            )
        )

        metadata[
            "element_index"
        ] = index

        element["metadata"] = metadata

    return elements