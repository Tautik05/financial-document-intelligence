import sys
import re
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


def normalize_section_name(text):
    """
    Normalize section names for comparison.

    DOCX documents may contain visually identical
    characters represented differently in Unicode,
    especially different dash characters and
    whitespace characters.

    This function is ONLY used for testing/comparison.
    It does not modify the parsed document data.
    """

    text = text.strip()

    # Normalize common Unicode dash variants.
    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("−", "-")

    # Normalize non-breaking spaces and other whitespace.
    text = text.replace("\xa0", " ")

    # Collapse repeated whitespace.
    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text


def print_element_counts(elements):
    """
    Print counts for each structural element type.
    """

    counts = {}

    for element in elements:

        element_type = element["type"]

        counts[element_type] = (
            counts.get(element_type, 0) + 1
        )

    print("Element counts:")
    print("-" * 40)

    for element_type, count in counts.items():

        print(
            f"{element_type}: {count}"
        )


def print_heading_hierarchy(elements):
    """
    Print the detected heading hierarchy.
    """

    print("\nHeading hierarchy:")
    print("=" * 100)

    for element in elements:

        if element["type"] != "heading":
            continue

        heading_type = element[
            "heading_type"
        ]

        if heading_type == "section":

            print(
                f"\n[SECTION] "
                f"{element['text']}"
            )

        elif heading_type == "major":

            print(
                f"    [MAJOR] "
                f"{element['text']}"
            )

        elif heading_type == "minor":

            print(
                f"        [MINOR] "
                f"{element['text']}"
            )


def print_contextual_elements(
    elements,
    limit=15,
):
    """
    Show real paragraphs/tables with their
    inherited structural context.
    """

    print(
        "\nSample contextual elements:"
    )

    print("=" * 100)

    count = 0

    for element in elements:

        if element["type"] not in (
            "paragraph",
            "table",
        ):
            continue

        hierarchy = element[
            "hierarchy"
        ]

        # We only care about elements that
        # have meaningful structural context.
        if hierarchy["section"] is None:
            continue

        print(
            f"\nType: {element['type']}"
        )

        print(
            f"Section: "
            f"{hierarchy['section']}"
        )

        print(
            f"Major: "
            f"{hierarchy['major']}"
        )

        print(
            f"Minor: "
            f"{hierarchy['minor']}"
        )

        if element["type"] == "paragraph":

            text = element["text"]

            print(
                f"Text: {text[:300]}"
            )

        else:

            rows = element["rows"]

            print(
                f"Rows: {len(rows)}"
            )

            if rows:

                print(
                    f"First row: "
                    f"{rows[0]}"
                )

        count += 1

        if count >= limit:
            break


def print_section_transition_tests(
    elements,
):
    """
    Verify that important document-level sections
    are correctly detected.

    Comparison is performed using normalized text
    so Unicode dash and whitespace differences do
    not produce false failures.
    """

    print(
        "\nSection transition checks:"
    )

    print("=" * 100)

    target_sections = {
        "MANAGEMENT’S DISCUSSION AND ANALYSIS "
        "OF FINANCIAL CONDITION AND RESULTS OF OPERATIONS",

        "FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA",

        "NOTES TO FINANCIAL STATEMENTS",

        "NOTE 1 — ACCOUNTING POLICIES",

        "NOTE 19 — SEGMENT INFORMATION AND GEOGRAPHIC DATA",

        "REPORT OF INDEPENDENT REGISTERED "
        "PUBLIC ACCOUNTING FIRM",

        "DIRECTORS AND EXECUTIVE OFFICERS "
        "OF MICROSOFT CORPORATION",

        "INVESTOR RELATIONS",
    }

    # Map normalized names back to their original
    # target-section strings.
    normalized_targets = {
        normalize_section_name(section): section
        for section in target_sections
    }

    found = set()

    for element in elements:

        if element["type"] != "heading":
            continue

        if element["heading_type"] != "section":
            continue

        text = element["text"]

        normalized_text = normalize_section_name(
            text
        )

        if normalized_text in normalized_targets:

            original_target = normalized_targets[
                normalized_text
            ]

            found.add(original_target)

            print(
                f"[OK] {text}"
            )

    missing = [
        section
        for section in target_sections
        if section not in found
    ]

    print(
        "\nMissing target sections:"
    )

    print("=" * 100)

    if not missing:

        print(
            "[NONE] All target sections "
            "were detected."
        )

    else:

        for section in missing:

            print(
                f"[MISSING] {section}"
            )

    print(
        f"\nDetected "
        f"{len(found)} / "
        f"{len(target_sections)} "
        f"target sections."
    )


