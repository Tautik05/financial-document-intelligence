import json
from pathlib import Path
from typing import Any


def load_benchmark(
    file_path: str,
) -> dict[str, Any]:
    """
    Load retrieval benchmark definitions.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Benchmark file not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def resolve_expected_chunk_ids(
    chunks: list[dict[str, Any]],
    benchmark: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Resolve benchmark text anchors to actual chunk IDs.

    Ground truth is based on manually selected text anchors
    from the source document rather than guessed chunk IDs.
    """

    resolved_questions = []

    for question in benchmark["questions"]:

        anchor = question[
            "expected_anchor"
        ]

        matches = []

        for chunk in chunks:

            if anchor.lower() in chunk[
                "text"
            ].lower():

                matches.append(
                    chunk["metadata"][
                        "chunk_id"
                    ]
                )

        resolved = {
            **question,
            "expected_chunk_ids": matches,
        }

        resolved_questions.append(
            resolved
        )

    return resolved_questions


def calculate_hit_at_k(
    retrieved_chunk_ids: list[int],
    expected_chunk_ids: list[int],
    k: int,
) -> bool:
    """
    Return True if at least one expected chunk
    appears in the top-k retrieved chunks.
    """

    top_k = set(
        retrieved_chunk_ids[:k]
    )

    expected = set(
        expected_chunk_ids
    )

    return bool(
        top_k.intersection(expected)
    )


def calculate_metrics(
    results: list[dict[str, Any]],
) -> dict[str, float]:
    """
    Calculate overall Hit@K metrics.
    """

    if not results:
        return {
            "hit_at_1": 0.0,
            "hit_at_3": 0.0,
            "hit_at_5": 0.0,
            "hit_at_10": 0.0,
        }

    total = len(results)

    metrics = {}

    for k in (
        1,
        3,
        5,
        10,
    ):

        hits = sum(
            result[
                f"hit_at_{k}"
            ]
            for result in results
        )

        metrics[
            f"hit_at_{k}"
        ] = (
            hits / total
        ) * 100

    return metrics


def calculate_category_metrics(
    results: list[dict[str, Any]],
) -> dict[str, dict[str, float]]:
    """
    Calculate Hit@K metrics separately for each
    benchmark category.
    """

    categories = {}

    for result in results:

        category = result[
            "category"
        ]

        categories.setdefault(
            category,
            [],
        ).append(
            result
        )

    output = {}

    for category, category_results in (
        categories.items()
    ):

        metrics = {}

        total = len(
            category_results
        )

        for k in (
            1,
            3,
            5,
            10,
        ):

            hits = sum(
                result[
                    f"hit_at_{k}"
                ]
                for result in category_results
            )

            metrics[
                f"hit_at_{k}"
            ] = (
                hits / total
            ) * 100

        output[
            category
        ] = metrics

    return output