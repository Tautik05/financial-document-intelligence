from __future__ import annotations

import re
from collections import defaultdict
from statistics import median
from typing import Any


# ============================================================================
# PATTERNS
# ============================================================================


PAGE_NUMBER_PATTERN = re.compile(
    r"^(?:page\s+)?\d+(?:\s+of\s+\d+)?$",
    re.IGNORECASE,
)


FOOTNOTE_MARKER_PATTERN = re.compile(
    r"^(?:\*+|\(\d+\)|\[\d+\])"
)


NUMBERED_SECTION_PATTERN = re.compile(
    r"^(?:"
    r"(?:item|part|chapter|section|note)\s+"
    r"(?:\d+[A-Za-z]?|[IVXLC]+)"
    r"(?:\s*[\.:]\s*|\s*$)"
    r"|"
    r"\d+(?:\.\d+){1,4}\s+"
    r"|"
    r"[IVXLC]+(?:\.\d+){1,3}\s+"
    r")",
    re.IGNORECASE,
)


# ============================================================================
# FRONT MATTER
# ============================================================================


NON_SECTION_PREFIXES = (
    "united states securities and exchange commission",
    "securities and exchange commission",
    "washington, d.c.",
    "form 10-k",
    "form 10-q",
    "form 20-f",
    "form 40-f",
    "commission file number",
    "registrant's telephone number",
    "registrant’s telephone number",
    "address of principal executive offices",
    "exact name of registrant",
    "securities registered pursuant",
    "securities registered under",
    "annual report pursuant",
    "transition report pursuant",
    "for the fiscal year ended",
    "for the year ended",
    "for the transition period",
    "table of contents",
    "documents incorporated by reference",
    "signatures",
)


NON_SECTION_EXACT = {
    "yes",
    "no",
    "none",
    "not applicable",
    "n/a",
    "na",
}


# ============================================================================
# ACCESSORS
# ============================================================================


def get_text(
    element: dict[str, Any],
) -> str:

    value = element.get(
        "text"
    )

    return (
        value.strip()
        if isinstance(value, str)
        else ""
    )


def is_text_element(
    element: dict[str, Any],
) -> bool:

    return element.get("type") in {
        "text",
        "paragraph",
    }


def is_table(
    element: dict[str, Any],
) -> bool:

    return element.get("type") == "table"


def get_metadata(
    element: dict[str, Any],
) -> dict[str, Any]:

    metadata = element.get(
        "metadata"
    )

    return (
        metadata
        if isinstance(metadata, dict)
        else {}
    )


def get_page(
    element: dict[str, Any],
) -> int | None:

    page = get_metadata(
        element
    ).get("page")

    return (
        page
        if isinstance(page, int)
        else None
    )


def get_bbox(
    element: dict[str, Any],
) -> tuple[
    float,
    float,
    float,
    float,
] | None:

    bbox = element.get(
        "bbox"
    )

    if bbox is None:
        bbox = get_metadata(
            element
        ).get("bbox")

    if not bbox:
        return None

    try:

        if len(bbox) != 4:
            return None

        return tuple(
            float(value)
            for value in bbox
        )

    except (
        TypeError,
        ValueError,
    ):
        return None


# ============================================================================
# TEXT QUALITY
# ============================================================================