def print_all_detected_sections(
    elements,
):
    """
    Print every detected document-level section
    in document order.
    """

    print(
        "\nAll detected sections:"
    )

    print("=" * 100)

    section_number = 0

    for element in elements:

        if element["type"] != "heading":
            continue

        if element["heading_type"] != "section":
            continue

        section_number += 1

        print(
            f"{section_number:03d}. "
            f"{element['text']}"
        )

    print(
        f"\nTotal detected sections: "
        f"{section_number}"
    )


def print_heading_false_positive_audit(
    elements,
):
    """
    Look for suspicious short generic headings.

    This is a diagnostic tool, not a classifier.
    It helps us identify whether conservative
    heading detection is incorrectly promoting
    ordinary financial labels into headings.
    """

    print(
        "\nPotential heading false positives:"
    )

    print("=" * 100)

    suspicious_terms = {
        "total",
        "current",
        "assets",
        "liabilities",
        "revenue",
        "income",
        "expenses",
        "cash",
        "debt",
        "equity",
        "credit",
        "rate",
        "balance",
        "amount",
        "year",
        "years",
        "millions",
        "percent",
    }

    found = []

    for element in elements:

        if element["type"] != "heading":
            continue

        text = element["text"].strip()

        normalized = text.lower()

        # Only inspect very short headings.
        if len(text.split()) > 3:
            continue

        if normalized in suspicious_terms:

            found.append(element)

    if not found:

        print(
            "[NONE] No obvious generic "
            "financial labels were detected "
            "as headings."
        )

        return

    for element in found:

        hierarchy = element[
            "hierarchy"
        ]

        print(
            f"[{element['heading_type'].upper()}] "
            f"{element['text']}"
        )

        print(
            f"    Section: "
            f"{hierarchy['section']}"
        )

        print(
            f"    Major: "
            f"{hierarchy['major']}"
        )

        print(
            f"    Minor: "
            f"{hierarchy['minor']}"
        )


def print_short_heading_audit(
    elements,
):
    """
    Print short headings so we can manually inspect
    whether the classifier is assigning sensible
    hierarchy levels.

    This is intentionally diagnostic and does not
    modify classification.
    """

    print(
        "\nShort heading audit:"
    )

    print("=" * 100)

    found = False

    for element in elements:

        if element["type"] != "heading":
            continue

        text = element["text"].strip()

        # Focus on short headings because these are
        # the most difficult cases for heuristic
        # classification.
        if len(text.split()) > 4:
            continue

        hierarchy = element[
            "hierarchy"
        ]

        print(
            f"[{element['heading_type'].upper()}] "
            f"{text}"
        )

        print(
            f"    Section: "
            f"{hierarchy['section']}"
        )

        print(
            f"    Major: "
            f"{hierarchy['major']}"
        )

        print(
            f"    Minor: "
            f"{hierarchy['minor']}"
        )

        found = True

    if not found:

        print(
            "[NONE] No short headings found."
        )


def print_heading_statistics(elements):
    """
    Print statistics about detected headings.

    This helps identify potentially suspicious headings
    before changing the parser heuristics.
    """

    print(
        "\nHeading statistics:"
    )

    print("=" * 100)

    counts = {
        "section": 0,
        "major": 0,
        "minor": 0,
    }

    for element in elements:

        if element["type"] != "heading":
            continue

        heading_type = element[
            "heading_type"
        ]

        if heading_type in counts:
            counts[heading_type] += 1

    print(
        f"Sections: {counts['section']}"
    )

    print(
        f"Major headings: {counts['major']}"
    )

    print(
        f"Minor headings: {counts['minor']}"
    )