def normalize_for_comparison(
    text: str,
) -> str:

    text = text.lower()

    text = re.sub(
        r"\d+",
        "#",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def normalize_heading_text(
    text: str,
) -> str:

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def calculate_text_quality(
    text: str,
) -> float:

    if not text:
        return 0.0

    text = text.strip()

    if len(text) < 3:
        return 0.10

    score = 1.0

    tokens = text.split()

    if len(tokens) >= 5:

        short_tokens = sum(
            1
            for token in tokens
            if len(token) == 1
            and token.isalpha()
        )

        ratio = (
            short_tokens
            / len(tokens)
        )

        if ratio > 0.55:
            score -= 0.60

        elif ratio > 0.40:
            score -= 0.45

        elif ratio > 0.30:
            score -= 0.30

        elif ratio > 0.20:
            score -= 0.15

    alphanumeric = sum(
        character.isalnum()
        for character in text
    )

    ratio = (
        alphanumeric
        / len(text)
    )

    if ratio < 0.35:
        score -= 0.35

    elif ratio < 0.50:
        score -= 0.20

    if re.search(
        r"[_]{4,}|[.\-]{6,}",
        text,
    ):
        score -= 0.20

    return max(
        0.0,
        min(1.0, score),
    )


# ============================================================================
# PAGE GEOMETRY
# ============================================================================


def calculate_page_geometry(
    elements: list[dict[str, Any]],
) -> dict[
    int,
    tuple[float, float],
]:

    geometry: dict[
        int,
        tuple[float, float],
    ] = {}

    for element in elements:

        page = get_page(
            element
        )

        if page is None:
            continue

        metadata = get_metadata(
            element
        )

        width = metadata.get(
            "page_width"
        )

        height = metadata.get(
            "page_height"
        )

        if (
            isinstance(width, (int, float))
            and isinstance(height, (int, float))
            and width > 0
            and height > 0
        ):

            geometry[page] = (
                float(width),
                float(height),
            )

    return geometry


def get_vertical_position(
    element: dict[str, Any],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
) -> str | None:

    page = get_page(
        element
    )

    bbox = get_bbox(
        element
    )

    if (
        page is None
        or bbox is None
    ):
        return None

    dimensions = page_geometry.get(
        page
    )

    if dimensions is None:
        return None

    _, page_height = dimensions

    _, y0, _, y1 = bbox

    top_ratio = y0 / page_height
    bottom_ratio = y1 / page_height

    if top_ratio <= 0.10:
        return "top"

    if bottom_ratio >= 0.90:
        return "bottom"

    return "middle"


def get_horizontal_position(
    element: dict[str, Any],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
) -> str | None:

    page = get_page(
        element
    )

    bbox = get_bbox(
        element
    )

    if (
        page is None
        or bbox is None
    ):
        return None

    dimensions = page_geometry.get(
        page
    )

    if dimensions is None:
        return None

    page_width, _ = dimensions

    x0, _, x1, _ = bbox

    center_x = (
        x0 + x1
    ) / 2

    ratio = center_x / page_width

    if ratio < 0.40:
        return "left"

    if ratio > 0.60:
        return "right"

    return "center"


# ============================================================================
# TYPOGRAPHY BASELINES
# ============================================================================


def calculate_page_font_baselines(
    elements: list[dict[str, Any]],
) -> dict[int, float]:

    page_sizes = defaultdict(list)

    for element in elements:

        if not is_text_element(
            element
        ):
            continue

        page = get_page(
            element
        )

        if page is None:
            continue

        font_size = get_metadata(
            element
        ).get(
            "font_size_median"
        )

        if isinstance(
            font_size,
            (int, float),
        ) and font_size > 0:

            page_sizes[page].append(
                float(font_size)
            )

    return {
        page: median(values)
        for page, values in page_sizes.items()
        if values
    }


# ============================================================================
# REPEATED PAGE FURNITURE
# ============================================================================


def detect_repeated_page_furniture(
    elements: list[dict[str, Any]],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
    minimum_pages: int = 5,
) -> set[str]:

    occurrences = defaultdict(set)
    positions = defaultdict(set)

    for element in elements:

        if not is_text_element(
            element
        ):
            continue

        text = get_text(
            element
        )

        if not text or len(text) > 180:
            continue

        position = get_vertical_position(
            element,
            page_geometry,
        )

        if position not in {
            "top",
            "bottom",
        }:
            continue

        page = get_page(
            element
        )

        if page is None:
            continue

        normalized = normalize_for_comparison(
            text
        )

        if not normalized:
            continue

        occurrences[
            normalized
        ].add(page)

        positions[
            normalized
        ].add(position)

    repeated = set()

    for text, pages in occurrences.items():

        if len(pages) < minimum_pages:
            continue

        if len(positions[text]) != 1:
            continue

        repeated.add(text)

    return repeated


# ============================================================================
# HEADING SIGNALS
# ============================================================================


def looks_like_all_caps(
    text: str,
) -> bool:

    letters = [
        character
        for character in text
        if character.isalpha()
    ]

    if not letters:
        return False

    uppercase_ratio = (
        sum(
            character.isupper()
            for character in letters
        )
        / len(letters)
    )

    return uppercase_ratio >= 0.85


def looks_like_numbered_section(
    text: str,
) -> bool:

    return bool(
        NUMBERED_SECTION_PATTERN.match(
            text
        )
    )


def looks_like_title(
    text: str,
) -> bool:

    words = text.split()

    if not 1 <= len(words) <= 10:
        return False

    meaningful = [
        word
        for word in words
        if any(
            character.isalpha()
            for character in word
        )
    ]

    if not meaningful:
        return False

    capitalized = sum(
        1
        for word in meaningful
        if word[0].isupper()
    )

    return (
        capitalized
        / len(meaningful)
        >= 0.65
    )


def looks_like_list_item(
    text: str,
) -> bool:

    normalized = normalize_heading_text(
        text
    )

    return bool(
        re.match(
            r"^(?:"
            r"[-•▪◦‣*]"
            r"|\d+[.)]"
            r"|\([A-Z]\)"
            r"|[A-Z]\)"
            r"|\([ivxlcdm]+\)"
            r"|[ivxlcdm]+\)"
            r")\s+",
            normalized,
            re.IGNORECASE,
        )
    )


# ============================================================================
# NON-SECTION DETECTION
# ============================================================================


def is_obvious_non_section(
    text: str,
) -> bool:

    normalized = normalize_heading_text(
        text
    )

    lowered = normalized.lower()

    if lowered in NON_SECTION_EXACT:
        return True

    if any(
        lowered.startswith(prefix)
        for prefix in NON_SECTION_PREFIXES
    ):
        return True

    if re.search(
        r"https?://|www\.|@\S+\.",
        lowered,
    ):
        return True

    if re.fullmatch(
        r"[_\-=\s]{5,}",
        normalized,
    ):
        return True

    digits = sum(
        character.isdigit()
        for character in normalized
    )

    if (
        len(normalized) <= 80
        and digits >= 7
        and (
            digits
            / max(len(normalized), 1)
            > 0.12
        )
    ):
        return True

    return False


# ============================================================================
# HEADING DETECTION
# ============================================================================


def detect_heading(
    element: dict[str, Any],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
    page_font_baselines: dict[int, float],
) -> tuple[bool, float]:

    text = get_text(
        element
    )

    if not text:
        return False, 0.0

    normalized = normalize_heading_text(
        text
    )

    words = normalized.split()

    if len(normalized) < 3:
        return False, 0.0

    if len(normalized) > 140:
        return False, 0.0

    if len(words) > 16:
        return False, 0.0

    if normalized.endswith(
        (
            ".",
            ",",
            ";",
            "?",
            "!",
        )
    ):
        return False, 0.0

    if is_obvious_non_section(
        normalized
    ):
        return False, 0.0

    if looks_like_list_item(
        normalized
    ):
        return False, 0.0

    quality = calculate_text_quality(
        normalized
    )

    if quality < 0.50:
        return False, quality

    numeric_tokens = sum(
        1
        for token in words
        if any(
            character.isdigit()
            for character in token
        )
    )

    numeric_ratio = (
        numeric_tokens
        / len(words)
        if words
        else 0.0
    )

    if (
        len(words) >= 2
        and numeric_ratio >= 0.50
    ):
        return False, 0.10

    numbered = looks_like_numbered_section(
        normalized
    )

    all_caps = looks_like_all_caps(
        normalized
    )

    title_like = looks_like_title(
        normalized
    )

    metadata = get_metadata(
        element
    )

    bold_ratio = metadata.get(
        "bold_ratio",
        0.0,
    )

    font_size = metadata.get(
        "font_size_median"
    )

    baseline = None

    page = get_page(
        element
    )

    if page is not None:

        baseline = page_font_baselines.get(
            page
        )

    relative_font_size = 1.0

    if (
        isinstance(font_size, (int, float))
        and isinstance(baseline, (int, float))
        and baseline > 0
    ):

        relative_font_size = (
            float(font_size)
            / float(baseline)
        )

    vertical_position = (
        get_vertical_position(
            element,
            page_geometry,
        )
    )

    score = 0.0

    if numbered:
        score += 0.55

    if all_caps:
        score += 0.18

    elif title_like:
        score += 0.10

    if (
        isinstance(
            bold_ratio,
            (int, float),
        )
        and bold_ratio >= 0.70
    ):

        score += 0.25

    elif (
        isinstance(
            bold_ratio,
            (int, float),
        )
        and bold_ratio >= 0.50
    ):

        score += 0.12

    if relative_font_size >= 1.30:
        score += 0.35

    elif relative_font_size >= 1.20:
        score += 0.25

    elif relative_font_size >= 1.12:
        score += 0.12

    if len(words) <= 8:
        score += 0.10

    if vertical_position == "middle":
        score += 0.05

    if (
        numeric_ratio > 0.20
        and not numbered
    ):
        score -= 0.20

    if len(words) > 12:
        score -= 0.20

    # Explicit numbered sections.
    if (
        numbered
        and quality >= 0.70
        and (
            bold_ratio >= 0.35
            or relative_font_size >= 1.05
            or len(words) <= 8
        )
    ):

        return (
            True,
            min(
                0.99,
                max(
                    0.80,
                    score,
                ),
            ),
        )

    # Strong all-caps headings.
    if (
        all_caps
        and len(words) <= 10
        and (
            bold_ratio >= 0.50
            or relative_font_size >= 1.12
        )
    ):

        return (
            True,
            min(
                0.95,
                max(
                    0.70,
                    score,
                ),
            ),
        )

    # Title-style headings.
    if (
        title_like
        and len(words) <= 10
        and bold_ratio >= 0.70
        and relative_font_size >= 1.12
    ):

        return (
            True,
            min(
                0.90,
                max(
                    0.70,
                    score,
                ),
            ),
        )

    if score >= 0.75:

        return (
            True,
            min(
                0.90,
                score,
            ),
        )

    return (
        False,
        max(
            0.0,
            min(
                1.0,
                score,
            ),
        ),
    )


# ============================================================================
# TABLE QUALITY
# ============================================================================


def calculate_table_quality(
    element: dict[str, Any],
) -> float:

    rows = element.get(
        "rows",
        [],
    )

    if not isinstance(
        rows,
        list,
    ):
        return 0.0

    valid_rows = [
        row
        for row in rows
        if isinstance(row, list)
    ]

    if not valid_rows:
        return 0.0

    column_counts = [
        len(row)
        for row in valid_rows
        if row
    ]

    if not column_counts:
        return 0.0

    max_columns = max(
        column_counts
    )

    if max_columns <= 1:
        return 0.25

    cells = []

    for row in valid_rows:

        for cell in row:

            text = str(
                cell
            ).strip()

            if text:
                cells.append(
                    text
                )

    if not cells:
        return 0.0

    cell_lengths = [
        len(cell)
        for cell in cells
    ]

    average_cell_length = (
        sum(cell_lengths)
        / len(cell_lengths)
    )

    max_cell_length = max(
        cell_lengths
    )

    score = 0.70

    if max_cell_length > 3000:
        score -= 0.35

    elif max_cell_length > 2000:
        score -= 0.25

    elif max_cell_length > 1000:
        score -= 0.15

    if average_cell_length > 2000:
        score -= 0.30

    elif average_cell_length > 1000:
        score -= 0.20

    elif average_cell_length > 500:
        score -= 0.10

    if (
        len(valid_rows) <= 2
        and average_cell_length > 500
    ):
        score -= 0.30

    if max_columns >= 15:
        score -= 0.25

    elif max_columns >= 10:
        score -= 0.10

    return max(
        0.0,
        min(1.0, score),
    )


# ============================================================================
# COLUMN DETECTION
# ============================================================================


def calculate_column_counts(
    elements: list[dict[str, Any]],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
) -> dict[int, int]:

    result: dict[int, int] = {}

    page_elements = defaultdict(list)

    for element in elements:

        page = get_page(
            element
        )

        if page is not None:
            page_elements[
                page
            ].append(element)

    for page, items in page_elements.items():

        dimensions = page_geometry.get(
            page
        )

        if dimensions is None:
            result[page] = 1
            continue

        page_width, _ = dimensions

        left = 0
        right = 0

        for element in items:

            if not is_text_element(
                element
            ):
                continue

            bbox = get_bbox(
                element
            )

            if bbox is None:
                continue

            x0, _, x1, _ = bbox

            width = x1 - x0

            if width >= page_width * 0.65:
                continue

            center = (
                x0 + x1
            ) / 2

            ratio = (
                center
                / page_width
            )

            if ratio < 0.40:
                left += 1

            elif ratio > 0.60:
                right += 1

        result[page] = (
            2
            if left >= 3
            and right >= 3
            else 1
        )

    return result


# ============================================================================
# ELEMENT CLASSIFICATION
# ============================================================================


def classify_element(
    element: dict[str, Any],
    repeated_furniture: set[str],
    page_geometry: dict[
        int,
        tuple[float, float],
    ],
    page_font_baselines: dict[int, float],
) -> tuple[str, float]:

    if is_table(element):

        quality = calculate_table_quality(
            element
        )

        if quality < 0.40:

            return (
                "low_quality_table",
                quality,
            )

        return (
            "table",
            quality,
        )

    if not is_text_element(
        element
    ):

        return (
            str(
                element.get(
                    "type",
                    "unknown",
                )
            ),
            0.50,
        )

    text = get_text(
        element
    )

    if not text:

        return (
            "empty",
            1.0,
        )

    text_quality = calculate_text_quality(
        text
    )

    if text_quality < 0.35:

        return (
            "low_quality_text",
            text_quality,
        )

    normalized = normalize_for_comparison(
        text
    )

    position = get_vertical_position(
        element,
        page_geometry,
    )

    if PAGE_NUMBER_PATTERN.fullmatch(
        text.strip()
    ):

        return (
            "page_number",
            0.98,
        )

    if (
        normalized in repeated_furniture
        and position in {
            "top",
            "bottom",
        }
    ):

        return (
            "header"
            if position == "top"
            else "footer",
            0.96,
        )

    if (
        position == "bottom"
        and FOOTNOTE_MARKER_PATTERN.match(
            text
        )
        and len(text) < 500
    ):

        return (
            "footnote",
            0.80,
        )

    is_heading, confidence = detect_heading(
        element,
        page_geometry,
        page_font_baselines,
    )

    if is_heading:

        return (
            "section",
            confidence,
        )

    return (
        "paragraph",
        max(
            0.50,
            text_quality,
        ),
    )


# ============================================================================
# SECTION CONTEXT
# ============================================================================


def attach_section_context(
    elements: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    current_section: str | None = None

    section_depth = 0

    result = []

    for element in elements:

        updated = dict(
            element
        )

        metadata = dict(
            get_metadata(
                element
            )
        )

        structure_type = metadata.get(
            "structure_type"
        )

        if structure_type == "section":

            title = get_text(
                element
            )

            if title:

                current_section = (
                    normalize_heading_text(
                        title
                    )
                )

                section_depth = (
                    _infer_section_depth(
                        current_section
                    )
                )

        metadata[
            "section"
        ] = current_section

        metadata[
            "section_depth"
        ] = section_depth

        updated[
            "metadata"
        ] = metadata

        result.append(
            updated
        )

    return result


def _infer_section_depth(
    title: str,
) -> int:

    match = re.match(
        r"^(\d+(?:\.\d+)*)\s+",
        title,
    )

    if match:
        return (
            match.group(1).count(".")
            + 1
        )

    match = re.match(
        r"^(?:part|item|chapter|section|note)\s+"
        r"([ivxlcdm]+|\d+)",
        title,
        re.IGNORECASE,
    )

    if match:
        return 1

    return 1


# ============================================================================
# MAIN ANALYZER
# ============================================================================


def analyze_document(
    elements: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    if not elements:
        return []

    page_geometry = (
        calculate_page_geometry(
            elements
        )
    )

    page_font_baselines = (
        calculate_page_font_baselines(
            elements
        )
    )

    repeated_furniture = (
        detect_repeated_page_furniture(
            elements,
            page_geometry,
        )
    )

    column_counts = (
        calculate_column_counts(
            elements,
            page_geometry,
        )
    )

    analyzed = []

    for reading_order, element in enumerate(
        elements
    ):

        structure_type, confidence = (
            classify_element(
                element,
                repeated_furniture,
                page_geometry,
                page_font_baselines,
            )
        )

        result = dict(
            element
        )

        metadata = dict(
            get_metadata(
                element
            )
        )

        page = get_page(
            element
        )

        metadata[
            "structure_type"
        ] = structure_type

        metadata[
            "structure_confidence"
        ] = confidence

        metadata[
            "reading_order"
        ] = reading_order

        metadata[
            "vertical_position"
        ] = get_vertical_position(
            element,
            page_geometry,
        )

        metadata[
            "horizontal_position"
        ] = get_horizontal_position(
            element,
            page_geometry,
        )

        metadata[
            "column_count"
        ] = column_counts.get(
            page,
            1,
        )

        if structure_type in {
            "table",
            "low_quality_table",
        }:

            metadata[
                "table_quality"
            ] = confidence

            metadata[
                "table_row_count"
            ] = (
                len(
                    element.get(
                        "rows",
                        [],
                    )
                )
                if isinstance(
                    element.get("rows"),
                    list,
                )
                else 0
            )

        result[
            "metadata"
        ] = metadata

        analyzed.append(
            result
        )

    return attach_section_context(
        analyzed
    )


# ============================================================================
# PUBLIC API
# ============================================================================


def analyze_structure(
    elements: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    return analyze_document(
        elements
    )