def print_suspicious_headings(elements):
    """
    Print short headings that may be false positives.

    These are headings with very short text that are
    classified as major headings.
    """

    print(
        "\nPotentially suspicious major headings:"
    )

    print("=" * 100)

    suspicious_words = {
        "credit",
        "equity",
        "revenue",
        "income",
        "cash",
        "debt",
        "foreign",
        "interest",
        "valuation",
        "commercial",
        "direct",
        "overview",
    }

    found = 0

    for element in elements:

        if element["type"] != "heading":
            continue

        if element["heading_type"] != "major":
            continue

        text = element["text"].strip()

        if text.lower() not in suspicious_words:
            continue

        hierarchy = element["hierarchy"]

        print(
            f"\n[MAJOR] {text}"
        )

        print(
            f"    Section: "
            f"{hierarchy['section']}"
        )

        print(
            f"    Major: "
            f"{hierarchy['major']}"
        )

        print(
            f"    Minor: "
            f"{hierarchy['minor']}"
        )

        found += 1

    if found == 0:

        print(
            "[NONE] No suspicious headings found."
        )  


def print_suspicious_heading_details(elements):
    """
    Print detailed metadata for suspicious headings.

    This helps determine whether heading classification
    can be improved using Word styles or formatting.
    """

    print(
        "\nSuspicious heading formatting details:"
    )

    print("=" * 100)

    suspicious_words = {
        "overview",
        "direct",
        "valuation",
        "credit",
        "equity",
        "revenue",
    }

    found = 0

    for element in elements:

        if element["type"] != "heading":
            continue

        if element["heading_type"] != "major":
            continue

        text = element["text"].strip()

        if text.lower() not in suspicious_words:
            continue

        print(
            f"\nHeading: {text}"
        )

        print(
            f"Section: "
            f"{element['hierarchy']['section']}"
        )

        print(
            f"Major: "
            f"{element['hierarchy']['major']}"
        )

        print(
            f"Minor: "
            f"{element['hierarchy']['minor']}"
        )

        metadata = element["metadata"]

        print(
            f"Style: "
            f"{metadata['style']}"
        )

        print(
            "Formatting:"
        )

        for run in metadata["formatting"]:

            print(
                f"    text={run['text']!r}, "
                f"bold={run['bold']}, "
                f"italic={run['italic']}, "
                f"font_size={run['font_size']}, "
                f"font_name={run['font_name']}"
            )

        found += 1

    if found == 0:

        print(
            "[NONE] No suspicious headings found."
        )  


def print_hierarchy_transition_audit(elements):
    """
    Audit hierarchy transitions to ensure that section,
    major, and minor context is correctly reset.
    """

    print(
        "\nHierarchy transition audit:"
    )

    print("=" * 100)

    previous_section = None
    previous_major = None
    previous_minor = None

    transitions = 0

    for element in elements:

        if element["type"] != "heading":
            continue

        heading_type = element[
            "heading_type"
        ]

        hierarchy = element[
            "hierarchy"
        ]

        section = hierarchy["section"]
        major = hierarchy["major"]
        minor = hierarchy["minor"]

        # Detect a section transition.
        if (
            heading_type == "section"
            and section != previous_section
        ):

            print(
                f"\nSECTION TRANSITION"
            )

            print(
                f"From: "
                f"{previous_section}"
            )

            print(
                f"To:   "
                f"{section}"
            )

            print(
                f"Major after transition: "
                f"{major}"
            )

            print(
                f"Minor after transition: "
                f"{minor}"
            )

            if (
                major is not None
                or minor is not None
            ):

                print(
                    "[WARNING] "
                    "Hierarchy was not fully reset."
                )

            else:

                print(
                    "[OK] "
                    "Hierarchy reset correctly."
                )

            transitions += 1

        previous_section = section
        previous_major = major
        previous_minor = minor

    print(
        f"\nTotal section transitions: "
        f"{transitions}"
    )  


def print_section_inspection(
    elements,
    target_section,
):
    """
    Inspect the raw sequence of elements belonging to a
    specific document section.

    Matching is normalized so that differences in whitespace
    and Unicode formatting do not cause false failures.
    """

    import re
    import unicodedata

    print("\nSection inspection:")
    print("=" * 100)

    print(
        f"Target: {target_section}"
    )

    print("=" * 100)

    # ---------------------------------------------------------
    # Normalization helper
    # ---------------------------------------------------------

    def normalize_text(text):
        """
        Normalize text for reliable comparison.
        """

        if text is None:
            return ""

        text = unicodedata.normalize(
            "NFKC",
            str(text),
        )

        # Normalize whitespace
        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    normalized_target = normalize_text(
        target_section
    )

    # ---------------------------------------------------------
    # Find target section
    # ---------------------------------------------------------

    target_index = None

    for index, element in enumerate(elements):

        if element.get("type") != "heading":
            continue

        if element.get("heading_type") != "section":
            continue

        actual_text = element.get(
            "text",
            "",
        )

        normalized_actual = normalize_text(
            actual_text
        )

        if normalized_actual == normalized_target:

            target_index = index

            print(
                f"Section heading found at "
                f"element index: {index}"
            )

            print(
                f"Actual text: "
                f"{actual_text!r}"
            )

            break

    # ---------------------------------------------------------
    # Target not found
    # ---------------------------------------------------------

    if target_index is None:

        print(
            "[ERROR] Target section heading "
            "was not found."
        )

        print(
            "\nDebugging section headings:"
        )

        print("-" * 100)

        for index, element in enumerate(elements):

            if element.get("type") != "heading":
                continue

            if element.get(
                "heading_type"
            ) != "section":
                continue

            text = element.get(
                "text",
                "",
            )

            # Print anything containing NOTE 19
            # so we can identify normalization issues.
            if "NOTE 19" in text.upper():

                print(
                    f"\nElement index: {index}"
                )

                print(
                    f"Raw text: {text!r}"
                )

                print(
                    f"Normalized: "
                    f"{normalize_text(text)!r}"
                )

                print(
                    f"Target normalized: "
                    f"{normalized_target!r}"
                )

        return

    # ---------------------------------------------------------
    # Collect elements until next section
    # ---------------------------------------------------------

    section_elements = []

    for index in range(
        target_index,
        len(elements),
    ):

        element = elements[index]

        # Skip the target heading itself when
        # checking for the next section.
        if index != target_index:

            if (
                element.get("type")
                == "heading"
                and
                element.get(
                    "heading_type"
                )
                == "section"
            ):

                break

        section_elements.append(
            element
        )

    # ---------------------------------------------------------
    # Summary
    # ---------------------------------------------------------

    print(
        f"\nTotal elements in section: "
        f"{len(section_elements)}"
    )

    # ---------------------------------------------------------
    # Print raw sequence
    # ---------------------------------------------------------

    for position, element in enumerate(
        section_elements
    ):

        element_type = element.get(
            "type"
        )

        hierarchy = element.get(
            "hierarchy",
            {},
        )

        print(
            f"\n[{position:03d}] "
            f"TYPE: {element_type}"
        )

        print(
            f"    Section: "
            f"{hierarchy.get('section')}"
        )

        print(
            f"    Major: "
            f"{hierarchy.get('major')}"
        )

        print(
            f"    Minor: "
            f"{hierarchy.get('minor')}"
        )

        # -----------------------------------------------------
        # Heading
        # -----------------------------------------------------

        if element_type == "heading":

            print(
                f"    Heading type: "
                f"{element.get('heading_type')}"
            )

            print(
                f"    Text: "
                f"{element.get('text')}"
            )

        # -----------------------------------------------------
        # Paragraph
        # -----------------------------------------------------

        elif element_type == "paragraph":

            text = element.get(
                "text",
                "",
            )

            print(
                f"    Text: "
                f"{text[:500]}"
            )

        # -----------------------------------------------------
        # Table
        # -----------------------------------------------------

        elif element_type == "table":

            rows = element.get(
                "rows",
                [],
            )

            print(
                f"    Rows: "
                f"{len(rows)}"
            )

            if rows:

                print(
                    f"    First row: "
                    f"{rows[0]}"
                )

                
if __name__ == "__main__":

    elements = parse_docx_structure(
        FILE_PATH
    )

    print_element_counts(
        elements
    )

    print_heading_hierarchy(
        elements
    )

    print_contextual_elements(
        elements,
        limit=15,
    )

    print_section_transition_tests(
        elements
    )

    print_all_detected_sections(
        elements
    )

    print_heading_false_positive_audit(
        elements
    )

    print_short_heading_audit(
        elements
    )

    print_heading_statistics(
        elements
    )

    print_suspicious_headings(
        elements
    )

    print_suspicious_heading_details(
        elements
    )

    print_hierarchy_transition_audit(
        elements
    )

    print_section_inspection(
        elements,
        "NOTE 19 — SEGMENT INFORMATION AND GEOGRAPHIC DATA",
    )